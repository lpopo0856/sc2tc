# AGENTS.md

Guidance for coding agents working in this repository.

## What this is
`sc2tc` converts the user's own copy of a Simplified-Chinese fan patch for
*The Great Ace Attorney Chronicles* (PC, MT Framework) to Traditional Chinese (Taiwan glyph
forms), and redraws the game's bitmap fonts with open-source Taiwanese fonts.
Input: the extracted patch folder (`nativeDX11x64` or a folder containing it); archives
(the patch ships as .rar) are extracted by the user first, on purpose: no archive code. Output: a complete Traditional
`nativeDX11x64` (the whole patch, converted files overwritten).
Two front ends over the same pipeline: a one-file Windows exe with the fonts bundled (for
non-technical users) and the CLI/GUI run from source (advanced users).
User docs: `README.md` (zh-TW). File formats and rendering method: `docs/FORMATS.md`.

## Hard rules (legal)
The repository is public and must contain **source code only**.
- Never commit or paste game files (`.arc` `.gmd` `.tex` `.gui`), extracted game or
  translation text, converted output, or font files. `.gitignore` covers these; do not
  weaken it.
- Short phrase fixes in `sc2tc/textconv.py` (`FIXES`, `PROTECT`) are fine; whole lines of
  game text are not.
- Do not add anything that decrypts, cracks or bypasses copy protection.
- Fonts are fetched from official/public sources and pinned by SHA-256 (`sc2tc/fetch.py`).
  Only the Release exe contains them, as **unmodified** files: never subset, merge or split
  them (that makes an OFL "Modified Version" with Reserved Font Name limits). Adding or
  changing a font means: URL + hash in `FILES`, its license text in `LICENSES`, a row in
  `NOTICE.md`, and for a GPL font its source attached to the Release (see the workflow).
- Commit with the GitHub noreply email, not a personal address.

## Layout
| File | Role |
|---|---|
| `sc2tc/__main__.py` | CLI: `python -m sc2tc --src <patch folder> --out <dir> [--fonts dir]` |
| `sc2tc/gui.py` | tkinter window (exe and `python -m sc2tc.gui`); fonts from the bundle when frozen |
| `sc2tc/source.py` | Finds the patch root (`archive/font_jpn.arc`) in the chosen folder; 5 GB guard; `UserError` |
| `sc2tc/pipeline.py` | `run()`: copy patch, convert text, then fonts (`FONT_PLAN` maps each GFD to its faces); removes output on failure |
| `sc2tc/textconv.py` | OpenCC `s2tw` plus fixes; `<...>` control codes untouched |
| `sc2tc/arc.py` `gmd.py` `gfd.py` `tex.py` | Format readers and writers |
| `sc2tc/fontbuild.py` `glyphs.py` | Char-set selection, size calibration, rendering, atlas packing |
| `sc2tc/fonts.py` | Font file names and face names inside `.ttc` collections |
| `sc2tc/fetch.py`, `fetch_fonts.py` | Download and verify fonts and their license texts into `fonts/` |
| `sc2tc/smoke.py` | Runtime self-check (fonts, OpenCC data, Pillow, OpenCV, BC7) |
| `tests/synthetic.py` | End-to-end test on a generated fake patch (bracketed path, error cases) |
| `packaging/`, `.github/workflows/windows-exe.yml` | PyInstaller entry, release notes, Windows build |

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
- Checks without game data: `python -m sc2tc.smoke` and `python tests/synthetic.py`. Rendering
  changes should keep output byte-identical unless the change is meant to alter it. A real
  run needs the user's patch and game; never point `--out` at the game folder.
- The exe can only be built on Windows: run the `windows-exe` workflow manually for a test
  artifact; pushing a `v*` tag publishes a Release. The workflow also self-checks the exe.
- Messages shown to users are zh-TW (`UserError`, GUI, pipeline log); docs for users stay zh-TW.
- Keep the code small and dependency-light.
