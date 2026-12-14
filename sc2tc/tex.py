"""MT Framework TEX textures used by the fonts: 24-byte header + one BC7 mip.
Glyph coverage is stored in the green channel (R=B=123, A=255)."""
import struct
import numpy as np
import texture2ddecoder
import etcpak


def dims(b):
    v = struct.unpack("<I", b[8:12])[0]
    return (v >> 6) & 0x1FFF, (v >> 19) & 0x1FFF


def decode_green(b):
    w, h = dims(b)
    bgra = np.frombuffer(texture2ddecoder.decode_bc7(b[24:], w, h), np.uint8).reshape(h, w, 4)
    return bgra[..., 1].copy()


def encode_green(header, cov):
    h, w = cov.shape
    rgba = np.empty((h, w, 4), np.uint8)
    rgba[..., 0] = 123
    rgba[..., 1] = cov
    rgba[..., 2] = 123
    rgba[..., 3] = 255
    return header[:24] + etcpak.compress_bc7(rgba.tobytes(), w, h)
