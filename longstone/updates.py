"""
Checking GitHub for a newer release, and installing it.

Nothing here runs by itself: the application calls check() only when someone
chooses Help > Check for updates. The request asks GitHub for the latest
release and sends nothing but Longstone's name and version.

An installer is run only if it is the one named in GitHub's own record of the
release and its SHA-256 matches the one in that record. That catches a damaged
or altered download; it cannot show that the release itself is genuine.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Tuple

from . import __version__

REPO = "SuperBladesman/Longstone"
LIST_URL = f"https://api.github.com/repos/{REPO}/releases?per_page=100"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
ASSET_PREFIX = f"https://github.com/{REPO}/releases/download/"
# made as Völva, before Longstone's numbers started again at 1.0.0; not newer versions of Longstone
VOLVA_VERSIONS = {"4.1.3", "4.2.0", "4.2.1", "4.3.0", "4.3.1", "4.3.2"}
TIMEOUT_S = 20
FOLDER_PREFIX = "longstone-update-"


class UpdateError(Exception):
    """A check or download that did not work, with a message for the user."""


class Cancelled(Exception):
    """The user stopped the download."""


@dataclass
class Release:
    version: str
    page: str
    notes: str = ""
    installer_url: str = ""       # empty: no installer that can be checked
    installer_name: str = ""
    installer_size: int = 0
    installer_sha256: str = ""

    @property
    def has_installer(self) -> bool:
        return bool(self.installer_url)


def parse_version(text: str) -> Tuple[int, int, int]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text.strip())
    if not m:
        raise UpdateError(f"GitHub's latest release has a version Longstone cannot read ({text}).")
    return tuple(int(x) for x in m.groups())


def is_newer(release: Optional[Release], than: str = __version__) -> bool:
    return release is not None and parse_version(release.version) > parse_version(than)


def read_release(data: dict) -> Optional[Release]:
    """GitHub's record of a release; None for one made as Völva."""
    if not isinstance(data, dict) or not isinstance(data.get("tag_name"), str):
        raise UpdateError("GitHub's answer was not a release.")
    version = ".".join(str(n) for n in parse_version(data["tag_name"]))
    if version in VOLVA_VERSIONS:
        return None
    page = data.get("html_url") or ""
    rel = Release(version, page if page.startswith(f"https://github.com/{REPO}/") else RELEASES_PAGE,
                  data.get("body") or "")
    want = f"Longstone_{version}_Setup.exe"
    for asset in data.get("assets") or []:
        url, digest, size = asset.get("browser_download_url") or "", asset.get("digest") or "", asset.get("size")
        m = re.fullmatch(r"sha256:([0-9a-f]{64})", digest)
        if asset.get("name") == want and m and url.startswith(ASSET_PREFIX) and isinstance(size, int) and size > 0:
            rel.installer_url, rel.installer_name = url, want
            rel.installer_size, rel.installer_sha256 = size, m.group(1)
    return rel


def _open(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": f"Longstone/{__version__}",
                                               "Accept": "application/vnd.github+json, application/octet-stream"})
    try:
        return urllib.request.urlopen(req, timeout=TIMEOUT_S)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise UpdateError("GitHub is not answering requests from this network at the moment, usually because "
                              "too many came from it in the last hour. Try again later.") from e
        raise UpdateError(f"GitHub answered with an error (HTTP {e.code}). Try again later.") from e
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLError):
            raise UpdateError("A secure connection to GitHub could not be made. Your network may inspect secure "
                              "traffic; the releases page in your browser may still work.") from e
        raise UpdateError("GitHub could not be reached. Check the internet connection and try again.") from e
    except (OSError, http.client.HTTPException) as e:
        raise UpdateError("GitHub could not be reached. Check the internet connection and try again.") from e


def check() -> Optional[Release]:
    """The latest release of Longstone on GitHub, or None if there is none yet."""
    try:
        with _open(LIST_URL) as r:
            data = json.loads(r.read(20_000_000).decode("utf-8"))
    except (OSError, ValueError, http.client.HTTPException) as e:
        raise UpdateError("GitHub's answer could not be read. Try again later.") from e
    if not isinstance(data, list):
        raise UpdateError("GitHub's answer was not a list of releases.")
    # the highest version, not the one GitHub calls "latest", which could be one made as Völva
    found = [read_release(d) for d in data if isinstance(d, dict) and not d.get("draft") and not d.get("prerelease")]
    return max((r for r in found if r is not None), key=lambda r: parse_version(r.version), default=None)


def installed_as() -> str:
    """How this copy got here: 'installer', 'folder' (the application copied by hand), 'source' (run from a copy
    of the repository) or 'pip'."""
    if getattr(sys, "frozen", False):
        here = Path(sys.executable).resolve().parent
        return "installer" if sys.platform == "win32" and (here / "unins000.exe").is_file() else "folder"
    return "source" if (Path(__file__).resolve().parents[1] / "pyproject.toml").is_file() else "pip"


def pip_command(release: Release) -> str:
    return f'pip install --upgrade "git+https://github.com/{REPO}.git@v{release.version}"'


def download(release: Release, progress: Callable[[int, int], None] = lambda done, total: None,
             cancelled: Callable[[], bool] = lambda: False) -> str:
    """Download the installer to a new temporary folder and check it. Returns its path; leaves nothing behind on
    failure."""
    if not release.has_installer:
        raise UpdateError("This release has no installer that Longstone can check.")
    folder = tempfile.mkdtemp(prefix=FOLDER_PREFIX)
    path = os.path.join(folder, release.installer_name)
    try:
        sha, done = hashlib.sha256(), 0
        with _open(release.installer_url) as r, open(path, "wb") as f:
            while chunk := r.read(262_144):
                if cancelled():
                    raise Cancelled
                done += len(chunk)
                if done > release.installer_size:
                    break
                sha.update(chunk)
                f.write(chunk)
                progress(done, release.installer_size)
        if cancelled():
            raise Cancelled
        if done != release.installer_size or sha.hexdigest() != release.installer_sha256:
            raise UpdateError("The download does not match the file GitHub published, so it was deleted and not "
                              "run. Try again.")
        return path
    except (OSError, http.client.HTTPException) as e:
        discard(path)
        raise UpdateError("The download did not finish. Check the internet connection and the free disk space, "
                          "and try again.") from e
    except BaseException:
        discard(path)
        raise


def discard(path: str) -> None:
    """Delete a downloaded installer and the folder made for it."""
    folder = os.path.dirname(path)
    if os.path.basename(folder).startswith(FOLDER_PREFIX):
        shutil.rmtree(folder, ignore_errors=True)


def tidy(older_than_s: float = 86_400) -> None:
    """Delete installers left in the temporary folder by earlier updates."""
    try:
        for d in Path(tempfile.gettempdir()).glob(FOLDER_PREFIX + "*"):
            if d.is_dir() and time.time() - d.stat().st_mtime > older_than_s:
                shutil.rmtree(d, ignore_errors=True)
    except OSError:
        pass


def start_installer(path: str) -> None:
    """Start the installer, which shows its progress and then starts the new version. Call as Longstone closes."""
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}      # the new version must not take this one's files
    if getattr(sys, "frozen", False):
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)               # nor the installer this one's DLLs
    subprocess.Popen([path, "/SILENT", "/NORESTART", "/RELAUNCH=1"], env=env, cwd=os.path.dirname(path),
                     close_fds=True)
