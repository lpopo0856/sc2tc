"""End-to-end conversion of a Simplified-Chinese patch (folder or zip) into a complete
Traditional-Chinese nativeDX11x64 folder."""
import glob
import os
import re
import shutil

from . import arc as A, gmd as M, gfd as G, tex as T, textconv, fonts as F
from .fontbuild import build as build_font
from .glyphs import thicken_ss, distress
from .source import UserError, open_source

FONT_ARC = os.path.join("archive", "font_jpn.arc")

# GFD name -> (mode, main face, fallbacks, post_ss, post_final)
FONT_PLAN = {
    r"UI\0_system\00_font\font00_jpn":               ("replace", "huninn", ["gensen_r"], None, None),
    r"UI\0_system\00_font\font02":                   ("restyle", "genseki_h", ["noto_sans_bold_tc"], None, None),
    r"UI\0_system\00_font\font03":                   ("restyle", "noto_serif_black_tc", ["noto_sans_bold_tc"], None, None),
    r"UI\0_system\00_font\together\font_pair":       ("restyle", "genseki_h", ["noto_sans_bold_tc"], None, None),
    r"UI\0_system\00_font\together\font_tag_topic01": ("restyle", "genseki_h", ["noto_sans_bold_tc"], None, None),
    r"UI\0_system\00_font\together\font_tag_conc01":  ("restyle", "cwkai", ["ukai_tw", "noto_serif_bold_jp"], thicken_ss, distress),
}


def _write(out_dir, rel, data):
    p = os.path.join(out_dir, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)


def _rel(src, p):
    return os.path.relpath(p, src)


def convert_text(src, out_dir, log=print):
    """Convert every loose .gmd and every .arc that contains GMD files. Returns the set of
    characters used by the converted text (needed to build the fonts)."""
    texts = []
    n = 0
    for p in sorted(glob.glob(os.path.join(glob.escape(src), "**", "*.gmd"), recursive=True)):
        b = open(p, "rb").read()
        if not M.is_gmd(b):
            continue
        assert M.rebuild(b, textconv.identity) == b, f"GMD self-check failed: {p}"
        nb = M.rebuild(b, textconv.convert)
        _write(out_dir, _rel(src, p), nb)
        texts.append(M.section_text(nb))
        n += 1
    for p in sorted(glob.glob(os.path.join(glob.escape(src), "archive", "**", "*.arc"), recursive=True)):
        ver, es, orig = A.read_arc(p)
        changed = False
        for e in es:
            if M.is_gmd(e["data"]):
                assert M.rebuild(e["data"], textconv.identity) == e["data"]
                e["newdata"] = M.rebuild(e["data"], textconv.convert)
                texts.append(M.section_text(e["newdata"]))
                changed = True
        if changed:
            data = A.write_arc(es, orig)
            _write(out_dir, _rel(src, p), data)
            _, es2, _ = A.read_arc(os.path.join(out_dir, _rel(src, p)))
            assert all(a.get("newdata", a["data"]) == b["data"] for a, b in zip(es, es2)), p
            n += 1
    if n == 0:
        raise UserError("漢化包裡找不到任何文字檔（.gmd），無法轉換。")
    log(f"文字：已轉換 {n} 個檔案")
    t = re.sub(r"<[^>]*>", "", "\n".join(texts))
    return {c for c in t if ord(c) >= 0x2E80}


def _tex_location(src, gfd_name, i, arc_names):
    """Textures of a font are either inside font_jpn.arc or loose files under UI\\0_system\\00_font."""
    name = f"{gfd_name}_{i:02d}_ID_HQ"
    if name in arc_names:
        return "arc", name
    rel = name.replace("\\", os.sep) + ".tex"
    p = os.path.join(src, rel)
    if os.path.exists(p):
        return "loose", rel
    raise FileNotFoundError(f"texture not found: {name}")


def convert_fonts(src, out_dir, fonts_dir, tc_chars, log=print):
    ver, es, orig = A.read_arc(os.path.join(src, FONT_ARC))
    by_name = {e["name"]: e for e in es}
    faces = {}

    def face(k):
        if k not in faces:
            faces[k] = F.load(fonts_dir, k)
        return faces[k]

    for gname, (mode, main, fbs, pss, pf) in FONT_PLAN.items():
        e = by_name.get(gname)
        if e is None or e["data"][:3] != b"GFD":
            log(f"字型：找不到 {gname}，略過")
            continue
        g = G.parse(e["data"])
        locs, headers, covs = [], [], []
        for i in range(g["hdr"][6]):
            kind, ref = _tex_location(src, gname, i, by_name)
            b = by_name[ref]["data"] if kind == "arc" else open(os.path.join(src, ref), "rb").read()
            locs.append((kind, ref, len(b)))
            headers.append(b[:24])
            covs.append(T.decode_green(b))
        new_gfd, atlas, info = build_font(e["data"], covs, tc_chars, mode, face(main), [face(x) for x in fbs], pss, pf)
        e["newdata"] = new_gfd
        for (kind, ref, size), hdr, cov in zip(locs, headers, atlas):
            b = T.encode_green(hdr, cov)
            assert len(b) == size
            if kind == "arc":
                by_name[ref]["newdata"] = b
            else:
                _write(out_dir, ref, b)
        log(f"字型：{gname.split(chr(92))[-1]} 完成（{info}）")
    data = A.write_arc(es, orig)
    _write(out_dir, FONT_ARC, data)
    _, es2, _ = A.read_arc(os.path.join(out_dir, FONT_ARC))
    assert all(a.get("newdata", a["data"]) == b["data"] for a, b in zip(es, es2))


def _inside(child, parent):
    child, parent = (os.path.normcase(os.path.abspath(p)) for p in (child, parent))
    return os.path.commonpath([child, parent]) == parent


def run(src, out_parent, fonts_dir, log=print):
    """Convert the patch at src (a .zip or a folder containing it) and write a complete
    Traditional-Chinese copy to out_parent/nativeDX11x64. Returns that folder."""
    missing = F.missing(fonts_dir)
    if missing:
        raise UserError(f"缺少字型檔：{', '.join(missing)}（請先執行 python fetch_fonts.py）")
    dest = os.path.join(out_parent, "nativeDX11x64")
    if os.path.isdir(dest) and os.listdir(dest):
        raise UserError(f"輸出位置已經有 nativeDX11x64 且不是空的：\n{dest}\n請換一個位置或先移走它。")
    if os.path.isdir(src) and (_inside(dest, src) or _inside(src, dest)):
        raise UserError("輸出位置不能在來源資料夾裡面（也不能反過來）。")
    with open_source(src, log) as root:
        log("複製漢化包…")
        try:
            shutil.copytree(root, dest, dirs_exist_ok=True)
            tc = convert_text(root, dest, log)
            convert_fonts(root, dest, fonts_dir, tc, log)
        except BaseException:
            shutil.rmtree(dest, ignore_errors=True)   # never leave a half-converted package
            raise
    log(f"完成，輸出在：{dest}")
    return dest
