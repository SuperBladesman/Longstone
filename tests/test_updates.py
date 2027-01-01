"""Checking for updates: what counts as newer, and that only the file GitHub names is ever run. No network."""
import hashlib
import http.server
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from longstone import cli, updates

ROOT = Path(__file__).resolve().parents[1]
SETUP = b"MZ" + os.urandom(700_000)


def record(version="1.2.0", **asset):
    a = {"name": f"Longstone_{version}_Setup.exe", "size": len(SETUP),
         "digest": "sha256:" + hashlib.sha256(SETUP).hexdigest(),
         "browser_download_url": f"{updates.ASSET_PREFIX}v{version}/Longstone_{version}_Setup.exe", **asset}
    return {"tag_name": f"v{version}", "html_url": f"https://github.com/{updates.REPO}/releases/tag/v{version}",
            "body": "## What's new\n- A change", "assets": [a]}


@pytest.fixture
def github(monkeypatch, tmp_path):
    """A stand-in for GitHub on this computer; temporary files go to tmp_path."""
    answers = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            status, body = answers.get(self.path, (404, b""))
            self.send_response(status)
            self.send_header("Content-Length", str(answers.get("length", len(body))))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(updates, "LIST_URL", base + "/latest")
    monkeypatch.setattr(updates, "ASSET_PREFIX", base + "/download/")
    monkeypatch.setattr(updates.tempfile, "tempdir", str(tmp_path))
    answers["/download/v1.2.0/Longstone_1.2.0_Setup.exe"] = (200, SETUP)
    yield answers
    server.shutdown()
    server.server_close()


def publish(github, *data):
    github["/latest"] = (200, json.dumps(data).encode())


def test_versions_compare_as_numbers():
    newer = lambda a, b: updates.is_newer(updates.Release(a, ""), b)
    assert newer("1.10.0", "1.9.0") and newer("2.0.0", "1.9.9") and newer("1.0.1", "1.0.0")
    assert not newer("1.0.0", "1.0.0") and not newer("1.0.0", "1.1.0")
    assert not updates.is_newer(None)


@pytest.mark.parametrize("tag", ["v4.3.2", "v4.1.3", "4.2.0"])
def test_a_release_made_as_volva_is_never_offered(tag):
    assert updates.read_release({**record(), "tag_name": tag}) is None


def test_takes_the_highest_longstone_version_whatever_the_order(github):
    publish(github, record("1.1.0"), {**record("1.3.0"), "prerelease": True}, {**record("1.4.0"), "draft": True},
            record("4.3.2"), record("1.2.0"), record("1.0.0"))
    assert updates.check().version == "1.2.0"
    publish(github, record("4.3.2"))
    assert updates.check() is None
    assert updates.read_release(record("4.0.0")).version == "4.0.0"     # Longstone's own, one day


def test_a_broken_reply_gives_a_message(monkeypatch):
    def broken(*a, **k):
        raise updates.http.client.IncompleteRead(b"")
    monkeypatch.setattr(updates.urllib.request, "urlopen", broken)
    with pytest.raises(updates.UpdateError):
        updates.check()


def test_the_application_starts_the_installer_only_after_an_update_was_asked_for(monkeypatch):
    pytest.importorskip("PySide6.QtWidgets")
    from longstone.gui import app
    order = []

    class App:
        def __getattr__(self, name):
            return lambda *a: None

        def exec(self):
            order.append("closed")
            return 0

    class Window:
        installer = ""

        def show(self):
            order.append("open")
    monkeypatch.setattr(app.QApplication, "instance", staticmethod(lambda: App()))
    monkeypatch.setattr(app, "QIcon", lambda path: None)        # a real one needs a real QApplication
    monkeypatch.setattr(app, "MainWindow", Window)
    monkeypatch.setattr(updates, "start_installer", lambda p: order.append(p))
    assert app.main() == 0 and order == ["open", "closed"]
    order.clear()
    Window.installer = "setup.exe"
    assert app.main() == 0 and order == ["open", "closed", "setup.exe"]


def test_file_windows_never_open_inside_the_application(tmp_path, monkeypatch):
    from longstone.gui.app import MainWindow

    class W:
        class qs:
            value = staticmethod(lambda key, default: str(last))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Longstone" / "Longstone.exe"))
    last = tmp_path / "Longstone" / "examples"
    assert MainWindow._dir(W) == os.path.expanduser("~")
    last = tmp_path / "data"
    assert MainWindow._dir(W) == str(last)


def test_reads_the_release_and_its_installer(github):
    publish(github, record())
    r = updates.check()
    assert (r.version, r.has_installer, r.installer_size) == ("1.2.0", True, len(SETUP))
    assert "A change" in r.notes and updates.is_newer(r, "1.0.0")
    assert updates.pip_command(r).endswith("Longstone.git@v1.2.0\"")


@pytest.mark.parametrize("asset", [
    {"name": "Something_else.exe"}, {"digest": None}, {"digest": "md5:abc"}, {"digest": "sha256:XYZ"}, {"size": 0},
    {"browser_download_url": "https://example.org/Longstone_1.2.0_Setup.exe"},
    {"browser_download_url": "https://github.com/someone/else/releases/download/v1.2.0/Longstone_1.2.0_Setup.exe"}])
def test_an_installer_that_cannot_be_checked_is_not_offered(asset):
    r = updates.read_release(record(**asset))
    assert r.version == "1.2.0" and not r.has_installer
    with pytest.raises(updates.UpdateError):
        updates.download(r)


@pytest.mark.parametrize("answer", [(403, b""), (429, b""), (404, b""), (500, b""), (200, b"<html>sign in</html>"),
                                    (200, b"{}"), (200, b'[{"tag_name": "nightly"}]'), (200, b'[{"tag_name": null}]')])
def test_an_answer_that_is_not_a_release_gives_a_message(github, answer):
    github["/latest"] = answer
    with pytest.raises(updates.UpdateError) as e:
        updates.check()
    assert len(str(e.value)) > 20


def test_no_connection_gives_a_message(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(updates, "LIST_URL", "http://127.0.0.1:9/latest")
    with pytest.raises(updates.UpdateError, match="could not be reached"):
        updates.check()


def test_download_checks_the_file_and_reports_progress(github, tmp_path):
    publish(github, record())
    seen = []
    path = updates.download(updates.check(), lambda done, total: seen.append((done, total)))
    assert Path(path).read_bytes() == SETUP and seen[-1] == (len(SETUP), len(SETUP))
    updates.discard(path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("served", [SETUP[:-1] + bytes([SETUP[-1] ^ 1]), SETUP[:-10], SETUP + b"more", b""])
def test_a_file_that_differs_is_deleted_and_refused(github, tmp_path, served):
    publish(github, record())
    github["/download/v1.2.0/Longstone_1.2.0_Setup.exe"] = (200, served)
    with pytest.raises(updates.UpdateError, match="deleted"):
        updates.download(updates.check())
    assert not list(tmp_path.iterdir())


def test_a_cut_connection_or_a_cancel_leaves_nothing_behind(github, tmp_path):
    publish(github, record())
    r = updates.check()
    calls = iter([False, True])
    with pytest.raises(updates.Cancelled):
        updates.download(r, cancelled=lambda: next(calls))
    github["/download/v1.2.0/Longstone_1.2.0_Setup.exe"] = (200, SETUP[:1000])
    github["length"] = len(SETUP)                      # promises more than it sends
    with pytest.raises(updates.UpdateError):
        updates.download(r)
    assert not list(tmp_path.iterdir())


def test_discard_only_deletes_its_own_folders(tmp_path):
    f = tmp_path / "results" / "keep.csv"
    f.parent.mkdir()
    f.write_text("x")
    updates.discard(str(f))
    assert f.exists()


def test_tidy_removes_old_downloads_only(tmp_path, monkeypatch):
    monkeypatch.setattr(updates.tempfile, "tempdir", str(tmp_path))
    old, new, other = (tmp_path / n for n in ("longstone-update-a", "longstone-update-b", "other"))
    for d in (old, new, other):
        d.mkdir()
    os.utime(old, (1, 1))
    os.utime(other, (1, 1))
    updates.tidy()
    assert not old.exists() and new.exists() and other.exists()


def test_how_this_copy_was_installed(tmp_path, monkeypatch):
    assert updates.installed_as() in ("source", "pip")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Longstone.exe"))
    assert updates.installed_as() == "folder"
    (tmp_path / "unins000.exe").write_text("")
    assert updates.installed_as() == "installer"


def test_command_line_check(github, capsys, tmp_path):
    publish(github, record("99.0.0"))
    assert cli.main(["check-updates", "-o", str(tmp_path / "out.txt")]) == 0
    assert "Longstone 99.0.0 is available" in capsys.readouterr().out
    assert "99.0.0" in (tmp_path / "out.txt").read_text(encoding="utf-8")
    github["/latest"] = (500, b"")
    assert cli.main(["check-updates"]) == 2


def test_nothing_asks_github_unless_told_to():
    """Importing and running Longstone never opens a connection: only updates.py can, and only from two places."""
    users = [str(p.relative_to(ROOT)) for p in (ROOT / "longstone").rglob("*.py")
             if any(w in p.read_text(encoding="utf-8") for w in ("urllib", "requests", "QtNetwork", "http.client", "socket"))]
    assert [u.replace("\\", "/") for u in users] == ["longstone/updates.py"]
    callers = sorted(p.name for p in (ROOT / "longstone").rglob("*.py")
                     if "updates.check(" in p.read_text(encoding="utf-8"))
    assert callers == ["cli.py", "updates.py"]


def test_the_installer_script_agrees_with_the_application():
    iss = (ROOT / "windows" / "Longstone_installer.iss").read_text(encoding="utf-8")
    app = (ROOT / "longstone" / "gui" / "app.py").read_text(encoding="utf-8")
    src = (ROOT / "longstone" / "updates.py").read_text(encoding="utf-8")
    assert "AppMutex=LongstoneIsRunning" in iss and '"LongstoneIsRunning"' in app
    assert "param:RELAUNCH" in iss and '"/RELAUNCH=1"' in src
    assert "OutputBaseFilename=Longstone_{#AppVer}_Setup" in iss


def test_every_bundled_package_has_a_licence(tmp_path):
    pytest.importorskip("PyInstaller")
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "collect_licences.py"), str(tmp_path / "l")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "LESSER GENERAL PUBLIC LICENSE" in (tmp_path / "l" / "Qt and PySide6" / "LGPL-3.0.txt").read_text()
