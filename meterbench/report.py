"""Summarises results into results/report.md and a chart."""
import collections
import json
import os


def run(out_dir: str, res_dir: str):
    rows = [json.loads(l) for l in open(os.path.join(out_dir, "results.jsonl"))]
    tasks = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(out_dir, "tasks.jsonl"))}
    types = ["read", "digit_at", "compare", "usage"]
    levels = ["clean", "mild", "hard"]
    grid = {(t, l): [0, 0] for t in types for l in levels}
    for r in rows:
        g = grid[(r["type"], r["level"])]
        g[1] += 1
        g[0] += r["correct"]
    lines = ["# Results", "", f"Model: `{rows[0]['model']}`  |  tasks scored: {len(rows)}", "",
             "| Task | clean | mild | hard |", "|---|---|---|---|"]
    for t in types:
        cells = [f"{grid[(t, l)][0]}/{grid[(t, l)][1]} ({100 * grid[(t, l)][0] / max(grid[(t, l)][1], 1):.0f}%)" for l in levels]
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    tot = {l: [sum(grid[(t, l)][0] for t in types), sum(grid[(t, l)][1] for t in types)] for l in levels}
    lines.append("| **all** | " + " | ".join(f"{tot[l][0]}/{tot[l][1]} ({100 * tot[l][0] / max(tot[l][1], 1):.0f}%)" for l in levels) + " |")
    # digit confusion on full readings
    conf = collections.Counter()
    for r in rows:
        if r["type"] == "read" and not r["correct"] and r["parsed"] is not None:
            truth = r["answer"].replace(".", "")
            got = f"{r['parsed']:.1f}".replace(".", "").zfill(6)
            if len(got) == len(truth):
                for a, b in zip(truth, got):
                    if a != b:
                        conf[(a, b)] += 1
    lines += ["", "## Most common digit confusions (true -> read), full-reading task", ""]
    lines += [f"- {a} read as {b}: {c} times" for (a, b), c in conf.most_common(8)] or ["- none"]
    wrong = [r for r in rows if not r["correct"]][:12]
    lines += ["", "## Example failures", "", "| id | truth | model answer |", "|---|---|---|"]
    lines += [f"| {r['id']} | {r['answer']} | {r['parsed']} |" for r in wrong]
    os.makedirs(res_dir, exist_ok=True)
    open(os.path.join(res_dir, "report.md"), "w").write("\n".join(lines) + "\n")
    json.dump({f"{t}|{l}": grid[(t, l)] for t in types for l in levels}, open(os.path.join(res_dir, "summary.json"), "w"), indent=2)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 3.6))
        w = 0.25
        for i, l in enumerate(levels):
            ax.bar([j + i * w for j in range(4)], [100 * grid[(t, l)][0] / max(grid[(t, l)][1], 1) for t in types], w, label=l)
        ax.set_xticks([j + w for j in range(4)])
        ax.set_xticklabels(["full reading", "digit at position", "compare two", "usage (diff)"])
        ax.set_ylabel("accuracy %")
        ax.set_ylim(0, 105)
        ax.legend()
        ax.set_title(f"{rows[0]['model']} on MeterBench")
        fig.tight_layout()
        fig.savefig(os.path.join(res_dir, "accuracy.png"), dpi=150)
    except ImportError:
        pass
    print("\n".join(lines))
