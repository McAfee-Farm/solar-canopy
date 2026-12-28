"""Solar yield sanity, drawings and the CAD model."""

import json

import ezdxf
import pytest

from canopy import cad, drawings, solar
from canopy.params import MM_PER_IN, ROOT


def test_annual_yield_is_plausible_and_agrees_with_pvwatts(p):
    r = solar.simulate(p, shading=False)
    assert 1300 < r.specific_yield < 1600  # kWh per kW, bifacial, southwest Ohio
    pv = json.loads((ROOT / "references/weather/pvwatts_v8_crosscheck_tilt25.json").read_text())
    same = solar.simulate(p, tilt=float(pv["inputs"]["tilt"]), shading=False)  # the saved response is for one tilt
    assert same.annual_kwh == pytest.approx(sum(pv["ac_monthly_kwh"]), rel=0.05)
    assert r.monthly_kwh[5] > 1.8 * r.monthly_kwh[11]  # June well above December
    assert r.peak_ac_kw <= p.inverter.count * p.inverter.ac_max_w / 1000


def test_tree_shading_only_reduces_output(p):
    assert solar.simulate(p).annual_kwh <= solar.simulate(p, shading=False).annual_kwh


def test_drawings_are_valid_dxf(p, g, elec, tmp_path):
    names = drawings.make_all(p, g, tmp_path, elec)
    assert len(names) == 10
    for n in names:
        doc = ezdxf.readfile(tmp_path / f"{n}.dxf")
        assert not doc.audit().errors
        assert len(doc.modelspace()) > 20
        assert (tmp_path / f"{n}.png").stat().st_size > 5000
        assert (tmp_path / f"{n}.svg").stat().st_size > 5000


def test_dxf_output_does_not_depend_on_the_hash_seed(tmp_path):
    """Regeneration must be reproducible: the same sheet written by two interpreters is byte-identical."""
    import hashlib
    import os
    import subprocess
    import sys

    code = ("import sys; from pathlib import Path; from canopy.drawings import Sheet; s = Sheet('T-1  test', 'T1'); "
            "s.poly([(0, 0), (10, 0), (10, 5), (0, 5)]); s.circle((2, 2), 0.5); s.line((0, 0), (10, 5)); "
            "s.dim((0, 0), (10, 0), -3, '10\"'); s.text((5, 2), 'note'); s.save(Path(sys.argv[1]))")
    digests = set()
    for seed in ("1", "2", "3"):
        out = tmp_path / seed
        out.mkdir()
        subprocess.run([sys.executable, "-c", code, str(out)], check=True, cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": seed})
        digests.add(hashlib.sha256((out / "T1.dxf").read_bytes()).hexdigest())
    assert len(digests) == 1


@pytest.mark.slow
def test_step_model_round_trips(p, g, tmp_path):
    from build123d import import_step

    info = cad.build_step(p, g, tmp_path)
    shape = import_step(tmp_path / "canopy_module.step")
    bb = shape.bounding_box()
    assert bb.size.X == pytest.approx(g.rail_len * MM_PER_IN, rel=0.01)
    assert bb.max.Z == pytest.approx(g.z_high_edge * MM_PER_IN, rel=0.01)
    assert bb.min.Z == pytest.approx(-p.foundation.pier_depth_in * MM_PER_IN, rel=0.01)
    assert len(shape.solids()) == info["parts"] == len(cad.boxes(p, g))
