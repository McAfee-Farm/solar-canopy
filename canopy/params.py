"""Load design/params.toml into nested attribute-style dictionaries."""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARAMS_FILE = ROOT / "design" / "params.toml"

MM_PER_IN = 25.4


class P(dict):
    """dict with attribute access: p.layout.tilt_deg."""

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError as exc:
            raise AttributeError(key) from exc

    def __setattr__(self, key, value):
        self[key] = value

    def __deepcopy__(self, memo):
        return P({k: copy.deepcopy(v, memo) for k, v in self.items()})


def _wrap(obj):
    if isinstance(obj, dict):
        return P({k: _wrap(v) for k, v in obj.items()})
    return obj


def load(path: Path | str = PARAMS_FILE, **overrides) -> P:
    """Read the parameter file. Overrides use dotted keys: load(**{"layout.tilt_deg": 30})."""
    with open(path, "rb") as f:
        p = _wrap(tomllib.load(f))
    for dotted, value in overrides.items():
        node = p
        *parents, leaf = dotted.split(".")
        for key in parents:
            node = node[key]
        if leaf not in node:
            raise KeyError(dotted)
        node[leaf] = value
    _validate(p)
    return p


def _validate(p: P) -> None:
    assert p.layout.orientation == "portrait", "only the portrait layout is modelled"
    assert 0 < p.layout.tilt_deg < 45
    assert p.electrical.strings * p.electrical.panels_per_string == (
        p.layout.modules * p.layout.rows * p.layout.cols
    ), "strings x panels per string must equal the number of panels mounted"
    lo, hi = (s / 2 for s in p.panel.mount_hole_spacing_mm)
    rail = p.panel.length_mm / 2 - p.layout.rail_from_panel_end_in * MM_PER_IN
    assert lo <= rail <= hi, "rails must sit inside the panel clamp zone"
