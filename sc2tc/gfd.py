"""MT Framework GFD bitmap-font tables (version 0x00011107).

hdr[5] = font size S, hdr[6] = texture count, hdr[7] = glyph count.
Each glyph is 36 bytes: u32 code point, 6 floats (ink w, ink h, bx, by, advance,
line height), u32 position (tex | x<<8 | y<<20), u32 flags. bx/by place the ink box
inside an S x S cell. Glyphs are sorted by code point."""
import struct


def parse(b):
    hdr = list(struct.unpack("<4sIIIIIII", b[:32]))
    tail = b[32:60]
    nl = struct.unpack("<I", b[60:64])[0]
    name = b[64:64 + nl].decode()
    off = 64 + nl + 1
    ents = []
    for i in range(hdr[7]):
        e = b[off + i * 36: off + (i + 1) * 36]
        code = struct.unpack("<I", e[:4])[0]
        f = list(struct.unpack("<6f", e[4:28]))
        p, flags = struct.unpack("<II", e[28:36])
        ents.append(dict(code=code, f=f, tex=p & 0xFF, x=(p >> 8) & 0xFFF, y=(p >> 20) & 0xFFF, last=flags))
    return dict(hdr=hdr, tail=tail, name=name, ents=ents, rest=b[off + hdr[7] * 36:])


def build(g):
    hdr = list(g["hdr"])
    hdr[7] = len(g["ents"])
    nb = g["name"].encode()
    out = bytearray(struct.pack("<4sIIIIIII", *hdr) + g["tail"] + struct.pack("<I", len(nb)) + nb + b"\0")
    for e in g["ents"]:
        p = e["tex"] | (e["x"] << 8) | (e["y"] << 20)
        out += struct.pack("<I6fII", e["code"], *e["f"], p, e["last"])
    return bytes(out) + g["rest"]
