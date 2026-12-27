"""Checks that the dev container's tools work, against known answers."""

import subprocess

import pytest


def openscad(*args):
    cmd = ["openscad", *map(str, args)]
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    return r


def test_openscad_with_bosl2(tmp_path):
    import trimesh

    scad, stl, png = (tmp_path / f"post.{ext}" for ext in ("scad", "stl", "png"))
    scad.write_text(
        "include <BOSL2/std.scad>\nrect_tube(size=100, wall=5, h=1000, anchor=BOTTOM);\n"
    )
    openscad("--backend=manifold", "-o", stl, scad)
    mesh = trimesh.load_mesh(stl)
    assert mesh.is_watertight
    assert mesh.volume == pytest.approx((100**2 - 90**2) * 1000, rel=1e-4)

    openscad("--render", "-o", png, scad)
    assert png.stat().st_size > 0


def test_build123d_step_roundtrip(tmp_path):
    from build123d import Box, export_step, import_step

    path = tmp_path / "tube.step"
    export_step(Box(100, 100, 1000) - Box(90, 90, 1000), path)
    assert import_step(path).volume == pytest.approx(1.9e6)


def test_pynite_simply_supported_beam():
    from Pynite import FEModel3D

    length, e, i, w = 6.0, 200e9, 8e-6, 2000.0  # m, Pa, m^4, N/m
    m = FEModel3D()
    m.add_node("A", 0, 0, 0)
    m.add_node("B", length, 0, 0)
    m.add_material("Steel", e, 77e9, 0.3, 7850)
    m.add_section("S", 2e-3, i, i, 1e-6)
    m.add_member("M", "A", "B", "Steel", "S")
    m.def_support("A", True, True, True, True, False, False)
    m.def_support("B", False, True, True, False, False, False)
    m.add_member_dist_load("M", "Fy", -w, -w)
    m.analyze()

    beam = m.members["M"]
    assert abs(beam.min_deflection("dy")) == pytest.approx(
        5 * w * length**4 / (384 * e * i), rel=1e-3
    )
    peak = max(abs(beam.max_moment("Mz")), abs(beam.min_moment("Mz")))
    assert peak == pytest.approx(w * length**2 / 8, rel=1e-3)


def test_sectionproperties_rectangle():
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import rectangular_section

    geometry = rectangular_section(d=200, b=100)
    geometry.create_mesh(mesh_sizes=[100])
    section = Section(geometry)
    section.calculate_geometric_properties()
    assert section.get_ic()[0] == pytest.approx(100 * 200**3 / 12)


def test_pvlib_equinox_sun_position():
    import pandas as pd
    import pvlib

    times = pd.date_range("2026-03-20", periods=24 * 12, freq="5min", tz="UTC")
    sun = pvlib.solarposition.get_solarposition(times, latitude=40, longitude=0)
    assert sun["elevation"].max() == pytest.approx(50, abs=0.5)
