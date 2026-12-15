"""Quick check that the runtime is complete (fonts, OpenCC data, Pillow, OpenCV, BC7).
Needs no game data. Used by the Windows build on the frozen exe."""
import numpy as np

from . import fonts as F, tex, textconv
from .glyphs import distress, render_cell, thicken_ss


def check(fonts_dir):
    assert textconv.convert("为什么里面") == "為什麼裡面", "OpenCC"
    missing = F.missing(fonts_dir)
    assert not missing, f"missing fonts: {missing}"
    for key in F.FONTS:
        im = np.array(render_cell("國", F.load(fonts_dir, key), 32, 32, 0, 0)).astype(np.float32)
        assert im.max() > 0, f"empty glyph from {key}"
    cov = distress(thicken_ss(im)[::4, ::4].copy(), "國").astype(np.uint8)
    hdr = bytearray(24)
    hdr[8:12] = ((64 << 6) | (64 << 19)).to_bytes(4, "little")
    assert tex.decode_green(tex.encode_green(bytes(hdr), cov[:64, :64])).shape == (64, 64), "BC7"
    return "ok"


if __name__ == "__main__":
    import os
    import sys
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(check(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "fonts")))
