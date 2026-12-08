"""Start MyoPREVA Cutter: the local service plus a native window (Edge WebView2 on Windows).

    python -m myopreva_app            # desktop window (needs pywebview)
    python -m myopreva_app --browser  # open in the default browser instead
    python -m myopreva_app --serve --port 8765 --token dev   # service only (development, UI tests)
"""

from __future__ import annotations

import argparse
import sys
import time
import webbrowser

from . import APP_NAME, __version__
from .server import AppServer
from .service import AppService


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="myopreva-cutter", description=APP_NAME)
    ap.add_argument("--browser", action="store_true", help="open in the default web browser instead of a window")
    ap.add_argument("--serve", action="store_true", help="run the local service only")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--token", default=None, help="fixed API token (development only)")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    service = AppService()
    server = AppServer(service, port=args.port, token=args.token)
    server.start()

    if args.serve or args.browser:
        print(f"{APP_NAME} {__version__} on {server.url}", flush=True)
        if args.browser:
            webbrowser.open(server.url)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            return 0

    try:
        import webview  # pywebview
    except ImportError:
        print("pywebview is not installed; opening in the browser", file=sys.stderr)
        webbrowser.open(server.url)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            return 0

    # Open maximised so the whole screen fits on laptop displays (1366 x 768 and up).
    window = webview.create_window(APP_NAME, server.url, width=1366, height=768, min_size=(1000, 600),
                                   background_color="#F4F8FD", maximized=True)

    def pick_folder():
        res = window.create_file_dialog(webview.FOLDER_DIALOG)
        return res[0] if res else ""

    server.dialogs["folder"] = pick_folder
    try:
        webview.start(private_mode=False)
    except Exception as exc:  # e.g. Edge WebView2 runtime missing: fall back to the browser
        print(f"Could not open the app window ({exc}); opening in the browser", file=sys.stderr)
        webbrowser.open(server.url)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass
    server.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
