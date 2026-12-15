"""Glyph rendering, size calibration against the original font, distress texture, packing."""
import functools
import io
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

SS = 4  # supersampling factor
REF = "國圖田回口自目日間開門問固園因困圍團加里德布夫人的家革命真久丸都"


@functools.lru_cache(maxsize=8)
def _font(path, index, size):
    # One load per (face, size), not per glyph. Loaded from memory because FreeType cannot
    # open non-ASCII paths on Windows (e.g. a Chinese user name in %TEMP%).
    with open(path, "rb") as f:
        return ImageFont.truetype(io.BytesIO(f.read()), size, index=index)


def render_cell(ch, face, S, scale, dx, dy):
    """Render ch centred in an S x S cell; the canvas is 2S x 2S (cell origin at S//2)."""
    ft = _font(face.path, face.index, max(1, int(round(scale * SS))))
    O = S // 2
    im = Image.new("L", (2 * S * SS, 2 * S * SS), 0)
    ImageDraw.Draw(im).text(((O + S / 2 + dx) * SS, (O + S / 2 + dy) * SS), ch, font=ft, fill=255, anchor="mm")
    return im


def calibrate(face, S, target):
    """Find size/offset so that the mean ink box of REF chars matches `target` (l,t,r,b)."""
    boxes = []
    O = S // 2
    for ch in REF:
        if not face.has(ch):
            continue
        im = np.array(render_cell(ch, face, S, S, 0, 0))
        ys, xs = np.where(im > 127)
        boxes.append((xs.min() / SS - O, ys.min() / SS - O, (xs.max() + 1) / SS - O, (ys.max() + 1) / SS - O))
    b = np.array(boxes).mean(0)
    k = ((target[2] - target[0]) / (b[2] - b[0]) + (target[3] - target[1]) / (b[3] - b[1])) / 2
    cx = (b[0] + b[2]) / 2 - S / 2
    cy = (b[1] + b[3]) / 2 - S / 2
    dx = (target[0] + target[2]) / 2 - S / 2 - cx * k
    dy = (target[1] + target[3]) / 2 - S / 2 - cy * k
    return S * k, dx, dy


def make_glyph(ch, face, S, cal, tmpl, tight, post_ss=None, post_final=None):
    """Return (bitmap uint8, 6 floats) or None for an empty glyph.
    tight: store the ink box (most fonts). Otherwise use the template's fixed rect."""
    scale, dx, dy = cal
    im = np.array(render_cell(ch, face, S, scale, dx, dy)).astype(np.float32)
    if post_ss:
        im = post_ss(im)
    O = S // 2
    if tight:
        ys, xs = np.where(im > 8)
        if len(xs) == 0:
            return None
        C = 2 * S
        l = max(0, xs.min() // SS - 1)
        t = max(0, ys.min() // SS - 1)
        r = min(C, (xs.max() + SS) // SS + 1)
        b = min(C, (ys.max() + SS) // SS + 1)
        bm = im[t * SS:b * SS, l * SS:r * SS].reshape(b - t, SS, r - l, SS).mean((1, 3))
        if post_final:
            bm = post_final(bm, ch)
        f = [float(r - l), float(b - t), float(l - O), float(t - O), tmpl["f"][4], tmpl["f"][5]]
    else:
        w, h = math.ceil(tmpl["f"][0]), math.ceil(tmpl["f"][1])
        bx, by = tmpl["f"][2], tmpl["f"][3]
        ox, oy = int(round((bx + O) * SS)), int(round((by + O) * SS))
        big = np.zeros((h * SS, w * SS), np.float32)
        ys0, xs0 = max(0, oy), max(0, ox)
        src = im[ys0:oy + h * SS, xs0:ox + w * SS]
        big[ys0 - oy:ys0 - oy + src.shape[0], xs0 - ox:xs0 - ox + src.shape[1]] = src
        bm = big.reshape(h, SS, w, SS).mean((1, 3))
        if post_final:
            bm = post_final(bm, ch)
        f = list(tmpl["f"])
    return np.clip(bm, 0, 255).astype(np.uint8), f


def pack(glyphs, dims, pad=2):
    """Shelf-pack (key, bitmap) pairs into textures of the given (w, h). Returns {key: (tex, x, y)}."""
    order = sorted(glyphs, key=lambda g: (-g[1].shape[0], -g[1].shape[1]))
    pos, ti, x, y, rowh = {}, 0, 0, 0, 0
    for key, bm in order:
        h, w = bm.shape
        while True:
            if ti >= len(dims):
                raise RuntimeError("font atlas full")
            W, H = dims[ti]
            if x + w > W:
                x, y, rowh = 0, y + rowh + pad, 0
            if y + h > H:
                ti, x, y, rowh = ti + 1, 0, 0, 0
                continue
            break
        pos[key] = (ti, x, y)
        x += w + pad
        rowh = max(rowh, h)
    return pos


# ---- effects for the deduction-conclusion font -------------------------------------------
_K5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))


def thicken_ss(im):
    return cv2.dilate(im, _K5)


def distress(cov, ch):
    """Worn-print texture, deterministic per character (seed = sum of code points)."""
    rng = np.random.default_rng(sum(map(ord, ch)))
    h, w = cov.shape
    up = 4
    big = cv2.resize(cov, (w * up, h * up), interpolation=cv2.INTER_LINEAR)
    n1 = cv2.GaussianBlur(rng.random((h * up, w * up)).astype(np.float32), (0, 0), 1.6 * up / 2)
    n1 = (n1 - n1.mean()) / n1.std()
    holes = np.clip((n1 - 0.62) * 1.4, 0, 1)
    n2 = cv2.GaussianBlur(rng.random((h * up, w * up)).astype(np.float32), (0, 0), 0.6 * up / 2)
    n2 = (n2 - n2.mean()) / n2.std()
    speck = np.clip((n2 - 1.15) * 1.5, 0, 1)
    m = 1 - np.clip(holes * 0.9 + speck * 0.8, 0, 1)
    edge = cv2.GaussianBlur(rng.random((h * up, w * up)).astype(np.float32), (0, 0), 1.0 * up / 2)
    edge = (edge - edge.mean()) / edge.std()
    b = big / 255.0
    b = np.clip((b - 0.5 + edge * 0.13) * 1.5 + 0.5, 0, 1) * (big > 20)
    return cv2.resize(b * m * 255, (w, h), interpolation=cv2.INTER_AREA)
