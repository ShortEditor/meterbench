"""Independent verifier.

Different method from the renderer: it never sees the polygons or the label. It reads
pixels of the clean image, finds the digit blobs by column projection, samples the
seven segment areas of each blob and decodes the number. A task is only kept when this
decoder agrees with the ground-truth label on the clean render.
"""
import numpy as np
from PIL import Image
from .render import DIGITS

SEG_TO_DIGIT = {
    frozenset("abcdef"): "0", frozenset("bc"): "1", frozenset("abged"): "2",
    frozenset("abgcd"): "3", frozenset("fgbc"): "4", frozenset("afgcd"): "5",
    frozenset("afgedc"): "6", frozenset("abc"): "7", frozenset("abcdefg"): "8",
    frozenset("abcdfg"): "9",
}


def _blobs(mask: np.ndarray):
    cols = mask.sum(axis=0) >= 4
    runs, start = [], None
    for x, v in enumerate(cols):
        if v and start is None:
            start = x
        if not v and start is not None:
            runs.append((start, x))
            start = None
    if start is not None:
        runs.append((start, len(cols)))
    return runs


def decode(img: Image.Image) -> str | None:
    g = np.asarray(img.convert("L")).astype(np.float32)
    h, w = g.shape
    band = g[int(h * 0.165):int(h * 0.66), int(w * 0.10):int(w * 0.96)]
    mask = band < 100
    runs = [(a, b) for a, b in _blobs(mask) if b - a >= 3]
    sized = []
    for a, b in runs:
        rows = np.where(mask[:, a:b].any(axis=1))[0]
        if len(rows) == 0:
            continue
        sized.append((a, b, rows.min(), rows.max()))
    if not sized:
        return None
    max_h = max(r[3] - r[2] for r in sized)
    sized = [r for r in sized if (r[3] - r[2]) > 0.5 * max_h]   # drops the decimal point
    if len(sized) != DIGITS:
        return None
    digits = []
    for a, b, top, bot in sized:
        cell_h = bot - top
        # width of a full digit is about 0.62 * height, a "1" is narrow so use cell_h to size the box
        full_w = 0.541 * cell_h
        right = b
        left = right - full_w
        def frac(x0, x1, y0, y1):
            xa, xb = int(left + x0 * full_w), int(left + x1 * full_w)
            ya, yb = int(top + y0 * cell_h), int(top + y1 * cell_h)
            xa, xb = max(xa, 0), max(xb, xa + 1)
            patch = mask[ya:yb, xa:xb]
            return patch.size > 0 and patch.mean() > 0.45
        lit = set()
        probes = {
            "a": (0.30, 0.70, 0.01, 0.08), "d": (0.30, 0.70, 0.92, 0.99), "g": (0.30, 0.70, 0.46, 0.54),
            "b": (0.84, 0.98, 0.18, 0.40), "c": (0.84, 0.98, 0.62, 0.84),
            "f": (0.02, 0.16, 0.18, 0.40), "e": (0.02, 0.16, 0.62, 0.84),
        }
        for s, p in probes.items():
            if frac(*p):
                lit.add(s)
        ch = SEG_TO_DIGIT.get(frozenset(lit))
        if ch is None:
            return None
        digits.append(ch)
    s = "".join(digits)
    return s[:5] + "." + s[5]
