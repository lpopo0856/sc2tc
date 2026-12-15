"""PyInstaller entry point for the Windows exe.
`sc2tc.exe --smoke result.txt` runs the self-check instead of the window (used in CI).
Everything, imports included, runs inside try: an uncaught error in a windowed exe opens a
dialog that waits forever on a CI runner."""
import sys
import traceback


def smoke(out):
    try:
        from sc2tc import gui, smoke
        msg, code = smoke.check(gui.fonts_dir()), 0
        import tkinter as tk                     # the window can be built (Tk is bundled)
        r = tk.Tk()
        gui.App(r)
        r.update()
        r.destroy()
    except BaseException:
        msg, code = traceback.format_exc(), 1
    with open(out, "w", encoding="utf-8") as f:
        f.write(msg)
    sys.exit(code)


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        smoke(sys.argv[sys.argv.index("--smoke") + 1])
    from sc2tc import gui
    gui.main()
