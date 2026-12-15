"""End-to-end test on a tiny synthetic patch (no game data needed; the fonts are).

Usage:  python tests/synthetic.py [fonts_dir]
Builds a fake nativeDX11x64 (font_jpn.arc with one GFD font + BC7 texture, GMD text inside an
ARC and loose), converts it from a folder and from a GBK-named zip, and checks the output."""
import os
import shutil
import struct
import sys
import tempfile
import zipfile
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from sc2tc import gfd, gmd, arc, tex  # noqa: E402
from sc2tc.glyphs import REF  # noqa: E402
from sc2tc.pipeline import FONT_PLAN, run  # noqa: E402
from sc2tc.source import UserError  # noqa: E402

TEXT = ["为什么<COLOR 1>在</COLOR>里面", "东西后，伦敦后街"]


def make_arc(items):
    n = len(items)
    first = 8 + n * 144 + 4
    hdr = bytearray(b"ARC\0" + struct.pack("<HH", 7, n) + bytes(n * 144 + 4))
    blobs, off = b"", first
    for i, (name, data) in enumerate(items):
        c = zlib.compress(data)
        e = 8 + i * 144
        hdr[e:e + len(name)] = name.encode()
        struct.pack_into("<IIII", hdr, e + 128, i, len(c), 0x40000000 | len(data), off)
        blobs += c
        off += len(c)
    return bytes(hdr) + blobs


def make_gmd(strings):
    sec = b"".join(s.encode() + b"\0" for s in strings)
    head = bytearray(40)
    head[:4] = b"GMD\0"
    struct.pack_into("<IIIII", head, 20, 0, len(strings), 0, len(sec), 0)
    return bytes(head) + sec


def make_font(name, face_path, S=28, W=256):
    chars = sorted(set(REF + "为什么在里面东西后伦敦街A"))
    ft = ImageFont.truetype(face_path, S)
    atlas = np.zeros((W, W), np.uint8)
    ents, x, y = [], 0, 0
    for ch in chars:
        im = Image.new("L", (S * 2, S * 2), 0)
        ImageDraw.Draw(im).text((S, S), ch, font=ft, fill=255, anchor="mm")
        a = np.array(im)
        ys, xs = np.where(a > 0)
        crop = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h, w = crop.shape
        if x + w > W:
            x, y = 0, y + S + 2
        atlas[y:y + h, x:x + w] = crop
        ents.append(dict(code=ord(ch), f=[float(w), float(h), float(xs.min() - S // 2), float(ys.min() - S // 2),
                                          float(S), float(S)], tex=0, x=x, y=y, last=0))
        x += w + 2
    g = dict(hdr=[b"GFD\0", 0x00011107, 0, 0, 0, S, 1, len(ents)], tail=bytes(28), name=name, ents=ents, rest=b"")
    hdr = bytearray(24)
    hdr[8:12] = ((W << 6) | (W << 19)).to_bytes(4, "little")
    return gfd.build(g), tex.encode_green(bytes(hdr), atlas)


def make_patch(root, fonts_dir):
    items = []
    for name in FONT_PLAN:                     # every game font, same synthetic glyphs
        g, t = make_font(name, os.path.join(fonts_dir, "jf-openhuninn-2.1.ttf"))
        items += [(name, g), (name + "_00_ID_HQ", t)]
    files = {
        "archive/font_jpn.arc": make_arc(items),
        "archive/msg/test.arc": make_arc([("msg\\a", make_gmd(TEXT)), ("msg\\pic", b"\x01\x02")]),
        "message/loose.gmd": make_gmd(TEXT[:1]),
        "ui/untouched.bin": b"keep me",
    }
    for rel, data in files.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(data)


def check(out, src):
    want = ["為什麼<COLOR 1>在</COLOR>裡面", "東西後，倫敦後街"]
    for d, _, fs in os.walk(src):          # every source file is in the output
        for f in fs:
            assert os.path.exists(os.path.join(out, os.path.relpath(os.path.join(d, f), src)))
    assert open(os.path.join(out, "ui", "untouched.bin"), "rb").read() == b"keep me"
    assert gmd.split(open(os.path.join(out, "message", "loose.gmd"), "rb").read())[1] == [want[0].encode()]
    _, es, _ = arc.read_arc(os.path.join(out, "archive", "msg", "test.arc"))
    assert [s.decode() for s in gmd.split(es[0]["data"])[1]] == want
    assert es[1]["data"] == b"\x01\x02"
    _, es, _ = arc.read_arc(os.path.join(out, "archive", "font_jpn.arc"))
    for g, t in zip(es[::2], es[1::2]):
        codes = {chr(e["code"]) for e in gfd.parse(g["data"])["ents"]}
        assert set("為什麼裡面東西後倫敦街A") <= codes, (g["name"], codes)
        assert not set("为么里东伦") & codes, f"Simplified-only glyphs left in {g['name']}"
        assert len(t["data"]) == 24 + 256 * 256
        assert tex.decode_green(t["data"]).max() > 0


def main():
    sys.stdout.reconfigure(errors="replace")
    fonts_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "fonts")
    tmp = tempfile.mkdtemp(prefix="sc2tc-test-")
    try:
        src = os.path.join(tmp, "[3DM] patch", "nativeDX11x64")   # brackets: not a glob
        make_patch(src, fonts_dir)

        out = run(os.path.dirname(src), os.path.join(tmp, "out1"), fonts_dir)   # parent folder picked
        check(out, src)

        zp = os.path.join(tmp, "patch.zip")      # GBK top folder without the UTF-8 flag, as
        top = "漢化補丁".encode("gbk").decode("cp437")   # zips made on Chinese Windows have
        zipfile.ZipInfo._encodeFilenameFlags = lambda self: (self.filename.encode("cp437"), self.flag_bits)
        with zipfile.ZipFile(zp, "w") as z:
            for d, _, fs in os.walk(src):
                for f in fs:
                    p = os.path.join(d, f)
                    z.write(p, top + "/nativeDX11x64/" + os.path.relpath(p, src).replace(os.sep, "/"))
        with zipfile.ZipFile(zp) as z:
            assert not z.infolist()[0].flag_bits & 0x800
        out = run(zp, os.path.join(tmp, "out2"), fonts_dir)
        check(out, src)

        for k in "ab":                           # a folder holding two patches
            shutil.copytree(src, os.path.join(tmp, "two", k, "nativeDX11x64"))

        for bad, why in [((zp, os.path.join(tmp, "out2")), "non-empty output"),
                         ((os.path.join(tmp, "two"), os.path.join(tmp, "out3")), "two patches"),
                         ((os.path.join(src, "ui"), os.path.join(tmp, "out4")), "not a patch"),
                         ((src, src), "output inside source")]:
            try:
                run(*bad, fonts_dir)
                raise AssertionError(f"expected UserError: {why}")
            except UserError:
                pass
        assert not os.path.exists(os.path.join(tmp, "out3", "nativeDX11x64"))
        print("synthetic test ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
