# 第三方元件與字型授權

原始碼庫只包含原始碼（MIT 授權），**不包含**任何遊戲檔案、漢化內容或字型檔。
Windows 版 `sc2tc.exe`（GitHub Releases）另外內含 Python 執行環境、下列套件，以及下列字型的**未修改**原檔；
各授權全文在同一 Release 的 `licenses.zip`（也打包在 exe 內）。

## Python 相依套件（原始碼使用者以 pip 安裝；exe 已內含）
| 套件 | 授權 |
|---|---|
| numpy | BSD-3-Clause |
| Pillow | MIT-CMU (HPND) |
| opencv-python-headless | Apache-2.0（exe 中已移除未使用的 FFmpeg 元件） |
| fonttools | MIT |
| opencc-python-reimplemented | Apache-2.0 |
| texture2ddecoder | MIT |
| etcpak | MIT |
| zstandard | BSD-3-Clause |

## 字型（由 `fetch_fonts.py` 從官方或公開來源下載並核對 SHA-256；原始碼庫不含，exe 內含未修改原檔）
| 檔案 | 字型 | 授權 | 來源 |
|---|---|---|---|
| jf-openhuninn-2.1.ttf | jf open 粉圓 2.1 | SIL OFL 1.1 | github.com/justfont/open-huninn-font |
| GenSenRounded2-R.ttc | 源泉圓體2 | SIL OFL 1.1 | github.com/ButTaiwan/gensen-font |
| GenSekiGothic2-H.ttc | 源石黑體2 | SIL OFL 1.1 | github.com/ButTaiwan/genseki-font |
| NotoSerifCJK-Black.ttc、NotoSerifCJK-Bold.ttc、NotoSansCJK-Bold.ttc | Noto Serif／Sans CJK | SIL OFL 1.1 | Ubuntu 套件 fonts-noto-cjk(-extra) 1:20230817+repack1-3 |
| cwkai.ttf | cwTeX 楷書 | GPL-2.0-or-later（對應原始碼 fonts-cwtex 1.0-4 隨 Release 提供） | Ubuntu 套件 fonts-cwtex-kai 1.0-4 |
| ukai.ttc | AR PL UKai | Arphic Public License | Ubuntu 套件 fonts-arphic-ukai 0.2.20080216.2-5 |

各字型的授權全文會由 `fetch_fonts.py` 一併下載到 `fonts/licenses/`（粉圓的 LICENSE 另說明其漢字部分衍生自 Kosugi Maru，Apache-2.0）。
本工具只是在使用者自己的電腦上，用這些字型把字畫進使用者自己的遊戲貼圖，供其個人使用。
