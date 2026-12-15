## 一般使用者
1. 下載 **sc2tc.exe**，雙擊執行（第一次開啟要等幾秒）。
   如果出現「Windows 已保護您的電腦」（藍色或紅色畫面，寫著「無法辨識的應用程式」），按「其他資訊」→「仍要執行」。這是因為程式是新的、還沒有下載信譽，不是偵測到病毒。
2. 先把下載的簡體漢化包（rar／zip）解壓縮：Windows 11 可在壓縮檔上按右鍵 →「解壓縮全部」，或使用 7-Zip。
3. 選擇解開後的資料夾（`nativeDX11x64` 或它的上層資料夾都可以），再選擇輸出位置，按「開始轉換」。
4. 完成後，輸出位置（預設是漢化包旁邊的「大逆轉繁體中文化」資料夾）會有新的 `nativeDX11x64`，**使用方式和簡體漢化包完全相同**：照原本安裝簡體漢化包的步驟，改用這個 `nativeDX11x64` 即可。安裝前請先備份遊戲的 `nativeDX11x64`。
5. 用完直接刪掉 sc2tc.exe 即可；程式正常關閉時會自動清除執行期間解開的字型和暫存檔。

轉換結果只供你自己在自己的電腦上使用，請勿上傳、分享或散布。

## 授權
- sc2tc.exe 內含程式（MIT）、Python 與相依套件，以及下列字型的原始檔案（未修改）：jf open 粉圓、源泉圓體2、源石黑體2、Noto Serif／Sans CJK（SIL OFL 1.1）、cwTeX 楷書（GPL-2.0-or-later）、AR PL UKai（Arphic Public License）。
- 各元件授權全文在 **licenses.zip**。
- cwTeX 楷書的對應原始碼：`fonts-cwtex_1.0.orig.tar.xz`、`fonts-cwtex_1.0-4.debian.tar.xz`（取自 Ubuntu 套件庫）。
- 進階使用者可以直接使用原始碼，不需要 exe，見 README。
