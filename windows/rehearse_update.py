"""Rehearses an update, for windows/test_installer.ps1. Not part of the application people get.

Run with the path of an installer, it is a stand-in for GitHub on this machine. Built into a copy of the
application (LONGSTONE_UPDATE_REHEARSAL, longstone.spec), it makes that copy believe it is 0.9.0, ask the
stand-in, and press its own buttons: Check for updates, Update, Close Longstone and install.
"""
import sys

PORT = 47831
BASE = f"http://127.0.0.1:{PORT}"


def serve(installer):
    import hashlib
    import http.server
    import json
    import re
    from pathlib import Path
    data = Path(installer).read_bytes()
    name = Path(installer).name
    version = re.search(r"_([\d.]+)_", name)[1]
    record = {"tag_name": f"v{version}", "html_url": "", "body": "A rehearsal", "assets": [
        {"name": name, "size": len(data), "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
         "browser_download_url": f"{BASE}/download/{name}"}]}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = data if self.path.startswith("/download/") else json.dumps([record]).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


def rehearse():
    import os
    os.environ["NO_PROXY"] = "127.0.0.1"
    from PySide6.QtCore import QTimer
    from longstone import updates
    from longstone.gui import app
    newer = updates.is_newer
    updates.is_newer = lambda release: newer(release, "0.9.0")
    updates.LIST_URL, updates.ASSET_PREFIX = BASE + "/releases", BASE + "/download/"
    show = app.MainWindow.show

    def shown(window):
        show(window)
        window.check_for_updates()
        timer = QTimer(window, interval=500)

        def press():
            button = window.dlg_update.btn_update
            if button.isVisible() and button.isEnabled():
                button.click()
        timer.timeout.connect(press)
        timer.start()
    app.MainWindow.show = shown


if getattr(sys, "frozen", False):
    rehearse()
elif __name__ == "__main__":
    serve(sys.argv[1])
