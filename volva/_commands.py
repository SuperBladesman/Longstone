"""The old commands, volva and volva-cli. They run Longstone's and say so; Longstone 2.0 removes them."""
import sys


def _notice(old, new):
    if sys.stderr is not None:      # a windowed program on Windows has none
        print(f"Völva is now called Longstone: use {new} instead of {old}. "
              "The old command will be removed in Longstone 2.0.", file=sys.stderr)


def cli():
    _notice("volva-cli", "longstone-cli")
    from longstone.cli import main
    return main()


def app():
    _notice("volva", "longstone")
    from longstone.gui.app import main
    return main()
