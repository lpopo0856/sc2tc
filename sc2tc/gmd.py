"""MT Framework GMD text files (version 0x00010302).

Header bytes 20..40 hold five u32: label count, string count, label block size,
string block size (offset 32) and name length (offset 36). The string block is at
the end of the file; strings are NUL-terminated and read in order."""
import struct

SECTION_SIZE_OFFSET = 32


def is_gmd(b):
    return b[:4] == b"GMD\x00"


def split(b):
    sc = struct.unpack("<I", b[24:28])[0]
    ss = struct.unpack("<I", b[32:36])[0]
    head, sec = b[:len(b) - ss], b[len(b) - ss:]
    parts = sec.split(b"\0")
    strs, tail = parts[:sc], b"\0".join(parts[sc:])
    assert b"".join(x + b"\0" for x in strs) + tail == sec
    return head, strs, tail


def rebuild(b, convert):
    """Return a copy of GMD bytes b with every string passed through convert(str)->str."""
    head, strs, tail = split(b)
    new = [convert(x.decode("utf-8")).encode("utf-8") for x in strs]
    sec = b"".join(x + b"\0" for x in new) + tail
    head = bytearray(head)
    struct.pack_into("<I", head, SECTION_SIZE_OFFSET, len(sec))
    return bytes(head) + sec


def section_text(b):
    ss = struct.unpack("<I", b[32:36])[0]
    return b[len(b) - ss:].decode("utf-8", "ignore")
