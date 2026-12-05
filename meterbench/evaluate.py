"""Runs a vision model (any OpenAI-compatible endpoint) on the tasks and scores it."""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request

BASE = os.environ.get("MB_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.environ.get("MB_MODEL", "qwen/qwen3.8-27b")


def _key():
    k = os.environ.get("MB_API_KEY") or os.environ.get("GROQ_API_KEY")
    if not k and os.environ.get("MB_API_KEY_FILE"):
        k = open(os.environ["MB_API_KEY_FILE"]).read().strip()
    if not k:
        raise SystemExit("Set MB_API_KEY, GROQ_API_KEY or MB_API_KEY_FILE (keys stay in the environment).")
    return k


def ask(image_path: str, question: str, retries: int = 6) -> str:
    b64 = base64.b64encode(open(image_path, "rb").read()).decode()
    body = json.dumps({
        "model": MODEL, "max_tokens": 300, "temperature": 0,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}]}],
    }).encode()
    for attempt in range(retries):
        req = urllib.request.Request(BASE + "/chat/completions", body,
                                     {"Authorization": "Bearer " + _key(), "Content-Type": "application/json",
                                      "User-Agent": "meterbench/0.1"})
        try:
            data = json.loads(urllib.request.urlopen(req, timeout=90).read())
            return data["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                wait = float(e.headers.get("retry-after", 5 * (attempt + 1)))
                time.sleep(min(wait, 60))
                continue
            raise
        except Exception:
            time.sleep(3)
    return ""


NUM = re.compile(r"-?\d+(?:\.\d+)?")


def parse(ttype: str, raw: str):
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    if ttype in ("read", "usage"):
        m = NUM.findall(text)
        return float(m[-1]) if m else None
    if ttype == "digit_at":
        m = re.findall(r"(?<!\d)\d(?!\d)", text)
        return m[-1] if m else None
    m = re.findall(r"\b([AB])\b", text)
    return m[-1] if m else None


def is_correct(ttype: str, parsed, answer: str) -> bool:
    if parsed is None:
        return False
    if ttype in ("read", "usage"):
        return abs(parsed - float(answer)) < 0.05
    return str(parsed) == answer


def run(out_dir: str, limit: int | None = None, pause: float = 0.6, per_cell: int | None = None):
    tasks = [json.loads(l) for l in open(os.path.join(out_dir, "tasks.jsonl"))]
    if per_cell:
        tasks = [t for t in tasks if int(t['id'].rsplit('-', 1)[1]) < per_cell]
    res_path = os.path.join(out_dir, "results.jsonl")
    done = {json.loads(l)["id"] for l in open(res_path)} if os.path.exists(res_path) else set()
    n = 0
    with open(res_path, "a") as f:
        for t in tasks:
            if t["id"] in done:
                continue
            raw = ask(os.path.join(out_dir, t["images"][0]), t["question"])
            parsed = parse(t["type"], raw)
            row = {"id": t["id"], "type": t["type"], "level": t["level"], "answer": t["answer"], "raw": raw[:400],
                   "parsed": parsed, "correct": is_correct(t["type"], parsed, t["answer"]), "model": MODEL}
            f.write(json.dumps(row) + "\n")
            f.flush()
            n += 1
            print(f"{t['id']:<18} answer={t['answer']:<8} parsed={parsed!s:<8} {'OK' if row['correct'] else 'WRONG'}", flush=True)
            time.sleep(pause)
            if limit and n >= limit:
                break
