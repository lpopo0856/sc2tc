"""Small window for non-technical users: pick the patch, pick an output place, convert.

Run with `python -m sc2tc.gui`, or the Windows exe (which bundles the fonts)."""
import os
import queue
import sys
import threading
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .pipeline import run
from .source import UserError

HINT = ("請先把下載的簡體漢化包（rar／zip）解壓縮：Windows 11 可在壓縮檔上按右鍵 →「解壓縮全部」，\n"
        "或使用 7-Zip。然後選擇解開後的資料夾（nativeDX11x64 或它的上層資料夾都可以）。")
NOTICE = ("會在輸出位置建立新的 nativeDX11x64 資料夾（完整的繁體漢化包），使用方式和簡體漢化包完全相同。\n"
          "轉換結果只供你自己在自己的電腦上使用，請勿上傳、分享或散布。")


def fonts_dir():
    if getattr(sys, "frozen", False):                # bundled exe: fonts ship inside it
        return os.path.join(sys._MEIPASS, "fonts")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")


class App:
    def __init__(self, root):
        self.root, self.q, self.busy = root, queue.Queue(), False
        root.title("sc2tc：大逆轉裁判 簡體漢化 → 繁體中文")
        root.minsize(640, 420)
        f = ttk.Frame(root, padding=12)
        f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)

        self.src, self.out = tk.StringVar(), tk.StringVar()
        ttk.Label(f, text=HINT).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        ttk.Label(f, text="簡體漢化包資料夾").grid(row=1, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.src).grid(row=1, column=1, sticky="ew", padx=6)
        self.b_dir = ttk.Button(f, text="選擇…", command=self.pick_dir)
        self.b_dir.grid(row=1, column=2)

        ttk.Label(f, text="輸出位置").grid(row=2, column=0, sticky="w", pady=8)
        ttk.Entry(f, textvariable=self.out).grid(row=2, column=1, sticky="ew", padx=6)
        self.b_out = ttk.Button(f, text="選擇…", command=self.pick_out)
        self.b_out.grid(row=2, column=2)

        ttk.Label(f, text=NOTICE, foreground="#a33").grid(row=3, column=0, columnspan=3, sticky="w")
        self.b_go = ttk.Button(f, text="開始轉換", command=self.start)
        self.b_go.grid(row=4, column=0, columnspan=3, pady=10)
        self.bar = ttk.Progressbar(f, mode="indeterminate")
        self.bar.grid(row=5, column=0, columnspan=3, sticky="ew")

        self.log = tk.Text(f, height=12, state="disabled", wrap="word")
        self.log.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(8, 0))
        f.rowconfigure(6, weight=1)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.poll)

    # --- pickers -------------------------------------------------------------------------
    def _set_src(self, p):
        if p:
            self.src.set(os.path.normpath(p))
            if not self.out.get():
                self.out.set(os.path.join(os.path.dirname(os.path.normpath(p)), "大逆轉繁體中文化"))

    def pick_dir(self):
        self._set_src(filedialog.askdirectory(title="選擇解壓後的簡體漢化包資料夾"))

    def pick_out(self):
        p = filedialog.askdirectory(title="選擇輸出位置")
        if p:
            self.out.set(os.path.normpath(p))

    # --- run -----------------------------------------------------------------------------
    def write(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_busy(self, busy):
        self.busy = busy
        for b in (self.b_dir, self.b_out, self.b_go):
            b.configure(state="disabled" if busy else "normal")
        self.bar.start(12) if busy else self.bar.stop()

    def start(self):
        src, out = self.src.get().strip(), self.out.get().strip()
        if not src or not out:
            messagebox.showwarning("sc2tc", "請先選擇簡體漢化包和輸出位置。")
            return
        self.set_busy(True)
        self.write("開始轉換，需要幾分鐘，請不要關閉視窗…")
        threading.Thread(target=self.work, args=(src, out), daemon=True).start()

    def work(self, src, out):
        log = lambda m: self.q.put(("log", m))
        try:
            fd = fonts_dir()
            if not getattr(sys, "frozen", False):
                from .fonts import missing
                if missing(fd):                       # running from source: fetch once
                    from .fetch import fetch
                    fetch(fd, log)
            self.q.put(("done", run(src, out, fd, log)))
        except UserError as e:
            self.q.put(("error", str(e)))
        except Exception:
            log(traceback.format_exc())
            self.q.put(("error", "發生未預期的錯誤，詳細內容在下方訊息區。"))

    def poll(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log":
                    self.write(val)
                elif kind == "done":
                    self.set_busy(False)
                    if messagebox.askyesno("完成", f"轉換完成：\n{val}\n\n使用方式和簡體漢化包完全相同：照原本安裝簡體漢化包的步驟，"
                                                      f"改用這個 nativeDX11x64 即可（請先備份遊戲檔案）。\n\n要開啟這個資料夾嗎？"):
                        self.open_folder(val)
                else:
                    self.set_busy(False)
                    messagebox.showerror("sc2tc", val)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    @staticmethod
    def open_folder(p):
        if hasattr(os, "startfile"):
            os.startfile(p)

    def close(self):
        if self.busy:
            messagebox.showinfo("sc2tc", "正在轉換，請等它完成再關閉。")
            return
        self.root.destroy()


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)   # sharp text on high-DPI screens
        except Exception:
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
