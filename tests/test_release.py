"""Every place the version is written down agrees."""
import json
import re
from pathlib import Path

import longstone

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_versions_agree():
    v = longstone.__version__
    assert re.search(rf'^version = "{re.escape(v)}"$', _read("pyproject.toml"), re.M)
    assert re.search(rf"^version: {re.escape(v)}$", _read("CITATION.cff"), re.M)
    assert json.loads(_read(".zenodo.json"))["version"] == v
    assert f'#define AppVer "{v}"' in _read("windows/Longstone_installer.iss")
    assert f"badge/version-{v}-green.svg" in _read("README.md")
    assert f"The current version is **{v}**" in _read("README.md")


def test_changelog_has_an_entry_for_this_version_or_unreleased():
    head = [line for line in _read("CHANGELOG.md").splitlines() if line.startswith("## ")][0]
    assert head == "## Unreleased" or head.startswith(f"## {longstone.__version__}:")


def test_shortcuts_have_the_applications_taskbar_identity():
    """Windows matches a window to its shortcut, and so to its icon, by this name."""
    app = re.search(r'^TASKBAR_ID = "([^"]+)"', _read("longstone/gui/app.py"), re.M).group(1)
    iss = _read("windows/Longstone_installer.iss")
    assert f'#define TaskbarId "{app}"' in iss
    icons = iss.split("[Icons]")[1].split("[")[0]
    lines = [line for line in icons.splitlines() if line.startswith("Name:")]
    assert len(lines) == 2 and all('AppUserModelID: "{#TaskbarId}"' in line for line in lines)
