"""The comparison study: load placement, its inputs, and that the stored results are the ones the code gives."""

import csv
import json

import pytest

from canopy import design, frame, geometry, loads, params, study, study_doc


@pytest.fixture(scope="module")
def stored():
    return {r["id"]: r for r in json.loads((study.OUT / "variants.json").read_text())}


@pytest.fixture(scope="module")
def adopted_p():
    return params.load(**study.adopted_loads())


@pytest.fixture(scope="module")
def adopted_frame(adopted_p):
    return frame.analyze(adopted_p, geometry.build(adopted_p), base_spring=True)


def test_the_filed_design_uses_the_default_model_options(p):
    """[model] in params.toml states the filed loading; the study's options must be off in it."""
    assert dict(frame.model_options(p)) == frame.MODEL_DEFAULTS
    assert set(p.model) <= set(frame.MODEL_DEFAULTS)


def test_every_variant_sets_parameters_that_exist():
    vs = study.load_variants()
    assert len({v["id"] for v in vs}) == len(vs)
    base = params.load()
    for v in vs:
        for key in v["set"]:
            node = base
            *path, last = key.split(".")
            for part in path:
                node = node[part]
            assert last in node or (path == ["model"] and last in frame.MODEL_DEFAULTS), (v["id"], key)
        study.variant_params(v)


def test_rail_reactions_add_up_and_match_a_hand_case(g):
    w = frame.rail_reaction_widths(g)
    assert sum(w) == pytest.approx(g.array_w, rel=1e-9)
    assert w == pytest.approx(w[::-1], rel=1e-6)
    # three equal supports, no overhang: wL/8 x (3, 10, 3) for two spans of 100 in
    three = params.P(array_w=200.0, rafter_x=[-100.0, 0.0, 100.0])
    assert frame.rail_reaction_widths(three) == pytest.approx([37.5, 125.0, 37.5])


def test_north_south_equilibrium_with_wind_on_the_framing(adopted_p, adopted_frame):
    """The bases return the roof's horizontal force plus 0.6 of the wind on posts, beams and knee braces."""
    g = geometry.build(adopted_p)
    roof = {r.name: r for r in loads.summary(adopted_p, g).resultants}
    drag = adopted_frame.meta.ns_drag_lb
    qd = adopted_frame.meta.wind.qh_psf * adopted_frame.meta.wind.g * adopted_p.design_criteria.ew_cf_member / 144
    posts = qd * g.post_w * 4 * (g.z_post_s_top + g.z_post_n_top - 2 * g.z_post_bot)
    assert drag > 1.5 * posts  # the beams and braces come on top of the posts
    for name, way in (("W180CA", 1), ("W0CA", -1)):
        got = sum(v[2] for v in adopted_frame.reactions[f"D+0.6{name}"].values())
        assert got == pytest.approx(way * (abs(roof[name].horizontal_lb) + 0.6 * drag), rel=0.01), name


def test_a_diagonal_on_the_pier_loads_the_pier_and_not_the_post_base():
    """Review round 11, F11-1 and F11-3: the base keeps the post's own reaction, the pier gets everything, and the pier
    totals are the same whether the foot stands in line with the posts or lapped on one face. Since round 13 both have
    their own anchor beside the base."""
    vs = {v["id"]: study.variant_params(v) for v in study.load_variants()}
    runs = {k: frame.analyze(vs[k], geometry.build(vs[k])) for k in ("a_stalls_pier_anchor", "a_stalls_pier_anchor_lapped")}
    on, lap = runs["a_stalls_pier_anchor"], runs["a_stalls_pier_anchor_lapped"]
    cb = "0.6D+0.6W0CA"
    for r in (on, lap):
        assert max(abs(r.pier_reactions[cb][b][2] - r.base_reactions[cb][b][2]) for b in r.meta.bases) > 500  # the diagonal's push is not in the base
        assert sum(len(v) for v in r.anchor_reactions.values()) == len(r.combos) * 6
        for k in range(3):  # base and anchors together are what the pier gets
            parts = sum(v[k] for v in r.base_reactions[cb].values()) + sum(v[k] for v in r.anchor_reactions[cb].values())
            assert parts == pytest.approx(sum(v[k] for v in r.pier_reactions[cb].values()), abs=1.0), k
    for k in range(3):
        a, b = (sum(v[k] for v in r.pier_reactions[cb].values()) for r in (on, lap))
        assert a == pytest.approx(b, abs=max(15.0, 0.005 * abs(a))), k


def test_rows_about_parts_a_variant_leaves_out_do_not_count(stored):
    for vid, r in stored.items():
        if "rows" not in r:
            continue
        live = [x for x in r["rows"] if x["applies"]]
        assert r["rows_over_1"] == sum(1 for x in live if x["ratio"] is None or x["ratio"] > 1.0), vid
        off = [x for x in r["rows"] if not x["applies"]]
        # the two embedment rows of design.py give way to one from shear and moment acting together, in every variant with filed joints
        replaced = [x for x in off if x["note"].startswith("not counted: replaced by")]
        assert all(x["item"] == "Concrete pier" and x["check"].startswith("embedment") for x in replaced), vid
        assert len(replaced) == (0 if vid.startswith("d_") else 2), vid
        assert sum(x["check"].startswith("embedment, shear and moment acting together") for x in live) == (0 if vid.startswith("d_") else 1), vid
        assert (len(off) > len(replaced)) == vid.startswith(("a_", "b_")), vid


def test_the_way_the_roof_load_is_spread_does_not_change_its_total(p, g, adopted_frame):
    """Loads at the rails or along the rafters: same vertical reaction in every roof wind case."""
    filed = frame.analyze(p, g, base_spring=True)
    for cb in ("D+S", "D+0.6W180CA", "0.6D+0.6W0CA"):
        a, b = (sum(v[1] for v in r.reactions[cb].values()) for r in (filed, adopted_frame))
        assert a == pytest.approx(b, rel=2e-3, abs=5.0), cb


def test_stored_results_belong_to_the_present_inputs(stored, result):
    """If this fails the inputs or the code changed: run `python -m canopy.study`."""
    assert json.loads((study.OUT / "inputs.json").read_text())["sha256_of_input_values"] == study.fingerprint()
    assert set(stored) == {v["id"] for v in study.load_variants()}
    assert stored["filed"]["rows_over_1"] == 0
    assert stored["filed"]["max_ratio"] == pytest.approx(result.max_ratio, abs=1e-3)
    row = next(r for r in result.rows if "moment interaction, spring-base model" in r.check)
    assert stored["filed"]["base_tight"]["ratio"] == pytest.approx(row.ratio, abs=1e-3)


def test_the_hold_rests_on_a_run_that_can_be_repeated(stored, adopted_p):
    """The adopted-loading run behind the construction hold: recomputed here, equal to the study and to the table the report wrote."""
    rows = design.run(adopted_p).rows
    over = sorted(min(float(r.ratio), 99.0) for r in rows if r.ratio > 1.0)  # 99: no finite ratio (stored as null)
    kept = [99.0 if r["ratio"] is None else r["ratio"] for r in stored["filed_adopted"]["rows"] if r["applies"]]
    assert over == pytest.approx(sorted(x for x in kept if x > 1.0), abs=2e-3)
    with (params.ROOT / "docs/calcs/checks_adopted_loading.csv").open() as fh:
        table = [min(float(r["ratio"]), 99.0) for r in csv.DictReader(fh)]
    assert sorted(x for x in table if x > 1.0) == pytest.approx(over, abs=2e-3)
    proposal = (params.ROOT / "docs/proposal.md").read_text()
    assert bool(over) == ("CONSTRUCTION HOLD" in proposal)
    for name in ("bom/HOLD.txt", "docs/guide/steps.json", "docs/calcs/electrical.md", "docs/build_guide.md", "docs/sourcing.md", "cad/drawings/S3_section.dxf"):
        assert (params.ROOT / name).is_file() == (bool(over) or name != "bom/HOLD.txt"), name
        if over:
            assert "CONSTRUCTION HOLD" in (params.ROOT / name).read_text(), name


def test_earlier_trials_are_reproduced(stored):
    """Figures reported in review rounds 8 to 10, from trials that were not kept as code."""
    for vid, base in (("filed", 0.894), ("r8_shelter_050", 1.032), ("r8_post_drag", 1.028), ("r8_clear_96", 0.952), ("r10_wide", 0.986),
                      ("r10_wide_field_drag_050", 1.164), ("r10_wide_roof_cross", 1.087), ("r9_stalls_100", 0.736), ("r9_stalls_025", 0.742),
                      ("r9_stalls_010", 0.800), ("r9_stalls_005", 0.928)):
        assert stored[vid]["base_tight"]["ratio"] == pytest.approx(base, abs=0.0016), vid


def test_the_document_is_the_one_the_stored_results_give(stored):
    results = json.loads((study.OUT / "variants.json").read_text())
    assert (study.OUT / "comparison.md").read_text() == study_doc.markdown(results)
