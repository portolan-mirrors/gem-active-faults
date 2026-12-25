"""Shared facts about the GEM Global Active Faults Database (GEM GAF-DB),
used by the build, the catalog generator, the sync job and the tests.

Every fact here is quoted from the upstream repository's README.md,
contributing.md and LICENSE.txt, or from the article it asks users to cite.
"""
from __future__ import annotations

import re

OWNER_REPO = "GEMScienceTools/gem-global-active-faults"
REPO_URL = f"https://github.com/{OWNER_REPO}"
API = f"https://api.github.com/repos/{OWNER_REPO}"
BRANCH = "master"
RAW = f"https://raw.githubusercontent.com/{OWNER_REPO}"
GEM_PRODUCT = "https://globalquakemodel.org/product/active-faults-database"
VIEWER = "https://blogs.openquake.org/hazard/global-active-fault-viewer/"
CONTRIBUTING = f"{REPO_URL}/blob/{BRANCH}/contributing.md"
PAPER_DOI = "10.1177/8755293020944182"
PAPER_URL = f"https://doi.org/{PAPER_DOI}"
# The Zenodo concept DOI of the repository's GitHub releases. Its newest
# version is the 2019.0 release (2019-08-23); the 2021 commits mirrored here
# are not in any release.
ZENODO_CONCEPT = "https://doi.org/10.5281/zenodo.1404387"
LICENSE_ID = "CC-BY-SA-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
LICENSE_NAME = "Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)"
USER_AGENT = "portolan-mirror-sync/1.0 (+https://github.com/portolan-mirrors/gem-active-faults)"

# The citation the upstream README gives under "Citation", verbatim.
CITATION = ("Styron, Richard, and Marco Pagani. \u201cThe GEM Global Active Faults "
            "Database.\u201d Earthquake Spectra, vol. 36, no. 1_suppl, Oct. 2020, "
            "pp. 160\u2013180, doi:10.1177/8755293020944182.")
ATTRIBUTION = "GEM Global Active Faults Database, Styron and Pagani (2020), GEM Foundation"

# The two GeoJSON files of record (README: "GeoJSON ... is also the version of
# record") and the collection each becomes.
FILES = {
    "geojson/gem_active_faults_harmonized.geojson": "active-faults-harmonized",
    "geojson/gem_active_faults.geojson": "active-faults",
}
COLLECTION_IDS = list(FILES.values())
WATCHED_DIRS = ("geojson",)

# Every property the two files carry, in the order the files write them.
# A new property stops the build: it needs a researched column description.
SOURCE_COLUMNS = [
    "average_dip", "average_rake", "catalog_id", "catalog_name", "dip_dir",
    "lower_seis_depth", "name", "net_slip_rate", "slip_type", "upper_seis_depth",
    "reference", "epistemic_quality", "accuracy", "activity_confidence", "fs_name",
    "last_movement", "downthrown_side_dir", "vert_sep_rate", "strike_slip_rate",
    "exposure_quality", "shortening_rate", "notes", "downthrown_side_id",
]

# The `(most-likely, min, max)` tuple columns (README, "Data Types").
TUPLE_COLUMNS = [
    "average_dip", "average_rake", "upper_seis_depth", "lower_seis_depth",
    "net_slip_rate", "strike_slip_rate", "shortening_rate", "vert_sep_rate",
]
PARTS = ("most_likely", "min", "max")

_NUM = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
# Placeholders the files use for a missing part or a missing value.
_MISSING = {"", "na", "nan", "none"}


def parse_tuple(value: str | None) -> tuple[tuple[float | None, ...], bool]:
    """Split one tuple string into (most_likely, min, max).

    Returns the three numbers (None where a part is empty, NA, nan or None)
    and whether the value failed to parse. A missing or empty value, or the
    bare word None, is no value, not a failure. Anything that is not three
    comma-separated parts inside parentheses, each a number or a missing
    placeholder, is a failure and gives three Nones: the original string is
    kept beside the parts, so nothing is lost.
    """
    if value is None or value.strip().lower() in _MISSING:
        return (None, None, None), False
    m = re.fullmatch(r"\((.*)\)", value.strip())
    parts = [p.strip() for p in m.group(1).split(",")] if m else []
    if len(parts) != 3 or not all(_NUM.fullmatch(p) or p.lower() in _MISSING for p in parts):
        return (None, None, None), True
    return tuple(float(p) if _NUM.fullmatch(p) else None for p in parts), False


# Slip-type colours: GEM's own palette, misc/fault_colors.cpt in the upstream
# repository. A type it does not list takes the colour of its first term
# (the cpt colours every combined type that way, e.g. Dextral-Reverse is
# Dextral blue and Reverse-Dextral is Reverse black).
CPT = {
    "Anticline": "#959595", "Dextral": "#0000ff", "Normal": "#e31a1c",
    "Reverse": "#000000", "Sinistral": "#b936ff", "Spreading_Ridge": "#e31a1c",
    "Strike-Slip": "#d9d900", "Subduction_Thrust": "#000000", "Syncline": "#959595",
    "Thrust": "#000000",
}
CPT_FULL = {
    **CPT, "Dextral-Normal": "#0000ff", "Dextral-Reverse": "#0000ff",
    "Dextral_Transform": "#0000ff", "Normal-Dextral": "#e31a1c",
    "Normal-Sinistral": "#e31a1c", "Reverse-Dextral": "#000000",
    "Reverse-Sinistral": "#000000", "Sinistral-Normal": "#b936ff",
    "Sinistral-Reverse": "#b936ff", "Sinistral_Transform": "#b936ff",
}
NO_TYPE = "#a6a6a6"


def slip_colour(slip_type: str) -> str | None:
    """GEM's colour for a slip type, or None when neither the type nor its
    first term is in the cpt (a new kind of type, held back for review)."""
    if slip_type in CPT_FULL:
        return CPT_FULL[slip_type]
    for name in sorted(CPT, key=len, reverse=True):
        if slip_type.startswith(name + "-") or slip_type.startswith(name + " "):
            return CPT[name]
    if slip_type.endswith(" Thrust"):  # "Blind Thrust"
        return CPT["Thrust"]
    return None
