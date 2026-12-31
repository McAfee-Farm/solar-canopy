"""The build guide of the plan (canopy/steel_guide.py): its counts are those of the lists, its places are free, its files are current."""

import csv
import itertools
import json
import math

import pytest

from canopy import steel, steel_guide
from canopy.params import P


@pytest.fixture(scope="module")
def kit():
    p, c = steel.inputs()
    g = steel.geometry(p, c)
    top = max(float(r["moment"]) for r in csv.DictReader((steel.OUT / "cases.csv").open()) if r["case"] == "design")
    c = P({**c, "info_moment": top})
    return steel_guide.Kit(p, c, g, steel.quantities(p, c, g))


@pytest.fixture(scope="module")
def sts(kit):
    return steel_guide.steps(kit)


def test_the_steps_use_every_part_once(kit, sts):
    used: dict[str, int] = {}
    for s in sts:
        for code, n, _ in s.parts:
            used[code] = used.get(code, 0) + n
    assert used == {code: v[0] for code, v in kit.cnt.items()}


def test_counts_are_those_of_the_model(kit):
    n = lambda role, word="": sum(q.role == role and word in q.name for q in kit.pt)
    c = kit.cnt
    assert c["A"][0] + c["B"][0] == n("post") and c["C"][0] == n("beam") and c["D"][0] == n("cross")
    assert 2 * (c["E"][0] + c["F"][0]) == n("angle")  # two legs each
    assert c["1"][0] == n("bolt", "saddle") and c["2"][0] == n("bolt", "crossing") and c["3"][0] == n("bolt", "angle")
    assert c["9"][0] == n("foot") and c["15"][0] == n("panel")


def test_the_materials_list_covers_both_canopies(kit):
    items = {r["item"]: float(r["quantity"]) for r in csv.DictReader((steel.OUT / "bom.csv").open())}
    has = lambda word: sum(v for k, v in items.items() if word in k)
    for code, word in {"A": "South post", "B": "North post", "C": "2x12", "D": "4x8", "1": "x 7-1/2 in", "2": "Bolt 5/8 x 7 in", "3": "Bolt 5/8 x 5 in", "4": "Structural screw", "5": "Bar #5", "8": "Form ring",
                       "9": "L-foot", "11": "Rail XR100", "12": "splice", "16": "Mid clamp", "17": "End clamp"}.items():
        need = 2 * kit.cnt[code][0]
        assert need <= has(word) <= 1.12 * need + 1, code
    assert has("Angle for") == 2 * (kit.cnt["E"][0] + kit.cnt["F"][0])


def test_plank_screws_stay_clear(kit):
    """Of the bolts and of each other, and no head under a saddle plate or an angle."""
    c, g = kit.c, kit.g
    b, cl, sd = c.build, c.clip, c.saddle
    d = [(u, w, "w") for u in b.screws_west_in for w in b.screw_rows_in] + [(u, w, "e") for u in b.screws_east_in for w in b.screw_rows_in]
    bolts = [(u - g.cross_w / 2 - cl.gauge_in, w) for u in g.cross_u for w in cl.beam_bolts_below_top_in]
    bolts += [(u + a, g.beam_d - sd.bolt_above_seat_in) for u in g.post_u.values() for a in sd.bolts_along]
    for u, w, _ in d:
        assert min(math.hypot(u - x, w - y) for x, y in bolts) >= 2.0, (u, w)
        assert u >= 2.5 and g.length - u >= 2.5 and w >= 1.5 and g.beam_d - w >= 1.5
        assert all(abs(u - v) >= sd.seat_along_in / 2 + 0.4 for v in g.post_u.values()), u
        assert all(not (m - g.cross_w / 2 - cl.leg_in - 0.4 < u < m - g.cross_w / 2 + 0.4) for m in g.cross_u), u
    assert all(math.hypot(a[0] - e[0], a[1] - e[1]) >= 2.0 for a, e in itertools.combinations(d, 2))
    assert g.beam_w > 4.0  # a 4 in screw does not come out on the other side


def test_lag_screws_miss_the_bolts_and_the_joint(kit):
    c, g = kit.c, kit.g
    bolts = [x + s * (g.beam_w / 2 + c.clip.gauge_in) for x in g.post_x for s in (-1, 1)]
    assert min(abs(a - b) for a in g.foot_x for b in bolts) >= 2.0
    assert min(abs(a) for a in g.foot_x) >= 3.0


def test_rail_splices_lie_between_feet(kit):
    g = kit.g
    for s in (168.0, 336.0):
        x = s - g.rail_len / 2
        assert g.foot_x[0] < x < g.foot_x[-1] and min(abs(x - a) for a in g.foot_x) >= 6.0


def test_a_pair_without_crossbeams_stands_by_itself(kit):
    assert 0.05 < steel_guide.bare_pair(kit.p, kit.c, kit.g) / kit.c.info_moment < 0.35


def test_the_guide_on_file_is_current(kit, sts):
    data = json.loads((steel_guide.DIR / "steps.json").read_text())
    assert [s["title"] for s in data["steps"]] == [s.title for s in sts]
    assert [s["do"] for s in data["steps"]] == [s.text for s in sts]
    pictures = {f.name for f in steel_guide.DIR.glob("*.png")}
    assert pictures == {s["picture"] for s in data["steps"]} | {"parts.png"}
    text = (steel.OUT / "build.md").read_text()
    known = (steel.ROOT / "docs" / "open_questions.md").read_text()
    for s in data["steps"]:
        assert s["picture"] in text and s["check"] and s["to_confirm"]
        assert all(f"| {q} |" in known for q in s["to_confirm"])
