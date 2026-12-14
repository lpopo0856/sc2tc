# AGENTS.md

Guidance for coding agents working in this repository.

## What this is
`sc2tc` converts the user's own, locally installed Simplified-Chinese fan translation of
*The Great Ace Attorney Chronicles* (PC, MT Framework) to Traditional Chinese (Taiwan glyph
forms), and redraws the game's bitmap fonts with open-source Taiwanese fonts.
User docs: `README.md` (zh-TW). File formats and rendering method: `docs/FORMATS.md`.

## Hard rules (legal)
The repository is public and must contain **source code only**.
- Never commit or paste game files (`.arc` `.gmd` `.tex` `.gui`), extracted game or
  translation text, converted output, or font files. `.gitignore` covers these; do not
  weaken it.
- Short phrase fixes in `sc2tc/textconv.py` (`FIXES`, `PROTECT`) are fine; whole lines of
  game text are not.
- Do not add anything that decrypts, cracks or bypasses copy protection.
- Fonts are fetched by `fetch_fonts.py` from official/public sources and pinned by SHA-256.
  Adding or changing a font means: new URL + hash in `fetch_fonts.py`, its license text in
  `LICENSES`, and a row in `NOTICE.md`.
- Commit with the GitHub noreply email, not a personal address.

## Layout
| File | Role |
|---|---|
| `sc2tc/__main__.py` | CLI: `python -m sc2tc --src <nativeDX11x64> --out <empty dir> [--fonts dir]` |
| `sc2tc/pipeline.py` | End to end: text conversion, then fonts (`FONT_PLAN` maps each GFD to its faces) |
| `sc2tc/textconv.py` | OpenCC `s2tw` plus fixes; `<...>` control codes untouched |
| `sc2tc/arc.py` `gmd.py` `gfd.py` `tex.py` | Format readers and writers |
| `sc2tc/fontbuild.py` `glyphs.py` | Char-set selection, size calibration, rendering, atlas packing |
| `sc2tc/fonts.py` | Font file names and face names inside `.ttc` collections |
| `fetch_fonts.py` | Downloads and verifies fonts into `fonts/` |

## Invariants (breaking these breaks the game)
- GMD: update only the string block and the size at offset **32**. Writing offset 36 hangs
  the game on a black "loading" screen. Trailing bytes after the strings are kept.
- GMD self-check: rebuilding with `textconv.identity` must reproduce the file byte for byte
  (asserted in `pipeline.py`; keep it).
- ARC: keep the top 8 flag bits of the decompressed-size field, and the header area before
  the first data block.
- TEX: header copied verbatim, size unchanged (asserted). Coverage lives in G; R=B=123, A=255.
- Use `s2tw`, not `s2twp`: the text is Meiji-era and must not get modern Taiwanese vocabulary.
- The font choices in `README.md` are required by the project, not suggestions.

## Working on it
- Python 3.10+. `pip install -r requirements.txt`, then `python fetch_fonts.py`.
- There is no test suite and no game data in the repo. Without the game you can check:
  `python -m py_compile sc2tc/*.py fetch_fonts.py`, `python -m sc2tc --help`, the
  `textconv.convert` output, and round-trips on synthetic ARC/GMD/TEX bytes. A real run needs
  the user's patched `nativeDX11x64` folder; never point `--out` at the game folder.
- Keep the code small and dependency-light; docs for users stay in zh-TW.
