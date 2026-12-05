import argparse
import os
from . import tasks, evaluate, mutation, report, render, verify


def main():
    p = argparse.ArgumentParser(prog="meterbench")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="build verified tasks")
    g.add_argument("--out", default="outputs")
    g.add_argument("--per-cell", type=int, default=10)
    g.add_argument("--seed", type=int, default=2026)
    e = sub.add_parser("evaluate", help="score a vision model (needs an API key in the environment)")
    e.add_argument("--out", default="outputs")
    e.add_argument("--limit", type=int)
    e.add_argument("--per-cell", type=int, help="score only the first N tasks of every (type, level) cell")
    m = sub.add_parser("mutate", help="mutation tests for the verifier")
    m.add_argument("--out", default="results/mutation.json")
    r = sub.add_parser("report", help="write results/report.md")
    r.add_argument("--out", default="outputs")
    r.add_argument("--results", default="results")
    b = sub.add_parser("baseline", help="classical decoder accuracy per level")
    b.add_argument("--n", type=int, default=200)
    a = p.parse_args()
    if a.cmd == "generate":
        _, meta = tasks.build(a.out, a.per_cell, a.seed)
        print(meta)
    elif a.cmd == "evaluate":
        evaluate.run(a.out, a.limit, per_cell=a.per_cell)
    elif a.cmd == "mutate":
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        mutation.run(a.out)
    elif a.cmd == "report":
        report.run(a.out, a.results)
    elif a.cmd == "baseline":
        import random, json
        rng = random.Random(1)
        vs = [rng.randint(0, 999999) for _ in range(a.n)]
        out = {}
        for lv in render.LEVELS:
            ok = sum(verify.decode(render.render(v, lv, 1)) == render.reading_to_str(v) for v in vs)
            out[lv] = f"{ok}/{a.n}"
        os.makedirs("results", exist_ok=True)
        json.dump(out, open("results/classical_baseline.json", "w"), indent=2)
        print("classical decoder, full-reading accuracy:", out)


main()
