"""Mutation tests: prove the verifier notices deliberately broken data."""
import json
import random
from . import render as R
from .verify import decode


def label_corruption(n=300, seed=7):
    """Change one digit of the label. The verifier must reject every corrupted pair."""
    rng = random.Random(seed)
    caught = 0
    for _ in range(n):
        v = rng.randint(0, 999999)
        img = R.render_clean(v)
        s = list(f"{v:06d}")
        i = rng.randrange(6)
        s[i] = str((int(s[i]) + rng.randint(1, 9)) % 10)
        wrong = int("".join(s))
        if decode(img) != R.reading_to_str(wrong):
            caught += 1
    return {"name": "label_corruption", "cases": n, "caught": caught}


def renderer_fault(n=300, seed=8):
    """Break one segment in the renderer. Images that contain the faulty digit must disagree with their label."""
    out = []
    for digit, bad in (("7", "abcf"), ("6", "afgdc"), ("4", "fgb"), ("9", "abcdf")):
        saved = R.DIGIT_SEGS[digit]
        R.DIGIT_SEGS[digit] = bad
        rng = random.Random(seed)
        affected = caught = 0
        for _ in range(n):
            v = rng.randint(0, 999999)
            if digit not in f"{v:06d}":
                continue
            affected += 1
            if decode(R.render_clean(v)) != R.reading_to_str(v):
                caught += 1
        R.DIGIT_SEGS[digit] = saved
        out.append({"name": f"renderer_fault_digit_{digit}", "cases": affected, "caught": caught})
    return out


def run(path):
    results = [label_corruption()] + renderer_fault()
    # sanity: unmutated pipeline must still pass
    rng = random.Random(9)
    ok = sum(decode(R.render_clean(v)) == R.reading_to_str(v) for v in (rng.randint(0, 999999) for _ in range(300)))
    results.append({"name": "unmutated_control", "cases": 300, "agree": ok})
    json.dump(results, open(path, "w"), indent=2)
    for r in results:
        print(r)
    return results
