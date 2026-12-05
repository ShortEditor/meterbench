"""Task generation: turns random meter readings into verified visual questions."""
import json
import os
import random
from . import render as R
from .verify import decode

TASK_TYPES = ("read", "digit_at", "compare", "usage")


def _val(rng):
    # bias toward digits that models and OCR often confuse (1/7, 3/8, 5/6, 0)
    pool = "0123456789" + "1738560"
    return int("".join(rng.choice(pool) for _ in range(6)))


def _verified(v):
    """True when the independent decoder reads the clean render back to the label."""
    return decode(R.render_clean(v)) == R.reading_to_str(v)


def build(out_dir: str, per_cell: int, seed: int):
    rng = random.Random(seed)
    img_dir = os.path.join(out_dir, "images")
    os.makedirs(img_dir, exist_ok=True)
    tasks, rejected = [], 0
    for ttype in TASK_TYPES:
        for level in R.LEVELS:
            made = 0
            while made < per_cell:
                tid = f"{ttype}-{level}-{made:02d}"
                if ttype in ("read", "digit_at"):
                    v = _val(rng)
                    if not _verified(v):
                        rejected += 1
                        continue
                    path = os.path.join(img_dir, tid + ".png")
                    R.render(v, level, seed).save(path)
                    if ttype == "read":
                        q = ("This is a photo of an electricity meter display with five black digits and one red "
                             "decimal digit. Read the full reading in kWh. Reply with only the number, like 01234.5")
                        ans = R.reading_to_str(v)
                        extra = {}
                    else:
                        k = rng.randint(1, 6)
                        q = (f"This is a photo of an electricity meter display. Counting from the left, what digit is in "
                             f"position {k}? The decimal point is not a position and the red digit is position 6. "
                             f"Reply with a single digit only.")
                        ans = f"{v:06d}"[k - 1]
                        extra = {"position": k}
                    tasks.append(dict(id=tid, type=ttype, level=level, images=[path], question=q, answer=ans,
                                      spec={"reading_tenths": v, **extra}, verified=True))
                else:
                    a, b = _val(rng), _val(rng)
                    if ttype == "usage":
                        a, b = sorted((a % 900000, b % 900000))
                        b = a + (b - a) % 9000          # keep the difference below 900.0 kWh
                    if a == b or not (_verified(a) and _verified(b)):
                        rejected += 1
                        continue
                    pa = os.path.join(img_dir, tid + "-a.png")
                    pb = os.path.join(img_dir, tid + "-b.png")
                    ia, ib = R.render(a, level, seed), R.render(b, level, seed + 1)
                    path = os.path.join(img_dir, tid + ".png")
                    if ttype == "compare":
                        R.stack(ia, ib, "A", "B").save(path)
                        q = ("The image shows two electricity meter displays, A on top and B below. "
                             "Which meter shows the higher reading? Reply with only the letter A or B.")
                        ans = "A" if a > b else "B"
                    else:
                        R.stack(ia, ib, "PREVIOUS reading", "CURRENT reading").save(path)
                        q = ("The top meter is the previous reading and the bottom meter is the current reading. "
                             "How many kWh were used (current minus previous)? Reply with only the number, like 123.4")
                        ans = f"{(b - a) / 10:.1f}"
                    tasks.append(dict(id=tid, type=ttype, level=level, images=[path], question=q, answer=ans,
                                      spec={"a_tenths": a, "b_tenths": b}, verified=True))
                made += 1
    with open(os.path.join(out_dir, "tasks.jsonl"), "w") as f:
        for t in tasks:
            t["images"] = [os.path.relpath(p, out_dir) for p in t["images"]]
            f.write(json.dumps(t) + "\n")
    meta = {"seed": seed, "per_cell": per_cell, "tasks": len(tasks), "rejected_by_verifier": rejected}
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), indent=2)
    return tasks, meta
