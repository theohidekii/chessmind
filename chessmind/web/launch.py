"""Starts ChessMind: the local server plus a Chrome "app" window (no tabs, no address bar)."""
import argparse
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

from .. import config, lock, log
from ..bot import pwsource
from .routes import build_router
from .controller import Controller
from .server import WebApp

L = log.get("web.launch")
PREFERRED_PORT = 8765
UI_PROFILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ChessMind" / "ui-profile"


def open_window(url):
    """A Chrome app window with its own profile (separate from the coach's Chrome)."""
    exe = next((p for p in pwsource.CHROME_PATHS if p and os.path.exists(p)), None)
    if exe is None:
        webbrowser.open(url)
        return
    UI_PROFILE.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={UI_PROFILE}", "--window-size=1380,900",
                      "--no-first-run", "--no-default-browser-check", "--disable-features=Translate"])


def error_box(text):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text, "ChessMind", 0x10)
    except Exception:
        print(text, file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description="ChessMind")
    ap.add_argument("--no-window", action="store_true", help="only start the server and print its address")
    ap.add_argument("--port", type=int, default=PREFERRED_PORT)
    args = ap.parse_args(argv)

    if not lock.acquire():
        port = lock.read_port()
        if port:                                   # already running: just bring the window back
            open_window(f"http://127.0.0.1:{port}/")
            return 0
        error_box(f"Já existe outro ChessMind em execução (PID {lock.owner_pid()}).")
        return 1

    try:
        controller = Controller()
        app = WebApp(controller, build_router())
        try:
            app.start(args.port)
        except OSError:
            app.start(0)                           # the preferred port is taken: any free one
        lock.write_port(app.port)
        L.info("interface em %s", app.url())
        if sys.stdout:                             # pythonw has no stdout
            print(app.url(), flush=True)
        if not args.no_window:
            open_window(app.url())
        app.quit.wait()
        app.stop()
        return 0
    except Exception as e:
        L.exception("falha ao iniciar a interface")
        error_box(f"O ChessMind não conseguiu iniciar:\n\n{type(e).__name__}: {e}\n\nDetalhes em {log.LOG_DIR}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
