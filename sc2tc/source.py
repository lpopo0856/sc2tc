"""Locate the patch root (the folder holding archive/font_jpn.arc) inside the chosen folder."""
import os

MARKER = ("archive", "font_jpn.arc")
MAX_BYTES = 5 * 1024 ** 3   # a patch is far smaller; a whole game folder is far larger
EXTRACT_FIRST = ("請先把下載的漢化包（rar／zip）解壓縮，再選擇解開後的資料夾。\n"
                 "Windows 11 可在壓縮檔上按右鍵 →「解壓縮全部」；也可以用 7-Zip。")


class UserError(Exception):
    """A problem the user can fix; the message is shown as is."""


def find_root(path):
    """Return the folder that contains archive/font_jpn.arc somewhere inside path."""
    if os.path.isfile(path):
        raise UserError(EXTRACT_FIRST)
    if not os.path.isdir(path):
        raise UserError(f"找不到這個資料夾：{path}")
    roots, total = [], 0
    for d, _, fs in os.walk(path):
        for f in fs:
            total += os.path.getsize(os.path.join(d, f))
            if total > MAX_BYTES:
                raise UserError("來源超過 5 GB，看起來是遊戲資料夾而不是漢化包。請選擇解壓後的簡體漢化包資料夾。")
        if os.path.basename(d).lower() == MARKER[0] and MARKER[1] in (f.lower() for f in fs):
            roots.append(os.path.dirname(d))
    if not roots:
        raise UserError("找不到 archive/font_jpn.arc，這看起來不是簡體漢化包（nativeDX11x64）。\n"
                        "如果你選的是還沒解壓的漢化包，" + EXTRACT_FIRST)
    if len(roots) > 1:
        raise UserError("這個資料夾裡有不只一份漢化包，請只選其中一份：\n" + "\n".join(sorted(roots)))
    return roots[0]
