"""MT Framework ARC (version 7) archives: read and rebuild."""
import struct
import zlib

ENTRY = 144  # 128-byte name + hash, compressed size, decompressed size(+flags), offset


def read_arc(path):
    d = open(path, "rb").read()
    if d[:4] != b"ARC\x00":
        raise ValueError(f"not an ARC file: {path}")
    ver, n = struct.unpack("<HH", d[4:8])
    entries = []
    for i in range(n):
        e = d[8 + i * ENTRY: 8 + (i + 1) * ENTRY]
        name = e[:128].split(b"\0")[0].decode("ascii")
        h, cs, ds, off = struct.unpack("<IIII", e[128:144])
        raw = d[off:off + cs]
        try:
            data, comp = zlib.decompress(raw), True
        except zlib.error:
            data, comp = raw, False
        entries.append(dict(name=name, hash=h, cs=cs, ds=ds, off=off, raw=raw, data=data, comp=comp))
    return ver, entries, d


def write_arc(entries, orig):
    """Rebuild an archive. Entries with a 'newdata' key are replaced and recompressed;
    the rest are copied byte for byte. The header area before the first data block is kept."""
    first = min(e["off"] for e in entries)
    out = bytearray(orig[:first])
    blobs, off = [], first
    for i, e in enumerate(entries):
        if "newdata" in e:
            data = e["newdata"]
            raw = zlib.compress(data, 9) if e["comp"] else data
            ds = (e["ds"] & 0xFF000000) | len(data)   # keep the flag bits
        else:
            raw, ds = e["raw"], e["ds"]
        struct.pack_into("<III", out, 8 + i * ENTRY + 132, len(raw), ds, off)
        blobs.append(raw)
        off += len(raw)
    return bytes(out) + b"".join(blobs)
