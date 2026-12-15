"""Download the exact font files used by sc2tc from their official/public sources and
verify them by SHA-256. Fonts are NOT part of this repository: advanced users download
them with fetch_fonts.py; the Windows build downloads them once and bundles them."""
import hashlib, io, os, tarfile, urllib.request, zipfile

GH = "https://github.com"
UB = "http://archive.ubuntu.com/ubuntu/pool"
DEB_NOTO = (f"{UB}/main/f/fonts-noto-cjk/fonts-noto-cjk_20230817%2brepack1-3_all.deb",
            "7d64b985f6fe128c99eae5610d5c047338e572bdcfb2bb09736be01b824a7f6c")
DEB_NOTO_EXTRA = (f"{UB}/main/f/fonts-noto-cjk/fonts-noto-cjk-extra_20230817%2brepack1-3_all.deb",
                  "68c8da6484bfefebc68d38e871b67ce75c1e951ef0c3c8ef8564b7bed5250688")
DEB_CWTEX = (f"{UB}/universe/f/fonts-cwtex/fonts-cwtex-kai_1.0-4_all.deb",
             "facaf0549dcac67796e88a96987817960008f0c62e1b1204e0c8ab986ac0abf0")
DEB_UKAI = (f"{UB}/main/f/fonts-arphic-ukai/fonts-arphic-ukai_0.2.20080216.2-5_all.deb",
            "98468c5ed3c9b4ba97f0ea3c04ff69a839ff62f1065cfe23152438677eff5599")
GENSEN = (f"{GH}/ButTaiwan/gensen-font/releases/download/v2.100/GenSenRounded2-TTC.zip",
          "01f57ff5eac25143c654cfd37ab06d191703fb67aea94811ec48f101a2f6e203")
GENSEKI = (f"{GH}/ButTaiwan/genseki-font/releases/download/v2.100/GenSekiGothic2-TTC.zip",
           "a1e4a7b1e60b206451336f3c0e224f2936310cdcdb85f54a7642baba7cdd6cdf")

# output name, sha256, source, member inside the archive (None = direct file)
FILES = [
    ("jf-openhuninn-2.1.ttf", "9d5bf4932d31fe94c18cd8cfddc98bc1b14ce10f4e354c682179db290a99c825",
     (f"{GH}/justfont/open-huninn-font/releases/download/v2.1/jf-openhuninn-2.1.ttf", None), None),
    ("GenSenRounded2-R.ttc", "34ec5dbacd7f2b8dd14569cf4a41d0eeaf2bdaede45087bf51919857a26528a2", GENSEN, "GenSenRounded2-R.ttc"),
    ("GenSekiGothic2-H.ttc", "41b327e17c96ffb64681db16ec341de898ee66f497064259ee8bd0e95b01ba4d", GENSEKI, "GenSekiGothic2-H.ttc"),
    ("NotoSerifCJK-Black.ttc", "f9ea56d72ca0f7fb6cbb550eb40b1002686f10fb9173bbca80210caa12e7b861", DEB_NOTO_EXTRA,
     "./usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"),
    ("NotoSerifCJK-Bold.ttc", "9d3c0d769c703cfe41c49cbe2b14d4718e26545593dc247485486335b783fe94", DEB_NOTO,
     "./usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"),
    ("NotoSansCJK-Bold.ttc", "faa5f3656a78b2e2d450d27fe8382c778bc2b6bb5ea29c986664a6a435056ceb", DEB_NOTO,
     "./usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
    ("cwkai.ttf", "551751724f76ec21fa6ee01cb6cbb53f1b3c8d2a4c939afdcc2a88765cb95ff4", DEB_CWTEX,
     "./usr/share/fonts/truetype/cwtex/cwkai.ttf"),
    ("ukai.ttc", "cfc758e69386a21bade8cb3b373fda20d7f2fac6e8904ced2ded98588b63e274", DEB_UKAI,
     "./usr/share/fonts/truetype/arphic/ukai.ttc"),
]
# license texts saved next to the fonts
LICENSES = [
    ("licenses/jf-openhuninn-LICENSE.txt",
     ("https://raw.githubusercontent.com/justfont/open-huninn-font/v2.1/LICENSE",
      "5df6de36ba2fe26119ac161edbed97c62a9da3c1493f6930b9d9af7f5c93004b"), None),
    ("licenses/GenSen-OFL.txt", GENSEN, "SIL_Open_Font_License_1.1.txt"),
    ("licenses/GenSeki-OFL.txt", GENSEKI, "SIL_Open_Font_License_1.1.txt"),
    ("licenses/fonts-noto-cjk.copyright", DEB_NOTO, "./usr/share/doc/fonts-noto-cjk/copyright"),
    ("licenses/fonts-cwtex-kai.copyright", DEB_CWTEX, "./usr/share/doc/fonts-cwtex-kai/copyright"),
    ("licenses/GPL-2.0.txt",   # full text; the Debian copyright file only points to it
     ("https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt",
      "edaef632cbb643e4e7a221717a6c441a4c1a7c918e6e4d56debc3d8739b233f6"), None),
    ("licenses/fonts-arphic-ukai.copyright", DEB_UKAI, "./usr/share/doc/fonts-arphic-ukai/copyright"),
]

_cache = {}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def download(src, log=print):
    url, expected = src
    if url not in _cache:
        log(f"downloading {url}")
        with urllib.request.urlopen(url) as r:
            data = r.read()
        if expected and sha(data) != expected:
            raise RuntimeError(f"checksum mismatch for {url}")
        _cache[url] = data
    return _cache[url]


def deb_member(deb, member):
    # .deb = ar archive containing data.tar.(xz|zst)
    assert deb[:8] == b"!<arch>\n"
    pos = 8
    while pos < len(deb):
        name = deb[pos:pos + 16].decode().strip().rstrip("/")
        size = int(deb[pos + 48:pos + 58].decode().strip())
        body = deb[pos + 60:pos + 60 + size]
        pos += 60 + size + (size & 1)
        if name.startswith("data.tar"):
            if name.endswith(".zst"):
                import zstandard
                body = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(body)).read()
                mode = "r:"
            else:
                mode = "r:*"
            with tarfile.open(fileobj=io.BytesIO(body), mode=mode) as t:
                return t.extractfile(member).read()
    raise KeyError(member)


def extract(src, member):
    data = download(src)
    if member is None:
        return data
    if src[0].endswith(".zip"):
        return zipfile.ZipFile(io.BytesIO(data)).read(member)
    return deb_member(data, member)


def fetch(target, log=print):
    """Download every font and license text into target, verifying SHA-256."""
    os.makedirs(os.path.join(target, "licenses"), exist_ok=True)
    try:
        for name, expected, src, member in FILES:
            p = os.path.join(target, name)
            if os.path.exists(p) and sha(open(p, "rb").read()) == expected:
                log(f"ok (cached) {name}")
                continue
            download(src, log)
            data = extract(src, member)
            if sha(data) != expected:
                raise RuntimeError(f"checksum mismatch for {name}")
            with open(p, "wb") as f:
                f.write(data)
            log(f"ok {name}")
        for name, src, member in LICENSES:
            download(src, log)
            with open(os.path.join(target, name), "wb") as f:
                f.write(extract(src, member))
    finally:
        _cache.clear()
    log(f"all fonts verified in {target}")

