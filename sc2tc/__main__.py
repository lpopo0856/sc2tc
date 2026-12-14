import argparse
import os
from .pipeline import run


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(prog="python -m sc2tc",
        description="Convert a Simplified-Chinese fan translation (your own files) to Traditional Chinese.")
    ap.add_argument("--src", required=True, help="your nativeDX11x64 folder with the Simplified-Chinese patch applied")
    ap.add_argument("--out", required=True, help="new, empty output folder (never the game folder itself)")
    ap.add_argument("--fonts", default=os.path.join(here, "fonts"), help="folder containing the font files")
    a = ap.parse_args()
    run(a.src, a.out, a.fonts)


if __name__ == "__main__":
    main()
