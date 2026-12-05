"""Renders synthetic electricity-meter displays (7-segment LCD) with ground truth.

The label of every image is the reading it was drawn from, so the answer is known
by construction. Degradation levels add realistic phone-photo problems.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

W, H = 560, 240
DIGITS = 6                      # 5 integer digits + 1 red decimal digit
CELL_W, CELL_H = 62, 110
GAP = 16
X0 = 56
Y0 = 44

SEG = {
    "a": ((0.15, 0.0), (0.85, 0.0), (0.72, 0.1), (0.28, 0.1)),
    "b": ((0.88, 0.03), (0.98, 0.13), (0.98, 0.47), (0.88, 0.52), (0.78, 0.45), (0.78, 0.12)),
    "c": ((0.88, 0.55), (0.98, 0.60), (0.98, 0.95), (0.88, 1.0), (0.78, 0.92), (0.78, 0.60)),
    "d": ((0.15, 1.0), (0.85, 1.0), (0.72, 0.9), (0.28, 0.9)),
    "e": ((0.12, 0.55), (0.22, 0.60), (0.22, 0.92), (0.12, 1.0), (0.02, 0.95), (0.02, 0.60)),
    "f": ((0.12, 0.03), (0.22, 0.12), (0.22, 0.45), (0.12, 0.52), (0.02, 0.47), (0.02, 0.13)),
    "g": ((0.15, 0.5), (0.26, 0.44), (0.74, 0.44), (0.85, 0.5), (0.74, 0.56), (0.26, 0.56)),
}
DIGIT_SEGS = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg",
}

LEVELS = ("clean", "mild", "hard")


def xpos(i: int) -> int:
    return X0 + i * (CELL_W + GAP) + (14 if i == DIGITS - 1 else 0)


def reading_to_str(value_tenths: int) -> str:
    """4827.3 kWh is stored as 48273 tenths and shown as 04827.3"""
    s = f"{value_tenths:06d}"
    return s[:5] + "." + s[5]


def _poly(draw, pts, ox, oy, fill):
    draw.polygon([(ox + x * CELL_W, oy + y * CELL_H) for x, y in pts], fill=fill)


def render_clean(value_tenths: int) -> Image.Image:
    digits = f"{value_tenths:06d}"
    img = Image.new("RGB", (W, H), (150, 152, 156))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, W - 8, H - 8), 18, fill=(196, 198, 202), outline=(90, 90, 95), width=3)
    d.rectangle((X0 - 22, Y0 - 18, X0 + DIGITS * (CELL_W + GAP) + 20, Y0 + CELL_H + 18), fill=(203, 213, 190), outline=(60, 60, 60), width=3)
    for i, ch in enumerate(digits):
        ox = xpos(i)
        red = i == DIGITS - 1
        if red:
            d.rectangle((ox - 8, Y0 - 12, ox + CELL_W + 8, Y0 + CELL_H + 12), outline=(215, 150, 150), width=3)
        lit = (150, 25, 25) if red else (22, 28, 22)
        ghost = (190, 200, 177)
        for s, pts in SEG.items():
            _poly(d, pts, ox, Y0, lit if s in DIGIT_SEGS[ch] else ghost)
    # decimal point between digit 5 and 6
    px = (xpos(DIGITS - 2) + int(0.98 * CELL_W) + xpos(DIGITS - 1) - 8) // 2
    d.ellipse((px - 5, Y0 + CELL_H - 8, px + 5, Y0 + CELL_H + 2), fill=(22, 28, 22))
    d.text((X0, Y0 + CELL_H + 34), "kWh", fill=(30, 30, 30))
    d.text((W - 150, Y0 + CELL_H + 34), "SINGLE PHASE METER", fill=(60, 60, 60))
    return img


def degrade(img: Image.Image, level: str, rng: random.Random) -> Image.Image:
    if level == "clean":
        return img
    hard = level == "hard"
    angle = rng.uniform(-8, 8) if hard else rng.uniform(-3, 3)
    out = img.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(120, 120, 124))
    if hard:  # mild perspective squeeze
        k = rng.uniform(0.05, 0.12)
        coeffs = (1, k, 0, 0, 1 + k / 2, 0, 0, k / 900)
        out = out.transform(out.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(120, 120, 124))
    out = out.filter(ImageFilter.GaussianBlur(rng.uniform(1.4, 2.2) if hard else rng.uniform(0.6, 1.0)))
    arr = np.asarray(out).astype(np.float32)
    nrng = np.random.default_rng(rng.randint(0, 2**31))
    arr += nrng.normal(0, 16 if hard else 6, arr.shape)
    contrast = rng.uniform(0.6, 0.78) if hard else rng.uniform(0.88, 1.0)
    arr = (arr - 128) * contrast + 128
    if hard:  # glare blob over the display
        yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
        cx, cy = rng.uniform(150, 420), rng.uniform(70, 150)
        g = np.exp(-(((xx - cx) / 70) ** 2 + ((yy - cy) / 28) ** 2))
        arr += g[..., None] * rng.uniform(60, 110)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def render(value_tenths: int, level: str, seed: int) -> Image.Image:
    rng = random.Random(f"{seed}-{value_tenths}-{level}")
    return degrade(render_clean(value_tenths), level, rng)


def stack(top: Image.Image, bottom: Image.Image, label_top: str, label_bottom: str) -> Image.Image:
    out = Image.new("RGB", (W, 2 * H + 70), (245, 245, 245))
    d = ImageDraw.Draw(out)
    d.text((12, 8), label_top, fill=(0, 0, 0))
    out.paste(top, (0, 26))
    d.text((12, H + 40), label_bottom, fill=(0, 0, 0))
    out.paste(bottom, (0, H + 58))
    return out
