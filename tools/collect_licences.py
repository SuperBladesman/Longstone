"""Gather the licences of everything the Windows application contains, for the folder "licences" beside it.

    python tools/collect_licences.py OUTPUT_FOLDER

Run by longstone.spec, in the environment the application is built from. It stops the build if a package has no
licence text, so that nothing is distributed without one.
"""
import importlib.metadata as metadata
import re
import shutil
import sys
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
QT = {"pyside6", "pyside6-essentials", "pyside6-addons", "shiboken6"}
WANTED = re.compile(r"(licen[cs]e|copying|notice)", re.I)


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def packages():
    """What requirements.txt names and all that they need, plus PyInstaller, whose start-up code is included."""
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    todo, seen = [Requirement(x).name for x in lines if x.strip() and not x.startswith("#")] + ["pyinstaller"], {}
    while todo:
        name = norm(todo.pop())
        if name in seen:
            continue
        seen[name] = dist = metadata.distribution(name)
        if name == "pyinstaller":
            continue
        for text in dist.requires or []:
            r = Requirement(text)
            if r.marker is None or r.marker.evaluate({"extra": ""}):
                todo.append(r.name)
    return seen


def main(out):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shutil.copy(ROOT / "LICENSE", out / "Longstone.txt")
    missing, rows = [], []
    for name, dist in sorted(packages().items()):
        files = [f for f in dist.files or [] if WANTED.search(f.name) and f.suffix.lower() not in (".py", ".pyc", ".pyi")
                 and Path(dist.locate_file(f)).is_file()]
        rows.append(f"{dist.metadata['Name']} {dist.version}")
        if name in QT:
            continue                    # their packages carry no text; the LGPL is added below
        if not files:
            missing.append(name)
        (out / name).mkdir()
        for i, f in enumerate(files):
            target = out / name / f.name
            shutil.copy(dist.locate_file(f), target if not target.exists() else out / name / f"{i}_{f.name}")
    python = next((p for p in (Path(sys.base_prefix) / n for n in ("LICENSE.txt", "LICENSE_PYTHON.txt", "LICENSE"))
                   if p.is_file()), None)
    if python is None:                  # Linux and macOS keep it with the standard library
        python = next(iter(Path(shutil.__file__).parent.glob("LICENSE*")), None)
    if python is None:
        missing.append("python")
    else:
        shutil.copy(python, out / "Python.txt")
    if missing:
        sys.exit("No licence text found for: " + ", ".join(missing))
    (out / "Qt and PySide6").mkdir()
    for f in ("LGPL-3.0.txt", "GPL-3.0.txt"):
        shutil.copy(ROOT / "windows" / "licences" / f, out / "Qt and PySide6" / f)
    qt = metadata.version("PySide6")
    (out / "READ ME.txt").write_text(
        "Longstone is distributed under the MIT licence (Longstone.txt).\n\n"
        "This Windows application also contains the packages below, each under its own licence, in the folder of "
        "its name.\n\n"
        f"It uses Qt and PySide6 {qt}, unmodified, under the GNU Lesser General Public License, version 3 "
        "(folder \"Qt and PySide6\"). They are separate files in the folder _internal\\PySide6 and may be "
        "replaced with a compatible version of your own. Their source code is at "
        f"https://download.qt.io/official_releases/QtForPython/pyside6/ (PySide6 {qt}) and "
        f"https://download.qt.io/official_releases/qt/ (Qt {qt}). Qt's own third-party components are listed at "
        "https://doc.qt.io/qt-6/licenses-used-in-qt.html.\n\n"
        "The source code of gemmi (Mozilla Public License 2.0) is at https://github.com/project-gemmi/gemmi.\n\n"
        + "\n".join([f"Python {sys.version.split()[0]}"] + rows) + "\n", encoding="utf-8")
    print(f"{len(rows) + 1} licences gathered in {out}")


if __name__ == "__main__":
    main(sys.argv[1])
