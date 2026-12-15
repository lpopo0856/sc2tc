#!/usr/bin/env python3
"""Download the fonts used by sc2tc into ./fonts (or the given folder) and verify SHA-256.

Usage:  python fetch_fonts.py [target_dir]
"""
import os
import sys

from sc2tc.fetch import fetch

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    fetch(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "fonts"))
