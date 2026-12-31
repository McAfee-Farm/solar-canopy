"""The parking study: clearances, fit, statics of the frame, and that the stored results belong to the inputs."""

import itertools
import json
import math

import numpy as np
import pytest

from canopy import parking, parking_checks, parking_doc, parking_report

IDS = [q.id for q in parking.inputs().concepts]
SEL = parking.inputs().selected.id


@pytest.fixture(scope="module")
def stored():
    return json.loads((parking_report.OUT / "results.json").read_text())


@pytest.fixture(scope="module")
def c():
    return parking.inputs()


def made(c, cid):
    con = parking.concept(cid)
    p = parking.parameters(c, con)
    return p, con, parking.build(p, c, con)


def test_stored_results_belong_to_the_inputs(stored):
    assert stored["inputs_sha256"] == parking_report.fingerprint(), "run python -m canopy.parking_report"


def test_documents_are_the_generated_ones(stored, c):
    _, _, g = made(c, SEL)
    v = parking_report._wrap(stored["concepts"][SEL])
    assert (parking_report.OUT / "comparison.md").read_text() == parking_doc.markdown(stored, c)
    assert (parking_report.OUT / "field_sheet.md").read_text() == parking_doc.field_sheet(stored, c, v, parking_report.stakes(c, g))


@pytest.mark.parametrize("cid", IDS)
def test_twenty_panels_and_timbers_that_do_not_overlap(c, cid):
    p, _, g = made(c, cid)
    assert len(g.panels) == 20
    assert not parking.clashes(g)
    assert all(q["ok"] for q in parking.placements(p, c, g))
    xs = [(x, x + w, u, u + up) for x, u, w, up in g.panels]
    for a, b in itertools.combinations(xs, 2):  # no panel lies over another
        assert a[1] <= b[0] + 1e-6 or b[1] <= a[0] + 1e-6 or a[3] <= b[2] + 1e-6 or b[3] <= a[2] + 1e-6


def test_the_tractor_box_misses_every_timber(c):
    """Not through the clear-width formula: every timber's corners against the parked box and its way in."""
    from canopy.parking_draw import corners

    _, _, g = made(c, SEL)
    room = parking.parking(c, g)
    tr = room.tractor
    assert room.tractor_stalls == 3
    for s in room.stalls:
        lo = np.array([s.x - tr.width / 2, s.tractor.y_nose, 0.0])
        hi = np.array([s.x + tr.width / 2, g.front_drip + 400, tr.height])
        for m in g.members:
            q = corners(m)
            assert np.any(q.min(axis=0) >= hi) or np.any(q.max(axis=0) <= lo), (s.bay, m.id)
        assert s.tractor.y_tail <= g.front_drip


def test_clear_width_by_hand(c):
    """Post spacing less one 8x8 and a plank on each side."""
    _, _, g = made(c, SEL)
    s = parking.parking(c, g).stalls[0]
    assert s.width_above == pytest.approx(g.post_x[1] - g.post_x[0] - 7.5 - 2 * 1.5, abs=0.01)
    assert s.width_ground == pytest.approx(g.post_x[1] - g.post_x[0] - c.common.pedestal_square_in, abs=0.01)


@pytest.fixture(scope="module")
def solved(c):
    p, con, g = made(c, SEL)
    return p, con, g, parking.solve(p, c, con, g, weak=0.1, j="sway")


def test_reactions_balance_the_loads_in_force_and_moment(solved):
    r = solved[3]
    m = r.model
    for combo in ("D+0.6W0OA", "0.6D+0.6WE+", "D+0.45W180CA+0.75S"):
        f, mo = np.zeros(3), np.zeros(3)
        cases = m.load_combos[combo].factors

        def put(pos, force, moment=(0, 0, 0), f=f, mo=mo):
            f += force
            mo += np.cross(pos, force) + np.array(moment)

        for n in m.nodes.values():
            pos = np.array([n.X, n.Y, n.Z], float)
            put(pos, [n.RxnFX.get(combo, 0), n.RxnFY.get(combo, 0), n.RxnFZ.get(combo, 0)], [n.RxnMX.get(combo, 0), n.RxnMY.get(combo, 0), n.RxnMZ.get(combo, 0)])
            for d, v, case in n.NodeLoads:
                k = cases.get(case, 0)
                vec = np.zeros(3)
                vec["XYZ".index(d[-1])] = v * k
                put(pos, vec if d[0] == "F" else np.zeros(3), vec if d[0] == "M" else np.zeros(3))
        for q in m.members.values():
            a, b = (np.array([n.X, n.Y, n.Z], float) for n in (q.i_node, q.j_node))
            ln = np.linalg.norm(b - a)
            for d, v, x, case in q.PtLoads:
                assert d in ("FX", "FY", "FZ")
                vec = np.zeros(3)
                vec["XYZ".index(d[-1])] = v * cases.get(case, 0)
                put(a + (b - a) * x / ln, vec)
            for d, w1, w2, x1, x2, case, *_ in q.DistLoads:
                assert d in ("FX", "FY", "FZ")
                k = cases.get(case, 0)
                for t, wt in ((-math.sqrt(1 / 3), 1), (math.sqrt(1 / 3), 1)):  # two Gauss points: exact for a linear load
                    x = (x1 + x2) / 2 + t * (x2 - x1) / 2
                    vec = np.zeros(3)
                    vec["XYZ".index(d[-1])] = (w1 + (w2 - w1) * (x - x1) / max(x2 - x1, 1e-9)) * k * (x2 - x1) / 2 * wt
                    put(a + (b - a) * x / ln, vec)
        assert np.abs(f).max() < 1.0, combo
        assert np.abs(mo).max() < 200.0, combo  # lb-in, on moments of the order of a million


def test_it_stands_on_hinges_free_to_twist(solved):
    """No base gives a moment of any kind in the hinged run, and the roof moves inches, not feet."""
    m = solved[3].model
    for n in m.nodes.values():
        for q in (n.RxnMX, n.RxnMY, n.RxnMZ):
            assert all(abs(v) < 1e-3 for v in q.values())
        if n.support_DX:
            assert not (n.support_RX or n.support_RY or n.support_RZ)
    assert max(abs(v) for n in m.nodes.values() for v in n.DX.values()) < 6.0


def test_the_selected_concept_has_no_row_above_one(stored):
    v = stored["concepts"][SEL]
    assert v["rows_over_1"] == 0 and v["max_ratio"] <= 1.0
    assert all(q["ratio"] is not None for q in v["rows"])


def test_every_concept_reports_its_failing_rows(stored):
    for v in stored["concepts"].values():
        assert v["rows_over_1"] == sum(q["ratio"] is None or q["ratio"] > 1.0 for q in v["rows"])


def test_one_run_again_gives_the_stored_rows(stored):
    rows, _ = parking_checks.run_one(SEL, "bases hold, bent rafters give")
    new = max(q["ratio"] for q in rows if "MPB88Z" in q["item"])
    assert new == pytest.approx(next(q["ratio"] for q in stored["concepts"][SEL]["rows"] if "MPB88Z" in q["item"]), rel=1e-3)


def test_the_study_says_it_is_on_hold():
    for name in ("comparison.md", "field_sheet.md"):
        assert parking_doc.NOTICE in (parking_report.OUT / name).read_text()


def test_costs_add_up_and_use_the_whole_panel_count(stored):
    for v in stored["concepts"].values():
        assert sum(v["cost"]["groups"].values()) == pytest.approx(v["cost"]["total_usd"], abs=3)
        q = v["cost"]["quantities"]
        assert q["mid"] * 2 + q["end"] == 80  # four clamp points a panel, a mid clamp holds two


def test_the_simplest_canopy_reproduces():
    import csv

    from canopy import simplest

    stored = list(csv.DictReader((simplest.OUT / "results.csv").open()))
    assert len(stored) == len(simplest.CASES)
    now = simplest.run(*simplest.CASES[1])
    for key in ("moment_lbft", "shear_lb", "uplift_lb", "download_lb"):
        assert abs(now[key] - float(stored[1][key])) <= 2
    assert all(float(q["post_bending_if_each_stood_alone"]) < 1 for q in stored)
