"""Locate the patch root (the folder holding archive/font_jpn.arc) inside a folder or a .zip."""
import contextlib
import os
import shutil
import tempfile
import zipfile
import zlib

MARKER = ("archive", "font_jpn.arc")
MAX_BYTES = 5 * 1024 ** 3   # a patch is far smaller; a whole game folder is far larger


class UserError(Exception):
    """A problem the user can fix; the message is shown as is."""


def _too_big(n):
    if n > MAX_BYTES:
        raise UserError("來源超過 5 GB，看起來是遊戲資料夾而不是漢化包。請選擇簡體漢化包的 zip 或解壓後的 nativeDX11x64。")


def _zip_name(info):
    # zips made on Chinese Windows store GBK names without the UTF-8 flag
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("gbk")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return info.filename


def _find_root(paths):
    """paths: iterable of '/'-separated relative file paths. Returns the root prefix ('' or 'a/b/')."""
    tail = "/".join(MARKER)
    roots = {p[:len(p) - len(tail)] for p in paths
             if p.lower() == tail or p.lower().endswith("/" + tail)}
    if not roots:
        raise UserError("找不到 archive/font_jpn.arc，這看起來不是簡體漢化包（nativeDX11x64）。")
    if len(roots) > 1:
        raise UserError("來源裡有不只一份漢化包，請只放一份：\n" + "\n".join(sorted(r or "(最上層)" for r in roots)))
    return roots.pop()


def _from_folder(path):
    files, total = [], 0
    for d, _, fs in os.walk(path):
        for f in fs:
            p = os.path.join(d, f)
            files.append(os.path.relpath(p, path).replace(os.sep, "/"))
            total += os.path.getsize(p)
            _too_big(total)
    root = _find_root(files)
    return os.path.join(path, *root.split("/")) if root else path


def _extract_zip(path, dest, log):
    with zipfile.ZipFile(path) as z:
        infos = [(i, _zip_name(i).replace("\\", "/")) for i in z.infolist() if not i.is_dir()]
        _too_big(sum(i.file_size for i, _ in infos))
        root = _find_root(n for _, n in infos)
        log(f"解壓縮 {os.path.basename(path)}…")
        try:
            _write_members(z, infos, root, dest)
        except (RuntimeError, NotImplementedError, zipfile.BadZipFile, zlib.error):
            raise UserError("這個 zip 有密碼或壓縮格式不支援。請先用解壓縮軟體解開，再選擇解開後的資料夾。")


def _write_members(z, infos, root, dest):
    for info, name in infos:
        if not name.startswith(root):
            continue
        parts = [p for p in name[len(root):].split("/") if p]
        if not parts or any(p in ("..", ".") or ":" in p for p in parts):
            continue   # never write outside dest
        out = os.path.join(dest, *parts)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with z.open(info) as s, open(out, "wb") as d:
            shutil.copyfileobj(s, d)


@contextlib.contextmanager
def open_source(path, log=print):
    """Yield the patch root folder for a folder or .zip; a zip is extracted to a temp
    folder that is removed afterwards."""
    if os.path.isdir(path):
        yield _from_folder(path)
    elif zipfile.is_zipfile(path):
        tmp = tempfile.mkdtemp(prefix="sc2tc-src-")
        try:
            _extract_zip(path, tmp, log)
            yield tmp
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    else:
        raise UserError(f"無法讀取來源：{path}\n請選擇 .zip 檔或 nativeDX11x64 資料夾。")
