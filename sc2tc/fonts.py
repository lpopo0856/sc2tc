"""Font files and faces. Faces inside .ttc collections are selected by name, so the
index order of a collection does not matter."""
import os
from fontTools.ttLib import TTFont, TTCollection

# key: (file name in the fonts directory, full face name or None for single-face files)
FONTS = {
    "huninn":      ("jf-openhuninn-2.1.ttf", None),
    "gensen_r":    ("GenSenRounded2-R.ttc", "GenSenRounded2 TW R"),
    "genseki_h":   ("GenSekiGothic2-H.ttc", "GenSekiGothic2 TW H"),
    "noto_serif_black_tc": ("NotoSerifCJK-Black.ttc", "Noto Serif CJK TC Black"),
    "noto_serif_bold_jp":  ("NotoSerifCJK-Bold.ttc", "Noto Serif CJK JP Bold"),
    "noto_sans_bold_tc":   ("NotoSansCJK-Bold.ttc", "Noto Sans CJK TC Bold"),
    "cwkai":       ("cwkai.ttf", None),
    "ukai_tw":     ("ukai.ttc", "AR PL UKai TW"),
}


class Face:
    def __init__(self, path, index):
        self.path, self.index = path, index
        f = TTCollection(path).fonts[index] if path.lower().endswith(".ttc") else TTFont(path)
        self.cmap = set(f.getBestCmap())

    def has(self, ch):
        return ord(ch) in self.cmap

    def __hash__(self):
        return hash((self.path, self.index))

    def __eq__(self, o):
        return (self.path, self.index) == (o.path, o.index)


def missing(fonts_dir):
    """Font files required by FONTS that are absent from fonts_dir."""
    return sorted({fn for fn, _ in FONTS.values() if not os.path.exists(os.path.join(fonts_dir, fn))})


def load(fonts_dir, key):
    fn, face = FONTS[key]
    path = os.path.join(fonts_dir, fn)
    if not os.path.exists(path):
        raise FileNotFoundError(f"missing font file: {path} (run `python fetch_fonts.py`; sources in NOTICE.md)")
    if face is None:
        return Face(path, 0)
    for i, f in enumerate(TTCollection(path).fonts):
        if f["name"].getDebugName(4) == face:
            return Face(path, i)
    raise ValueError(f"face '{face}' not found in {path}")
