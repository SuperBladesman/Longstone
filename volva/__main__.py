import sys

from volva._commands import _notice

if __name__ == "__main__":
    _notice("python -m volva", "python -m longstone")
    from longstone.cli import main
    sys.exit(main())
