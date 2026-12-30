"""The illustrated build guide: one picture per step, from the same model as the drawings and the STEP files.

`steps()` is the single list the pictures, docs/build_guide.md and docs/guide/steps.json are written from.
Part counts come from bom.quantities(); a test adds them up over the steps and compares them with the bill of
materials, so the guide cannot ask for a fastener the list does not buy.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import bom, foundation, guide_model
from . import render3d as r3
from .docs import TIE_ROOM, blocking_stagger_note, brace_tie_gap, frac, ftin, table
from .guide_pic import BLUE, GREY, RED, H, Pic, W
from .params import P

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"  # no I or O: they read as 1 and 0
STAGES = ["pier", "base", "post", "block", "beam", "strap", "beambolt", "rafter_bent", "screw_rafter", "brace_ns", "brace_ew", "rafter_field", "tie",
          "blocking_seat", "blocking", "lfoot", "rail", "panel_upper", "panel_lower"]
SMALL = ("bolt:", "screw:", "tie", "lfoot", "strap")  # too small to show in a view of the whole canopy
HIGHLIGHT = {"built": "new", "steel": "steel_new", "concrete": "new", "panel": "panel_new", "rail": "rail_new"}
MAIN = (10, 95, 1150, 895)  # the main view when a parts box stands on the right


# ---- part codes ---------------------------------------------------------------------------------------------

def lumber_codes(p: P, g: P, b: P) -> list[P]:
    """One code letter for each different piece of lumber, in the order of the cut list."""
    f = p.frame
    out: list[P] = []
    for r in b.cut_list:
        ids = r["member_ids"].split()
        role = r["role"]
        lines = sorted({i[2] for i in ids}) if role in ("seat_block", "foot_block", "brace_ns", "brace_ew") else []
        where = {"S": "south", "N": "north"}[lines[0]] if len(lines) == 1 else ""
        if role == "post_south":
            name = "South post"
        elif role == "post_north":
            name = "North post"
        elif role == "beam":
            bays = {int(i[2]) for i in ids}
            name = "Beam ply, end bays" if bays <= {1, f.bays} else "Beam ply, middle bay" if f.bays == 3 else "Beam ply, inner bays"
        elif role == "seat_block":
            one = bool(where) and len(g.seat_block[lines[0]].blocks) == 1
            name = ("Post block ply" if one else "Seat block ply") + (f", {where} posts" if where else "")
        elif role == "foot_block":
            name = "Foot block ply" + (f", {where} posts" if where else "")
        elif role in ("rafter_bent", "rafter_field"):
            name = "Rafter"
        elif role == "brace_ns":
            name = "North-south brace" + (f", {where} posts" if where else "")
        elif role == "brace_ew":
            name = "East-west brace" + (f", {where} line" if where else "")
        elif role == "blocking_seat":
            name = "Seat blocking"
        else:
            name = "Mid-span blocking"
        same = next((q for q in out if q.name == name and q.section == r["section"] and abs(q.length_in - r["cut_length_in"]) < 1e-6), None)
        if same:  # bent and field rafters are the same piece
            same.ids += ids
            same.qty += r["qty_per_module"]
            same.roles.append(role)
            continue
        out.append(P(code=LETTERS[len(out)], name=name, section=r["section"], length_in=r["cut_length_in"], qty=r["qty_per_module"], ids=ids, roles=[role],
                     lines=lines, cuts=r["cuts"], stock_ft=r["stock_ft"]))
    return out


def hardware_codes(p: P, g: P, q: P) -> list[P]:
    """One code number for each fastener, connector and racking part, with the count for one canopy (no spares)."""
    f, fd, cn, r = p.frame, p.foundation, p.connectors, p.rail
    d = frac(f.brace_bolt_dia_in)
    rows = [(f"bolt_{ln:g}", f"Hex bolt {d} x {frac(ln)} in", n) for ln, n in q.bolts_by_length.items()]
    rows += [
        ("nut", f"Heavy hex nut {d} in", q.nuts),
        ("washer", f"Round washer {d} in", q.round_washers),
        ("plate", "Plate washer 3 x 3 in", q.plate_washers),
        ("sds", f"{f.rafter_post_screw} screw, 1/4 x {frac(f.rafter_post_screw_length_in)} in", q.sds_rafter + q.sds_ply),
        ("sdws", "Structural wood screw, 4 in", q.ply_row_screws + q.block_screws + q.blocking_screws),
        ("nail16", "16d nail, 3-1/2 in", q.nails_16d_rafters + q.nails_16d_blocking),
        ("nail10", "Strap nail, 0.148 x 2-1/2 in", q.strap_nails),
        ("nail_conn", "Connector nail, 1-1/2 in", q.tie_nails),
        ("strap", f"{cn.strap} strap, {cn.strap_length_in} in", q.straps),
        ("tie", f"{f.rafter_tie} hurricane tie", q.ties),
        ("base", f"{f.post_base} post base, with its {cn.mpb_screws} screws", q.bases),
        ("lfoot", "L-foot with T-bolt and nut", q.lfeet),
        ("lag", f"Lag screw {frac(r.lag_dia_in)} x {frac(r.lag_length_in)} in, stainless", q.lfeet),
        ("pad", "Rubber pad, 2 x 4 in", q.lfeet),
        ("rail", f"{r.model} rail, {r.stock_length_in // 12} ft", q.rail_pieces),
        ("splice", "Rail splice", q.rail_splices),
        ("mid", "Mid clamp", q.mid_clamps),
        ("end", "End clamp", q.end_clamps),
        ("lug", "Grounding lug", q.lugs),
        ("cap", "Rail end cap", q.end_caps),
        ("panel", "Solar panel", q.panels),
        ("vertical", f"{fd.rebar_vertical} bar, {frac(foundation.cage(p, g).vertical_len_in)} in", q.rebar_verticals),
        ("rebar_tie", f"{fd.rebar_tie} tie, {fd.rebar_cage_square_in} in square", q.rebar_ties),
        ("tube", f"Form tube, {fd.pier_dia_in} in x {fd.form_tube_length_in} in", q.posts),
        ("paver", "Concrete pad, 16 x 16 x 3 in", q.posts),
    ]
    return [P(code=str(i + 1), key=k, name=n, qty=qty) for i, (k, n, qty) in enumerate(rows)]


# ---- the model, staged ------------------------------------------------------------------------------------------

def stage_of(part: P) -> str | None:
    gr = part.group
    if gr.startswith("bolt:"):
        use = gr[5:]
        return "block" if use in ("Seat block to post", "Foot block to post") else "beambolt" if use == "Beam to post" else "brace_ns" if use.startswith("N-S") else "brace_ew"
    if gr == "panel":
        return "panel_lower" if part.id.startswith("PV1-") else "panel_upper"
    return {"pier": "pier", "base": "base", "screw:base": "post", "post_south": "post", "post_north": "post", "seat_block": "block", "foot_block": "block",
            "beam": "beam", "strap": "strap", "screw:ply": "strap", "rafter_bent": "rafter_bent", "screw:rafter": "screw_rafter", "brace_ns": "brace_ns",
            "brace_ew": "brace_ew", "rafter_field": "rafter_field", "tie": "tie", "blocking_seat": "blocking_seat", "blocking": "blocking", "lfoot": "lfoot",
            "rail": "rail"}.get(gr)


class Kit:
    """Everything the step functions need: parameters, geometry, quantities, codes and the staged model."""

    def __init__(self, p: P, g: P, b: P):
        self.p, self.g, self.b = p, g, b
        self.q = b.quantities
        self.lumber = lumber_codes(p, g, b)
        self.hardware = hardware_codes(p, g, self.q)
        self.hw = {h.key: h for h in self.hardware}
        self.parts = guide_model.build(p, g)
        self.pier = guide_model.pier_parts(p, g, cut=True)
        self.code_of = {i: lc.code for lc in self.lumber for i in lc.ids}

    def lum(self, role: str, line: str = "", which: str = "") -> P:
        """The lumber entry for a role ('beam', 'brace_ns', ...), a post line and, for beams, 'end' or 'middle'."""
        for lc in self.lumber:
            if role in lc.roles or (role == "rafter" and "rafter_bent" in lc.roles):
                if line and lc.lines and line not in lc.lines:
                    continue
                if which and which not in lc.name:
                    continue
                return lc
        raise KeyError((role, line, which))

    def bolt(self, use: str) -> P:
        return self.q.bolts_by_use[use]

    def solids(self, upto: str, new=(), *, small: bool | tuple = False, near=None, only=None, ghost=None, temp: bool | None = None, ground: bool = True):
        """Parts in place once stage `upto` is done. `new`: stages (or a test on a part) to highlight. `small`: include
        fasteners (True, or the groups wanted). `near` = (point, radius): leave out what is farther away. `only`: a test on a part. `ghost`: a test
        for parts to draw faint."""
        cur = STAGES.index(upto)
        is_new = new if callable(new) else (lambda part, _n=set(new): stage_of(part) in _n)
        show_temp = STAGES.index("post") <= cur <= STAGES.index("brace_ew") if temp is None else temp

        def tone(part):
            if part.group == "ground":
                return "ghost" if ground else None
            if part.group == "temp":
                return "temp" if show_temp else None
            st = stage_of(part)
            if st is None or STAGES.index(st) > cur:
                return None
            if part.group.startswith(SMALL) and not (small is True or (small and part.group.startswith(small))):
                return None
            if only and not only(part):
                return None
            if near is not None:
                c, rad = np.asarray(near[0], float), near[1]
                gap = np.maximum(np.maximum(np.asarray(part.lo) - c, c - np.asarray(part.hi)), 0.0)
                if float(np.linalg.norm(gap)) > rad:
                    return None
            if is_new(part):
                return HIGHLIGHT.get(part.tone, part.tone)
            if ghost and ghost(part):
                return "ghost"
            return part.tone

        return guide_model.solids(self.parts, tone)

    def pts(self, *ids) -> np.ndarray:
        return np.vstack([np.vstack([np.vstack(sh) for sh in self.parts[i].shapes]) for i in ids])

    def frame_pts(self) -> np.ndarray:
        g = self.g
        lr = self.p.frame.rafter_length_in
        return np.vstack([self.pts("GROUND"), [(g.post_x[0], g.y_post_s, g.z_post_s_top), (g.post_x[-1], g.y_post_n, g.z_post_n_top)],
                          [g.pt(x, u, 8) for x in (-g.rail_len / 2, g.rail_len / 2) for u in (-g.overhang_panel, lr + g.overhang_panel)]])


@dataclass
class Step:
    stage: str
    title: str
    draw: Callable  # (kit, pic, step) -> None
    do: list[str]
    parts: list[tuple] = field(default_factory=list)  # (quantity, lumber entry or hardware key), consumed in this step
    makes: list[tuple] = field(default_factory=list)  # (quantity, lumber entry) cut or made ready in this step
    extra: list[tuple] = field(default_factory=list)  # (quantity text, description): site materials without a code
    tools: list[str] = field(default_factory=list)
    check: list[str] = field(default_factory=list)
    warn: str = ""
    see: list[tuple] = field(default_factory=list)  # (caption, path from docs/): a drawing to have open beside the picture
    number: int = 0
    image: str = ""


CAM_SW, CAM_NE, CAM_SE, CAM_EAST, CAM_SOUTH, CAM_NORTH, CAM_TOP = (r3.Camera(215, 24), r3.Camera(40, 20), r3.Camera(145, 24), r3.Camera(90, 0),
                                                                    r3.Camera(180, 6), r3.Camera(0, 6), r3.Camera(180, 90))
CAM_UNDER = r3.Camera(35, 9)


def _wrap(s: str, width: int) -> str:
    """Break a name onto two lines at the last comma or space before `width`."""
    if len(s) <= width:
        return s
    cut = max(s.rfind(", ", 0, width), s.rfind(" ", 0, width))
    return s[:cut].rstrip(",") + ("," if s[cut] == "," else "") + "\n" + s[cut + 1:].lstrip()


def _rows(kit: Kit, st: Step) -> list[tuple[str, str, str]]:
    """Parts box rows for a step: (quantity text, code, description)."""
    rows = []
    fitted = {id(key) for _, key in st.parts if not isinstance(key, str)}
    for qty, lc in st.makes:
        if id(lc) in fitted:  # cut and fitted in the same step: one row for the piece, with what is still to cut
            continue
        rows.append((f"{qty}x", lc.code, f"{lc.name}\n{lc.section}, {ftin(lc.length_in)}"))
    cut_now = {id(lc): qty for qty, lc in st.makes}
    for qty, key in st.parts:
        if isinstance(key, str):
            h = kit.hw[key]
            rows.append((f"{qty}x", h.code, _wrap(h.name, 33)))
        elif id(key) in cut_now:
            rows.append((f"{qty}x", key.code, f"{key.name}\n({cut_now[id(key)]} of them still to cut: {ftin(key.length_in)})"))
        else:
            rows.append((f"{qty}x", key.code, key.name))
    for qty, desc in st.extra:
        rows.append((qty, "", _wrap(desc, 39)))
    return rows


def _standard(kit: Kit, pic: Pic, st: Step, title: str = "For this step"):
    pic.header(str(st.number), st.title)
    rows = _rows(kit, st)
    bottom = pic.parts_box(rows, title=title) if rows else 20
    if st.warn:
        pic.warning((W - 400, bottom + 34 + 10 * st.warn.count("\n")), st.warn)
    return bottom


def _bolt_parts(kit: Kit, uses: list[str]) -> list[tuple]:
    """Bolts for the named uses with the nuts and washers they take."""
    by_len: dict[float, int] = {}
    nuts = rounds = plates = 0
    for use in uses:
        bt = kit.bolt(use)
        by_len[bt.length] = by_len.get(bt.length, 0) + bt.qty
        nuts += bt.qty
        rounds += bt.round_washers
        plates += bt.plate_washers
    out = [(n, f"bolt_{ln:g}") for ln, n in sorted(by_len.items())] + [(nuts, "nut")]
    if rounds:
        out.append((rounds, "washer"))
    if plates:
        out.append((plates, "plate"))
    return out


# ---- pictures: foundations ---------------------------------------------------------------------------------------

def _pier_solids(kit: Kit, tones: dict[str, str]) -> list[r3.Solid]:
    """Parts of the single cut-away pier. `tones`: group -> palette name; groups not named are left out."""
    return guide_model.solids(kit.pier, lambda part: tones.get(part.group))


def _draw_setout(kit: Kit, pic: Pic, st: Step):
    g, f = kit.g, kit.p.frame
    _standard(kit, pic, st)
    sol = kit.solids("pier", ghost=lambda part: True)
    for x in g.post_x:
        for y in (g.y_post_s, g.y_post_n):
            sol.append(r3.Solid(f"STAKE{x}{y}", r3.box((x, y, 4), (1, 0, 0), (0, 0, 1), (3, 3, 8)), "mark"))
    ground = kit.pts("GROUND")
    v = pic.view(sol, CAM_TOP, ground, MAIN, margin=40)
    ys, yn, z = g.y_post_s, g.y_post_n, 0.0
    for a, b in zip(g.post_x, g.post_x[1:]):
        pic.dim(v, (a, ys, z), (b, ys, z), (0, 95), ftin(f.bay_in))
    pic.dim(v, (g.post_x[0], ys, z), (g.post_x[0], yn, z), (-95, 0), ftin(g.post_spacing_ns))
    a, b = v.px((g.post_x[0], ys, z)), v.px((g.post_x[-1], yn, z))
    c, d = v.px((g.post_x[0], yn, z)), v.px((g.post_x[-1], ys, z))
    pic.line(a, b, RED, 1.4, "--")
    pic.line(c, d, RED, 1.4, "--")
    diag = math.hypot(g.post_x[-1] - g.post_x[0], g.post_spacing_ns)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    pic.text((mid[0], mid[1] - 46), f"both diagonals {ftin(diag)}", 13, ha="center", color=RED, weight="bold", box=True)
    n0 = v.px((g.post_x[-1] + 50, yn + 20, z))
    pic.arrow((n0[0], n0[1] + 50), (n0[0], n0[1] - 10), GREY, 2.5)
    pic.text((n0[0], n0[1] - 26), "N", 16, ha="center", weight="bold", color=GREY)
    pic.note(v, (g.post_x[1], yn, z), "south line and north line:\ntrue east-west", (30, -70))
    pic.note(v, (g.post_x[2], ys, z), f"stake at each post centre;\nthe {kit.p.foundation.pier_dia_in} in hole goes here", (40, 60))
    lay = kit.p.layout
    lane = lay.module_gap_ft * 12 + 2 * (g.array_w / 2 - g.post_x[-1])
    pic.text((30, H - 40), f"The second canopy stands on the same two lines: {ftin(lane)} from the last post centre of this one to the first post centre of the next.", 12.5, color=BLUE, weight="bold")


def _draw_hole(kit: Kit, pic: Pic, st: Step):
    fd = kit.p.foundation
    _standard(kit, pic, st)
    r, depth = fd.pier_dia_in / 2, fd.pier_depth_in + fd.gravel_base_in
    sol = _pier_solids(kit, {"soil": "soil", "stone": "stone"})
    cam = r3.Camera(180, 10)
    v = pic.view(sol, cam, np.array([(-r - 30, 0, -depth - 8), (r + 30, 30, 4)]), MAIN, margin=14)
    pic.dim(v, (-r, 0, 0), (r, 0, 0), (0, -46), f"{fd.pier_dia_in} in")
    pic.dim(v, (-r, 0, -depth), (-r, 0, 0), (-150, 0), f"{depth} in")
    pic.dim(v, (r, 0, -depth), (r, 0, -depth + fd.gravel_base_in), (150, 0), f"{fd.gravel_base_in} in", text_off=(40, 0))
    pic.note(v, (0, 0, -depth + fd.gravel_base_in / 2), "crushed stone, tamped\nfrom the surface", (60, -90))
    pic.note(v, (-r - 12, 0, 0), "grade", (-50, -40), ha="right")
    pic.text((40, H - 40), f"x {kit.q.posts}", 30, weight="bold")


def _draw_cage(kit: Kit, pic: Pic, st: Step):
    fd, g = kit.p.foundation, kit.g
    cg = foundation.cage(kit.p, g)
    _standard(kit, pic, st)
    sol = _pier_solids(kit, {"rebar_vertical": "steel", "rebar_tie": "steel_new"})
    hs = fd.rebar_cage_square_in / 2
    cam = r3.Camera(205, 16)
    v = pic.view(sol, cam, np.array([(-hs, -hs, cg.vertical_bot), (hs, hs, cg.vertical_top)]), MAIN, margin=12)
    top, zs = cg.vertical_top, cg.tie_z
    pic.dim(v, (-hs, -hs, top), (hs, -hs, top), (0, -50), f"{fd.rebar_cage_square_in} in outside")
    pic.dim(v, (hs, -hs, cg.vertical_bot), (hs, -hs, top), (190, 0), f"{frac(cg.vertical_len_in)} in")
    n_top = fd.rebar_tie_top_count
    pic.dim(v, (-hs, -hs, zs[n_top - 1]), (-hs, -hs, zs[0]), (-120, 0), f"{n_top} ties,\n{fd.rebar_tie_top_spacing_in} in apart")
    pic.dim(v, (-hs, -hs, zs[-1]), (-hs, -hs, zs[n_top - 1]), (-120, 0), f"{len(zs) - n_top} more,\n{fd.rebar_tie_spacing_in} in apart")
    pic.tag(v, (hs - 0.6, -hs + 0.6, (top + cg.vertical_bot) / 2), kit.hw["vertical"].code, (150, 60))
    pic.tag(v, (0, -hs, zs[3]), kit.hw["rebar_tie"].code, (-200, 80))
    pic.note(v, (-hs + 0.6, -hs + 0.6, top), "first tie at the top of the bars;\nties go round the outside", (-70, -90), ha="right")
    pic.text((40, H - 40), f"x {kit.q.posts}", 30, weight="bold")


def _draw_base(kit: Kit, pic: Pic, st: Step):
    fd, g, cn = kit.p.foundation, kit.g, kit.p.connectors
    _standard(kit, pic, st)
    r = fd.pier_dia_in / 2
    sol = _pier_solids(kit, {"soil": "soil", "stone": "stone", "paver": "stone", "rebar_vertical": "steel", "rebar_tie": "steel", "tube": "new", "base": "steel_new",
                             "frame": "temp", "mast": "ghost"})
    cam = r3.Camera(200, 14)
    top = g.z_pier_top
    v = pic.view(sol, cam, np.array([(-r - 30, -6, top - fd.form_tube_length_in - 34), (r + 30, 30, g.z_post_bot + 50)]), MAIN, margin=4)
    pic.dim(v, (r + 0.5, 0, 0), (r + 0.5, 0, top), (170, 0), f"{frac(top)} in above grade", text_off=(72, 0))
    pic.dim(v, (-r - 0.5, 0, top - fd.form_tube_length_in), (-r - 0.5, 0, top), (-190, 0), f"{fd.form_tube_length_in} in")
    pic.tag(v, (-r - 0.5, 0, top - 16), kit.hw["tube"].code, (-70, 40))
    pic.tag(v, (g.post_w / 2 + 0.2, -g.post_w / 2, g.z_post_bot + cn.mpb_sleeve_height_in / 2), kit.hw["base"].code, (150, -30))
    pic.tag(v, (6, -8, -fd.pier_depth_in + fd.rebar_cover_in / 2), kit.hw["paver"].code, (150, 30))
    pic.note(v, (0, -g.post_w / 2 - 0.2, g.z_post_bot), f"standoff plate {frac(kit.p.frame.post_base_standoff_in)} in above\nthe finished concrete", (-270, -60), ha="right")
    pic.note(v, (-r - 18, -g.post_w / 2 - 2, g.z_post_bot + 1.5), "2x4 frame on stakes,\nnot touching the tube", (-60, -190), ha="right")
    pic.note(v, (0, -g.post_w / 2, g.z_post_bot + 40), "4 ft mast: plumb both ways,\nthen lift it out before the pour", (120, -30))
    pic.note(v, (fd.rebar_cage_square_in / 2, -fd.rebar_cage_square_in / 2, top - fd.rebar_top_cover_in), f"bar tops {frac(fd.rebar_top_cover_in)} in below\nthe top of the tube", (190, 60))
    pic.text((40, H - 40), f"x {kit.q.posts}", 30, weight="bold")


def _draw_pour(kit: Kit, pic: Pic, st: Step):
    fd, g = kit.p.foundation, kit.g
    _standard(kit, pic, st)
    r = fd.pier_dia_in / 2
    sol = _pier_solids(kit, {"soil": "soil", "stone": "stone", "paver": "stone", "rebar_vertical": "steel", "rebar_tie": "steel", "tube": "temp", "base": "steel",
                             "frame": "temp", "concrete": "new"})
    cam = r3.Camera(200, 14)
    top = g.z_pier_top
    v = pic.view(sol, cam, np.array([(-r - 30, -6, -fd.pier_depth_in - fd.gravel_base_in - 8), (r + 30, 30, g.z_post_bot + 14)]), MAIN, margin=4)
    pic.note(v, (0, 0, top), "fill and rod the inside of the sleeve:\nconcrete finishes here, 1 in below the standoff plate", (150, -110))
    pic.note(v, (r * 0.6, 0, -fd.pier_depth_in / 2), "vibrate around the cage", (170, 0))
    pic.note(v, (-r, 0, top), "slope the top away from the post", (-60, -70), ha="right")
    pic.text((40, H - 40), f"x {kit.q.posts}", 30, weight="bold")


# ---- pictures: cutting the timber ---------------------------------------------------------------------------------

def _draw_cut_posts(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st, "Cut in this step")
    sol = kit.solids("post", new={"post"}, only=lambda part: part.id in ("PS1", "PN1"), ground=False, temp=False)
    cam = r3.Camera(104, 7)
    v = pic.view(sol, cam, kit.pts("PS1", "PN1"), MAIN, margin=30)
    xe, pw, zb = g.post_x[0] + g.post_w / 2, g.post_w, g.z_post_bot
    for ys, lo, hi in ((g.y_post_s, g.z_post_s_top_low, g.z_post_s_top), (g.y_post_n, g.z_post_n_top_low, g.z_post_n_top)):
        pic.dim(v, (xe, ys - pw / 2, zb), (xe, ys - pw / 2, lo), (-70, 0), ftin(lo - zb))
        pic.dim(v, (xe, ys + pw / 2, zb), (xe, ys + pw / 2, hi), (70, 0), ftin(hi - zb))
    pic.tag(v, (xe, g.y_post_s, zb + 40), kit.lum("post_south").code, (-150, 30), 18)
    pic.tag(v, (xe, g.y_post_n, zb + 60), kit.lum("post_north").code, (150, 30), 18)
    pic.note(v, (xe, g.y_post_n, (g.z_post_n_top + g.z_post_n_top_low) / 2), f"top cut on the roof slope:\n{kit.p.layout.tilt_deg:g} degrees, high side to the north", (60, -70))
    pic.note(v, (xe, g.y_post_s, zb), "square cut;\nno notches anywhere", (40, 60))
    a = v.px((xe, g.y_post_s + 20, zb - 6))
    pic.arrow(a, (a[0] + 90, a[1]), GREY, 2.5)
    pic.text((a[0] + 100, a[1]), "north", 14, color=GREY, weight="bold")


def _draw_cut_rafter(kit: Kit, pic: Pic, st: Step):
    g, f = kit.g, kit.p.frame
    _standard(kit, pic, st, "Cut in this step")
    rid = next(pt.id for pt in kit.parts.values() if pt.group == "rafter_field")
    x = kit.parts[rid].center[0]
    sol = kit.solids("rafter_field", new={"rafter_field"}, only=lambda part: part.id == rid or (part.group == "beam" and part.id[2] == "1"),
                     ghost=lambda part: part.group == "beam", ground=False, temp=False)
    v = pic.view(sol, CAM_EAST, kit.pts(rid), (10, 95, 1150, 560), margin=26)
    rd, c, s = g.rafter_d, math.cos(g.theta), math.sin(g.theta)
    down, up = (s, c), (-s, -c)  # screen directions square to the rafter

    def bottom(y):  # point of the bottom edge above plan position y, and its distance from the low end along that edge
        m = (y - rd / 2 * s) / c
        return g.pt(x, m, -rd / 2), m

    low = g.pt(x, 0, -rd / 2)
    for k, y in enumerate((g.y_seat_n[0], g.y_seat_n[1])):
        q, m = bottom(y)
        d = 40 + 32 * k
        pic.dim(v, low, q, (down[0] * d, down[1] * d), ftin(m))
    pic.dim(v, g.pt(x, 0, rd / 2), g.pt(x, f.rafter_length_in, rd / 2), (up[0] * 40, up[1] * 40), f"{ftin(f.rafter_length_in)}  (trim the stock, both ends square)")
    pic.tag(v, g.pt(x, 60, 0), kit.lum("rafter").code, (0, 120), 18)
    pic.text((40, 640), "Marks are measured along the BOTTOM edge\nfrom the low (south) end.", 13, weight="bold", color=BLUE)
    # the south birdsmouth, enlarged, with its two marks
    qh, mh = bottom(g.y_seat_s[0])
    qs, ms = bottom(g.y_seat_s[1])
    target = tuple((a + b) / 2 for a, b in zip(low, qs))
    near = kit.solids("rafter_field", new={"rafter_field"}, only=lambda part: part.id == rid or (part.group == "beam" and part.id[1:3] == "S1"),
                      ghost=lambda part: part.group == "beam", ground=False, temp=False)
    m = pic.magnify(v, target, near, CAM_EAST, 10.5, (890, 770), 215)
    pic.dim(m, low, qh, (down[0] * 60, down[1] * 60), ftin(mh))
    pic.dim(m, low, qs, (down[0] * 100, down[1] * 100), ftin(ms))
    cs_ = (x, g.y_seat_s[0], g.z_beam_s_top)
    pic.dim(m, cs_, (x, g.y_seat_s[1], g.z_beam_s_top), (0, -70), f"{frac(f.rafter_seat_in)} in level seat")
    pic.dim(m, qh, cs_, (-50, 0), f"{frac(g.birdsmouth_plumb)} in plumb", text_off=(-62, -22))
    pic.text((40, 790), "Birdsmouth: plumb cut against the\nsouth face of the beam, level seat\non its top. Shallow on purpose:\ndo not cut it deeper.", 13)
    pic.text((40, 900), "The north birdsmouth is the same shape.", 13)


def _draw_cut_ns(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st, "Cut in this step")
    show = {"PS1", "PN1", "R02", "KNS1E", "KNN1E"}
    sol = kit.solids("brace_ns", new={"brace_ns"}, only=lambda part: part.id in show or (part.group == "beam" and part.id[2] == "1"),
                     ghost=lambda part: part.group != "brace_ns", ground=False, temp=False)
    cam = r3.Camera(100, 5)
    v = pic.view(sol, cam, kit.pts("PS1", "PN1", "R02"), MAIN, margin=22)
    for line, mid, off, toff in (("S", "KNS1E", (26, 44), (60, -80)), ("N", "KNN1E", (-36, 40), (-70, -40))):
        br = g.brace_ns[line]
        m = next(q for q in g.members if q.id == mid)
        xo = m.p0[0] + 1.75
        pic.dim(v, (xo, *m.p0[1:]), (xo, *m.p1[1:]), off, f"{ftin(br.pattern.overall)} long point")
        pic.tag(v, (xo, (m.p0[1] + m.p1[1]) / 2, (m.p0[2] + m.p1[2]) / 2), kit.lum("brace_ns", line).code, toff, 18)
    bs = g.brace_ns["S"]
    pic.note(v, (g.post_x[0] + g.post_w / 2 + 3.5, bs.b[0], bs.b[1]), f"top end: dapped {frac(bs.pattern.dap)} in deep where it laps the rafter\n({frac(bs.pattern.leaf)} in left), and trimmed flush with the rafter top", (-260, -150))
    pic.text((60, H - 70), "Cutting pattern with every mark: drawing S-8.  Each post takes one brace as drawn and one mirror image:\nthe dapped face always goes against the rafter.", 13)


def _draw_cut_ew(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st, "Cut and make in this step")
    be = g.brace_ew
    for k, (line, cam, post) in enumerate((("S", r3.Camera(188, 8), "PS2"), ("N", r3.Camera(8, 8), "PN2"))):
        i = post[2]
        show = {post, f"KE{line}{i}"}
        blocks = [pt.id for pt in kit.parts.values() if pt.group in ("seat_block", "foot_block") and pt.id[2:4] == f"{line}{i}"]
        sol = kit.solids("brace_ew", new={"brace_ew", "block"}, only=lambda part, _s=show | set(blocks): part.id in _s,
                         ghost=lambda part: part.group.startswith("post"), ground=False, temp=False)
        rect = (10 + 580 * k, 130, 560, 800)
        v = pic.view(sol, cam, kit.pts(post, f"KE{line}{i}"), rect, margin=16)
        m = next(q for q in g.members if q.id == f"KE{line}{i}")
        sgn = -1 if line == "S" else 1
        yo = m.p0[1] + sgn * 1.75
        sx = 1 if cam.right[0] * (m.p1[0] - m.p0[0]) > 0 else -1
        pic.dim(v, (m.p0[0], yo, m.p0[2]), (m.p1[0], yo, m.p1[2]), (sx * 40, 40), ftin(be[line]["length"] + 2 * be.lap))
        pic.tag(v, ((m.p0[0] + m.p1[0]) / 2, yo, (m.p0[2] + m.p1[2]) / 2), kit.lum("brace_ew", line).code, (sx * 70, 90), 18)
        yb = (g.y_post_s if line == "S" else g.y_post_n) + sgn * (g.post_w / 2 + g.seat_block.thick)
        xp = g.post_x[int(i) - 1]
        for kind, z0, z1 in g.seat_block[line].blocks:
            xe = xp - sx * cam.right[0] * g.seat_block.width / 2
            pic.dim(v, (xe, yb, z0), (xe, yb, z1), (-sx * 60, 0), f"{frac(z1 - z0)} in")
            role = "seat_block" if kind == "seat" else "foot_block"
            pic.tag(v, (xp, yb, z1 - 6), kit.lum(role, line).code, (-sx * 120, -50), 16)
            a = v.px((xp, yb, z1 - 6))
            pic.text((a[0] - sx * 120, a[1] - 78), "3 plies", 12, ha="center")
        pic.text((rect[0] + 20, 112), f"{'South' if line == 'S' else 'North'} posts, seen from outside", 14, weight="bold")
    pic.text((60, H - 46), f"Braces: square ends, do not trim the corners.  Blocks: three plies, {bom.BLOCK_SCREWS} screws driven flush from the face that will be outermost, clear of the bolt positions.", 12.5)


# ---- pictures: posts, blocks and beams ------------------------------------------------------------------------------

def _overall(kit: Kit, pic: Pic, upto: str, new, cam=CAM_SW, rect=MAIN, **kw):
    sol = kit.solids(upto, new, **kw)
    return pic.view(sol, cam, kit.frame_pts(), rect, margin=10)


def _draw_stand_posts(kit: Kit, pic: Pic, st: Step):
    g, cn = kit.g, kit.p.connectors
    _standard(kit, pic, st)
    v = _overall(kit, pic, "post", {"post"})
    pic.tag(v, (g.post_x[1], g.y_post_s - g.post_w / 2, 70), kit.lum("post_south").code, (-60, 70), 18)
    pic.tag(v, (g.post_x[2], g.y_post_n - g.post_w / 2, 110), kit.lum("post_north").code, (70, -60), 18)
    pic.note(v, (g.post_x[3], g.y_post_n, g.z_post_n_top), "slope cut up,\nhigh side to the north", (-40, -70), ha="right")
    pic.note(v, (g.post_x[0] + 30, g.y_post_s + 4, 24), "temporary 2x4 braces, two ways,\non the east, west or inner faces, below 4 ft", (20, 130))
    target = (g.post_x[0], g.y_post_s, g.z_post_bot + 3)
    near = kit.solids("post", lambda part: part.group in ("screw:base", "post_south"), small=("screw:base",), near=(target, 22), temp=False)
    m = pic.magnify(v, target, near, r3.Camera(215, 18), 13, (1385, 770), 195)
    pic.note(m, (g.post_x[0] - g.post_w / 2 - 0.3, g.y_post_s, g.z_post_bot + 4), f"all {cn.mpb_screws} screws that come\nwith the base: every face", (-40, -120))


def _draw_marks(kit: Kit, pic: Pic, st: Step):
    g, f = kit.g, kit.p.frame
    _standard(kit, pic, st)
    pw = g.post_w
    xe = g.post_x[0] + pw / 2
    be, bs, bn = g.brace_ew, g.brace_ns["S"], g.brace_ns["N"]
    sol = kit.solids("post", only=lambda part: part.id in ("PS1", "PN1"), ground=False, temp=False)
    marks = []
    for line, yp, zb, ns in (("S", g.y_post_s, g.z_beam_s_bot, bs), ("N", g.y_post_n, g.z_beam_n_bot, bn)):
        zs = [zb, *g.seat_block[line].bolts_z, ns.z_post, be[line]["z_post"]]
        marks.append((line, yp, zb, zs))
        for k, z in enumerate(zs):
            sol.append(r3.Solid(f"MARK{line}{k}", r3.box((g.post_x[0], yp, z), (1, 0, 0), (0, 0, 1), (pw + 0.3, pw + 0.3, 0.6 if k == 0 else 0.3)), "mark"))
    z_lo = min(be["S"]["z_post"], be["N"]["z_post"]) - 16
    focus = np.array([(xe, g.y_post_s - pw / 2 - 105, z_lo), (xe, g.y_post_n + pw / 2 + 105, g.z_post_n_top + 6)])
    v = pic.view(sol, r3.Camera(96, 4), focus, (10, 95, W - 20, 800), margin=2)
    what = ["seat-block bolt", "seat-block bolt", "north-south brace bolts\n(centre of the pair)", "east-west brace bolts\n(centre of the pair)"]
    for line, yp, zb, zs in marks:
        side = -1 if line == "S" else 1
        ha = "right" if side < 0 else "left"
        ye = yp + side * pw / 2
        top = g.z_post_s_top if line == "S" else g.z_post_n_top
        a = v.px((xe, ye, zb))
        pic.text((a[0] + side * 16, a[1] - 13), "LASER LINE = underside of the beam", 12.5, ha=ha, color=RED, weight="bold")
        for k, z in enumerate(zs[1:]):
            a = v.px((xe, ye, z))
            pic.text((a[0] + side * 16, a[1] + (3 if k < 2 else 10)), f"{frac(zb - z)} in down:  {what[k]}", 12, ha=ha, color=BLUE, weight="bold")
        a = v.px((xe, yp + pw / 2, top))
        pic.text((a[0] + side * 16 - (pw * v.scale if side < 0 else 0), a[1]), f"{frac(top - zb)} in up:  post top, high (north) side", 12.5, ha=ha, color=BLUE, weight="bold")
        pic.tag(v, (xe, yp, z_lo + 8), kit.lum("post_south" if line == "S" else "post_north").code, (side * 90, 10), 18)
    a, b = v.px((xe, g.y_post_s + pw / 2, g.z_beam_s_bot)), v.px((xe, g.y_post_n - pw / 2, g.z_beam_n_bot))
    pic.line(a, (b[0], a[1]), RED, 1.2, "--")
    pic.dim_px((b[0] - 30, a[1]), (b[0] - 30, b[1]), (0, 0), f"{ftin(g.z_beam_n_bot - g.z_beam_s_bot)}", RED)
    pic.text((b[0] - 46, (a[1] + b[1]) / 2 + 70), "the north line\nis higher by", 12, ha="right", color=RED)
    pic.text((60, H - 46), f"Foot-block bolts: {frac(max(f.foot_block_bolts_in))} in above and below the centre of the east-west brace bolts.\nSquare every mark round the post. Measure from the laser line, not from the bottom of the post.", 12.5)


def _draw_blocks(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    v = _overall(kit, pic, "block", {"block"})
    pw, bt = g.post_w, g.seat_block.thick
    code = kit.hw[f"bolt_{kit.bolt('Seat block to post').length:g}"].code
    views = (("S", g.y_post_s, -1, r3.Camera(205, 12), (990, 770), g.post_x[1]), ("N", g.y_post_n, 1, r3.Camera(35, 12), (1395, 770), g.post_x[2]))
    for line, yp, sgn, cam, centre, xp in views:
        blocks = g.seat_block[line].blocks
        z_lo, z_hi = min(b[1] for b in blocks), max(b[2] for b in blocks)
        target = (xp, yp + sgn * (pw / 2 + bt / 2), (z_lo + z_hi) / 2)
        rad = (z_hi - z_lo) / 2 + 7
        near = kit.solids("block", {"block"}, small=("bolt:",), near=(target, rad + 6), temp=False)
        m = pic.magnify(v, target, near, cam, rad, centre, 185)
        yf = yp + sgn * (pw / 2 + bt)
        zb = g.z_beam_s_bot if line == "S" else g.z_beam_n_bot
        zs = g.seat_block[line].bolts_z
        side = -1 if line == "S" else 1
        pic.tag(m, (xp, yf, zs[0]), code, (side * 95, -30), 13)
        zf = g.brace_ew[line]["z_post"]
        fo = max(kit.p.frame.foot_block_bolts_in)
        pic.tag(m, (xp, yf, zf - fo), code, (side * 95, 30), 13)
        cap = ("south posts: one block (E),\ntop on the laser line" if line == "S" else
               "north posts: seat block (F) top on the line;\nfoot block (G) centred on the brace mark")
        pic.text((centre[0], centre[1] + 208), cap, 12, ha="center", weight="bold")
        _ = zb
    pic.note(v, (g.post_x[0], g.y_post_s - pw / 2 - bt, g.z_beam_s_bot - 12), "blocks on the OUTER face of every post,\ncentred on the face", (-60, -330))
    pic.text((30, H - 60), "Leave the middle of each foot block clear:\nthe two east-west brace bolts go there later.", 12.5, box=True)


def _draw_beams(kit: Kit, pic: Pic, st: Step):
    g, f = kit.g, kit.p.frame
    _standard(kit, pic, st)
    v = _overall(kit, pic, "beam", {"beam"})
    ys = g.y_beam_s - g.beam_w / 2
    zb = g.z_beam_s_top - g.beam_d / 2
    pic.tag(v, ((g.post_x[0] + g.post_x[1]) / 2, ys, zb), kit.lum("beam", which="end").code, (-40, 110), 18)
    pic.tag(v, ((g.post_x[1] + g.post_x[2]) / 2, ys, zb), kit.lum("beam", which="middle").code, (-40, 110), 18)
    pic.tag(v, ((g.post_x[2] + g.post_x[3]) / 2, ys, zb), kit.lum("beam", which="end").code, (-40, 110), 18)
    pic.note(v, (g.post_x[1], ys, g.z_beam_s_top), "plies butt on the centreline\nof each interior post", (-120, -150))
    pic.note(v, (g.beam_breaks[0], ys, g.z_beam_s_top), f"beam runs {frac(g.beam_end_ext)} in past\nthe centre of the end post", (-40, -110), ha="right")
    pic.note(v, ((g.post_x[2] + g.post_x[3]) / 2, g.y_beam_n - g.beam_w / 2, g.z_beam_n_top), f"{f.beam_plies} plies, one at a time,\nclamped to the posts", (60, -90))
    pic.text((60, H - 36), "Each beam sits on the seat blocks, on the outer face of the posts. Screw the plies together: two rows, 16 in apart, from both faces.", 12.5)


def _draw_strap(kit: Kit, pic: Pic, st: Step):
    g, f, cn = kit.g, kit.p.frame, kit.p.connectors
    _standard(kit, pic, st)
    xj, yb, zb = g.post_x[1], g.y_beam_s, g.z_beam_s_top - g.beam_d / 2
    yo, yi = yb - g.beam_w / 2, yb + g.beam_w / 2
    target = (xj, yb, zb)
    sds = kit.hw["sds"].code
    for k, (cam, name) in enumerate(((r3.Camera(186, 7), "OUTER face (seen from the south)"), (r3.Camera(354, 7), "INNER face (seen from under the roof)"))):
        near = kit.solids("strap", {"strap"}, small=("strap", "screw:ply", "bolt:Seat", "bolt:Foot"), near=(target, 30), temp=False)
        rect = (10, 130 + 420 * k, 1150, 400)
        v = pic.view(near, cam, np.array([(xj - 22, yo, zb - 9), (xj + 22, yi, zb + 9)]), rect, margin=3)
        pic.text((30, rect[1] + 6), name, 14, weight="bold")
        if k == 0:
            xs = f.beam_end_ply_screws_outer_x_in
            pic.tag(v, (xj - 9, yo, zb), kit.hw["strap"].code, (-60, 120), 15)
            for sx in (-1, 1):
                for q, dx in enumerate(xs):
                    pic.dim(v, (xj, yo, zb + 6.2), (xj + sx * dx, yo, zb + 6.2), (0, -22 - 26 * q), f"{frac(dx)} in")
            pic.dim(v, (xj - 13, yo, zb), (xj - 13, yo, zb + f.beam_end_ply_screw_z_in), (-190, 0), f"{frac(f.beam_end_ply_screw_z_in)} in")
            pic.dim(v, (xj - 13, yo, zb - f.beam_end_ply_screw_z_in), (xj - 13, yo, zb), (-190, 0), f"{frac(f.beam_end_ply_screw_z_in)} in")
            pic.tag(v, (xj + xs[-1], yo, zb - f.beam_end_ply_screw_z_in), sds, (110, 60), 15)
            pic.note(v, (xj, yo, zb - 5.6), "butt joint, on the\npost centreline", (-50, 80), ha="right")
            pic.note(v, (xj + 16, yo, zb), f"{cn.strap_nails_per_side} nails each side of the joint:\nevery hole but the one nearest it", (120, -70))
        else:
            xs = f.beam_end_ply_screws_inner_x_in
            for sx in (-1, 1):
                for q, dx in enumerate(xs):
                    pic.dim(v, (xj, yi, zb + 6.2), (xj + sx * dx, yi, zb + 6.2), (0, -22 - 26 * q), f"{frac(dx)} in")
            pic.tag(v, (xj - xs[-1], yi, zb - f.beam_end_ply_screw_z_in), sds, (70, 70), 15)
            pic.note(v, (xj, g.y_post_s + g.post_w / 2, zb - 2), "post", (0, 90), ha="left")
    pic.text((60, H - 30), "Strap first, then these screws, then drill for the beam bolts. Low-speed drill; heads bedded, not sunk.", 12.5)


def _draw_beam_bolts(kit: Kit, pic: Pic, st: Step):
    g, f = kit.g, kit.p.frame
    _standard(kit, pic, st)
    yo, zb = g.y_beam_s - g.beam_w / 2, g.z_beam_s_top - g.beam_d / 2
    code = kit.hw[f"bolt_{kit.bolt('Beam to post').length:g}"].code
    cam = r3.Camera(190, 8)
    sp = f.beam_bolt_spacing_in
    for k, (xp, name) in enumerate(((g.post_x[1], "Interior post: two beam ends, a row for each"), (g.post_x[0], "End post: one row on the post centreline"))):
        target = (xp, g.y_beam_s, zb)
        near = kit.solids("beambolt", {"beambolt"}, small=("strap", "screw:ply", "bolt:Beam"), near=(target, 26), temp=False)
        rect = (10 + 580 * k, 150, 560, 640)
        v = pic.view(near, cam, np.array([(xp - 13, yo, zb - 10), (xp + 13, g.y_post_s, zb + 10)]), rect, margin=3)
        pic.text((rect[0] + 14, 124), name, 13.5, weight="bold")
        dxs = (-g.beam_bolt_end_dist_interior, g.beam_bolt_end_dist_interior) if k == 0 else (0.0,)
        pic.dim(v, (xp + dxs[-1], yo, zb - sp / 2), (xp + dxs[-1], yo, zb + sp / 2), (170, 0), f"{frac(sp)} in")
        if k == 0:
            pic.dim(v, (xp + dxs[0], yo, zb + sp / 2 + 2.6), (xp + dxs[1], yo, zb + sp / 2 + 2.6), (0, -44), f"{frac(abs(dxs[0]))} in each side of the joint")
            pic.note(v, (xp + 8, yo, zb), f"bolts {frac(sp / 2 - kit.p.connectors.strap_width_in / 2)} in above and\nbelow the strap's edges", (40, 150))
        pic.tag(v, (xp + dxs[0], yo - 0.8, zb - sp / 2), code, (-110, 110), 15)
    pic.text((60, H - 150), "Plate washer under the head and under the nut, set square to the beam.\nHead on the beam, nut on the inner face of the post.\nSwab each hole with preservative before the bolt goes in.", 13)


def _draw_measure(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st, "Cut in this step")
    rid = next(pt.id for pt in kit.parts.values() if pt.group == "rafter_field")
    x = kit.parts[rid].center[0]
    show = {"PS1", "PN1", rid}
    sol = kit.solids("rafter_field", lambda part: part.id == rid, only=lambda part: part.id in show or part.id[2:3] == "1" and part.group in ("beam", "seat_block", "foot_block"),
                     ground=False, temp=False)
    v = pic.view(sol, CAM_EAST, kit.pts("PS1", "PN1", rid), MAIN, margin=26)
    c, s, rd = math.cos(g.theta), math.sin(g.theta), g.rafter_d
    ys, yn = g.y_seat_s[0], g.y_seat_n[0]
    zl = g.z_beam_s_top - 22
    a, b = v.px((x, yn, g.z_beam_n_bot)), v.px((x, yn, zl))
    pic.line(a, b, RED, 1.3, "--")
    a, b = v.px((x, ys, g.z_beam_s_bot)), v.px((x, ys, zl))
    pic.line(a, b, RED, 1.3, "--")
    pic.dim(v, (x, ys, zl), (x, yn, zl), (0, 30), f"{ftin(yn - ys)} level, south face to south face", RED)
    pic.note(v, (x, yn, (g.z_beam_n_bot + zl) / 2), "plumb line from the\nsouth face of the north beam", (50, 30))
    qa = g.pt(x, (ys - rd / 2 * s) / c, -rd / 2)
    qb = g.pt(x, (yn - rd / 2 * s) / c, -rd / 2)
    pic.dim(v, qa, qb, (-s * 170, -c * 170), f"{ftin((yn - ys) / c)} heel to heel along the bottom edge  (level distance x {1 / c:.4f})")
    pic.tag(v, g.pt(x, 100, 0), kit.lum("rafter").code, (60, 80), 18)
    pic.text((60, H - 40), "Measure at every rafter position. Cut the rest of the rafters from the pattern, adjusting the heel-to-heel distance to what was measured.", 12.5)


# ---- pictures: bents, roof framing, racking -------------------------------------------------------------------------

def _draw_bent_rafters(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    v = _overall(kit, pic, "rafter_bent", {"rafter_bent"})
    x0 = g.post_x[0]
    pic.tag(v, g.pt(x0 - g.bent_rafter_offset, 70, g.rafter_d / 2), kit.lum("rafter").code, (-80, -60), 18)
    pic.note(v, g.pt(g.post_x[2] + g.bent_rafter_offset, 100, g.rafter_d / 2), "one rafter on each side of each post,\nbirdsmouths tight on both beams", (40, -100))
    target = (g.post_x[1], g.y_post_s - 2, g.z_beam_s_top + 3)
    near = kit.solids("rafter_bent", {"rafter_bent"}, near=(target, 30), temp=False)
    m = pic.magnify(v, target, near, r3.Camera(215, 22), 17, (1385, 770), 195)
    pic.note(m, (g.post_x[1], g.y_post_s, g.z_post_s_top_low - 0.5), "rafter tops flush with the\nsloped post top", (-150, -120))
    pic.note(m, (g.post_x[1] - g.bent_rafter_offset - 0.75, g.y_seat_s[0], g.z_beam_s_top + 1.2), f"{kit.p.frame.rafter_toe_nails} toe-nails into each\nbeam, in pilot holes", (-60, 110))


def _draw_rafter_screws(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    rp = g.rafter_post
    pw, rd, c = g.post_w, g.rafter_d, math.cos(g.theta)
    xe = g.post_x[0] + pw / 2 + 1.5
    half_v = rd / 2 / c
    cam = CAM_EAST
    for k, (line, yp) in enumerate((("S", g.y_post_s), ("N", g.y_post_n))):
        zc = g.zc(yp)
        target = (xe, yp, zc - 1.5)
        near = kit.solids("screw_rafter", {"screw_rafter"}, small=("screw:rafter",), near=(target, 22), temp=False,
                          only=lambda part, line=line: part.group != "screw:rafter" or (part.post == f"P{line}1" and part.side == "E"))
        rect = (10 + 580 * k, 140, 560, 700)
        v = pic.view(near, cam, np.array([(xe, yp - 9.5, zc - 10.5), (xe, yp + 9.5, zc + 8.5)]), rect, margin=1)
        pic.text((rect[0] + 14, 118), f"{'South' if line == 'S' else 'North'} post, seen from the east", 14, weight="bold")
        z_lo = zc - 12
        for sy in (-1, 1):  # the post behind the rafter
            pic.line(v.px((xe, yp + sy * pw / 2, z_lo)), v.px((xe, yp + sy * pw / 2, g.zc(yp + sy * pw / 2) + half_v)), GREY, 1.2, "--")
        pic.line(v.px((xe, yp, z_lo)), v.px((xe, yp, zc + half_v)), GREY, 0.9, "-.")
        a = v.px((xe, yp, z_lo))
        pic.text((a[0], a[1] + 16), "post centreline", 11, ha="center", color=GREY)
        for q, ln in enumerate(rp.lines):
            y = yp + ln.y
            ztop = g.zc(y) + half_v
            pic.line(v.px((xe, y, ztop)), v.px((xe, y, zc + min(ln.z) - 1.5)), BLUE, 0.9, "--")
            zr = zc + min(min(q_.z) for q_ in rp.lines) - 3.0 - 1.6 * q
            pic.dim(v, (xe, yp, zr), (xe, y, zr), (0, 0), f"{frac(abs(ln.y))} in", text_off=((-44 if ln.y < 0 else 44), 0))
            if (ln.y > 0) == (k == 0) or len(rp.lines) == 1:
                side = 1 if ln.y > 0 else -1
                for j, dep in enumerate(ln.depths):
                    pic.dim(v, (xe, y, ztop), (xe, y, ztop - dep), (side * (70 + 52 * j), 0), f"{frac(dep)} in")
        pic.tag(v, (xe, yp + rp.lines[0 if k == 0 else -1].y, zc + rp.lines[0 if k == 0 else -1].z[0]), kit.hw["sds"].code, (-110 if k == 0 else 110, -70), 15)
    pic.text((40, H - 100), f"{rp.n} screws through each rafter into the post, on {len(rp.lines)} plumb lines. Depths are measured plumb down from the rafter's top edge\non that line, the same on both lines, so the rows follow the slope. No predrilling. Low-speed drill, square to the face,\nuntil the washer head beds and no further. Keep to the marks within 1/8 in.", 12.5)


def _draw_ns_braces(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    v = _overall(kit, pic, "brace_ns", {"brace_ns"})
    pw = g.post_w
    xw = g.post_x[0] - pw / 2 - 3.5
    bs, bn = g.brace_ns["S"], g.brace_ns["N"]
    pic.tag(v, (xw, (bs.a[0] + bs.b[0]) / 2, (bs.a[1] + bs.b[1]) / 2), kit.lum("brace_ns", "S").code, (-70, 40), 18)
    pic.tag(v, (xw, (bn.a[0] + bn.b[0]) / 2, (bn.a[1] + bn.b[1]) / 2), kit.lum("brace_ns", "N").code, (-80, -40), 18)
    foot_code = kit.hw[f"bolt_{kit.bolt('N-S brace pair to south post').length:g}"].code
    top_code = kit.hw[f"bolt_{kit.bolt('N-S brace to rafter, south').length:g}"].code
    cam = r3.Camera(240, 12)
    x1 = g.post_x[1]
    foot = (x1 - pw / 2 - 3.5, bs.a[0], bs.a[1])
    near = kit.solids("brace_ns", {"brace_ns"}, small=("bolt:N-S",), near=(foot, 24), temp=False)
    m = pic.magnify(v, foot, near, cam, 12, (990, 790), 180)
    pic.tag(m, (x1 - pw / 2 - 3.5 - 0.8, bs.a[0], bs.a[1] + 1.5), foot_code, (-90, -60), 14)
    pic.text((990, 790 + 198), f"foot: {kit.p.frame.brace_bolts_per_end} bolts through brace, post and brace", 12, ha="center", weight="bold")
    top = (x1 - pw / 2 - 3.5, bs.b[0], bs.b[1])
    near = kit.solids("brace_ns", {"brace_ns"}, small=("bolt:N-S",), near=(top, 26), temp=False)
    m = pic.magnify(v, top, near, cam, 13, (1395, 760), 180)
    pic.tag(m, (x1 - pw / 2 - 3.5 - 0.8, bs.b[0], bs.b[1]), top_code, (-100, 80), 14)
    pic.text((1395, 760 + 198), f"top: {bs.n_top} bolts (south line),\n{bn.n_top} (north line); nut on the brace", 12, ha="center", weight="bold")
    pic.note(v, (g.post_x[3] + pw / 2 + 3.5, bn.b[0], bn.b[1]), "a pair at every post:\ndapped face against the rafter,\ntop end flush with the rafter top", (-520, -150))


def _draw_ew_braces(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    v = _overall(kit, pic, "brace_ew", {"brace_ew"})
    be = g.brace_ew
    ybr = be["S"]["y"] - 1.75
    m0 = next(q for q in g.members if q.id == "KES1")
    pic.tag(v, ((m0.p0[0] + m0.p1[0]) / 2, ybr, (m0.p0[2] + m0.p1[2]) / 2), kit.lum("brace_ew", "S").code, (-80, 60), 18)
    pic.note(v, (g.post_x[0], ybr, be["S"]["z_post"]), "one brace per post, on the outer face,\nleaning toward the middle of the canopy", (40, 190))
    foot_code = kit.hw[f"bolt_{kit.bolt('E-W brace and block to post').length:g}"].code
    top_code = kit.hw[f"bolt_{kit.bolt('E-W brace to beam').length:g}"].code
    cam = r3.Camera(195, 10)
    x1, sx = g.post_x[1], be.dirs[1]
    foot = (x1, ybr, be["S"]["z_post"])
    near = kit.solids("brace_ew", {"brace_ew"}, small=("bolt:E-W", "bolt:Foot", "bolt:Seat"), near=(foot, 26), temp=False)
    m = pic.magnify(v, foot, near, cam, 13, (990, 790), 180)
    pic.tag(m, (x1, ybr - 0.8, be["S"]["z_post"] + 1.5), foot_code, (90, -70), 14)
    bsp = kit.p.frame.bolt_spacing_in
    pic.text((990, 790 - 216), f"foot: 2 bolts through brace, block and post, {frac(bsp)} in apart,\none above the other, {frac(be.lap)} in from the end of the brace", 12, ha="center", weight="bold", box=True)
    top = (x1 + sx * be["S"]["drop"], ybr, be["S"]["z_beam"])
    near = kit.solids("brace_ew", {"brace_ew"}, small=("bolt:E-W", "strap", "screw:ply"), near=(top, 26), temp=False)
    m = pic.magnify(v, top, near, cam, 13, (1395, 735), 180)
    pic.tag(m, (top[0], ybr - 0.8, top[2]), top_code, (-100, 90), 14)
    pic.text((1395, 735 + 222), f"top: 2 bolts in a row ALONG the brace,\n{frac(be.top_spacing)} in apart, {frac(be.lap)} in from its end;\ncentre {frac(be['S']['drop'])} in (south line) or {frac(be['N']['drop'])} in\n(north line) from the post centre", 11.5, ha="center", weight="bold")
    mn = next(q for q in g.members if q.id == "KEN4")
    pic.tag(v, ((mn.p0[0] + mn.p1[0]) / 2, be["N"]["y"], (mn.p0[2] + mn.p1[2]) / 2 + 3), kit.lum("brace_ew", "N").code, (80, -70), 18)


def _draw_field_rafters(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    v = _overall(kit, pic, "rafter_field", {"rafter_field"})
    xs = g.field_rafter_x
    pic.tag(v, g.pt(xs[0], 80, g.rafter_d / 2), kit.lum("rafter").code, (-50, -90), 18)
    a, b = g.rafter_x[1], g.rafter_x[2]
    pic.dim(v, g.pt(a, 0, g.rafter_d / 2), g.pt(b, 0, g.rafter_d / 2), (0, 60), f"{frac(b - a)} in")
    pic.note(v, g.pt(xs[-1], 120, g.rafter_d / 2), f"{len(xs) // kit.p.frame.bays} between each pair of bents, evenly spaced;\nheel hard against the beam", (40, -110))
    pic.text((30, H - 50), "The temporary post braces are off: all four bents are braced both ways and bolted.", 12.5, box=True)


def _draw_ties(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    x = g.field_rafter_x[1]
    target = (x, g.y_beam_s, g.z_beam_s_top + 1)
    near = kit.solids("tie", {"tie"}, small=("tie",), near=(target, 30), temp=False, ground=False)
    cam = r3.Camera(238, 16)
    v = pic.view(near, cam, np.array([(x - 11, g.y_beam_s - 6, g.z_beam_s_top - 12), (x + 11, g.y_beam_s + 6, g.z_beam_s_top + 12)]), MAIN, margin=1)
    yf = g.y_beam_s - g.beam_w / 2
    pic.tag(v, (x - 1.8, yf - 0.1, g.z_beam_s_top - 2), kit.hw["tie"].code, (-130, 110), 16)
    pic.note(v, (x - 0.9, g.y_beam_s + g.beam_w / 2 - 0.6, g.z_beam_s_top + 3), "a second tie on the\nother face of the beam", (-250, -150), ha="right")
    pic.note(v, (x + 1.6, yf - 0.1, g.z_beam_s_top - 2.6), f"every hole filled:\n{bom.TIE_NAILS} connector nails per tie", (150, 140))
    pic.text((40, H - 40), f"x {len(g.field_rafter_x) * 2}  seats (every field rafter, both beams)", 22, weight="bold")


def _draw_seat_blocking(kit: Kit, pic: Pic, st: Step):
    g, f = kit.g, kit.p.frame
    _standard(kit, pic, st)
    v = _overall(kit, pic, "blocking_seat", {"blocking_seat"})
    m0 = next(q for q in g.members if q.role == "blocking_seat")
    mid = tuple((a + b) / 2 for a, b in zip(m0.p0, m0.p1))
    pic.tag(v, (mid[0], mid[1], mid[2] + 4.6), kit.lum("blocking_seat").code, (-90, -80), 18)
    target = (mid[0], mid[1], mid[2])
    near = kit.solids("blocking_seat", {"blocking_seat"}, small=("tie",), near=(target, 34), temp=False)
    m = pic.magnify(v, target, near, r3.Camera(215, 24), 22, (1385, 770), 195)
    pic.note(m, (mid[0], mid[1] - 0.75, mid[2] - 2), f"{f.seat_blocking_end_nails} toe-nails each end, low down;\n{f.seat_blocking_toe_nails} into the beam top", (-140, 120))
    pic.note(v, (g.post_x[2], g.y_beam_n, g.z_beam_n_top + 9), "a block between every pair of rafters,\nstanding on the beam, on both beam lines", (60, -100))


def _draw_blocking(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    v = _overall(kit, pic, "blocking", {"blocking"})
    rd = g.rafter_d
    x0 = g.rafter_x[0]
    for u in g.blocking_u:
        pic.note(v, g.pt(x0, u, rd / 2), ftin(u), (-18, -60), size=13, ha="center", color=BLUE)
    m0 = next(q for q in g.members if q.role == "blocking")
    mid = tuple((a + b) / 2 for a, b in zip(m0.p0, m0.p1))
    pic.tag(v, g.pt(mid[0], g.blocking_u[0], rd / 2), kit.lum("blocking").code, (60, 130), 18)
    pic.note(v, g.pt(g.post_x[2], g.blocking_u[-1], rd / 2), "two lines of blocks, square to the roof,\nstaggered a rafter thickness so each end\ncan be screwed through the rafter", (80, -120))
    pic.text((30, H - 50), "Measured along the rafter's top edge from its low (south) end.", 12.5, box=True, color=BLUE, weight="bold")


def _draw_lfeet(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    cam = r3.Camera(215, 32)
    v = _overall(kit, pic, "lfoot", {"lfoot"}, cam=cam, small=("lfoot",))
    rd = g.rafter_d
    x0 = g.rafter_x[0]
    for u in g.rail_u:
        pic.note(v, g.pt(x0, u, rd / 2), ftin(u), (-18, -60), size=13, ha="center", color=BLUE)
    xm = g.rafter_x[5]
    target = g.pt(xm, g.rail_u[0] + 1, rd / 2 + 1)
    near = kit.solids("lfoot", {"lfoot"}, small=("lfoot",), near=(target, 16), temp=False)
    m = pic.magnify(v, target, near, r3.Camera(215, 26), 7.5, (1385, 770), 195)
    pic.tag(m, g.pt(xm, g.rail_u[0] + 1.8, rd / 2 + 0.3), kit.hw["lfoot"].code, (-120, -90), 15)
    pic.tag(m, g.pt(xm, g.rail_u[0] + 2.4, rd / 2 + 0.3), kit.hw["lag"].code, (120, -110), 15)
    pic.note(m, g.pt(xm, g.rail_u[0] + 3.2, rd / 2), "pad under the foot; lag in the\ncentre of the rafter edge", (-110, 120))
    pic.text((30, H - 50), "Rail centres, measured along the rafter's top edge from its low (south) end. One L-foot on every rafter at every line.", 12.5, box=True, color=BLUE, weight="bold")


def _draw_rails(kit: Kit, pic: Pic, st: Step):
    g = kit.g
    _standard(kit, pic, st)
    cam = r3.Camera(215, 32)
    v = _overall(kit, pic, "rail", {"rail"}, cam=cam, small=("lfoot",))
    r0 = g.rails[0]
    pic.tag(v, (0.0, r0.p0[1], r0.p0[2] + 1.5), kit.hw["rail"].code, (-40, 130), 16)
    pic.dim(v, (r0.p0[0], r0.p0[1], r0.p0[2]), (r0.p1[0], r0.p1[1], r0.p1[2]), (30, 80), ftin(g.rail_len))
    pic.note(v, (g.rails[-1].p1[0], g.rails[-1].p1[1], g.rails[-1].p1[2]), f"{len(g.rails)} rail lines, each from {kit.q.rail_pieces_per_line} lengths\njoined with splices", (-60, -90), ha="right")
    pic.note(v, (g.rails[1].p0[0], g.rails[1].p0[1], g.rails[1].p0[2]), "string each rail straight\nbefore tightening", (-20, -150))


def _draw_panels(row: str):
    def draw(kit: Kit, pic: Pic, st: Step):
        g = kit.g
        _standard(kit, pic, st)
        cam = r3.Camera(215, 32)
        stage = "panel_upper" if row == "upper" else "panel_lower"
        v = _overall(kit, pic, stage, {stage}, cam=cam, small=("lfoot",))
        pv = [q for q in g.panels if q.row == (1 if row == "upper" else 0)]
        pic.tag(v, pv[6 if row == "upper" else 7].center, kit.hw["panel"].code, (-40, -150) if row == "upper" else (80, 170), 16)
        a, b = pv[0].center, pv[1].center
        mid = tuple((p0 + p1) / 2 for p0, p1 in zip(a, b))
        pic.note(v, mid, "mid clamp between panels,\non each rail", (-60, 150) if row == "lower" else (-30, -150))
        e = pv[-1].center
        pic.note(v, (e[0] + g.panel_w / 2, e[1], e[2]), "end clamp\nat each rail end", (60, 60 if row == "upper" else 90))
        if row == "lower":
            pic.note(v, tuple((p0 + p1) / 2 for p0, p1 in zip(pv[5].center, [q for q in g.panels if q.row == 1][5].center)), f"{frac(kit.p.layout.row_gap_in)} in between the rows", (140, -200))
    return draw


def _draw_cover(kit: Kit, pic: Pic, st: Step | None = None):
    g = kit.g
    sol = kit.solids("panel_lower", small=("lfoot",))
    v = pic.view(sol, CAM_SW, kit.frame_pts(), (10, 60, W - 20, H - 80), margin=10)
    ys, z0 = g.y_post_s - 60, 0.0
    pic.dim(v, (-g.rail_len / 2, ys, z0), (g.rail_len / 2, ys, z0), (0, 40), f"{ftin(g.rail_len)} overall")
    x0 = g.post_x[0]
    pic.dim(v, (x0, g.y_post_s - g.post_w / 2, 0), (x0, g.y_post_s - g.post_w / 2, g.z_beam_s_bot), (-60, 0), f"{ftin(g.z_beam_s_bot)} clear\nunder the south beam")
    pic.dim(v, (g.post_x[-1] + g.post_w / 2, g.y_post_n, 0), (g.post_x[-1] + g.post_w / 2, g.y_post_n, g.z_high_edge), (150, 0), f"{ftin(g.z_high_edge)}\nhigh edge")
    pic.text((28, 36), "One canopy, finished", 22, weight="bold")


def _draw_overview_site(kit: Kit, pic: Pic, st: Step | None = None):
    """Both canopies on their east-west line, for the README and the proposal."""
    g = kit.g
    one = kit.solids("panel_lower", ground=False)
    half = (g.array_w + kit.p.layout.module_gap_ft * 12) / 2
    sol = [r3.Solid(f"{so.key}@{side}", [f + np.array([dx, 0.0, 0.0]) for f in so.faces], so.tone, so.smooth) for side, dx in (("W", -half), ("E", half)) for so in one]
    x1, y0, y1 = half + g.array_w / 2 + 60, g.y_post_s - 110, g.y_post_n + 90
    sol.append(r3.Solid("GROUND", r3.box((0, (y0 + y1) / 2, -1.0), (1, 0, 0), (0, 0, 1), (2 * x1, y1 - y0, 2.0)), "ghost"))
    pts = np.array([(sx * x1, y, 0.0) for sx in (-1, 1) for y in (y0, y1)] + [(sx * (half + g.array_w / 2), g.y_post_n, g.z_high_edge) for sx in (-1, 1)])
    v = pic.view(sol, CAM_SW, pts, (10, 70, W - 20, H - 90), margin=10)
    ys = g.y_post_s - 70
    lane = half - g.array_w / 2
    pic.dim(v, (-half - g.array_w / 2, ys, 0), (-lane, ys, 0), (0, 40), f"west canopy, {ftin(g.array_w)}")
    pic.dim(v, (-lane, ys, 0), (lane, ys, 0), (0, 40), f"lane, {ftin(2 * lane)}")
    pic.dim(v, (lane, ys, 0), (half + g.array_w / 2, ys, 0), (0, 40), f"east canopy, {ftin(g.array_w)}")
    pic.text((28, 36), "Both canopies, from the south-west", 22, weight="bold")


def _draw_overview_under(kit: Kit, pic: Pic, st: Step | None = None):
    """One canopy from the north-east and low down: the frame and the room underneath."""
    g = kit.g
    sol = kit.solids("panel_lower")
    v = pic.view(sol, CAM_UNDER, kit.frame_pts(), (10, 60, W - 20, H - 80), margin=10)
    hw, xw = g.post_w / 2, g.post_x[0]
    pic.dim(v, (xw - hw, g.y_post_n, 0), (xw - hw, g.y_post_n, g.z_beam_n_bot), (110, 0), f"{ftin(g.z_beam_n_bot)} clear\nunder the north beam")
    yn = g.y_post_n + 50
    pic.dim(v, (g.post_x[1] + hw, yn, 0), (g.post_x[2] - hw, yn, 0), (0, 36), f"{ftin(g.post_x[2] - g.post_x[1] - g.post_w)} between posts")
    pic.text((28, 36), "One canopy, from the north-east", 22, weight="bold")


# ---- pictures: the parts, laid out ------------------------------------------------------------------------------------

def _lay_flat(shapes: list, axis, depth) -> list:
    """Turn a part so that its length runs left to right and its depth stands up, about its own middle."""
    x = np.asarray(axis, float)
    x = x / np.linalg.norm(x)
    z = np.asarray(depth, float)
    z = z - x * z.dot(x)
    z = z / np.linalg.norm(z)
    y = np.cross(z, x)
    rot = np.array([x, y, z])
    c = np.vstack([np.vstack(sh) for sh in shapes]).mean(axis=0)
    return [[(f - c) @ rot.T for f in sh] for sh in shapes]


def _draw_lumber_sheet(kit: Kit, pic: Pic, st: Step | None = None):
    pic.text((28, 40), "Lumber for one canopy", 22, weight="bold")
    pic.text((28, 72), "Cut lengths. A letter in a yellow square on a step picture means one of these pieces.", 12.5, color=GREY)
    members = {m.id: m for m in kit.g.members}
    cam = r3.Camera(200, 22)
    rows = math.ceil(len(kit.lumber) / 2)
    cw, ch = (W - 40) / 2, (H - 110) / rows
    for i, lc in enumerate(kit.lumber):
        x0, y0 = 20 + cw * (i // rows), 100 + ch * (i % rows)
        m = members[lc.ids[0]]
        shapes = _lay_flat(kit.parts[m.id].shapes, np.subtract(m.p1, m.p0), m.depth_dir)
        sol = [r3.Solid(lc.code, sh, "new") for sh in shapes]
        pts = np.vstack([np.vstack(sh) for sh in shapes])
        iw = min(330.0, 60 + m.length_in * 1.75)
        pic.view(sol, cam, pts, (x0 + 60, y0 + 6, iw, ch - 12), margin=3)
        pic.badge((x0 + 30, y0 + ch / 2), lc.code, 17)
        tx = x0 + 410
        pic.text((tx, y0 + ch / 2 - 13), f"{lc.qty} x  {lc.name}", 14, weight="bold")
        pic.text((tx, y0 + ch / 2 + 12), f"{lc.section},  {ftin(lc.length_in)}   (from {lc.stock_ft} ft stock)", 12.5)


def _icon(kit: Kit, key: str) -> tuple[list, str]:
    """Stand-in shapes for a hardware code, lying along x, and the palette tone."""
    p, g = kit.p, kit.g
    up = (0, 0, 1)

    def pin(length, r, head_r, head_t, hexagon=False):
        return [r3.prism((-head_t, 0, 0), (0, 0, 0), head_r, 6 if hexagon else 16), r3.prism((0, 0, 0), (length, 0, 0), r, 12)]

    if key.startswith("bolt_"):
        return pin(float(key[5:]), 0.375, 0.65, 0.5, True), "steel"
    if key == "nut":
        return [r3.prism((0, 0, 0), (0.65, 0, 0), 0.65, 6)], "steel"
    if key == "washer":
        return [r3.prism((0, 0, 0), (0.15, 0, 0), 1.0, 24)], "steel"
    if key == "plate":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (0.25, 3, 3))], "steel"
    if key == "sds":
        return pin(p.frame.rafter_post_screw_length_in, 0.12, 0.3, 0.18, True), "steel"
    if key == "sdws":
        return pin(4.0, 0.11, 0.26, 0.1), "steel"
    if key.startswith("nail"):
        return pin({"nail16": 3.5, "nail10": 2.5, "nail_conn": 1.5}[key], 0.075, 0.17, 0.05), "steel"
    if key == "strap":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (p.connectors.strap_length_in, 0.08, p.connectors.strap_width_in))], "steel"
    if key == "tie":
        tie = next(pt for pt in kit.parts.values() if pt.group == "tie")
        return _lay_flat(tie.shapes, (1, 0, 0), up), "steel"
    if key == "base":
        return _lay_flat(kit.pier["BASE"].shapes, (1, 0, 0), up), "steel"
    if key == "lfoot":
        return [r3.box((0, 0, 0.125), (1, 0, 0), up, (3.2, 1.5, 0.25)), r3.box((-1.5, 0, 1.5), (1, 0, 0), up, (0.25, 1.5, 3.0))], "steel"
    if key == "lag":
        return pin(p.rail.lag_length_in, 0.15, 0.3, 0.22, True), "steel"
    if key == "pad":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (4, 2, 0.15))], "built"
    if key == "rail":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (40, 1.6, p.rail.height_in))], "rail"
    if key == "splice":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (8, 1.3, 1.8))], "rail"
    if key in ("mid", "end"):
        return [r3.box((0, 0, 0), (1, 0, 0), up, (1.4, 1.6, 0.4)), r3.prism((0, 0, -1.6), (0, 0, 0.6), 0.16, 12), r3.prism((0, 0, 0.2), (0, 0, 0.55), 0.3, 6)] + \
            ([r3.box((0.6, 0, -0.7), (1, 0, 0), up, (0.2, 1.6, 1.4))] if key == "end" else []), "steel"
    if key == "lug":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (1.6, 0.8, 0.7)), r3.prism((0, 0, 0.35), (0, 0, 0.7), 0.2, 6)], "steel"
    if key == "cap":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (0.4, 1.7, p.rail.height_in + 0.1))], "built"
    if key == "panel":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (g.panel_l, g.panel_w, g.panel_t))], "panel"
    if key == "vertical":
        return [r3.prism((0, 0, 0), (foundation.cage(p, g).vertical_len_in, 0, 0), 0.25, 12)], "steel"
    if key == "rebar_tie":
        tie = next(pt for pt in kit.pier.values() if pt.group == "rebar_tie")
        return _lay_flat(tie.shapes, (1, 0, 0), up), "steel"
    if key == "tube":
        return _lay_flat(guide_model.pier_parts(p, g, cut=False)["TUBE"].shapes, (0, 0, 1), (1, 0, 0)), "built"
    if key == "paver":
        return [r3.box((0, 0, 0), (1, 0, 0), up, (16, 16, 3))], "concrete"
    raise KeyError(key)


def _draw_hardware_sheet(kit: Kit, pic: Pic, st: Step | None = None):
    pic.text((28, 40), "Fasteners, connectors and racking for one canopy", 22, weight="bold")
    pic.text((28, 72), "Exact counts, no spares: buy to the bill of materials, which adds them. A number in a red circle on a step picture means one of these.", 12.5, color=GREY)
    cam = r3.Camera(205, 24)
    cols = 3
    rows = math.ceil(len(kit.hardware) / cols)
    cw, ch = (W - 40) / cols, (H - 104) / rows
    for i, h in enumerate(kit.hardware):
        x0, y0 = 20 + cw * (i // rows), 96 + ch * (i % rows)
        shapes, tone = _icon(kit, h.key)
        smooth = h.key not in ("nut", "plate", "strap", "tie", "base", "lfoot", "pad", "rail", "splice", "lug", "cap", "panel", "paver")
        sol = [r3.Solid(f"{h.key}{k}" if h.key in ("mid", "end", "lug") else h.key, sh, tone, smooth and len(sh) > 8) for k, sh in enumerate(shapes)]
        pts = np.vstack([np.vstack(sh) for sh in shapes])
        size = np.ptp(r3.window(cam, pts)[:2])
        iw = float(np.clip(40 + size * 7, 46, 150))
        pic.view(sol, cam, pts, (x0 + 56 + (150 - iw) / 2, y0 + 4, iw, ch - 8), margin=size * 0.04 + 0.05)
        pic.badge((x0 + 28, y0 + ch / 2), h.code, 14)
        pic.text((x0 + 216, y0 + ch / 2), _wrap(f"{h.qty:,} x  {h.name}", 38), 11.5)


# ---- the steps ------------------------------------------------------------------------------------------------------------

def steps(kit: Kit) -> list[Step]:
    p, g, q, b = kit.p, kit.g, kit.q, kit.b
    f, fd, cn, lay = p.frame, p.foundation, p.connectors, p.layout
    cg = foundation.cage(p, g)
    L, hole = kit.lum, f.brace_bolt_dia_in + 1 / 16
    diag = math.hypot(g.post_x[-1] - g.post_x[0], g.post_spacing_ns)
    conc = next(it for it in b["items"] if it["item"].startswith("Concrete"))["qty_per_module"]
    rp, be, bs, bn = g.rafter_post, g.brace_ew, g.brace_ns["S"], g.brace_ns["N"]
    post_s, post_n, rafter = L("post_south"), L("post_north"), L("rafter")
    n_bent, n_field = len(g.bent_rafter_x), len(g.field_rafter_x)
    blocks = [lc for lc in kit.lumber if set(lc.roles) & {"seat_block", "foot_block"}]
    lane_posts = lay.module_gap_ft * 12 + 2 * (g.array_w / 2 - g.post_x[-1])
    overall_posts = g.site_length - 2 * (g.array_w / 2 - g.post_x[-1])
    heel = (g.y_seat_n[0] - g.y_seat_s[0]) / math.cos(g.theta)
    tie_gap = brace_tie_gap(p, g)
    ns_first = 2  # north-south braces cut as patterns for each post line (one of each hand) before the rest
    s8 = ("Drawing S-8: cutting patterns for the braces", "../cad/drawings/S8_brace_patterns.png")
    s7 = ("Drawing S-7: beam line, strap, screws and the east-west brace", "../cad/drawings/S7_beam_line_detail.png")
    marks_txt = {}
    for ln_, zb_, ns_ in (("S", g.z_beam_s_bot, bs), ("N", g.z_beam_n_bot, bn)):
        seat = " and ".join(frac(zb_ - z) for z in g.seat_block[ln_].bolts_z)
        marks_txt[ln_] = (f"seat-block bolts {seat} in; centre of the north-south brace bolts {frac(zb_ - ns_.z_post)} in; "
                          f"centre of the east-west brace bolts {frac(zb_ - be[ln_]['z_post'])} in")
    drill = f"Drill {frac(hole)} in holes for the {frac(f.brace_bolt_dia_in)} in bolts, with a drill guide so the hole runs true. Swab each hole with preservative before the bolt goes in."
    snug = "Snug every nut until the washer just beds. Do not crush the wood."
    out = [
        Step("Foundations", "Set out the post centres", _draw_setout,
             ["Stake the south post line true east-west. Magnetic north is about 6 degrees west of true here.",
              f"Set the north line {ftin(g.post_spacing_ns)} from it. Mark {f.bays + 1} post centres on each line, {ftin(f.bay_in)} apart.",
              f"Square it: measure both corner-to-corner diagonals. Each must be {ftin(diag)}.",
              "Set batter boards and strings outside the work, so the centres can be found again after drilling.",
              (f"Both canopies stand on the same two lines. From the last post centre of one to the first of the next: {ftin(lane_posts)} (that leaves the {lay.module_gap_ft} ft lane between the panels). "
               f"First post centre to last, both canopies: {ftin(overall_posts)}. Set out both from one pair of strings if the piers are poured together.")],
             extra=[(str(q.posts), "stakes at the post centres"), ("", "batter boards, string, 100 ft tape")],
             tools=["laser or builder's level", "100 ft tape", "string and batter boards"],
             check=["Both diagonals equal within 1/4 in, post spacing within 1/4 in. The cast-in post bases fix the posts: nothing can be adjusted later."]),
        Step("Foundations", "Drill the holes and tamp the stone", _draw_hole,
             [f"Drill {q.posts} holes, {fd.pier_dia_in} in across and {fd.pier_depth_in + fd.gravel_base_in} in deep. Clean out loose soil from the surface.",
              f"Widen the top of each hole by hand now, so that the {fd.form_tube_length_in} in form tube of step 4 will slide in: loose soil must not fall on the stone later.",
              f"Tamp {fd.gravel_base_in} in of crushed stone into the bottom with a long-handled tamper.",
              "Cover every open hole with plywood until it is poured."],
             extra=[(f"{fd.gravel_base_in} in", "crushed stone in each hole")],
             tools=[f"skid steer with a {fd.pier_dia_in} in auger and extension", "long-handled tamper"],
             check=[f"The centre of each hole within 3/4 in of its mark: the top of the pier has to hold a {cn.mpb_pedestal_square_in} in square centred on the post. Widen a hole that has wandered, by hand, on the short side.",
                    "If a hole takes water or shows fill, stop and call the engineer."],
             warn="Nobody goes into a hole."),
        Step("Foundations", "Tie the cages", _draw_cage,
             [f"For each pier tie {len(cg.tie_z)} square ties round the outside of {fd.rebar_vertical_count} upright bars: one upright in each corner, the rest between.",
              f"First tie at the top of the bars, then {fd.rebar_tie_top_count - 1} more {fd.rebar_tie_top_spacing_in} in apart, then the rest {fd.rebar_tie_spacing_in} in apart.",
              "If the inspector wants the cages used as grounding electrodes, clamp a 6 AWG bare copper tail to one cage per canopy now, with a clamp listed for rebar in concrete, and bring the tail out above grade. Tie wire is not a connection.",
              f"The counts in the box are for all {q.posts} cages: {fd.rebar_vertical_count} bars and {len(cg.tie_z)} ties in each.",
              f"Now also cast the {q.posts} concrete pads the cages will stand on (step 4): 16 x 16 in and {fd.rebar_cover_in} in thick, from bagged concrete, in a form {fd.rebar_cover_in} in deep. A 2x4 on edge is 3-1/2 in: too deep. Give them a week before they are lowered in."],
             parts=[(q.rebar_verticals, "vertical"), (q.rebar_ties, "rebar_tie")],
             extra=[("", "tie wire"), ("", "bagged concrete for the pads")],
             tools=["tie wire and pliers", "a form 3 in deep and 16 in square inside"]),
        Step("Foundations", "Set the form tube, the cage and the post base", _draw_base,
             [(f"Before any base is cast in: try the foot of every post in a loose base, on the ground. The sleeve is 7-9/16 in inside and a wet 8x8 can be 7-5/8 in. "
               f"Plane the bottom 8 in of a tight post to {frac(g.post_w)} in and brush preservative on the planed faces."),
              f"Cut the form tubes {fd.form_tube_length_in} in long. Set one in the widened top of each hole, its top level at {frac(g.z_pier_top)} in above grade. Brace it. Level all {q.posts} tube tops to each other. Rod crushed stone into the gap round the tube.",
              f"Lower the concrete pad onto the stone on two cords, flat and centred, and pull the cords out. Lower the cage in next, onto the pad, so the bars stop {fd.rebar_cover_in} in above the stone. It will not pass the base afterwards.",
              ("Stake a 2x4 frame over the hole, not touching the tube. Hang the post base from it, screwed through the form-board holes in its flanges: exactly on the string lines, square to them, standoff plate "
              f"{frac(f.post_base_standoff_in)} in above the finished concrete."),
              f"Centre the cage on the base, not on the hole, and tie it to the frame: bar tops {frac(fd.rebar_top_cover_in)} in below the top of the tube.",
              ("Stand a 4 ft length of 8x8 in the base as a mast and fix it with two of the base's screws. Plumb it both ways, brace the base (not the mast), check again. "
              "Then take the screws out and lift the mast out.")],
             parts=[(q.posts, "tube"), (q.posts, "paver"), (q.bases, "base")],
             extra=[("1", "4 ft mast cut from an 8x8, used at each pier in turn")],
             tools=["4 ft level", "string lines", "2x4s and stakes"],
             check=["Before the truck comes, every base: position within 1/8 in, square to the lines, level, at height, and plumb within 1/16 in on a 4 ft level both ways with the mast in.",
                    "The base goes in before the pour. Its code report does not allow it to be pushed into wet concrete."]),
        Step("Foundations", "Pour the piers", _draw_pour,
             [f"Pour {fd.concrete_fc_psi} psi air-entrained concrete: about {conc:g} cubic yards for one canopy, with allowance.",
              "Vibrate around the cage and the base. Fill and rod the inside of the base's sleeve: the concrete there finishes 1 in below the standoff plate.",
              "Slope the pier top away from the post. Put the mast back for a moment and check each base against the strings and for plumb while the concrete is wet.",
              "Cure a week before loading; keep it damp or covered. Take the 2x4 frames off the next day.",
              "Shoot the level of all standoff plates and write the differences on the piers. The bases cannot be shimmed, so each post is cut to suit."],
             extra=[(f"{conc:g} yd3", f"concrete, {fd.concrete_fc_psi} psi, air-entrained")],
             tools=["concrete vibrator", "level"],
             check=["All bases still on the strings and plumb after the pour."]),
        Step("Cut the timber", "Cut the posts", _draw_cut_posts,
             [f"Cut each post to length with its top on the roof slope: {lay.tilt_deg:g} degrees, high side to the north.",
              "Use the difference written on each pier: a pier that finished high gets a shorter post, a low pier a longer one. Take the difference at the square bottom end, never at the sloped top.",
              "No notches. Do not mark bolt positions yet.",
              "Flood every cut end with copper naphthenate preservative. This matters more than anything else for how long the frame lasts."],
             makes=[(post_s.qty, post_s), (post_n.qty, post_n)],
             tools=["beam saw or circular saw and handsaw", "preservative and brush"]),
        Step("Cut the timber", "Cut one pattern rafter", _draw_cut_rafter,
             ["Check the 2x and 4x lumber is dry: 19 % moisture or less on a pin meter. If it is wetter when it is time to drill, stop and ask the engineer.",
              f"Trim every rafter to {ftin(f.rafter_length_in)} exactly, both ends square.",
              f"Cut ONE pattern rafter from the marks in the picture and try it on two offcuts set at the drawn beam spacing: {ftin(heel)} between the two heel cuts, along the rafter's bottom edge.",
              "Leave the birdsmouths of the others until the beams are up, so they are cut to the spacing actually built. If the built spacing differs from the drawing, fit the pattern rafter last, where it sits best.",
              "Keep the three kinds of structural screw in separate marked buckets from now on: the ones that come with the post bases, the Simpson SDS screws (rated joints only) and the ordinary structural wood screws."],
             makes=[(1, rafter)],
             tools=["moisture meter with insulated pins", "circular saw", "handsaw for the inside corner"]),
        Step("Cut the timber", "Cut the north-south braces", _draw_cut_ns,
             ["Cut to drawing S-8, shown under the picture: it has the shoulder, the dap and the hole marks. The lengths in the picture are to the long point.",
              f"Dap the lapped face {frac(bs.pattern.dap)} in deep with several saw kerfs, then chisel flat. That leaves {frac(bs.pattern.leaf)} in.",
              f"Each post takes one brace as drawn and one mirror image. Cut only {2 * ns_first} now: one of each hand for each post line. The other {L('brace_ns', 'S').qty + L('brace_ns', 'N').qty - 2 * ns_first} are cut in step 19, after these have been tried on the first bent.",
              "Preservative on every cut and dap."],
             makes=[(ns_first, L("brace_ns", "S")), (ns_first, L("brace_ns", "N"))],
             tools=["circular saw", "chisel and mallet", "drawing S-8"], see=[s8]),
        Step("Cut the timber", "Cut the east-west braces and make the post blocks", _draw_cut_ew,
             ["East-west braces: square ends. Do not trim the corners: the bolts need the end distance.",
              (f"Before cutting the south braces, measure a hurricane tie. The part that nails to the beam face is drawn reaching {frac(cn.h10a_flange_in)} in to each side of the rafter, "
               f"and the top of a south brace ends {frac(tie_gap)} in from the rafter. If the tie reaches more than {frac(tie_gap - TIE_ROOM)} in, stop and ask before cutting."),
              "On the south posts the seat block and the foot block are one long piece (E). On the north posts they are two (F above, G below).",
              (f"Post blocks: screw {f.seat_block_plies} plies together with {bom.BLOCK_SCREWS} structural screws, driven flush from the face that will be outermost and clear of the bolt positions. "
              "Nothing may stand proud of the face that beds on the post: check the back of each block. A 4 in screw stops short of it; if a point shows, a longer screw was used: take it out."),
              "Preservative on every cut end."],
             makes=[(L("brace_ew", "S").qty, L("brace_ew", "S")), (L("brace_ew", "N").qty, L("brace_ew", "N")), *[(lc.qty, lc) for lc in blocks]],
             parts=[(q.block_screws, "sdws")],
             tools=["circular saw", "low-speed drill"]),
        Step("Posts", "Stand the posts", _draw_stand_posts,
             ["Look up first: no overhead line within reach of the machine or of a post on its hook.",
              "Rig each post with a choker above its middle so that it hangs plumb, slope cut up, with a tag line. Lift it, turn the high side of the cut to the north, lower it into its base. Guide it with the tag line, and by hand only once the foot is inside the sleeve.",
              "Plumb both ways. Brace to stakes with 2x4s in two directions, fixed to the east, west or inner face, below 4 ft. The outer face and the upper side faces must stay clear. Run the braces of the two middle posts along the post line, not into the bay, so that the lift can drive between the two lines of posts.",
              f"With the sling still on, drive the base's screws on two adjacent faces. Release the lift, then drive the rest: all {cn.mpb_screws}, low-speed drill, no predrilling."],
             parts=[(post_s.qty, post_s), (post_n.qty, post_n)],
             extra=[(str(cn.mpb_screws * q.posts), f"screws that come with the bases ({cn.mpb_screws} per post)"), ("", "2x4s and stakes for the temporary braces")],
             tools=["telehandler, or skid steer with a lifting jib (about 12 ft of hook height)", "slings and a tag line", "low-speed drill", "4 ft level"],
             check=["Posts plumb within 1/4 in over their height."],
             warn="The posts weigh 250 to 330 lb.\nNobody under the load."),
        Step("Posts", "Mark the posts from one laser line", _draw_marks,
             [f"Set the laser to the underside of the south beam: {ftin(g.z_beam_s_bot - g.z_post_bot)} above the standoff plate on the post with the highest base. Mark that line on every south post.",
              f"The north row's line is {ftin(g.z_beam_n_bot - g.z_beam_s_bot)} higher, from the same set-up.",
              "Measure the other marks up or down from the line on each post, not from the post's bottom. Square each mark round the post.",
              f"South posts, down from the line: {marks_txt['S']}.",
              f"North posts, down from the line: {marks_txt['N']}."],
             tools=["laser level", "square", "tape"],
             check=["One level beam-underside line on each row.",
                    "Each post top finishes flush with the rafter tops, or up to 1/8 in below. Trim a high top now. A top more than 1/8 in low: tell the engineer."]),
        Step("Blocks and beams", "Bolt the blocks to the posts", _draw_blocks,
             ["Tape the top of each block with butyl flashing tape.",
              "Check the moisture of the blocks before drilling: 19 % or less. The same goes for every 2x and 4x piece drilled from here on.",
              ("Clamp each block to the OUTER face of its post (south face of south posts, north face of north posts), centred on the face. "
               f"South posts: the one long block E, top on the laser line. North posts: seat block F, top on the laser line; foot block G, centred on the east-west brace mark, so its top is {frac(g.z_beam_n_bot - g.seat_block['N'].blocks[-1][2])} in below the line."),
              drill,
              f"Seat bolts: {' and '.join(frac(v) for v in f.seat_block_bolts_in)} in below the line. Foot-block bolts: {frac(max(f.foot_block_bolts_in))} in above and below the centre of the east-west brace bolts. Head on the block, nut on the post."],
             parts=[*[(lc.qty, lc) for lc in blocks], *_bolt_parts(kit, ["Seat block to post", "Foot block to post"])],
             extra=[("", "butyl flashing tape"), ("", "preservative for the holes")],
             tools=["bar clamps", "1/2 in drill, ship auger bit and drill guide", "impact wrench", "moisture meter"]),
        Step("Blocks and beams", "Lift the beam plies and screw them together", _draw_beams,
             ["Measure the post spacing at beam height and cut the beam plies to it.",
              f"Lift the first ply onto the seat blocks of one bay and clamp it to the posts; then the second and the third. Plies butt on the centreline of the interior posts and run {frac(g.beam_end_ext)} in past the centre of the end posts.",
              (f"Screw the plies together with the ordinary structural wood screws: two rows, about {frac(g.beam_d / 4)} in from the top and bottom edges, a screw every 16 in, from both faces. "
               "Preservative on every cut end first."),
              (f"Keep these screws out of the places that are drilled or screwed later (drawing S-7, under the picture): within {frac(max(f.beam_end_ply_screws_inner_x_in) + 3)} in of a butt joint or a post centreline; "
               f"and from {frac(be['S']['drop'] - 6)} to {frac(be['S']['drop'] + 6)} in from each post centre on the south beam, {frac(be['N']['drop'] - 6)} to {frac(be['N']['drop'] + 6)} in on the north beam, on the side the brace leans to.")],
             parts=[(L("beam", which="end").qty, L("beam", which="end")), (L("beam", which="middle").qty, L("beam", which="middle")), (q.ply_row_screws, "sdws")],
             tools=["scissor lift", "bar clamps", "low-speed drill", "saw"],
             warn="Work above 8 ft from a scissor lift,\nnot from a loader bucket or forks.", see=[s7]),
        Step("Blocks and beams", "Strap and screw each beam joint", _draw_strap,
             [f"With the beams still clamped, nail a strap across each butt joint, on the outer face at mid-depth, centred on the joint: {cn.strap_nails_per_side} nails each side, every hole but the one nearest the joint.",
              (f"Then drive {2 * g.ply_screws_per_interface} screws through the plies at each beam end, {frac(f.beam_end_ply_screw_z_in)} in above and below mid-depth: from the outer face at "
              f"{' and '.join(frac(v) for v in f.beam_end_ply_screws_outer_x_in)} in from the joint, from the inner face at {' and '.join(frac(v) for v in f.beam_end_ply_screws_inner_x_in)} in."),
              "Only the Simpson SDS screws here. If an ordinary ply screw of the step before is closer than 3 in to one of these positions, take it out."],
             parts=[(q.straps, "strap"), (q.strap_nails, "nail10"), (q.sds_ply, "sds")],
             tools=["palm nailer", "low-speed 1/2 in drill with a 3/8 in hex driver (not an impact driver)"],
             check=["Strap on every joint before any beam bolt hole is drilled. The strap is what stops a brace pulling a beam end off its bolts."]),
        Step("Blocks and beams", "Bolt the beams to the posts", _draw_beam_bolts,
             [drill,
              (f"{f.beam_bolts_per_end} bolts at each beam end, {frac(f.beam_bolt_spacing_in)} in apart about mid-depth. At a joint, mark them from the strap: "
              f"{frac(f.beam_bolt_spacing_in / 2 - cn.strap_width_in / 2)} in above its top edge and the same below its bottom edge."),
              f"Interior posts: a row for each beam end, {frac(g.beam_bolt_end_dist_interior)} in each side of the joint, no closer. End posts: one row on the post centreline.",
              "Plate washer under the head and under the nut, set square to the beam.",
              "Cover the beam tops and post tops with butyl flashing tape."],
             parts=_bolt_parts(kit, ["Beam to post"]),
             extra=[("", "butyl flashing tape"), ("", "preservative for the holes")],
             tools=["1/2 in drill, ship auger bit and drill guide", "impact wrench"]),
        Step("Blocks and beams", "Measure between the beams and cut the rest of the rafters", _draw_measure,
             [f"At each rafter position measure the level distance between the south faces of the two beams, with a plumb line from the north beam: {ftin(g.y_seat_n[0] - g.y_seat_s[0])} as drawn.",
              f"Multiply by {1 / math.cos(g.theta):.4f} for the distance between the two heel cuts along the rafter's bottom edge: {ftin((g.y_seat_n[0] - g.y_seat_s[0]) / math.cos(g.theta))} as drawn.",
              "Cut the other birdsmouths from the pattern rafter, adjusting the heel-to-heel distance to what was measured. Do not deepen a seat to make a rafter sit.",
              "Preservative on every birdsmouth."],
             makes=[(rafter.qty - 1, rafter)],
             tools=["plumb line", "tape", "circular saw"]),
        Step("Bents", "Clamp and nail the bent rafters", _draw_bent_rafters,
             [("At each pair of posts, clamp a rafter to each side of the two posts: birdsmouths tight on both beams, top edge flush with (or just above) the sloped post tops. "
               "A cleat screwed to the post under each rafter helps."),
              f"Toe-nail each rafter to each beam: {f.rafter_toe_nails} nails in 1/8 in pilot holes, two from each side. The two between the rafters go in through the gap; a palm nailer fits."],
             parts=[(n_bent, rafter), (q.nails_16d_bent_rafters, "nail16")],
             tools=["scissor lift", "bar clamps", "palm nailer"]),
        Step("Bents", "Screw the bent rafters to the posts", _draw_rafter_screws,
             [(f"Mark {len(rp.lines)} plumb lines on each rafter, {frac(abs(rp.lines[0].y))} in either side of the post centreline. To find them, square the post's south face up onto the rafter: "
               f"the lines are {' and '.join(frac(g.post_w / 2 + ln.y) for ln in rp.lines)} in north of it."),
              f"On each line mark {len(rp.lines[0].depths)} screws at {', '.join(frac(v) for v in rp.lines[0].depths)} in, measured plumb down from the rafter's top edge.",
              f"Drive {rp.n} screws through each rafter into the post: {2 * rp.n} at each post. No predrilling, square to the face, low speed, until the washer head beds and no further.",
              "On the north posts the lowest screw passes about 1 in above the top beam bolt: sight it against the bolt before driving."],
             parts=[(q.sds_rafter, "sds")],
             tools=["low-speed 1/2 in drill with a 3/8 in hex driver (not an impact driver)", "square", "level"],
             check=["Every screw within 1/8 in of its mark. The screws must stay 3 in apart, and the top screw has only 1/4 in more than the 4 in of post it needs above it."]),
        Step("Bents", "Fit the north-south braces", _draw_ns_braces,
             [(f"Offer up the {2 * ns_first} pattern braces of step 8 on the first bent. When they fit, cut the other {L('brace_ns', 'S').qty + L('brace_ns', 'N').qty - 2 * ns_first} to match (drawing S-8, under the picture); "
               "if they do not, correct the pattern first."),
              "One brace on each side of each post: foot flat against the post, dapped top lapping the outside of the rafter, top end flush with the rafter top. Nothing may stand above the rafters.",
              "Tape the trimmed top of the leaf and the top of the lap. Clamp.",
              drill,
              f"Foot: {f.brace_bolts_per_end} bolts through brace, post and brace, {frac(f.bolt_spacing_in)} in apart, one above the other, centred on the north-south brace mark of step 11 and on the brace's width.",
              f"Top: through the lap and the rafter at the pattern marks, {bs.n_top} bolts on the south line (in a row along the brace) and {bn.n_top} on the north line (in a row along the rafter). Nut on the brace side.",
              snug],
             makes=[(L("brace_ns", "S").qty - ns_first, L("brace_ns", "S")), (L("brace_ns", "N").qty - ns_first, L("brace_ns", "N"))],
             parts=[(L("brace_ns", "S").qty, L("brace_ns", "S")), (L("brace_ns", "N").qty, L("brace_ns", "N")),
                    *_bolt_parts(kit, ["N-S brace pair to south post", "N-S brace pair to north post", "N-S brace to rafter, south", "N-S brace to rafter, north"])],
             extra=[("", "butyl flashing tape"), ("", "preservative for the cuts and holes")], see=[s8],
             tools=["scissor lift", "24 in bar clamps", "1/2 in drill, ship auger bit and drill guide", "impact wrench"]),
        Step("Bents", "Fit the east-west braces", _draw_ew_braces,
             [f"One brace per post, on the outer face of the beam and the block, leaning toward the middle of the canopy at {be.angle_deg:g} degrees.",
              (f"On the ground, mark the two bolt groups on each brace: each is centred {frac(be.lap)} in from its end of the brace, on the brace's centreline. "
               f"On the beam, mark the top group {frac(be['S']['drop'])} in (south line) or {frac(be['N']['drop'])} in (north line) from the post centre, at the beam's mid-depth. The foot group is on the east-west brace mark of step 11."),
              drill,
              f"Foot: {f.brace_bolts_per_end} bolts through brace, block and post, one above the other and {frac(f.bolt_spacing_in)} in apart, between the two foot-block bolts already in. Plate washer and round washers under the nut, as the bolt table says. Set the two plates plumb: they meet edge to edge, so grind 1/4 in off the meeting edge of one and paint the cut with zinc-rich paint.",
              f"Top: {f.brace_bolts_per_end} bolts through brace and beam, in a row ALONG the brace, {frac(be.top_spacing)} in apart: not one above the other.",
              snug],
             parts=[(L("brace_ew", "S").qty, L("brace_ew", "S")), (L("brace_ew", "N").qty, L("brace_ew", "N")), *_bolt_parts(kit, ["E-W brace and block to post", "E-W brace to beam"])],
             extra=[("", "preservative for the holes"), ("", "zinc-rich paint")], see=[s7],
             tools=["scissor lift", "bar clamps", "1/2 in drill, 24 in ship auger bit and drill guide", "impact wrench", "angle grinder"],
             check=["All four bents braced both ways and every bolt in, before the temporary post braces come off."]),
        Step("Roof framing", "Set and nail the field rafters", _draw_field_rafters,
             ["Take the temporary post braces off.",
              "Set the field rafters between the bents, evenly spaced, birdsmouths tight, heel hard against the beam.",
              (f"Toe-nail every rafter to each beam FIRST: {f.rafter_toe_nails} nails, two from each side, in pilot holes, started about 1-1/8 in up the rafter at 30 degrees. "
              "These nails carry the roof's push toward the low edge when wind lifts it.")],
             parts=[(n_field, rafter), (q.nails_16d_rafters - q.nails_16d_bent_rafters, "nail16")],
             tools=["scissor lift", "palm nailer"]),
        Step("Roof framing", "Nail the hurricane ties", _draw_ties,
             [f"{f.ties_per_field_seat} ties at every field-rafter seat: the tie straddles the rafter, one on each face of the beam.",
              f"Every hole filled with the 1-1/2 in connector nails: {bom.TIE_NAILS} per tie.",
              "Beside a south east-west brace there is little room: nail that tie by hand if the palm nailer does not fit."],
             parts=[(q.ties, "tie"), (q.tie_nails, "nail_conn")],
             tools=["palm nailer", "hammer"]),
        Step("Roof framing", "Fit the blocking over the beams", _draw_seat_blocking,
             ["Stand a block on the beam between each pair of rafters, centred on the beam top, on both beam lines. Cut each 1/8 in short of the gap; preservative on the cut ends.",
              f"{f.seat_blocking_end_nails} toe-nails at each end into the rafter, in the lower part of the block (2 in or more below its top), and {f.seat_blocking_toe_nails} toe-nails into the beam top.",
              "These blocks stop the rafters rolling over. They carry no roof thrust."],
             parts=[(L("blocking_seat").qty, L("blocking_seat")), (q.nails_16d_blocking, "nail16")],
             tools=["palm nailer", "saw"]),
        Step("Roof framing", "Fit the mid-span blocking", _draw_blocking,
             [f"Two lines of blocks between the rafters, at {' and '.join(ftin(u) for u in g.blocking_u)} from the low end along the top edge. Cut each block to the gap it fills; preservative on the cut ends.",
              f"Stagger them a rafter thickness so each end can be screwed through the rafter: {bom.BLOCKING_SCREWS // 2} screws each end. Toe-screw at the bent rafters. (The picture draws each line straight; the stagger is not drawn.)",
              blocking_stagger_note(p, g)],
             parts=[(L("blocking").qty, L("blocking")), (q.blocking_screws, "sdws")],
             tools=["low-speed drill", "saw"]),
        Step("Rails and panels", "Lag the L-feet to the rafters", _draw_lfeet,
             [(f"Snap lines across the rafter tops at the {len(g.rail_u)} rail positions: {', '.join(ftin(u) for u in g.rail_u)} from the low (south) end of the rafters, along the top edge. "
               "Those are rail centres: offset the line by the L-foot's own offset (measure the part)."),
              "At every crossing: pad under the L-foot, 7/32 in pilot hole in the centre of the rafter edge, fill it with sealant, drive the lag.",
              "Keep every lag at least 2 in along the rafter from any bolt; turn the L-foot to the other side of the rail if needed."],
             parts=[(q.lfeet, "lfoot"), (q.lfeet, "pad"), (q.lfeet, "lag")],
             extra=[("", "roofing sealant")],
             tools=["chalk line", "drill with 7/32 in bit", "socket wrench", "sealant gun"]),
        Step("Rails and panels", "Fit the rails", _draw_rails,
             [f"Make up each rail line from {q.rail_pieces_per_line} lengths with bonded splices. A splice may sit anywhere within a span, never in the end overhang, and 1 in clear of any clamp.",
              f"Bolt the rails to the L-feet. String the top of each rail straight before tightening to {p.rail.torque_rail_to_lfoot_in_lb} in-lb.",
              f"Fit a grounding lug to each rail line: nut {p.rail.torque_clamp_in_lb} in-lb, terminal screw {p.rail.torque_lug_terminal_in_lb} in-lb."],
             parts=[(q.rail_pieces, "rail"), (q.rail_splices, "splice"), (q.lugs, "lug")],
             tools=["torque wrench", "string", "metal-cutting saw"],
             check=["Torques against the sheet packed with the parts (IronRidge manual in references/racking/)."]),
        Step("Rails and panels", "Clamp the upper row of panels", _draw_panels("upper"),
             ["Work from the scissor lift. If module-level shutdown receivers are used, clip one to each panel frame on the ground first.",
              "Upper row first, so that no clamp has to be reached over glass. Start at one end with the end clamps, then mid clamps between panels.",
              f"Torque every clamp to {p.rail.torque_clamp_in_lb} in-lb as you go. Never leave a panel unclamped.",
              "A panel makes voltage whenever light falls on it. Keep the lead ends capped and apart; never join two panels' leads here."],
             parts=[(lay.cols, "panel"), (q.mid_clamps // lay.rows, "mid"), (q.end_clamps // lay.rows, "end")],
             tools=["scissor lift", "torque wrench"],
             warn="Stop panel work when the\nwind is above 15 mph."),
        Step("Rails and panels", "Clamp the lower row of panels", _draw_panels("lower"),
             [f"The same again for the lower row, leaving {frac(lay.row_gap_in)} in between the two rows.",
              "Clip the leads to the rails and panel frames. Nothing hangs or rubs.",
              "Leave the strings disconnected at the panels: the leads are live in daylight.",
              f"Trim the rails to {ftin(g.rail_len)} if the clamp gaps differ from the drawing, then fit the end caps."],
             parts=[(lay.cols, "panel"), (q.mid_clamps // lay.rows, "mid"), (q.end_clamps // lay.rows, "end"), (q.end_caps, "cap")],
             tools=["scissor lift", "torque wrench", "wire clips", "metal-cutting saw"]),
    ]
    for i, st in enumerate(out):
        if st.stage not in ("Foundations", "Cut the timber") and st.title != "Stand the posts" and not any("scissor lift" in t_ for t_ in st.tools):
            st.tools.insert(0, "scissor lift")
        st.number = i + 1
        st.image = f"guide/step_{st.number:02d}.png"
    return out


# ---- writing it out ---------------------------------------------------------------------------------------------------

EXTRA_PICTURES = {"cover": _draw_cover, "overview_site": _draw_overview_site, "overview_under": _draw_overview_under, "parts_lumber": _draw_lumber_sheet, "parts_hardware": _draw_hardware_sheet}
HEADER = "<!-- Generated by `python -m canopy.report` from design/params.toml. Edit the parameters or canopy/guide.py, not this file. -->\n\n"


def render(kit: Kit, out_dir: Path, only: set[str] | None = None, strict: bool = True) -> list[str]:
    """Write every picture of the guide into out_dir (docs/guide). Returns the file names.
    strict: fail if any lettering runs off a picture or lies across a parts box (a cut-off figure reads as a wrong one)."""
    names, faults = [], []
    jobs = [(f"{name}.png", draw, None) for name, draw in EXTRA_PICTURES.items()] + [(Path(st.image).name, st.draw, st) for st in steps(kit)]
    for name, draw, st in jobs:
        if only is None or name[:-4] in only:
            pic = Pic()
            draw(kit, pic, st)
            pic.save(out_dir / name)
            names.append(name)
            faults += [f"{name}: {f_}" for f_ in pic.faults]
    if faults and strict:
        raise ValueError("build-guide pictures with lettering out of place:\n" + "\n".join(faults))
    return names


def _part_rows(kit: Kit, pairs) -> list[list]:
    rows = []
    for qty, key in pairs:
        if isinstance(key, str):
            h = kit.hw[key]
            rows.append([f"{qty:,}", h.code, h.name])
        else:
            rows.append([qty, key.code, f"{key.name}, {key.section} x {ftin(key.length_in)}"])
    return rows


def steps_json(kit: Kit, hold: str = "") -> str:
    def items(pairs):
        out = []
        for qty, key in pairs:
            e = kit.hw[key] if isinstance(key, str) else key
            out.append({"code": e.code, "name": e.name, "qty": qty})
        return out

    data = {
        **({"construction_hold": hold} if hold else {}),
        "note": "Generated by canopy.guide. Quantities are for one canopy, without spares. Lengths in inches.",
        "lumber": [{"code": lc.code, "name": lc.name, "section": lc.section, "cut_length_in": lc.length_in, "qty": lc.qty, "stock_ft": lc.stock_ft, "member_ids": lc.ids}
                   for lc in kit.lumber],
        "hardware": [{"code": h.code, "key": h.key, "name": h.name, "qty": h.qty} for h in kit.hardware],
        "steps": [{"number": st.number, "stage": st.stage, "title": st.title, "image": st.image, "parts": items(st.parts), "cut_or_make": items(st.makes),
                   "other_materials": [{"qty": a, "what": b_} for a, b_ in st.extra], "see_also": [{"caption": a, "path": b_} for a, b_ in st.see], "tools": st.tools, "do": st.do, "check_before_going_on": st.check,
                   "warning": st.warn.replace("\n", " ")} for st in steps(kit)],
    }
    return json.dumps(data, indent=1) + "\n"


def markdown(kit: Kit, banner: str = "") -> str:
    p, g, b, q = kit.p, kit.g, kit.b, kit.q
    sts = steps(kit)
    lumber_rows = [[lc.code, lc.name, lc.section, ftin(lc.length_in), lc.qty, f"{lc.stock_ft} ft", lc.cuts] for lc in kit.lumber]
    hw_rows = [[h.code, h.name, f"{h.qty:,}"] for h in kit.hardware]
    bolt_rows = [[kit.hw[f"bolt_{h['bolt_length_in']:g}"].code, h["use"], h["qty_per_module"], f"{frac(h['bolt_length_in'])} in", h["pieces_in"], h["under_head"], h["under_nut"], h["nut_on"]]
                 for h in b.hardware]
    out = [HEADER + "# Build guide: one canopy, step by step\n"]
    if banner:
        out.append(banner.rstrip() + "\n")
    out.append(f"""![One canopy, finished](guide/cover.png)

![Both canopies, from the south-west](guide/overview_site.png)

![One canopy, from the north-east](guide/overview_under.png)

{len(sts)} steps, one picture each, for one canopy. The second canopy is the same again. Every picture is drawn from the same model as the
drawings and the 3D files, and every count comes from the same lists as the [bill of materials](../bom/bom.csv), so they agree.

This guide shows what goes where and in what order. [assembly.md](assembly.md) is the reference behind it: the full set-out table,
tolerances, crew, equipment and time. If the two ever differ, the set-out table in assembly.md governs. The same steps, as data for
a script or an agent, are in [guide/steps.json](guide/steps.json).

**This is not a stamped design.** Nothing here has been checked by a licensed engineer or tried on site. Have the engineer's review
done and the permit questions settled before step 1 ([proposal.md](proposal.md), sections 6 and 11). Treat the first canopy as the
prototype: where a piece does not fit as drawn, stop and work out why before cutting the rest.

## How to read the pictures

| On the picture | Means |
|---|---|
| Yellow timber, red steel, bright blue panels | What is added in this step |
| Grey | Already built |
| Green | Temporary: braces, the template frame, the form tube |
| A letter in a yellow square | A piece of lumber from the lumber list below |
| A number in a red circle | A fastener, connector or racking part from the hardware list below |
| Blue figures | Measurements. Feet and inches (8'-6 1/2") or inches (4-1/2 in) |
| A circle joined to a spot by a line | That spot, enlarged |
| x 8 | Do this that many times |

North is always away from the low edge of the roof: the panels face south.

## Before step 1

- Engineer's review done, permits settled, buried services located (call 811).
- Order the 2x and 4x lumber kiln-dried after treatment, with a written quote and lead time, before anything else is bought. It must be
  at 19 % moisture or less when it is drilled; the 8x8 posts may be wet. Store it on stickers, under cover, off the ground.
- Crew of three. A telehandler (or a skid steer with a lifting jib) for the posts, a rough-terrain scissor lift for everything above
  8 ft, a skid steer with a {p.foundation.pier_dia_in} in auger for the holes. The full tool list is in [assembly.md](assembly.md).
- Drill, cage and pour the piers of both canopies together (steps 1 to 5 twice), then frame one canopy completely before starting the other.
- **Work above 8 ft is done from the scissor lift, from step 11 on.** Not from a loader bucket, not from a platform on forks, not from
  a ladder leaned on a post. Nobody climbs, sits or stands on the beams or rafters.
- Have the drawings open beside this guide: S-1 plan, S-2 and S-3 elevations, S-4 pier, S-5 and S-6 the joints at a south and a north
  post, S-7 the beam line and east-west brace, S-8 the brace cutting patterns ([cad/drawings/](../cad/drawings/)). S-7 and S-8 are shown
  again under the steps that need them.

## The parts

Quantities in this guide are exact counts for **one canopy**. Buy from the [bill of materials](../bom/bom.csv), which covers both
canopies and adds spares, with the [sourcing guide](sourcing.md) beside it: it says what each part must be and what not to accept.

![Lumber for one canopy](guide/parts_lumber.png)

{table(["Code", "Piece", "Section", "Cut length", "Qty", "From stock", "Work"], lumber_rows)}

![Hardware for one canopy](guide/parts_hardware.png)

{table(["Code", "Part", "Qty for one canopy"], hw_rows)}

**Which bolt goes where.** All bolts are {frac(p.frame.brace_bolt_dia_in)} in hot-dip galvanized hex bolts with a plain shank. Do not use threaded rod or carriage
bolts. The head goes against the first piece listed. The washers under the nut matter: they let the nut tighten with room left for a
wet post to shrink. If a nut still runs out of thread, add a washer; never leave it loose. Order two spare bolts of each length:
they are not in the counts.

**Three screws that look alike.** The post bases come with their own 1/4 x 3 in screws. Part 9, the Simpson SDS screw, is the only one
allowed in the rated joints (rafters to posts, beam plies at a joint). Part 10 is the ordinary structural wood screw for laminating
blocks and beam plies. Keep them in separate marked buckets.

{table(["Code", "Use", "Qty", "Bolt", "Pieces joined, head side first (in)", "Under the head", "Under the nut", "Nut on"], bolt_rows)}
""")
    stage = None
    for st in sts:
        if st.stage != stage:
            stage = st.stage
            out.append(f"## {stage}\n")
        out.append(f"### Step {st.number}. {st.title}\n\n![Step {st.number}: {st.title}]({st.image})\n")
        for cap, path in st.see:
            out.append(f"![{cap}]({path})\n\n*{cap}.*\n")
        if st.warn:
            out.append("**Warning:** " + st.warn.replace("\n", " ") + "\n")
        if st.makes:
            out.append("Cut or make in this step:\n\n" + table(["Qty", "Code", "Piece"], _part_rows(kit, st.makes)) + "\n")
        need = _part_rows(kit, st.parts) + [[a, "", b_] for a, b_ in st.extra]
        if need:
            out.append("You need:\n\n" + table(["Qty", "Code", "Part"], need) + "\n")
        if st.tools:
            out.append("Tools: " + "; ".join(st.tools) + ".\n")
        out.append("\n".join(f"{i + 1}. {s}" for i, s in enumerate(st.do)) + "\n")
        if st.check:
            out.append("**Check before going on:**\n\n" + "\n".join(f"- {s}" for s in st.check) + "\n")
    out.append(f"""## Wiring

![One-line diagram](../cad/drawings/E1_one_line.png)

This is electrician's work and needs inspection. Follow [calcs/electrical.md](calcs/electrical.md) and the one-line diagram E-1.

1. Mount the isolator and the conduit riser on the face of the post away from the lane. Set the bollards before the lane is used.
2. Trench with {p.electrical.burial_cover_in} in of cover to the top of the conduits ({p.electrical.burial_cover_lane_in} in under the lane); warning tape 12 in above; an expansion fitting on every riser.
3. Keep the strings disconnected at the panels until the isolators and inverters are terminated and checked.
4. Measure each string's open-circuit voltage and polarity at the isolator before closing it.

## Afterwards

- **After the first summer:** re-tighten every structural nut, and check the post-base screws, the rafter-to-post screws and the strap
  nails. The posts shrink and the joints loosen. Repeat after the second summer, then stake each thread with a centre punch.
- **Each spring:** walk it. Look for loose nuts, split brace ends, rust on connectors, soil washing from the piers, heaved piers,
  cracked glass, wire rubbing. Re-coat any checked end grain.
- **In winter:** snow slides off the low edge. Keep people, vehicles and anything fragile out of the strip south of it.
- Never store anything against the knee braces, keep fertiliser and manure away from the post bases, and do not hang loads from the rafters.

## What was added up

Over the {len(sts)} steps this guide uses {sum(lc.qty for lc in kit.lumber)} pieces of lumber, {q.nuts} bolts, {q.sds_rafter + q.sds_ply} {p.frame.rafter_post_screw} screws,
{q.bases} post bases and {q.panels} panels: the same counts as the cut list, the bolt table and the bill of materials for one canopy
({len(g.members)} timbers in the model). A test (`tests/test_guide.py`) fails if a step asks for a part the lists do not have, or leaves one over.
""")
    return "\n".join(out)
