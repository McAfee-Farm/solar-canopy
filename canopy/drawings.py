"""Dimensioned 2D drawings: each sheet is written as DXF (ezdxf), PNG and SVG (matplotlib).

Geometry comes from the same oriented boxes as the 3D model, projected onto the
view plane; outlines are painted far-to-near so nearer members hide farther ones.
"""

from __future__ import annotations

import math
from pathlib import Path

import ezdxf
import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "canopy"  # reproducible SVG ids
ezdxf.options.write_fixed_meta_data_for_testing = True  # reproducible DXF headers
import itertools

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

from . import cad, foundation
from .params import P

FILL = {"post": "#c9a877", "beam": "#d9bc8c", "rafter": "#e8d2a8", "brace": "#b08a55", "blocking": "#e8d2a8", "block": "#b89a66", "pier": "#cfcfcf",
        "panel": "#27365e", "rail": "#b8bcc4", "steel": "#8fa3b8"}


def inch(v: float) -> str:
    """Inches as a shop fraction to the nearest 1/16 in: 6.81 -> 6-13/16."""
    whole, rem = divmod(round(v * 16), 16)
    den = 16
    while rem and rem % 2 == 0:
        rem, den = rem // 2, den // 2
    return f"{int(whole)}-{int(rem)}/{den}" if rem and whole else (f"{int(rem)}/{den}" if rem else f"{int(whole)}")


def ftin(inches: float) -> str:
    """Feet and inches to the nearest 1/8 in. The set-out table in docs/assembly.md governs."""
    total = round(inches * 8) / 8
    ft, rem = divmod(total, 12)
    whole, frac = divmod(rem, 1)
    fr = {0.0: "", 0.125: " 1/8", 0.25: " 1/4", 0.375: " 3/8", 0.5: " 1/2", 0.625: " 5/8", 0.75: " 3/4", 0.875: " 7/8"}[frac]
    return f"{int(ft)}'-{int(whole)}{fr}\""


def _hull(pts):
    pts = sorted({(round(x, 4), round(y, 4)) for x, y in pts})
    if len(pts) <= 2:
        return pts

    def half(points):
        h = []
        for q in points:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h

    lo, up = half(pts), half(pts[::-1])
    return lo[:-1] + up[:-1]


def _clip(pts, point, normal):
    """Keep the part of a convex polygon on the side of the line opposite to `normal` (Sutherland-Hodgman)."""
    def side(q):
        return (q[0] - point[0]) * normal[0] + (q[1] - point[1]) * normal[1]

    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        sa, sb = side(a), side(b)
        if sa <= 0:
            out.append(a)
        if (sa < 0 < sb) or (sb < 0 < sa):
            t = sa / (sa - sb)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def _corners(b):
    x, z = b.x_dir, b.z_dir
    y = cad._cross(z, x)
    lx, ly, lz = (s / 2 for s in b.size)
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                out.append(tuple(b.center[i] + sx * lx * x[i] + sy * ly * y[i] + sz * lz * z[i] for i in range(3)))
    return out


def _finish(fig, out_dir: Path, sheet) -> None:
    """Lay out, stamp and write one sheet as PNG and SVG."""
    fig.tight_layout(rect=(0, 0, 1, 0.96) if sheet.stamp else None)
    if sheet.stamp:  # in its own strip above the title, so that it covers nothing
        fig.text(0.01, 0.99, sheet.stamp, fontsize=11, fontweight="bold", color="#b3261e", ha="left", va="top")
    fig.savefig(out_dir / f"{sheet.name}.png", dpi=130)
    svg = out_dir / f"{sheet.name}.svg"
    fig.savefig(svg, metadata={"Date": None})
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().split("\n")))  # matplotlib leaves spaces at line ends
    plt.close(fig)


class Sheet:
    stamp = ""  # printed at the foot of every sheet; the report sets it while the construction hold stands

    def __init__(self, title: str, name: str):
        self.title, self.name = title, name
        self.polys, self.lines, self.circles, self.texts, self.dims = [], [], [], [], []

    def poly(self, pts, kind="post", depth=0.0, layer=None, fill=True):
        self.polys.append((list(pts), kind, depth, layer or kind.upper(), fill))

    def line(self, a, b, layer="NOTES", style="-", lw=0.8, color="k"):
        self.lines.append((a, b, layer, style, lw, color))

    def circle(self, c, r, layer="NOTES", fill=None, style="-"):
        self.circles.append((c, r, layer, fill, style))

    def text(self, pos, s, size=8, ha="center", va="center", rot=0, layer="TEXT", color="k"):
        self.texts.append((pos, s, size, ha, va, rot, layer, color))

    def leader(self, target, pos, s, size=7, ha="left"):
        """Note at `pos` with a leader line to `target`."""
        self.line(target, pos, "NOTES", "-", 0.5, "#555555")
        self.text((pos[0] + (1.5 if ha == "left" else -1.5), pos[1]), s, size, ha=ha)

    def dim(self, a, b, offset, label=None, side="auto"):
        """Aligned dimension between a and b, drawn `offset` to the left of a->b."""
        self.dims.append((a, b, offset, label if label is not None else ftin(math.dist(a, b))))

    def boxes(self, boxes, axes, flip=(1, 1), depth_axis=None, depth_sign=1, kinds=None, clip=None):
        """Project oriented boxes. axes: (i, j) coordinate indices for drawing x and y.
        clip: (point, normal, roles): outlines of those roles are cut off beyond the line (the roof-slope cuts)."""
        for b in boxes:
            if kinds and b.kind not in kinds:
                continue
            c3 = _corners(b)
            if b.get("cylinder") and depth_axis == 2:
                self.circle((b.center[axes[0]] * flip[0], b.center[axes[1]] * flip[1]), b.size[0] / 2, "PIER", FILL["pier"])
                continue
            pts = _hull([(c[axes[0]] * flip[0], c[axes[1]] * flip[1]) for c in c3])
            if clip and b.role in clip[2]:
                pts = _clip(pts, clip[0], clip[1])
            depth = depth_sign * b.center[depth_axis] if depth_axis is not None else 0.0
            self.poly(pts, b.kind, depth)

    # ---- output ----------------------------------------------------------------
    def _dim_geometry(self, a, b, offset):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln
        a2, b2 = (a[0] + nx * offset, a[1] + ny * offset), (b[0] + nx * offset, b[1] + ny * offset)
        ang = math.degrees(math.atan2(dy, dx))
        if ang > 90 or ang <= -90:
            ang += 180
        return a2, b2, (nx, ny), ang

    def save(self, out_dir: Path, size=(16, 10), text_scale=1.0):
        out_dir.mkdir(parents=True, exist_ok=True)
        fig, ax = plt.subplots(figsize=size)
        for pts, kind, depth, _, fill in sorted(self.polys, key=lambda t: t[2]):
            ax.add_patch(Polygon(pts, closed=True, facecolor=FILL.get(kind, "white") if fill else "none", edgecolor="k", linewidth=0.6))
        for c, r, layer, fill, style in self.circles:
            z = 6 if layer == "BOLTS" else 0.5 if fill else 3
            ax.add_patch(Circle(c, r, facecolor=fill or "none", edgecolor="k", linewidth=0.6, linestyle=style, alpha=1.0, zorder=z))
        for a, b, _, style, lw, color in self.lines:
            ax.plot([a[0], b[0]], [a[1], b[1]], style, color=color, linewidth=lw, zorder=4)
        for a, b, offset, label in self.dims:
            a2, b2, n, ang = self._dim_geometry(a, b, offset)
            for p0, p1 in ((a, a2), (b, b2)):
                ax.plot([p0[0], p1[0] + n[0] * 2 * math.copysign(1, offset)], [p0[1], p1[1] + n[1] * 2 * math.copysign(1, offset)], "-", color="#1f4e9c", linewidth=0.5, zorder=5)
            ax.annotate("", xy=b2, xytext=a2, arrowprops={"arrowstyle": "<|-|>", "color": "#1f4e9c", "linewidth": 0.7, "shrinkA": 0, "shrinkB": 0}, zorder=5)
            mid = ((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2)
            ax.text(mid[0], mid[1], label, fontsize=8 * text_scale, color="#1f4e9c", ha="center", va="center", rotation=ang, zorder=6,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2})
        for pos, s, sz, ha, va, rot, _, color in self.texts:
            ax.text(pos[0], pos[1], s, fontsize=sz * text_scale, ha=ha, va=va, rotation=rot, color=color, zorder=7)
        ax.set_aspect("equal")
        ax.autoscale_view()
        ax.margins(0.04)
        ax.axis("off")
        ax.set_title(self.title, fontsize=12, loc="left")
        _finish(fig, out_dir, self)

        doc = ezdxf.new("R2010", setup=True)
        doc.units = ezdxf.units.IN
        msp = doc.modelspace()
        layers = set()

        def lay(name):
            if name not in layers:
                layers.add(name)
                doc.layers.add(name)
            return name

        for pts, _, _, layer, _ in self.polys:
            msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": lay(layer)})
        for c, r, layer, _, _ in self.circles:
            msp.add_circle(c, r, dxfattribs={"layer": lay(layer)})
        for a, b, layer, *_ in self.lines:
            msp.add_line(a, b, dxfattribs={"layer": lay(layer)})
        for a, b, offset, label in self.dims:
            a2, b2, _, ang = self._dim_geometry(a, b, offset)
            for p0, p1 in ((a, a2), (b, b2), (a2, b2)):
                msp.add_line(p0, p1, dxfattribs={"layer": lay("DIMS")})
            mid = ((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2)
            msp.add_text(label, height=3.0, dxfattribs={"layer": lay("DIMS"), "rotation": ang}).set_placement(mid, align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        for pos, s, sz, _, _, rot, layer, _ in self.texts:
            for k, part in enumerate(s.split("\n")):
                msp.add_text(part, height=sz * 0.4, dxfattribs={"layer": lay(layer), "rotation": rot}).set_placement(
                    (pos[0], pos[1] - k * sz * 0.6), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        msp.add_text(self.title, height=5.0, dxfattribs={"layer": lay("TEXT")})
        if self.stamp:
            msp.add_text(self.stamp, height=5.0, dxfattribs={"layer": lay("TEXT")}).set_placement((0, -8))
        # ezdxf registers the DXF classes of the entity types in use from a set, whose order changes from run to run.
        # Registering them here in sorted order keeps the file identical between runs.
        for dxftype in sorted(doc.entitydb.dxf_types_in_use()):
            doc.classes.add_class(dxftype)
        doc.saveas(out_dir / f"{self.name}.dxf")


def make_all(p: P, g: P, out_dir: Path, elec: P | None = None) -> list[str]:
    bx = cad.boxes(p, g)
    f = p.frame
    names = []

    top = g.pt(0, 0, g.rafter_d / 2)
    roof_clip = ((top[1], top[2]), (-math.sin(g.theta), math.cos(g.theta)), ("post_south", "post_north", "brace_ns"))

    def done(sheet, **kw):
        sheet.save(out_dir, **kw)
        names.append(sheet.name)

    # ---- 1. framing plan -------------------------------------------------------
    s = Sheet(f"S-1  Framing plan, one canopy ({p.layout.rows * p.layout.cols} panels). North is up.", "S1_framing_plan")
    s.boxes(bx, (0, 1), depth_axis=2, kinds=("pier", "post", "beam", "block", "rafter", "blocking", "brace", "rail"))
    x0, x1 = -g.array_w / 2, g.array_w / 2
    s.line((x0, g.y_low_edge), (x1, g.y_low_edge), "PANEL", "--", 1.0, "#27365e")
    s.line((x0, g.y_high_edge), (x1, g.y_high_edge), "PANEL", "--", 1.0, "#27365e")
    s.line((x0, g.y_low_edge), (x0, g.y_high_edge), "PANEL", "--", 1.0, "#27365e")
    s.line((x1, g.y_low_edge), (x1, g.y_high_edge), "PANEL", "--", 1.0, "#27365e")
    ys, yn = g.y_post_s, g.y_post_n
    for a, b in zip(g.post_x, g.post_x[1:]):
        s.dim((a, ys), (b, ys), -34)
    s.dim((g.post_x[0], ys), (g.post_x[-1], ys), -52)
    s.dim((x0, g.y_low_edge), (x1, g.y_low_edge), -78, f"{ftin(g.array_w)} panel field")
    s.dim((g.post_x[-1], ys), (g.post_x[-1], yn), -48)
    s.dim((x1, g.y_low_edge), (x1, g.y_high_edge), -66, f"{ftin(g.plan_depth)} plan depth")
    rx = g.rafter_x
    for a, b in itertools.pairwise(rx):
        s.dim((a, yn), (b, yn), 30, f'{b - a:.4g}"')
    s.text((0, g.y_low_edge - 125), f"Rafters {f.rafter} at the spacings shown (pattern repeats); bent rafters screwed to both sides of each post (S-5, S-6).\n"
           f"Dashed: panel field outline. Rails: {p.rail.model}, {len(g.rail_u)} lines. Blocking: {f.seat_blocking} standing on each beam, and {f.rafter} lines "
           f"at {' and '.join(ftin(u) for u in g.blocking_u)} up the rafter from its low end.\n"
           f"Beams are on the OUTER face of the posts. One east-west brace per post, on the outer face of the beam, leaning toward the middle of the canopy.", 8)
    s.text((x0 - 30, (ys + yn) / 2), "W", 11)
    s.text((x1 + 95, (ys + yn) / 2), "E", 11)
    for i, x in enumerate(g.post_x):
        s.text((x, ys - 14), f"PS{i + 1}", 7)
        s.text((x, yn + 14), f"PN{i + 1}", 7)
    done(s)

    # ---- 2. south elevation ----------------------------------------------------
    s = Sheet("S-2  South elevation (looking north)", "S2_south_elevation")
    s.boxes(bx, (0, 2), depth_axis=1, depth_sign=-1)
    half = g.array_w / 2 + 40
    s.line((-half, 0), (half, 0), "GRADE", "-", 1.4, "#4a6b2a")
    s.dim((g.post_x[0] + 30, 0), (g.post_x[0] + 30, g.z_beam_s_bot), 0, f"{ftin(g.z_beam_s_bot)} clear")
    s.dim((x1 + 8, 0), (x1 + 8, g.z_low_edge), -14, f"{ftin(g.z_low_edge)} low edge")
    s.dim((x1 + 8, 0), (x1 + 8, g.z_high_edge), -40, f"{ftin(g.z_high_edge)} high edge")
    for a, b in zip(g.post_x, g.post_x[1:]):
        s.dim((a, -g.z_pier_top), (b, -g.z_pier_top), -70)
    s.dim((x0, 0), (x0, -p.foundation.pier_depth_in), 16, f"{ftin(p.foundation.pier_depth_in)} pier")
    s.text((0, -p.foundation.pier_depth_in - 40), f"Posts {f.post} on {f.post_base}, not notched. Beams {f.beam_plies}-{f.beam} on {f.seat_block_plies}-{f.seat_block} seat blocks. "
           f"East-west braces {f.brace_ew}, one per post: {f.brace_ew_drop_south_in} in x {f.brace_ew_drop_south_in} in on this (south) line, "
           f"{f.brace_ew_drop_north_in} in x {f.brace_ew_drop_north_in} in on the north line. See S-7.", 8)
    done(s)

    # ---- 3. section / west elevation -------------------------------------------
    s = Sheet("S-3  Section through a bent (looking west; north is to the right)", "S3_section")
    xi = g.post_x[1]
    sel = [b for b in bx if abs(b.center[0] - xi) < 12 or b.kind in ("beam", "rail", "panel") or (b.kind == "blocking" and abs(b.center[0] - xi) < 40)]
    sel = [b for b in sel if not (b.kind == "panel" and b.center[0] > g.panel_w)]
    s.boxes(sel, (1, 2), depth_axis=0, depth_sign=1, clip=roof_clip)
    s.line((g.y_low_edge - 40, 0), (g.y_high_edge + 40, 0), "GRADE", "-", 1.4, "#4a6b2a")
    s.dim((g.y_low_edge, 0), (g.y_low_edge, g.z_low_edge), 22, f"{ftin(g.z_low_edge)}")
    s.dim((g.y_high_edge, 0), (g.y_high_edge, g.z_high_edge), -22, f"{ftin(g.z_high_edge)}")
    s.dim((g.y_post_s, -g.z_pier_top), (g.y_post_n, -g.z_pier_top), -78, f"{ftin(g.post_spacing_ns)} post centres")
    s.dim((g.y_low_edge, 0), (g.y_high_edge, 0), -100, f"{ftin(g.plan_depth)} plan depth")
    s.dim((g.y_post_s + 18, 0), (g.y_post_s + 18, g.z_lane_clear), 0, f"{ftin(g.z_lane_clear)} to rafter")
    s.dim((g.y_post_n - 14, 0), (g.y_post_n - 14, g.z_beam_n_bot), 0, f"{ftin(g.z_beam_n_bot)} under beam")
    s.dim((g.y_post_s - 26, 0), (g.y_post_s - 26, g.z_beam_s_bot), 0, f"{ftin(g.z_beam_s_bot)} under beam")
    s.dim((g.y_post_n + 34, 0), (g.y_post_n + 34, -p.foundation.pier_depth_in), 0, f"{ftin(p.foundation.pier_depth_in)}")
    s.text(((g.y_low_edge + g.y_high_edge) / 2, -p.foundation.pier_depth_in - 62),
           f"Tilt {p.layout.tilt_deg} deg. Rafter {f.rafter} x {ftin(f.rafter_length_in)}. N-S knee braces {f.brace_ns} (pair at each post).\n"
           f"Slope length of panel field {ftin(g.slope_len)}.", 8)
    s.text((g.y_low_edge - 20, g.z_low_edge + 10), "S", 11)
    s.text((g.y_high_edge + 20, g.z_high_edge - 10), "N", 11)
    done(s, size=(13, 11))

    # ---- 4. pier and post base detail -------------------------------------------
    fd = p.foundation
    pr = foundation.pier(p, g)
    s = Sheet("S-4  Pier and post base detail (section)", "S4_pier_detail")
    r, d, pj, pw = fd.pier_dia_in / 2, fd.pier_depth_in, g.z_pier_top, g.post_w
    s.poly([(-r, -d), (r, -d), (r, pj), (-r, pj)], "pier", 0)
    s.poly([(-r, -d - 6), (r, -d - 6), (r, -d), (-r, -d)], "rail", -1)
    s.poly([(-pw / 2, pj + f.post_base_standoff_in), (pw / 2, pj + f.post_base_standoff_in), (pw / 2, pj + 40), (-pw / 2, pj + 40)], "post", 1)
    s.poly([(-pw / 2 - 0.4, pj - 7.25), (-pw / 2 - 0.1, pj - 7.25), (-pw / 2 - 0.1, pj + 7.25), (-pw / 2 - 0.4, pj + 7.25)], "rail", 2)
    s.poly([(pw / 2 + 0.1, pj - 7.25), (pw / 2 + 0.4, pj - 7.25), (pw / 2 + 0.4, pj + 7.25), (pw / 2 + 0.1, pj + 7.25)], "rail", 2)
    s.line((-r - 30, 0), (-r, 0), "GRADE", "-", 1.4, "#4a6b2a")
    s.line((r, 0), (r + 30, 0), "GRADE", "-", 1.4, "#4a6b2a")
    s.line((-r - 30, -p.design_criteria.frost_depth_in), (r + 30, -p.design_criteria.frost_depth_in), "NOTES", ":", 0.9, "#1f4e9c")
    cg = fd.rebar_cage_square_in / 2
    cage = foundation.cage(p, g)
    for xr in (-cg + 0.6, 0, cg - 0.6):
        s.line((xr, cage.vertical_bot), (xr, cage.vertical_top), "REBAR", "-", 1.3, "#8a2b2b")
    for zt in cage.tie_z:
        s.line((-cg, zt), (cg, zt), "REBAR", "-", 0.8, "#8a2b2b")
    s.dim((-r, -d - 6), (r, -d - 6), -10, f'{fd.pier_dia_in}" dia')
    s.dim((r, -d), (r, 0), -22, f"{ftin(d)} below grade")
    s.dim((r, 0), (r, pj), -22, f'{pj:g}"')
    s.line((-r - 0.6, pj), (-r - 0.6, pj - fd.form_tube_length_in), "NOTES", "-", 2.0, "#7a5c2e")
    s.line((r + 0.6, pj), (r + 0.6, pj - fd.form_tube_length_in), "NOTES", "-", 2.0, "#7a5c2e")
    s.text((r + 36, -p.design_criteria.frost_depth_in + 3), f'frost line {p.design_criteria.frost_depth_in}"', 7, color="#1f4e9c")
    s.text((0, pj + 26), f"{f.post} post", 8)
    s.text((-r - 34, pj + 8), f"{f.post_base}\nfixed to a template and plumbed\nBEFORE the pour; do not wet-set.\n(36) SDS 1/4 x 3 screws", 7)
    s.text((-r - 34, -d * 0.72), f"{fd.concrete_fc_psi} psi concrete\n{fd.rebar_vertical_count} {fd.rebar_vertical} vertical, {cage.vertical_len_in:g} in long,\ntops {fd.rebar_top_cover_in:g} in below top of concrete\n{len(cage.tie_z)} {fd.rebar_tie} ties, {fd.rebar_cage_square_in} in square:\n{fd.rebar_tie_top_count} at {fd.rebar_tie_top_spacing_in} in from the bar tops,\nthen {fd.rebar_tie_spacing_in} in\n{fd.rebar_cover_in} in cover at the bottom;\ncage centred on the post base", 7)
    s.text((0, -d - 3), f"{fd.gravel_base_in} in compacted gravel", 7)
    s.text((0, -d - 22), f"Pier volume {pr.volume_ft3:.1f} ft3 each. Brown line: form tube, top of pier down to the frost line. Top sloped to drain.\nCage per ICC-ES ESR-3050 Fig. 11A (20 in square reinforced pedestal), carried down the pier. Pier design by the engineer of record.", 7)
    done(s, size=(9, 10))

    # ---- 5, 6. bent connections at a south and a north post -------------------------
    hole_r = (f.brace_bolt_dia_in + 1 / 16) / 2
    ipost = 1
    xi = g.post_x[ipost]

    def bolts_at(line):
        tag = f"P{line}{ipost + 1}"
        return [b for b in g.bolts if b.post == tag or (b.post is None and abs(b.pos[0] - xi) < 12
                                                       and (b.pos[1] < g.plan_depth / 2) == (line == "S"))]

    def draw_bolts(s, bl, across):
        """across: the bolt axis that is seen end-on in this view."""
        for b in bl:
            if b.axis == across:
                pos = (b.pos[1], b.pos[2]) if across == "x" else (b.pos[0], b.pos[2])
                s.circle(pos, hole_r * 1.5, "BOLTS", "#222222")
            elif across == "x":  # a north-south bolt seen from the side
                s.line((b.pos[1] - b.grip, b.pos[2]) if False else (b.pos[1] - g.post_w / 2 - 6, b.pos[2]), (b.pos[1] + g.post_w / 2 + 6, b.pos[2]), "BOLTS", "--", 0.7, "#222222")

    for line, name, title in (("S", "S5_bent_detail", "S-5  Connections at a south post, seen from the east (north is to the right)"),
                              ("N", "S6_bent_detail_north", "S-6  Connections at a north post, seen from the east (north is to the right)")):
        s = Sheet(title, name)
        yp = g.y_post_s if line == "S" else g.y_post_n
        yb = g.y_beam_s if line == "S" else g.y_beam_n
        zt = g.z_beam_s_top if line == "S" else g.z_beam_n_top
        sgn = -1 if line == "S" else 1
        sel = [b for b in bx if abs(b.center[0] - xi) < 12 and b.kind in ("post", "rafter", "brace", "block")]
        sel += [b for b in bx if b.kind == "beam" and b.id.startswith(f"B{line}")] + [b for b in bx if b.id == f"KE{line}{ipost + 1}"]
        sel += [b for b in bx if b.role == "blocking_seat" and abs(b.center[0] - xi) < 40 and (b.center[1] < g.plan_depth / 2) == (line == "S")]
        s.boxes(sel, (1, 2), depth_axis=0, depth_sign=1, clip=roof_clip)
        geo = g.brace_ns[line]
        bl = bolts_at(line)
        for b in bl:
            if b.axis == "x":
                s.circle((b.pos[1], b.pos[2]), hole_r * 1.5, "BOLTS", "#222222")
            else:
                y0, y1 = sorted((yp - sgn * g.post_w / 2, yp + sgn * (g.post_w / 2 + b.grip - g.post_w)))
                s.line((y0 - 1, b.pos[2]), (y1 + 1, b.pos[2]), "BOLTS", "--", 0.8, "#222222")
        for q in g.screws:  # the screws through the near (east) rafter into the post
            if q.post == f"P{line}{ipost + 1}" and q.side == "E":
                s.circle((q.pos[1], q.pos[2]), 0.45, "BOLTS", "#222222")
        zc_ = g.zc(yp)
        out = sgn  # direction away from the canopy middle (toward the beam)
        brace_txt = (f"N-S brace {f.brace_ns}, one each side of the post.\n{f.brace_bolts_per_end} x {f.brace_bolt_dia_in} in bolts through brace, post, brace,\n"
                     f"one above the other on the post centreline, {f.bolt_spacing_in:g} in apart")
        if line == "S":
            s.leader(geo.a, (yp + 34, geo.a[1] - 16), brace_txt, ha="left")
        else:  # on the outer side, between the seat block and foot block labels
            s.leader(geo.a, (yb + 16, geo.a[1] + 3), brace_txt, ha="left")
        s.leader(geo.b, (geo.b[0] - 8, geo.b[1] + 36), f"brace top dapped {geo.pattern.dap:g} in over the rafter and trimmed\nflush with the rafter top: pattern on S-8.\n{geo.n_top} x {f.brace_bolt_dia_in} in bolts, each brace",
                 ha="right")
        rp = g.rafter_post
        rp_txt = ";\n".join(f"{'on' if abs(q.y) < 1e-9 else f'{abs(q.y):g} in ' + ('south of' if q.y < 0 else 'north of')} the post centreline: " + ", ".join(inch(v) for v in q.depths) + " in" for q in rp.lines)
        s.leader((yp, zc_ - 2), (yp + out * 22, zc_ + 26), f"bent rafters {f.rafter}, one each side of the post.\nNo bolts here: {rp.n} x SDS 1/4 x {f.rafter_post_screw_length_in:g} in screws through EACH rafter\ninto the post, on {len(rp.lines)} plumb lines, the rows following the rafter's slope:\n{rp_txt}.\nDepths are plumb below the rafter top edge on that line", ha="right" if out < 0 else "left")
        s.leader((yb, zt - g.beam_d / 2), (yb + out * 16, zt - g.beam_d / 2 + 4),
                 f"beam {f.beam_plies}-{f.beam} on the OUTER post face\n{f.beam_bolts_per_end} x {f.beam_bolt_dia_in} in bolts per beam end,\n{f.beam_bolt_spacing_in:g} in apart about mid-depth,\n3 in plate washers", ha="right" if out < 0 else "left")
        blocks = g.seat_block[line].blocks
        one_piece = len(blocks) == 1  # seat block and foot block merged into one
        seat_z = zt - g.beam_d - 5 if one_piece else blocks[0][1] + 6
        s.leader((yb, seat_z), (yb + out * 16, seat_z - (14 if one_piece else 4)),
                 f"{'block' if one_piece else 'seat block'} {f.seat_block_plies}-{f.seat_block} x {inch(blocks[0][2] - blocks[0][1])} in, tight under the beam"
                 f"{' (seat and foot block in one)' if one_piece else ''}\n{len(f.seat_block_bolts_in)} bolts, {' and '.join(f'{v:g}' for v in f.seat_block_bolts_in)} in below its top",
                 ha="right" if out < 0 else "left")
        zw = g.brace_ew[line].z_post
        s.leader((yb, zw), (yb + out * 16, zw - 10),
                 f"{'E-W brace' if one_piece else f'foot block {f.seat_block_plies}-{f.seat_block} and E-W brace'} {f.brace_ew} (see S-7)\n{f.brace_bolts_per_end} bolts through brace, block and post,\n{len(f.foot_block_bolts_in)} more through block and post", ha="right" if out < 0 else "left")
        s.dim((yp + out * 5, geo.a[1]), (yp + out * 5, zc_), 0, f'{geo.drop:g}"')
        z_dim = max(zc_, g.zc(geo.b[0])) + 14  # a level dimension above the rafter, with witness lines down to the two points
        s.dim((yp, z_dim), (geo.b[0], z_dim), 0, f'{geo.run:g}" level')
        s.line((yp, zc_), (yp, z_dim + 1.5), "NOTES", ":", 0.6, "#555555")
        s.line(geo.b, (geo.b[0], z_dim + 1.5), "NOTES", ":", 0.6, "#555555")
        s.dim((yb + out * 4, zt - g.beam_d), (yb + out * 4, zw), 0, ftin(zt - g.beam_d - zw))
        lo, hi = sorted((yb + out * 105, geo.b[0] - out * 62))
        s.texts.append(((lo + 3, zw - 38), (f"Heights above the top of the post base (bottom of post): beam underside {ftin(zt - g.beam_d - g.z_post_bot)},\n"
                        f"N-S brace bolts centred {ftin(geo.a[1] - g.z_post_bot)}, E-W brace bolts centred {ftin(zw - g.z_post_bot)}.\n"
                        f"The brace centreline meets the post centreline {geo.drop:g} in below the rafter centreline\n"
                        f"and the rafter centreline {geo.run:g} in (level) from the post centreline.\n"
                        f"Birdsmouth: {f.rafter_seat_in:g} in level seat on the outer part of the beam top,\n"
                        f"{g.birdsmouth_plumb:.2f} in plumb cut against the outer beam face.\n"
                        f"Every rafter: {f.rafter_toe_nails} x 16d toe-nails into each beam, two from each side.\n"
                        f"Field rafters: {f.ties_per_field_seat} x {f.rafter_tie}, one on each beam face.\n"
                        f"{f.seat_blocking} blocking stands on the beam between rafters.\n"
                        f"All bolts {f.brace_bolt_dia_in} in hex, full shank, holes {f.brace_bolt_dia_in + 1 / 16:.4g} in.\n"
                        "Dimensions are to the nearest 1/8 in; the set-out table in docs/assembly.md governs."),
                        7, "left", "center", 0, "TEXT", "k"))
        fig_lim = ((lo, hi), (zw - 58, max(zc_, g.zc(geo.b[0])) + 48))
        s.save(out_dir, size=(14, 9))
        _crop(out_dir, s, fig_lim, size=(14, 9))
        names.append(s.name)

    # ---- 7. beam line at an interior post, from outside ---------------------------
    s = Sheet("S-7  South beam line at an interior post, seen from the south (north line similar, longer brace)", "S7_beam_line_detail")
    sel = [b for b in bx if b.center[1] < g.plan_depth / 2 and b.kind in ("post", "beam", "block") and abs(b.center[0] - xi) < 90]
    sel += [b for b in bx if b.id == f"KES{ipost + 1}"]
    s.boxes(sel, (0, 2), depth_axis=1, depth_sign=-1)
    for b in g.bolts:
        if b.axis == "y" and b.pos[1] < g.plan_depth / 2 and abs(b.pos[0] - xi) < 60:
            s.circle((b.pos[0], b.pos[2]), hole_r * 1.5, "BOLTS", "#222222")
    be, zb = g.brace_ew.S, g.brace_ew.S.z_beam
    sx = g.brace_ew.dirs[ipost]
    cn = p.connectors
    hl, hw_ = cn.strap_length_in / 2, cn.strap_width_in / 2
    s.poly([(xi - hl, zb - hw_), (xi + hl, zb - hw_), (xi + hl, zb + hw_), (xi - hl, zb + hw_)], "rail", 1e6, layer="STRAP")
    s.leader((xi + sx * 12, zb), (xi + sx * 20, zb + 24), f"{cn.strap} strap across the butt joint, on the outer face at\nbeam mid-depth, centred on the joint. Nail it BEFORE drilling for the beam bolts and\nmark the bolts {inch(f.beam_bolt_spacing_in / 2 - cn.strap_width_in / 2)} in from its edges; washers square to the beam.\n{cn.strap_nails_per_side} x 10d (0.148 x 2-1/2 in) nails each side: every hole but the one nearest the joint", ha="left" if sx > 0 else "right")
    ply = [q for q in g.ply_screws if q.line == "S" and abs(q.joint_x - xi) < 1e-6]
    for q in ply:  # solid: driven from this (outer) face; dashed: driven from the inner face, beyond the post
        s.circle((q.pos[0], q.pos[2]), 0.45, "BOLTS", "#222222" if q.face == "outer" else None, "-" if q.face == "outer" else "--")
    far = max(ply, key=lambda q: (-sx * (q.pos[0] - xi), -q.pos[2]))  # the lowest screw farthest from the brace side
    xo, xn = (" and ".join(inch(v) for v in xs) for xs in (f.beam_end_ply_screws_outer_x_in, f.beam_end_ply_screws_inner_x_in))
    s.leader((far.pos[0], far.pos[2]), (xi - sx * 14, zb - 19), f"{2 * g.ply_screws_per_interface} x SDS 1/4 x {f.rafter_post_screw_length_in:g} in screws through the plies at EACH beam end,\n{inch(f.beam_end_ply_screw_z_in)} in above and below mid-depth:\nfrom this face at {xo} in from the joint (solid),\nfrom the inner face at {xn} in (dashed).\nThey take the strap's pull to the inner ply", ha="right" if sx > 0 else "left")
    s.dim((xi, be.z_post), (xi, zb), 10 * sx, f'{be.drop:g}"')
    s.dim((xi, zb + 12), (xi + sx * be.drop, zb + 12), 0, f'{be.drop:g}"')
    s.leader((xi + sx * be.drop, zb), (xi + sx * (be.drop + 4), zb - 22), f"E-W brace {f.brace_ew} on the outer face of the beam\n{f.brace_bolts_per_end} bolts through brace and beam, on the brace centreline:\none {f.bolt_spacing_in / 2:g} in below beam mid-depth and {f.bolt_spacing_in / 2:g} in nearer the post,\none {f.bolt_spacing_in / 2:g} in above it and {f.bolt_spacing_in / 2:g} in farther from the post", ha="left" if sx > 0 else "right")
    s.leader((xi, be.z_post), (xi - sx * 16, be.z_post - 8), f"{f.brace_bolts_per_end} bolts through brace, foot block and post,\none above the other on the post centreline, {f.bolt_spacing_in:g} in apart;\n{len(f.foot_block_bolts_in)} more through foot block and post only,\n{max(f.foot_block_bolts_in):g} in above and below the middle of the pair.\nNuts on the far post face; the long pair over a 3 in plate\nwasher and round washers (bolt table, docs/assembly.md)", ha="right" if sx > 0 else "left")
    s.leader((xi - g.post_w / 4, zb + f.beam_bolt_spacing_in / 2), (xi - sx * 16, zb + 22), f"beam ends butt on the post centreline;\neach end has its own row of {f.beam_bolts_per_end} bolts,\n{ftin(g.post_w / 4).removeprefix("0'-")} from the joint, {f.beam_bolt_spacing_in:g} in apart", ha="right" if sx > 0 else "left")
    s.texts.append(((xi - 84, be.z_post - 30), (f"North line: same detail with a {f.brace_ew_drop_north_in} in x {f.brace_ew_drop_north_in} in brace and a separate foot block. End posts: the beam runs {g.beam_end_ext:g} in past the post centreline, "
                    f"one row of {f.beam_bolts_per_end} bolts on the centreline, no strap.\nDo not trim the brace corners: the bolts need the end distance. "
                    "Dimensions are to the nearest 1/8 in; the set-out table in docs/assembly.md governs."), 7, "left", "center", 0, "TEXT", "k"))
    s.save(out_dir, size=(11, 8))
    _crop(out_dir, s, ((xi - 88, xi + 88), (be.z_post - 34, zb + 34)))
    names.append(s.name)

    # ---- 8. knee brace cutting patterns ---------------------------------------------
    s = Sheet("S-8  North-south knee brace cutting patterns", "S8_brace_patterns")
    y0 = 0.0
    for line, label in (("S", "South-post brace"), ("N", "North-post brace")):
        pt_ = g.brace_ns[line].pattern
        hw = pt_.width / 2
        lo_w, hi_w = -hw, hw
        outline = [(0, y0 + lo_w), (pt_.trim[0], y0 + lo_w), (pt_.trim[1], y0 + hi_w), (0, y0 + hi_w)]
        s.poly(outline, "brace", 0)
        dap = [(pt_.shoulder[0], y0 + lo_w), (pt_.trim[0], y0 + lo_w), (pt_.trim[1], y0 + hi_w), (pt_.shoulder[1], y0 + hi_w)]
        s.poly(dap, "rafter", 1)
        for q in pt_.top_bolts + pt_.foot_bolts:
            s.circle((q[0], y0 + q[1]), hole_r * 1.5, "BOLTS", "#222222")
        s.dim((0, y0 + lo_w), (pt_.shoulder[0], y0 + lo_w), -5, f"{ftin(pt_.shoulder[0])} to shoulder")
        s.dim((0, y0 + lo_w), (pt_.trim[0], y0 + lo_w), -11, f"{ftin(pt_.trim[0])} to end")
        s.dim((0, y0 + hi_w), (pt_.shoulder[1], y0 + hi_w), 5, f"{ftin(pt_.shoulder[1])} to shoulder")
        s.dim((0, y0 + hi_w), (pt_.trim[1], y0 + hi_w), 11, f"{ftin(pt_.trim[1])} to end")
        fb = ", ".join(f"{ftin(q[0])} ({q[1]:+.2f})" for q in pt_.foot_bolts)
        tb = ", ".join(f"{ftin(q[0])} ({q[1]:+.2f})" for q in pt_.top_bolts)
        s.text((45, y0 - hw - 22), f"{label.upper()}: {f.brace_ns}, {ftin(pt_.overall)} long point. Pale area: dap {pt_.dap:g} in deep on the face that meets the rafter, leaving {pt_.leaf:g} in.\n"
               f"Hole centres from the foot end, with offset from the brace centreline in inches (+ is toward the edge drawn at the top):\nfoot {fb};  top {tb}.\n"
               "Drill the foot holes through brace, post and brace in place; mark the top holes from this pattern and drill through the rafter in place.", 7)
        y0 -= 66
    npair = len(g.post_x)
    s.text((45, y0 + 16), f"Each brace is drawn laid flat with its foot at the left and the edge that faces UP in the finished frame at the top of the drawing.\n"
           f"Make {2 * npair} of each per canopy: {npair} with the dap on the face you are looking at (as drawn) and {npair} with it on the far face (mirror image).\n"
           "The dapped face always goes against the rafter, toward the post: at each post one brace of each hand, one on the east side and one on the west.\n"
           "Cut one of each, offer it up on the first bent, correct the pattern if needed, then cut the rest. Dimensions are to the nearest 1/8 in.", 7)
    done(s, size=(14, 9))

    # ---- 6. site plan -------------------------------------------------------------
    s = Sheet("C-1  Site layout (schematic, not to survey). North is up.", "C1_site_plan")
    for k, xm in enumerate(g.module_x):
        a, b = xm - g.array_w / 2, xm + g.array_w / 2
        s.poly([(a, g.y_low_edge), (b, g.y_low_edge), (b, g.y_high_edge), (a, g.y_high_edge)], "panel", 0)
        for x in g.post_x:
            for y in (g.y_post_s, g.y_post_n):
                s.circle((xm + x, y), 12, "PIER", FILL["pier"])
        s.text((xm, g.plan_depth / 2), f"{['West', 'East'][k] if len(g.module_x) == 2 else k + 1} canopy\n{p.layout.rows * p.layout.cols} panels, strings {2 * k + 1} and {2 * k + 2}", 8, color="white")
    gap0, gap1 = g.module_x[0] + g.array_w / 2, g.module_x[-1] - g.array_w / 2
    s.dim((gap0, g.y_low_edge), (gap1, g.y_low_edge), -40, f"{ftin(gap1 - gap0)} lane")
    s.dim((-g.site_length / 2, g.y_low_edge), (g.site_length / 2, g.y_low_edge), -90, f"{ftin(g.site_length)} overall")
    s.dim((g.site_length / 2, g.y_low_edge), (g.site_length / 2, g.y_high_edge), -40)
    t = p.site.trees
    sb = t.setback_ft * 12
    be = math.radians(90 - t.line_bearing_deg)
    cx, cy = 0, g.y_high_edge + sb
    L = g.site_length * 0.9
    s.line((cx - L * math.cos(be), cy - L * math.sin(be)), (cx + L * math.cos(be), cy + L * math.sin(be)), "TREES", "-", 5, "#2f6b2f")
    s.text((cx - L * 0.55, cy - L * 0.55 * math.tan(be) + 60), f"tree line (assumed {t.height_ft} ft tall)", 8, color="#2f6b2f")
    s.dim((0, g.y_high_edge), (0, cy), 30, f"{t.setback_ft} ft min. setback")
    e = p.electrical
    pa = (g.module_x[0] + g.post_x[-1], g.y_post_n)   # west canopy, lane-side north post
    pb = (g.module_x[-1] + g.post_x[0], g.y_post_n)   # east canopy, lane-side north post
    yt = g.y_post_n + 50
    s.line(pa, (pa[0], yt), "ELEC", "--", 1.4, "#b33")
    s.line((pa[0], yt), (pb[0], yt), "ELEC", "--", 1.4, "#b33")
    s.line(pb, (pb[0], yt), "ELEC", "--", 1.4, "#b33")
    s.line((pb[0], yt), (pb[0] + 500, yt + 380), "ELEC", "--", 1.8, "#b33")
    for pt in (pa, pb):
        s.circle(pt, 9, "ELEC", "#b33")
    s.text((pb[0] + 400, yt + 95), f"{e.conduits} x 1-1/2 in PVC conduit in one trench,\n{e.burial_cover_in} in cover ({e.burial_cover_lane_in} in under the lane),\nabout {e.run_trench_ft} ft "
           "to the inverters\nin the main building", 8, color="#b33")
    s.text((pa[0] - 150, yt + 45), "DC isolator and pull box\non the lane-side north post\nof each canopy", 7, color="#b33")
    nx, ny = g.site_length / 2 + 120, g.y_high_edge + 200
    s.line((nx, ny), (nx, ny + 110), "NOTES", "-", 1.6)
    s.line((nx - 16, ny + 80), (nx, ny + 110), "NOTES", "-", 1.6)
    s.line((nx + 16, ny + 80), (nx, ny + 110), "NOTES", "-", 1.6)
    s.text((nx, ny + 130), "N", 12)
    s.text((0, g.y_low_edge - 150), f"Low edge faces due south (azimuth {p.layout.azimuth_deg}). Keep the ground south of the canopies clear of anything taller than the low edge.", 8)
    done(s, size=(15, 9))

    # ---- 7. electrical one-line ----------------------------------------------------
    if elec is not None:
        s = Sheet("E-1  DC one-line diagram", "E1_one_line")
        n = e.panels_per_string

        def block(x, y, w, h, label, kind="rail"):
            s.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], kind, 0)
            s.text((x + w / 2, y + h / 2), label, 7, color="white" if kind == "panel" else "k")

        for k in range(e.strings):
            y = 150 - k * 34
            block(0, y, 70, 24, f"String {k + 1}: {n} x {p.panel.pmax_w} W\nVoc {elec.voc_stc:.0f} V, Isc {p.panel.isc_a} A", "panel")
            s.line((70, y + 12), (110, y + 12), "ELEC", "-", 1.2, "#b33")
        for c in range(2):
            y = 150 - c * 68 - 34
            block(110, y, 50, 58, f"IMO SI32\nDC isolator\n4-pole, 2-string\n({['west', 'east'][c]} canopy)", "rail")
            block(175, y + 9, 44, 40, "Pull box\nNEMA 3R\nsurge\nprotectors", "rail")
            s.line((160, y + 29), (175, y + 29), "ELEC", "-", 1.2, "#b33")
            s.line((219, y + 29), (330, y + 29), "ELEC", "--", 1.6, "#b33")
            block(330, y + 7, 70, 44, f"{p.inverter.model} #{c + 1}\nMPPT 1: string {2 * c + 1}\nMPPT 2: string {2 * c + 2}\nbuilt-in PV switch", "rail")
            s.line((400, y + 29), (440, 82), "ELEC", "-", 1.2, "k")
            s.text((275, y + 38), f"{elec.ccc_per_conduit} x {e.conductor_awg} AWG PV wire + {e.egc_awg} AWG ground", 7)
            s.text((275, y + 21), f"1-1/2 in PVC conduit, about {e.run_trench_ft + (0 if c else e.lane_crossing_ft)} ft", 7)
        block(440, 62, 60, 40, "EG4 GridBOSS\n(existing)\nbatteries, loads,\nutility", "rail")
        s.line((135, 58), (135, 34), "GROUND", "-", 1.0, "#2f6b2f")
        s.text((135, 24), "ground rods at each canopy, bonded to the rails\nand to the equipment ground", 7, color="#2f6b2f")
        s.text((250, 2), f"Coldest-day string voltage {elec.voc_cold:.0f} V (limit {p.inverter.vdc_protect} V). Voltage drop {elec.vdrop_pct:.1f} % on the longest string. "
               "One string per MPPT: no fuses or combiner.\n"
               "RAPID SHUTDOWN IS NOT SHOWN: the method (module-level receivers, a contactor at the canopy, or disconnects outside the building)\n"
               "must be agreed with the inspector. See docs/calcs/electrical.md.", 8)
        done(s, size=(14, 6))
    return names


def _crop(out_dir: Path, s: Sheet, lim, size=(11, 9)) -> None:
    """Re-save the raster/vector outputs of a sheet limited to a window."""
    fig, ax = plt.subplots(figsize=size)
    for pts, kind, depth, _, fill in sorted(s.polys, key=lambda t: t[2]):
        ax.add_patch(Polygon(pts, closed=True, facecolor=FILL.get(kind, "white"), edgecolor="k", linewidth=0.7))
    for c, r, _, fill, style in s.circles:
        ax.add_patch(Circle(c, r, facecolor=fill or "none", edgecolor="k", linewidth=0.6, zorder=6))
    for a, b, _, style, lw, color in s.lines:
        ax.plot([a[0], b[0]], [a[1], b[1]], style, color=color, linewidth=lw, zorder=7)
    for a, b, offset, label in s.dims:
        a2, b2, _n, ang = s._dim_geometry(a, b, offset)
        ax.annotate("", xy=b2, xytext=a2, arrowprops={"arrowstyle": "<|-|>", "color": "#1f4e9c", "linewidth": 0.7, "shrinkA": 0, "shrinkB": 0}, zorder=5)
        ax.text((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2, label, fontsize=8, color="#1f4e9c", ha="center", va="center", rotation=ang, zorder=7,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2})
    for pos, txt, sz, ha, va, rot, _, color in s.texts:
        ax.text(pos[0], pos[1], txt, fontsize=sz + 1, ha=ha, va=va, rotation=rot, color=color, zorder=8,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0, "alpha": 0.85})
    ax.set_xlim(*lim[0])
    ax.set_ylim(*lim[1])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(s.title, fontsize=12, loc="left")
    _finish(fig, out_dir, s)
