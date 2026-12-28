"""Völva became Longstone at 1.0.0. The old name works, with a warning, until 2.0."""
import json
import os
import subprocess
import sys
import warnings

import pytest

import longstone
from longstone.citation import citation, in_text
from longstone.instrument import InstrumentProfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _py(*args, cwd=ROOT):
    env = dict(os.environ, PYTHONPATH=ROOT, PYTHONUTF8="1", MPLBACKEND="Agg")
    return subprocess.run([sys.executable, *args], cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=300)


def test_import_volva_works_and_warns():
    q = _py("-c", "import volva; print(volva.__version__, volva.run_analysis.__module__)")
    assert q.returncode == 0, q.stderr
    assert q.stdout.split() == [longstone.__version__, "longstone.pipeline"]
    assert "DeprecationWarning" in q.stderr and "import longstone" in q.stderr


def test_every_old_import_is_the_new_module():
    """No second copy of a module: a setting changed through one name is seen through the other."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        import volva
        import volva.peaks
        from volva import constants, forward
        from volva.io import Pattern
    import longstone.constants
    import longstone.io
    import longstone.peaks
    assert volva.peaks is longstone.peaks and constants is longstone.constants
    assert Pattern is longstone.io.Pattern and volva.InstrumentProfile is InstrumentProfile
    assert forward.__spec__.name == "longstone.forward" and forward.__name__ == "longstone.forward"
    with pytest.raises(ModuleNotFoundError):
        import volva.no_such_module  # noqa: F401


def test_every_longstone_module_has_its_old_name():
    code = ("import warnings; warnings.simplefilter('ignore')\n"
            "import importlib, pkgutil, longstone, volva\n"
            "names = [m.name for m in pkgutil.iter_modules(longstone.__path__) if m.name not in ('__main__', 'gui')]\n"
            "for n in names:\n"
            "    assert importlib.import_module('volva.' + n) is importlib.import_module('longstone.' + n), n\n"
            "print(len(names))")
    q = _py("-c", code)
    assert q.returncode == 0 and int(q.stdout) > 15, q.stderr


def test_the_old_commands_run_and_say_so():
    q = _py("-m", "volva", "--version")
    assert q.returncode == 0 and f"Longstone {longstone.__version__}" in q.stdout
    assert "python -m longstone" in q.stderr
    q = _py("-c", "import runpy; runpy.run_module('volva.cli', run_name='x')")
    assert q.returncode == 0, q.stderr
    q = _py("-c", "import sys; sys.argv = ['volva-cli', '--version']; from volva._commands import cli; cli()")
    assert q.returncode == 0 and "use longstone-cli" in q.stderr


def test_a_profile_saved_by_volva_opens_and_keeps_its_version(tmp_path):
    old = os.path.join(ROOT, "examples", "SYNTHETIC_LaB6_profile.json")
    with open(old, encoding="utf-8") as f:
        assert json.load(f)["volva_version"] == "4.1.2"
    prof = InstrumentProfile.load(old)
    assert prof.made_with == "Völva 4.1.2" and "Völva 4.1.2" in prof.summary()
    assert prof.volva_version == "4.1.2"
    prof.save(str(tmp_path / "again.json"))
    assert InstrumentProfile.load(str(tmp_path / "again.json")).made_with == "Völva 4.1.2"
    assert InstrumentProfile().made_with == f"Longstone {longstone.__version__}"


def test_a_version_is_cited_by_the_name_it_had():
    assert in_text("4.2.0").startswith("Völva 4.2.0") and "formerly" not in citation("4.2.0")
    assert in_text("4.1.2").startswith("Völva 4.1.2")
    assert in_text().startswith("Longstone 1.") and "Longstone (formerly Völva)" in citation()


def test_forward_models_registered_under_the_old_group_are_found(monkeypatch):
    import importlib.metadata as md
    from longstone import forward

    class Model:
        def rod(self):
            pass

    class EP:
        name = "old"

        def load(self):
            return Model

    monkeypatch.setattr(md, "entry_points", lambda group=None: [EP()] if group == "volva.forward_models" else [])
    assert "old" in forward.registry()


def test_the_application_copies_volvas_settings_once(tmp_path):
    code = ("import sys\n"
            "from PySide6.QtCore import QSettings\n"
            "QSettings.setDefaultFormat(QSettings.IniFormat)\n"
            "QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, sys.argv[1])\n"
            "import longstone.gui.app as app\n"
            "real = app.QSettings\n"
            "app.QSettings = lambda o, n: real(real.IniFormat, real.UserScope, o, n)\n"
            "old = app.QSettings('TestOrg', 'Volva'); old.setValue('theme', 'light'); old.sync()\n"
            "new = app.open_settings('TestOrg'); assert new.value('theme') == 'light'\n"
            "new.setValue('theme', 'dark'); new.sync()\n"
            "assert app.open_settings('TestOrg').value('theme') == 'dark'\n"
            "assert app.QSettings('TestOrg', 'Volva').value('theme') == 'light'\n")
    env = dict(os.environ, PYTHONPATH=ROOT, QT_QPA_PLATFORM="offscreen", MPLBACKEND="Agg")
    q = subprocess.run([sys.executable, "-c", code, str(tmp_path)], env=env, capture_output=True, text=True, timeout=300)
    assert q.returncode == 0, q.stderr
