"""The illustrated build guide: every part is handed out exactly once, the pictures show the model, and the output is reproducible."""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from canopy import bom, guide, guide_model
from canopy import render3d as r3

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def kit(p, g, materials_list):
    return guide.Kit(p, g, materials_list)


@pytest.fixture(scope="module")
def steps(kit):
    return guide.steps(kit)


def test_part_codes_are_unique_and_cover_the_cut_list(kit, materials_list):
    codes = [x.code for x in kit.lumber] + [h.code for h in kit.hardware]
    assert len(codes) == len(set(codes))
    assert not any(c in "IO" for c in codes)  # they read as 1 and 0
    # every cut piece of the bill of materials belongs to exactly one lettered part
    ids = [i for lc in kit.lumber for i in lc.ids]
    assert len(ids) == len(set(ids))
    assert sum(lc.qty for lc in kit.lumber) == sum(int(c["qty_per_module"]) for c in materials_list.cut_list)
    for lc in kit.lumber:
        assert lc.qty == len(lc.ids) or lc.qty % len(lc.ids) == 0 or len(lc.ids) % lc.qty == 0


def test_every_fastener_is_handed_out_exactly_once(kit, steps):
    """Adding the parts boxes of all the steps gives the counts of the bill of materials (before spares), no more and no less."""
    used = Counter()
    for st in steps:
        for qty, key in st.parts:
            if isinstance(key, str):
                used[key] += qty
    for h in kit.hardware:
        assert used[h.key] == h.qty, (h.key, h.name, used[h.key], h.qty)
    assert set(used) == {h.key for h in kit.hardware}


def test_every_timber_is_cut_once_and_fitted_once(kit, steps):
    cut, fitted = Counter(), Counter()
    for st in steps:
        for qty, key in st.makes:
            cut[key.code] += qty
        for qty, key in st.parts:
            if not isinstance(key, str):
                fitted[key.code] += qty
    for lc in kit.lumber:
        assert fitted[lc.code] == lc.qty, (lc.code, lc.name, "fitted", fitted[lc.code], lc.qty)
        if cut[lc.code] == 0:  # cut to the measured gap in the step that fits it: that step must say so
            st = next(s for s in steps if any(k is lc for _, k in s.parts))
            assert "cut" in " ".join(st.do).lower(), (lc.code, lc.name, st.title)
        else:
            assert cut[lc.code] == lc.qty, (lc.code, lc.name, "cut", cut[lc.code], lc.qty)


def test_hardware_counts_agree_with_the_bill_of_materials(kit, p, g):
    q = bom.quantities(p, g)
    assert kit.hw["nut"].qty == q.nuts == sum(v.qty for v in q.bolts_by_use.values())
    assert kit.hw["washer"].qty == q.round_washers
    assert kit.hw["plate"].qty == q.plate_washers
    assert kit.hw["sds"].qty == q.sds_rafter + q.sds_ply
    assert kit.hw["panel"].qty == q.panels == len(g.panels)
    for length, n in q.bolts_by_length.items():
        assert kit.hw[f"bolt_{length:g}"].qty == n


def test_every_model_part_appears_at_a_step(kit, steps):
    stages = {st.stage for st in steps} | set(guide.STAGES)
    for part in kit.parts.values():
        if part.group in ("ground", "temp"):
            continue
        assert guide.stage_of(part) in stages, (part.id, part.group)
    # and the model has as many of each thing as the counts say
    n = Counter(part.group.split(":")[0] if part.group.startswith("bolt:") else part.group for part in kit.parts.values())
    assert n["bolt"] == kit.hw["nut"].qty
    assert n["screw:rafter"] + n["screw:ply"] == kit.hw["sds"].qty
    assert n["tie"] == kit.hw["tie"].qty
    assert n["strap"] == kit.hw["strap"].qty
    assert n["lfoot"] == kit.hw["lfoot"].qty
    assert n["panel"] == kit.hw["panel"].qty
    assert n["base"] == kit.hw["base"].qty


def test_step_numbers_and_stage_order(steps):
    assert [st.number for st in steps] == list(range(1, len(steps) + 1))
    order = [guide.STAGES.index(st.stage) for st in steps if st.stage in guide.STAGES]
    assert order == sorted(order)  # nothing is fitted before the thing it is fixed to
    for st in steps:
        assert st.do and st.title and st.image == f"guide/step_{st.number:02d}.png"


def test_drawn_bolts_span_their_pieces(g):
    """The head and the nut of every drawn bolt sit on the outside faces of the pieces the bolt schedule lists."""
    for b in g.bolts:
        head, d = guide_model.bolt_ends(b, g)
        assert abs(np.linalg.norm(d) - 1) < 1e-9
        mid = head + d * b.grip / 2
        assert abs(sum(b.plies) - b.grip) < 1e-6
        # the bolt's own position lies on its axis, inside the grip
        along = (np.array(b.pos) - head).dot(d)
        assert -1e-6 <= along <= b.grip + 1e-6
        assert np.linalg.norm(np.array(b.pos) - head - d * along) < 1e-6
        assert np.all(np.isfinite(mid))


def test_renderer_box_and_clip():
    cube = r3.box((0, 0, 0), (1, 0, 0), (0, 0, 1), (2, 2, 2))
    assert len(cube) == 6 and all(len(f) == 4 for f in cube)
    half = r3.clip(cube, (0, 0, 0), (0, 0, 1))  # keep the part below z = 0
    pts = np.vstack(half)
    assert pts[:, 2].max() <= 1e-9 and pts[:, 2].min() == -1
    assert len(half) == 6  # five cut-down faces and the new cut face
    whole = r3.clip(cube, (0, 0, 5), (0, 0, 1))  # a plane that misses the solid leaves it alone
    assert len(whole) == 6 and np.allclose(np.vstack(whole), np.vstack(cube))
    # a picture of it: the cube covers the middle of the frame and not the corners
    cam = r3.Camera(215, 24)
    win = r3.window(cam, pts, 0.2)
    img = r3.render([r3.Solid("a", half, "new")], cam, win, 200, 150)
    assert img.rgb.shape == (150, 200, 3)
    assert img.rgb[0, 0].min() >= 250
    u, v = img.px((0, 0, -0.5))
    assert img.rgb[round(v), round(u)].min() < 250


def test_layout_check_catches_lettering_that_runs_off_or_covers_the_parts_box(tmp_path):
    """A figure cut off at the edge reads as a different figure (build-guide review G-1, G-2, G-9)."""
    from canopy.guide_pic import Pic

    ok = Pic()
    ok.parts_box([("4x", "A", "South post")])
    ok.text((200, 500), "8'-6 1/2\"", 13)
    ok.save(tmp_path / "ok.png")
    assert ok.faults == []
    off = Pic()
    off.text((20, 500), "18-11/16 in down", 13, ha="right")
    off.save(tmp_path / "off.png")
    assert any("runs off" in f for f in off.faults)
    over = Pic()
    over.parts_box([("4x", "A", "South post")])
    over.text((1300, 60), "a note laid over the parts box", 12, box=True)
    over.save(tmp_path / "over.png")
    assert any("parts box" in f for f in over.faults)


def test_markdown_and_json_agree_with_the_steps(kit, steps):
    md = guide.markdown(kit)
    assert md.startswith("<!-- Generated by")
    for st in steps:
        assert f"({st.image})" in md
        assert f"## Step {st.number}:" in md or f"Step {st.number}" in md
    for name in guide.EXTRA_PICTURES:
        assert f"(guide/{name}.png)" in md
    data = json.loads(guide.steps_json(kit))
    assert len(data["steps"]) == len(steps)
    assert {h["code"]: h["qty"] for h in data["hardware"]} == {h.code: h.qty for h in kit.hardware}
    total = Counter()
    for s in data["steps"]:
        for it in s["parts"]:
            total[it["code"]] += it["qty"]
    for e in data["hardware"] + data["lumber"]:
        assert total[e["code"]] == e["qty"]
    assert "not a stamped" in md.lower() or "licensed engineer" in md.lower()


def test_pictures_do_not_depend_on_the_hash_seed(tmp_path):
    """Regeneration must be reproducible: the same picture written by two interpreters is byte-identical."""
    code = ("import sys; from pathlib import Path; from canopy import params, geometry, electrical, bom, guide; "
            "p = params.load(); g = geometry.build(p); b = bom.build(p, g, electrical.run(p, g)); "
            "guide.render(guide.Kit(p, g, b), Path(sys.argv[1]), {'step_12', 'parts_lumber'})")
    digests = set()
    for seed in ("1", "2"):
        out = tmp_path / seed
        out.mkdir()
        subprocess.run([sys.executable, "-c", code, str(out)], check=True, cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": seed})
        digests.add(tuple(hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ("step_12.png", "parts_lumber.png")))
    assert len(digests) == 1


@pytest.mark.slow
def test_every_picture_renders(kit, steps, tmp_path):
    names = guide.render(kit, tmp_path)
    assert len(names) == len(steps) + len(guide.EXTRA_PICTURES)
    for n in names:
        assert (tmp_path / n).stat().st_size > 20_000
