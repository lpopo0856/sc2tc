"""Redraw the CJK glyphs of one GFD font with a new face and re-pack its textures."""
import math
from collections import Counter
import numpy as np
from opencc import OpenCC

from . import gfd as G
from .glyphs import REF, calibrate, make_glyph, pack

_s2t, _s2tw = OpenCC("s2t"), OpenCC("s2tw")
PUNCT_TW = "，。、！？：；"  # re-drawn centred, Taiwan style (main font only)


def is_cjk(c):
    return 0x3400 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF


def _crop(texs, e):
    w, h = math.ceil(e["f"][0]), math.ceil(e["f"][1])
    return texs[e["tex"]][e["y"]:e["y"] + h, e["x"]:e["x"] + w].copy()


def build(gfd_bytes, textures, tc_chars, mode, face, fallbacks=(), post_ss=None, post_final=None):
    """
    gfd_bytes : original GFD
    textures  : list of decoded green channels (one per texture, original sizes)
    tc_chars  : set of characters that occur in the converted Traditional text
    mode      : 'replace'  - every CJK char in the text plus the old non-Simplified-only chars
                             (main dialogue font), also re-draws PUNCT_TW
                'restyle'  - the old char set mapped to Traditional (display fonts)
    Returns (new GFD bytes, list of new coverage arrays, info dict).
    """
    g = G.parse(gfd_bytes)
    S = g["hdr"][5]
    dims = [(t.shape[1], t.shape[0]) for t in textures]
    ents = g["ents"]
    cj = [e for e in ents if is_cjk(e["code"])]
    tight = len(Counter((e["f"][0], e["f"][1]) for e in cj)) > 3
    key = Counter(tuple(e["f"][4:6]) + (e["last"],) for e in cj).most_common(1)[0][0]
    tm = [e for e in cj if (e["f"][4], e["f"][5], e["last"]) == key]
    tf, tl = Counter((tuple(e["f"]), e["last"]) for e in tm).most_common(1)[0][0]
    tmpl = {"f": list(tf), "last": tl}

    # mean ink box of the reference chars in the original font
    E = {chr(e["code"]): e for e in ents}
    boxes = []
    for ch in REF:
        e = E.get(ch)
        if not e:
            continue
        c = _crop(textures, e)
        ys, xs = np.where(c > 100)
        if len(xs):
            boxes.append((e["f"][2] + xs.min(), e["f"][3] + ys.min(), e["f"][2] + xs.max() + 1, e["f"][3] + ys.max() + 1))
    target = np.array(boxes).mean(0)

    old = {chr(e["code"]) for e in cj}

    def sc_only(c):  # a Simplified-only form that the Traditional text no longer uses
        return _s2t.convert(c) != c and c not in tc_chars

    if mode == "replace":
        want = {c for c in tc_chars if is_cjk(ord(c))} | {c for c in old if not sc_only(c)}
        want |= {c for c in PUNCT_TW if c in E}
        keep = [e for e in ents if not is_cjk(e["code"]) and chr(e["code"]) not in PUNCT_TW]
    elif mode == "restyle":
        add = {v for c in old for v in {_s2t.convert(c), _s2tw.convert(c)} if v in tc_chars}
        want = {c for c in old if not sc_only(c)} | add
        keep = [e for e in ents if not is_cjk(e["code"])]
    else:
        raise ValueError(mode)

    glyphs, new_ents, missing, cals = [], [], [], {}
    for e in keep:
        glyphs.append((("k", e["code"]), _crop(textures, e)))
    for ch in sorted(want):
        f = face if face.has(ch) else next((x for x in fallbacks if x.has(ch)), None)
        if f is None:
            missing.append(ch)
            continue
        if f not in cals:
            cals[f] = calibrate(f, S, target)
        r = make_glyph(ch, f, S, cals[f], tmpl, tight, post_ss, post_final)
        if r is None:
            continue
        bm, fl = r
        glyphs.append((("n", ord(ch)), bm))
        new_ents.append(dict(code=ord(ch), f=fl, last=tmpl["last"]))

    pos = pack(glyphs, dims, pad=2 if tight else 0)
    out = []
    for e in keep:
        t, x, y = pos[("k", e["code"])]
        ne = dict(e)
        ne.update(tex=t, x=x, y=y)
        out.append(ne)
    for e in new_ents:
        t, x, y = pos[("n", e["code"])]
        e.update(tex=t, x=x, y=y)
        out.append(e)
    out.sort(key=lambda e: e["code"])
    g["ents"] = out

    atlas = [np.zeros((h, w), np.uint8) for (w, h) in dims]
    bmap = dict(glyphs)
    for k, (t, x, y) in pos.items():
        bm = bmap[k]
        atlas[t][y:y + bm.shape[0], x:x + bm.shape[1]] = bm
    info = dict(size=S, kept=len(keep), new=len(new_ents), missing=missing)
    return G.build(g), atlas, info
