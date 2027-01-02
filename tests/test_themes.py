"""Every colour scheme of the window: complete, readable, and remembered."""

import pytest

pytest.importorskip("PySide6")
from longstone.gui.theme import DARK, LEVEL_TEXT, THEME_NAMES, THEMES, stylesheet  # noqa: E402

from test_figures import _contrast  # noqa: E402


@pytest.mark.parametrize("name", list(THEMES))
def test_contrast(name):
    t = THEMES[name]
    assert set(t) == set(DARK) and name in THEME_NAMES
    for fg in ("text", "body", "label", "quiet"):
        for bg in ("page", "band", "card", "input"):
            assert _contrast(t[fg], t[bg]) >= (7 if name == "contrast" else 4.5), (fg, bg)
    for bg in ("selection", "info_bg"):
        assert _contrast(t["text"], t[bg]) >= 4.5, bg
    for k in ("pass", "flag", "fail"):
        assert _contrast(t[k + "_fg"], t[k + "_bg"]) >= 4.5, k
    assert _contrast(t["on_accent"], t["accent"]) >= 4.5
    assert _contrast(t["accent"], t["page"]) >= 3
    for c in LEVEL_TEXT[name].values():
        assert _contrast(c, t["page"]) >= 4.5 and _contrast(c, t["card"]) >= 4.5
    assert "{" in stylesheet(name)


@pytest.mark.parametrize("name", list(THEMES))
def test_a_tick_shows(name):
    """A ticked box differs plainly from an empty one in every scheme."""
    import numpy as np
    from PySide6.QtWidgets import QApplication, QCheckBox, QStyle, QStyleOptionButton

    from longstone.gui.theme import palette
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setPalette(palette(name))
    app.setStyleSheet(stylesheet(name))
    shots = []
    for on in (False, True):
        b = QCheckBox("x")
        b.setChecked(on)
        b.show()
        app.processEvents()
        o = QStyleOptionButton()
        b.initStyleOption(o)
        r = b.style().subElementRect(QStyle.SE_CheckBoxIndicator, o, b)
        im = b.grab().toImage().copy(r)
        shots.append(np.array([[im.pixelColor(x, y).lightnessF() for x in range(im.width())] for y in range(im.height())]))
        b.close()
    app.setStyleSheet("")
    assert np.abs(shots[0] - shots[1]).max() > 0.4
    from PySide6.QtGui import QColor
    edge = shots[0][shots[0].shape[0] // 2]                       # across the middle of the empty box
    assert np.abs(edge - QColor(THEMES[name]["card"]).lightnessF()).max() > 0.15, "the empty box has no outline"
