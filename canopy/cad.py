"""3D model: STEP (build123d, millimetres) and an OpenSCAD scene for renders.

Both are generated from the same member list in geometry.py.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

from . import geometry
from .params import MM_PER_IN, P

CAD_VERSION = 2  # bump when build_step changes how solids are cut

COLORS = {
    "post": (0.62, 0.47, 0.30), "beam": (0.72, 0.56, 0.36), "rafter": (0.80, 0.65, 0.44), "brace": (0.55, 0.40, 0.24),
    "blocking": (0.80, 0.65, 0.44), "block": (0.66, 0.50, 0.30), "pier": (0.70, 0.70, 0.68), "panel": (0.08, 0.12, 0.28), "rail": (0.75, 0.77, 0.80),
}


def _unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def boxes(p: P, g: P) -> list[P]:
    """Every solid of one module as an oriented box or cylinder (inches, module-local)."""
    th = g.theta
    n_roof = (0.0, -math.sin(th), math.cos(th))
    slope = (0.0, math.cos(th), math.sin(th))
    out = []
    for m in g.members:
        kind = "block" if m.role in ("seat_block", "foot_block") else m.role.split("_")[0]
        mid = tuple((a + b) / 2 for a, b in zip(m.p0, m.p1))
        out.append(P(id=m.id, kind=kind, role=m.role, center=mid, x_dir=_unit(tuple(b - a for a, b in zip(m.p0, m.p1))),
                     z_dir=m.depth_dir, size=(m.length_in, m.b_in, m.d_in)))
    for i, r in enumerate(g.rails):
        mid = tuple((a + b) / 2 for a, b in zip(r.p0, r.p1))
        out.append(P(id=f"RAIL{i + 1}", kind="rail", role="rail", center=mid, x_dir=(1, 0, 0), z_dir=n_roof, size=(g.rail_len, 1.6, p.rail.height_in)))
    for pn in g.panels:
        out.append(P(id=f"PV{pn.row + 1}-{pn.col + 1:02d}", kind="panel", role="panel", center=pn.center, x_dir=(1, 0, 0), z_dir=n_roof,
                     size=(g.panel_w, g.panel_l, g.panel_t)))
    for pr in g.piers:
        h = pr.z_top - pr.z_bot
        out.append(P(id=pr.id, kind="pier", role="pier", center=(pr.x, pr.y, (pr.z_top + pr.z_bot) / 2), x_dir=(1, 0, 0), z_dir=(0, 0, 1),
                     size=(pr.dia, pr.dia, h), cylinder=True))
    _ = slope
    return out


def _fix_step_timestamp(path: Path) -> None:
    """Replace the export time in the STEP header so identical models give identical files."""
    text = path.read_text()
    head, sep, rest = text.partition("ENDSEC;")
    head = re.sub(r"'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'", "'2000-01-01T00:00:00'", head)
    path.write_text(head + sep + rest)


def build_step(p: P, g: P, out_dir: Path) -> dict:
    """Write cad/canopy_module.step and cad/canopy_site.step. Returns a summary used by the tests."""
    from build123d import Box, Color, Compound, Cylinder, Location, Plane, export_step

    k = MM_PER_IN
    th = g.theta
    n_roof = (0.0, -math.sin(th), math.cos(th))

    def solid(b):
        plane = Plane(origin=tuple(c * k for c in b.center), x_dir=b.x_dir, z_dir=b.z_dir)
        if b.get("cylinder"):
            return plane * Cylinder(b.size[0] / 2 * k, b.size[2] * k)
        return plane * Box(b.size[0] * k, b.size[1] * k, b.size[2] * k)

    bx = boxes(p, g)
    # cutters: beam envelopes (rafter birdsmouths), roof plane (post tops, brace tops), bent rafters (brace daps)
    span = (g.beam_breaks[-1] - g.beam_breaks[0]) + 4
    env = {}
    for ln, yb, zt in (("S", g.y_beam_s, g.z_beam_s_top), ("N", g.y_beam_n, g.z_beam_n_top)):
        env[ln] = Plane(origin=(0, yb * k, (zt - g.beam_d / 2) * k), x_dir=(1, 0, 0), z_dir=(0, 0, 1)) * Box(span * k, g.beam_w * k, g.beam_d * k)
    big = 400.0
    top_pt = g.pt(0, p.frame.rafter_length_in / 2, g.rafter_d / 2)
    above = Plane(origin=tuple((c + n * big / 2) * k for c, n in zip(top_pt, n_roof)), x_dir=(1, 0, 0), z_dir=n_roof) * Box(2 * big * k, 2 * big * k, big * k)
    bent = [solid(b) for b in bx if b.role == "rafter_bent"]
    bent_x = [b.center[0] for b in bx if b.role == "rafter_bent"]

    parts, volumes = [], {}
    for b in bx:
        s = solid(b)
        if b.kind == "post":
            s = s - above
        elif b.kind == "rafter":
            s = s - env["S"] - env["N"]
        elif b.role == "brace_ns":
            j = min(range(len(bent_x)), key=lambda i: abs(bent_x[i] - b.center[0]))
            s = s - bent[j] - above
        s.label = b.id
        s.color = Color(*COLORS[b.kind])
        parts.append(s)
        volumes[b.id] = s.volume / k**3
    module = Compound(children=parts, label="canopy_module")
    out_dir.mkdir(parents=True, exist_ok=True)
    export_step(module, out_dir / "canopy_module.step")
    _fix_step_timestamp(out_dir / "canopy_module.step")
    mods = []
    for i, x0 in enumerate(g.module_x):
        mods.append(Compound(children=[s.moved(Location((x0 * k, 0, 0))) for s in parts], label=f"canopy_{i + 1}"))
    site = Compound(children=mods, label="mcafee_solar_canopy")
    export_step(site, out_dir / "canopy_site.step")
    _fix_step_timestamp(out_dir / "canopy_site.step")
    bb = module.bounding_box()
    return {"parts": len(parts), "ids": [b.id for b in bx], "kinds": [b.kind for b in bx], "volumes_in3": volumes,
                "bbox_in": ((bb.min.X / k, bb.min.Y / k, bb.min.Z / k), (bb.max.X / k, bb.max.Y / k, bb.max.Z / k))}


def write_scad(p: P, g: P, path: Path) -> None:
    """OpenSCAD scene of the whole site (inches). Simple boxes: joints are not cut."""
    lines = ["// Generated by canopy.cad from design/params.toml. Units: inches. x east, y north, z up.", "$fn = 48;"]
    lines.append("module part(c, m, s) { color(c) multmatrix(m) cube(s, center = true); }")
    lines.append("module pier(c, t, d, h) { color(c) translate(t) cylinder(d = d, h = h, center = true); }")
    lines.append("module canopy() {")
    for b in boxes(p, g):
        col = list(COLORS[b.kind])
        if b.get("cylinder"):
            lines.append(f"  pier({col}, {[round(c, 3) for c in b.center]}, {b.size[0]}, {round(b.size[2], 3)}); // {b.id}")
            continue
        x, z = b.x_dir, b.z_dir
        y = _cross(z, x)
        mtx = [[round(x[i], 6), round(y[i], 6), round(z[i], 6), round(b.center[i], 3)] for i in range(3)] + [[0, 0, 0, 1]]
        lines.append(f"  part({col}, {mtx}, {[round(v, 3) for v in b.size]}); // {b.id}")
    lines.append("}")
    for x0 in g.module_x:
        lines.append(f"translate([{x0:.3f}, 0, 0]) canopy();")
    half = g.site_length / 2 + 180
    lines.append(f"color([0.45, 0.62, 0.35]) translate([0, {g.plan_depth / 2:.1f}, -0.5]) cube([{2 * half:.0f}, 520, 1], center = true);")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def render(scad: Path, out_dir: Path, g: P) -> list[Path]:
    """Render PNG views with OpenSCAD (software GL)."""
    cy, cz = g.plan_depth / 2, g.mean_roof_height / 2 + 20
    views = {
        "render_southwest": (f"{-g.site_length * 0.75:.0f},{-g.site_length * 0.95:.0f},{g.site_length * 0.42:.0f},0,{cy:.0f},{cz:.0f}"),
        "render_northeast": (f"{g.site_length * 0.70:.0f},{g.site_length * 0.95:.0f},{g.site_length * 0.38:.0f},0,{cy:.0f},{cz:.0f}"),
        "render_under": (f"{g.module_x[0] - 330:.0f},{cy + 40:.0f},70,{g.module_x[0]:.0f},{cy:.0f},{cz + 20:.0f}"),
    }
    made = []
    for name, cam in views.items():
        png = out_dir / f"{name}.png"
        cmd = ["openscad", "-o", str(png), "--camera", cam, "--imgsize", "1600,1000", "--projection", "p", "--colorscheme", "Tomorrow", str(scad)]
        r = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if r.returncode == 0 and png.exists():
            made.append(png)
        else:
            print("openscad render failed:", r.stderr[-400:])
    return made


def model_hash(p: P, g: P) -> str:
    """Fingerprint of everything that determines the 3D model."""
    data = [(b.id, b.kind, [round(v, 5) for v in (*b.center, *b.x_dir, *b.z_dir, *b.size)]) for b in boxes(p, g)]
    extra = (p.frame.rafter_seat_in, g.birdsmouth_depth, list(g.module_x), CAD_VERSION)
    return hashlib.sha256(json.dumps([data, extra], sort_keys=True).encode()).hexdigest()[:16]


def run(p: P, out_dir: Path, renders: bool = True) -> dict:
    """Write the STEP files, the OpenSCAD source and the renders.

    The STEP writer does not order its entities the same way twice, so the files are rewritten only when
    the geometry has changed (cad/model_manifest.json records the fingerprint and the part list).
    """
    g = geometry.build(p)
    manifest = out_dir / "model_manifest.json"
    digest = model_hash(p, g)
    steps = [out_dir / "canopy_module.step", out_dir / "canopy_site.step"]
    info = json.loads(manifest.read_text()) if manifest.exists() else {}
    if info.get("model_hash") != digest or not all(s.exists() for s in steps):
        info = build_step(p, g, out_dir)
        info = {"model_hash": digest, "units": "STEP files in millimetres; this manifest in inches and cubic inches", **info}
        manifest.write_text(json.dumps(info, indent=1) + "\n")
    scad = out_dir / "canopy_site.scad"
    write_scad(p, g, scad)
    info["renders"] = [str(x) for x in render(scad, out_dir / "drawings", g)] if renders else []
    return info
