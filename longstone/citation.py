"""
How to cite Longstone, and the Zenodo DOI of each release.

The DOI for all versions resolves to the latest release. Each release's own DOI
is added to VERSION_DOIS in the pull request that follows the release, together
with README.md and CITATION.cff.
"""

from __future__ import annotations

from typing import Tuple

from . import __version__

TITLE = "Longstone (formerly Völva): crystallite size and microstrain from powder X-ray diffraction line broadening"
VOLVA_TITLE = "Völva: crystallite size and microstrain from powder X-ray diffraction line broadening"
AUTHOR = "Reeves-McLaren, N."
CONCEPT_DOI = "10.5281/zenodo.24293731"   # all versions
RELEASE_YEAR = 2027                       # of the version in hand; tools/bump_version.py sets it

# version -> (Zenodo DOI of that release, year of release). The software was called Völva up to
# 4.3.2; Longstone starts again at 1.0.0. A paper cites the name its version had.
VERSION_DOIS = {
    "4.1.3": ("10.5281/zenodo.24293732", 2026),
    "4.2.0": ("10.5281/zenodo.25278159", 2026),
    "4.2.1": ("10.5281/zenodo.25285685", 2026),
    "4.3.0": ("10.5281/zenodo.25299091", 2026),
    "4.3.1": ("10.5281/zenodo.25520285", 2026),
    "4.3.2": ("10.5281/zenodo.25530481", 2026),
    "1.0.0": ("10.5281/zenodo.25899023", 2027),
}


def was_volva(version: str) -> bool:
    """True for the versions made under the old name, 4.0 to 4.3.2."""
    try:
        return (4,) <= tuple(int(p) for p in version.split(".")) <= (4, 3, 2)
    except ValueError:
        return False


def doi_for(version: str = __version__) -> Tuple[str, int, bool]:
    """Return (DOI, year, True) for a released version, or the DOI for all versions with False."""
    if version in VERSION_DOIS:
        doi, year = VERSION_DOIS[version]
        return doi, year, True
    return CONCEPT_DOI, RELEASE_YEAR, False


def citation(version: str = __version__) -> str:
    """A reference-list entry for the version used."""
    doi, year, own = doi_for(version)
    note = "" if own else " (DOI for all versions; this version has no DOI of its own)"
    title = VOLVA_TITLE if was_volva(version) else TITLE
    return (f"{AUTHOR} ({year}). {title} (version {version}) [Computer software]. Zenodo. "
            f"https://doi.org/{doi}{note}")


def in_text(version: str = __version__) -> str:
    """How to name the software in running text."""
    doi, year, _ = doi_for(version)
    name = "Völva" if was_volva(version) else "Longstone"
    return f"{name} {version} (Reeves-McLaren, {year}; doi:{doi})"
