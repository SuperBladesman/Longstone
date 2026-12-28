"""
Völva is now Longstone. This package keeps old code working through Longstone 1.x; 2.0 removes it.

`import volva`, `from volva import run_analysis` and `import volva.peaks` give Longstone's own objects:
`volva.peaks` is `longstone.peaks`, not a copy.
"""
import importlib
import importlib.abc
import importlib.util
import sys
import warnings

warnings.warn("Völva is now called Longstone: import longstone instead of volva. "
              "The old name still works, and will be removed in Longstone 2.0.",
              DeprecationWarning, stacklevel=2)


class _OldNames(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Answers for volva.X with the module longstone.X."""

    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith("volva.") or fullname in ("volva.__main__", "volva._commands"):
            return None
        new = "longstone" + fullname[len("volva"):]
        try:
            if importlib.util.find_spec(new) is None:
                return None
        except ModuleNotFoundError:
            return None
        return importlib.util.spec_from_loader(fullname, self)

    def create_module(self, spec):
        module = importlib.import_module("longstone" + spec.name[len("volva"):])
        spec.loader_state = module.__spec__   # the import system is about to put this spec in its place
        return module

    def exec_module(self, module):
        module.__spec__ = module.__spec__.loader_state      # already run, under its own name

    def get_code(self, fullname):             # python -m volva.X runs python -m longstone.X
        new = "longstone" + fullname[len("volva"):]
        return compile(f"import runpy; runpy.run_module({new!r}, run_name=__name__, alter_sys=True)", fullname, "exec")


if not any(type(f).__name__ == "_OldNames" for f in sys.meta_path):
    sys.meta_path.insert(0, _OldNames())

import longstone as _longstone  # noqa: E402

__all__ = [k for k in vars(_longstone) if not k.startswith("_")]
globals().update({k: v for k, v in vars(_longstone).items() if not k.startswith("__")})
__version__ = _longstone.__version__
__app_name__ = _longstone.__app_name__
