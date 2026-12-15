import argparse
import os
import sys

from .pipeline import run
from .source import UserError


def main():
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 Windows console must not crash on Chinese
        stream.reconfigure(errors="replace")
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(prog="python -m sc2tc",
        description="Convert a Simplified-Chinese fan patch (your own copy) to Traditional Chinese.")
    ap.add_argument("--src", required=True, help="the extracted Simplified-Chinese patch folder (nativeDX11x64 or a folder containing it)")
    ap.add_argument("--out", required=True, help="folder in which a new nativeDX11x64 is created")
    ap.add_argument("--fonts", default=os.path.join(here, "fonts"), help="folder containing the font files")
    a = ap.parse_args()
    try:
        run(a.src, a.out, a.fonts)
    except UserError as e:
        sys.exit(f"錯誤：{e}")


if __name__ == "__main__":
    main()
