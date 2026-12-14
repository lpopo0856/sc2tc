"""Simplified -> Traditional (Taiwan glyph forms only; no vocabulary substitution)."""
import re
from opencc import OpenCC

_cc = OpenCC("s2tw")      # s2twp would rewrite period vocabulary (文件->檔案, 保存->儲存)
PROTECT = ["胡同"]          # otherwise becomes 衚衕
FIXES = [("人影后面", "人影後面"), ("東西后，", "東西後，"), ("倫敦后街", "倫敦後街"),
         ("丑聞", "醜聞"), ("云裡霧裡", "雲裡霧裡")]
TAG = re.compile(r"(<[^>]*>)")  # game control codes are left untouched


def convert(s):
    parts = TAG.split(s)
    out = []
    for i, p in enumerate(parts):
        if i % 2 or not p:
            out.append(p)
            continue
        keys = {}
        for j, w in enumerate(PROTECT):
            k = chr(0xE000 + j)
            p = p.replace(w, k)
            keys[k] = w
        q = _cc.convert(p)
        for k, w in keys.items():
            q = q.replace(k, w)
        for a, b in FIXES:
            q = q.replace(a, b)
        out.append(q)
    return "".join(out)


def identity(s):
    return s
