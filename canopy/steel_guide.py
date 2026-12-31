"""The build guide of the current plan: one picture per step, parts, tools, instructions -> docs/plan/build.md, docs/plan/guide/.

Called by steel_doc.write (python -m canopy.steel). Numbers come from steel.geometry and steel.quantities; pictures from the solids of steel_doc.parts.
"""

from __future__ import annotations

import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import render3d as r3
from . import steel
from .guide_pic import BLUE, GREY, INK, RED, Pic
from .params import P
from .steel import OUT, feet_inches, frac

DIR = OUT / "guide"
MAIN = (20, 110, 1090, 860)
LETTERS = {"A": "south post", "B": "north post", "C": "2x12 plank", "D": "crossbeam piece", "E": "angle, west side", "F": "angle, east side"}


def counts(p: P, c: P, g: P) -> dict[str, tuple[int, str, str]]:
    """For one canopy: code -> (number, short name, what it is). Exact, without spares."""
    fi, cl, sd, k = feet_inches, c.clip, c.saddle, c.layout
    n, joints, lines = len(g.post_x), len(g.post_x) * len(g.cross_u), len(g.cross_u)
    cols, rows = p.layout.cols, p.layout.rows
    return {
        "A": (n, "south post", f"{c.post.name}, {fi(g.post_len['S'])} on its long side, saddle welded on"),
        "B": (n, "north post", f"{c.post.name}, {fi(g.post_len['N'])} on its long side, saddle welded on"),
        "C": (n * k.beam_plies, "2x12 plank", f"{fi(g.length)}, ends square"),
        "D": (2 * lines, "4x8 crossbeam piece", f"{fi(g.cross_half - 0.125)}, from 20 ft stock"),
        "E": (joints, "angle, west side", f"{cl.name}, {fi(cl.length_in)}"),
        "F": (joints, "angle, east side", "mirror image of E"),
        "1": (2 * n * len(sd.bolts_along), f"bolt {frac(sd.bolt_dia_in)} x 7-1/2 in", "saddle to beam; nut, 2 washers"),
        "2": (joints * len(cl.beam_bolts_below_top_in), f"bolt {frac(cl.bolt_dia_in)} x 7 in", "through a beam and both angles; nut, 2 washers"),
        "3": (2 * joints, f"bolt {frac(cl.bolt_dia_in)} x 5 in", "angle to crossbeam; nut, washer under the head, 2 in washer on the timber"),
        "4": (n * screws_per_beam(c), "structural screw 0.22 x 4 in", "planks together"),
        "5": (2 * n, "steel bar #5 x 18 in", "through the foot of each post"),
        "6": (2 * n, "coating and sealant set", "for the post at the concrete line"),
        "7": (2 * n, "plastic liner, two layers", f"6 mil, for the top {c.build.liner_depth_in:g} in of a hole"),
        "8": (2 * n, "form ring", f"{c.pier.dia_in:g} in round, {c.build.ring_height_in:g} in high"),
        "9": (lines * k.feet_per_rail, "rail foot (L-foot)", "with rubber pad, T-bolt and nut"),
        "10": (lines * k.feet_per_rail, "lag screw 5/16 x 4 in", "stainless"),
        "11": (3 * lines, "rail XR100, 14 ft", "three to a line, the last one cut"),
        "12": (2 * lines, "rail splice", "bonded type"),
        "13": (lines, "grounding lug", "one to a rail line"),
        "14": (2 * lines, "rail end cap", ""),
        "15": (rows * cols, "solar panel", f"{p.panel.weight_lb:g} lb"),
        "16": (2 * rows * (cols - 1), "mid clamp", "between two panels"),
        "17": (4 * rows, "end clamp", "at the ends of a row"),
    }


def screws_per_beam(c: P) -> int:
    return len(c.build.screw_rows_in) * (len(c.build.screws_west_in) + len(c.build.screws_east_in))


def bare_pair(p: P, c: P, g: P) -> float:
    """Bending at the concrete of a north post of a pair that is not yet tied by crossbeams, wind square to the beam, lb-ft (0.6 of the design wind)."""
    q = 0.00256 * 0.85 * 0.85 * p.design_criteria.wind_speed_mph**2 * 0.85 * 2.0  # ASCE 7-16 26.10, exposure C under 15 ft; drag 2.0 for a flat face
    arm = (g.post_top["N"] - g.z_pier_top) / 12
    return 0.6 * q * (g.beam_d * g.length / 144 / 2 * (arm + g.beam_d / 24) + c.post.side_in / 12 * arm**2 / 2)


# ---- scenes ---------------------------------------------------------------------------------------------------------------
class Kit:
    def __init__(self, p: P, c: P, g: P, qn: P):
        from . import steel_doc as sd

        self.p, self.c, self.g, self.qn, self.sd = p, c, g, qn, sd
        self.pt = sd.parts(p, c, g)
        self.up = [sd.ground(q) if q.role in ("pier", "post") else q for q in self.pt]
        self.box = np.vstack([sd.corners(q) for q in self.up if q.role in ("panel", "pier")])
        f = P({**g})  # the beams as they lie on trestles, level
        f.cs, f.sn, f.pt = 1.0, 0.0, lambda u, h: (u, 30.0 + h)
        self.flat = [q for q in sd.parts(p, c, f) if q.role in ("beam", "angle") or q.name.startswith("crossing bolt")]
        t = c.clip.thickness_in  # the hole in the free leg, drawn as a dark disc: it shows which end is up
        self.flat += [P({**q, "role": "hole", "center": q.center - np.array([0, q.center[1] - self._face(g, q), 0]), "size": (0.9, 0.9, t + 0.1)}) for q in sd.parts(p, c, f) if q.role == "bolt" and q.name.startswith("angle")]
        self.f, self.cnt = f, counts(p, c, g)
        self.beam_ready_lb = qn.beam_lb + 2 * len(g.cross_u) * qn.clip_lb + 8

    @staticmethod
    def _face(g, q) -> float:
        """Middle of the free leg's thickness, along the beam, for the bolt q of an angle."""
        u = min(g.cross_u, key=lambda v: abs(v - q.center[1]))
        return u - g.cross_w / 2 - 0.1875

    def solids(self, roles: str, hot: str = "", keep=lambda q: True, src=None):
        """Parts of these roles; those in `hot` in the colours of a new part."""
        col = {"rail": "rail_new", "panel": "panel_new", "cross": "new", "beam": "new"}
        return [self.sd.solid(q, "panel" if q.role == "hole" else col.get(q.role, "steel_new") if q.role in hot.split() else None) for q in (src or self.up) if q.role in roles.split() and keep(q)]

    def pic(self, st: P) -> Pic:
        v = Pic()
        v.text((24, 24), "NOT FOR CONSTRUCTION - waiting for the engineers", 11, color=RED, weight="bold")
        v.text((24, 70), str(st.n), 40, weight="bold")
        v.text((44 + 34 * len(str(st.n)), 74), st.title, 20, weight="bold")
        y = v.parts_box([(f"{q} x", code, self.cnt[code][1] + ("\n" + s if s else "")) for code, q, s in st.parts] or [("", "", "no new parts")], width=430, title="For this step, one canopy")
        v.below = y
        return v


def bar(a, b, r=1.75, key="t", tone="temp", n=4):
    return r3.Solid(key, r3.prism(a, b, r, n, 45), tone)


def cutaway(k: Kit, line: str, stage: str):
    """A hole seen from the south, cut open, with the post in it."""
    c, g = k.c, k.g
    y0, r, d = g.seat[line][0], c.pier.dia_in / 2, c.pier.depth_in
    s = lambda key, x0, x1, ya, yb, za, zb, tone: r3.Solid(key, r3.box(((x0 + x1) / 2, (ya + yb) / 2, (za + zb) / 2), (1, 0, 0), (0, 0, 1), (x1 - x0, yb - ya, zb - za)), tone)
    out = [s("soil", -r - 30, -r, y0, y0 + 40, -d - 12, 0, "soil"), s("soil", r, r + 30, y0, y0 + 40, -d - 12, 0, "soil"), s("soil", -r, r, y0 + r, y0 + 40, -d - 12, 0, "soil"), s("soil", -r, r, y0, y0 + r, -d - 12, -d, "soil")]
    ld = c.build.liner_depth_in
    out += [s(f"liner{e}", e * r - 0.7, e * r + 0.7, y0 - 0.5, y0 + r, -ld, 0, "temp") for e in (-1, 1)] + [s("liner0", -r, r, y0 + r - 1.4, y0 + r - 0.7, -ld, 0, "temp")]
    if stage == "hole":
        return out
    name = f"{line}2"
    post = [q for q in k.pt if q.role in ("post", "saddle") and name in q.name]
    out += [k.sd.solid(q, "steel_new" if stage == "hang" else None) for q in post] + [bar((-9, y0, g.foot + 12), (9, y0, g.foot + 12), 0.6, "bar", "mark", 10)]
    lo, hi = c.build.coat_below_in, c.build.coat_above_in
    out.append(r3.Solid("wrap", r3.box((0, y0, g.z_pier_top + (hi - lo) / 2), (1, 0, 0), (0, 0, 1), (6.4, 6.4, lo + hi)), "new"))
    out += [s(f"ring{e}", e * r - 1, e * r + 1, y0 - 1, y0 + 6, 0, c.build.ring_height_in, "steel_new" if stage == "hang" else "steel") for e in (-1, 1)]
    z = 12.0
    out += [bar((-48, y0 + e * 4.9, z), (48, y0 + e * 4.9, z), 2.4, f"hanger{e}") for e in (-1, 1)]
    out += [s(f"block{e}", e * 40 - 5, e * 40 + 5, y0 - 8, y0 + 8, 0, z - 1.75, "temp") for e in (-1, 1)]
    if stage == "pour":
        pier = r3.prism((0, y0, -d), (0, y0, g.z_pier_top), r - 0.8, 40)
        out.append(r3.Solid("pier", r3.clip(pier, (0, y0, 0), (0, -1, 0)), "new", True))
    return out


def braces(k: Kit):
    out = []
    for x in k.g.post_x:
        for ln, e in (("S", -1), ("N", 1)):
            y, h = k.g.seat[ln][0], 60.0
            out += [bar((x + 4, y, h), (x + 58, y, 2), 1.6, f"b{x}{ln}x"), bar((x, y + 4 * e, h), (x, y + 58 * e, 2), 1.6, f"b{x}{ln}y")]
            out += [bar((x - 40, y + d, 12), (x + 40, y + d, 12), 2.0, f"h{x}{ln}{d}") for d in (-4.9, 4.9)]
    return out


# ---- the steps --------------------------------------------------------------------------------------------------------------
def steps(k: Kit) -> list[P]:
    p, c, g, qn, n = k.p, k.c, k.g, k.qn, k.cnt
    fi, sd, cl, bd, th = feet_inches, c.saddle, c.clip, c.build, c.pier
    bay, ns = g.post_x[1] - g.post_x[0], g.seat["N"][0] - g.seat["S"][0]
    diag, far = math.hypot(bay, ns), math.hypot(2 * bay, ns)
    lane = p.layout.module_gap_ft * 12 + g.array_w - 2 * g.post_x[-1]
    every = lambda code: n[code][0]
    marks = ", ".join(fi(u) for u in g.cross_u)
    rows = " and ".join(fi(v) for v in bd.screw_rows_in)
    stock = 168.0
    last = g.rail_len - 2 * stock
    gap = g.cross_u[3] - g.cross_w / 2 - cl.leg_in - g.post_u["N"] - sd.seat_along_in / 2
    t = p.rail
    S, N = g.seat["S"][1], g.seat["N"][1]
    out = [
        P(title="Set out the six posts", group="Foundations", parts=[], draw=d_setout, confirm=["A-2", "O-12"],
          tools="two 100 ft tapes, string, stakes, marking paint, builder's level or laser",
          text=[f"Drive a stake at the middle of each post: {fi(bay)} apart east-west, {fi(ns)} north-south. Both lines run true east-west: find south by the sun at solar noon or from a map, not with an uncorrected compass.",
                f"Measure the diagonals: {fi(diag)} across each half, {fi(far)} across the whole. When both diagonals of a rectangle agree, it is square.",
                f"The second canopy stands on the same two lines, {fi(lane)} from the last post of this one to its first post, middle to middle ({p.layout.module_gap_ft:g} ft between the panels).",
                f"The ground at the six holes must be level within {bd.ground_fall_in:g} in. Level the place first if it is not: the posts come cut to length.",
                "The holes will take these stakes away. Set others 7 ft outside the ends of both post lines, and 7 ft north and south of each pair: strings between them cross at the middle of every post.",
                "Choose one fixed mark that will not be disturbed, such as a nail in a stake by the site, and call it the height mark. **All heights are measured from it**, not from the ground at each hole. Give it the level of the highest ground among the six holes."],
          check=["Diagonals agree within 1/4 in.", f"Ground at the holes level within {bd.ground_fall_in:g} in.", "Buried services are located and marked (call 811, plus the farm's own lines). No overhead line within reach of the machines."]),
        P(title="Drill the holes", group="Foundations", parts=[("7", every("7"), "")], draw=d_hole, confirm=["O-22", "E-7", "E-26"],
          tools=f"skid steer with the {th.dia_in:g} in auger and extensions, tape, covers for the holes, tape for the plastic",
          warn="Nobody goes into a hole, not even to fetch a tool: a wall can fall in. Cover every open hole. Machines and the truck stay as far from an open hole as it is deep.",
          text=[f"Drill {th.dia_in:g} in wide and {fi(th.depth_in)} deep, **measured from the ground at that hole**, not from the height mark. Clean the bottom with the auger until no loose soil is left.",
                "Drill the north row with the machine standing north of it, then the south row from the south, so that it never stands between open holes.",
                f"Tape two layers of plastic sheet into a sleeve on the ground, {fi(bd.liner_depth_in)} long. Lower it into the hole from above and pin it at the rim. Freezing soil then slides along the concrete and does not lift it. Below that the concrete must touch the soil: no plastic there.",
                "Fill the holes as soon as the posts hang right, within a day or two. A hole that has stood in rain is cleaned again from above."],
          check=["Depth of every hole, from the surface with a tape or rod.", "Soil like that of the test hole. **Stop and ask the engineer** if there is water, black or soft soil, or old fill."]),
        P(title="Get the posts ready", group="Foundations", parts=[("A", every("A"), n["A"][2].split(", ")[1]), ("B", every("B"), n["B"][2].split(", ")[1]), ("5", every("5"), ""), ("6", every("6"), "")], draw=d_prepare, confirm=["E-25", "O-23"],
          tools="trestles or timbers to lay the posts on, tape, zinc-rich paint, tie wire, marker",
          text=["Check each post against drawing [P5](drawings/P5_posts.png) before the truck leaves: length, saddle, slope of the cut, holes, zinc without bare spots.",
                "Lay the posts on timbers. Mark each one N or S and draw a line where the top of the concrete will be: " + f"{fi(g.z_pier_top - g.foot)} above the foot. (Where the ground lies lower than the height mark, the concrete ends that much lower.)",
                f"Coat or wrap the post from {bd.coat_below_in:g} in below that line to {bd.coat_above_in:g} in above it. This is where posts rust. Repair scratches in the zinc with zinc-rich paint.",
                "Push the 18 in bar through the hole 12 in above the foot, the same length out on both sides, and tie it.",
                "Leave the small vent hole under the saddle open for now: air has to get out while the concrete rises inside the post."],
          check=["Three posts of each length. The high side of the saddle is on the long side of the post."]),
        P(title="Hang the posts in the holes", group="Foundations", parts=[("8", every("8"), "")], draw=d_hang, confirm=["W-16"],
          tools="backhoe or skid steer with rated slings, laser and grade rod, 4 ft level, twelve 8 ft timbers 4x4 with blocks, twelve 1/2 in threaded rods to clamp them, twelve 2x4 braces 8 ft with stakes, plywood to stand on, a gauge: three straight 2x4 x 12 ft side by side, 4-1/2 in wide",
          warn="Tag line on the post, nobody under it. Cover the rest of the hole with plywood while people work at it.",
          text=[f"Set the form ring round the hole first and stake it, its top at least {c.pier.projection_in:g} in above the ground: once the post hangs, it cannot get past the timbers.",
                f"Put a {frac(sd.bolt_dia_in)} in bolt with its nut through both side plates of the saddle and sling round it. Lift the post (north posts about {round(qn.post_lb['N'], -1):.0f} lb, south posts about {round(qn.post_lb['S'], -1):.0f} lb) and lower it through the ring into its hole.",
                f"Clamp two 8 ft timbers tight to the post, one on each side, with two threaded rods. Blocks on firm ground on both sides of the hole carry them, their underside at least 10 in above the ground, clear of the ring and the coating. Stake them down. The post's foot hangs {c.post.bottom_cover_in:g} in above the bottom.",
                f"Set the height, always from the height mark to the middle of the seat: **south posts {fi(S)}, north posts {fi(N)}**.",
                "**All saddles face the same way**: the high side to the north, side plates in line north-south.",
                "Brace each post in two directions: a collar of 2x4 clamped round it, braces screwed to the collar and to stakes. Nothing is drilled or welded to the post.",
                "Lay the gauge through both saddles of a pair, as the beam will lie. It must drop in by hand and sit flat on both seats. That checks height, slope, twist and line together."],
          check=["Heights within 1/4 in.", f"Saddles of a pair {fi(ns)} apart, middle to middle, level measure, within 1/2 in; pairs {fi(bay)} apart within 1/2 in.", "Plumb within 1/4 in over 4 ft, both ways.", "Three saddles of a row within 1/4 in of a string; the two of a pair within 1/4 in of each other east-west. No post twisted by more than 1/16 in across its width.", "The gauge drops in at all three pairs.", "**More than any of these and the beam does not fit. It cannot be put right after the pour.**"]),
        P(title="Pour the concrete", group="Foundations", parts=[], draw=d_pour, confirm=["E-24", "E-15", "E-7"],
          tools="ready-mix truck or chute, concrete vibrator, trowel, laser, level, gloves and eye protection",
          text=[f"Pour {qn.concrete_yd3 / qn.posts:.1f} cubic yards into each hole. Order {qn.concrete_yd3 / 2 * c.cost.concrete_over:.1f} for the canopy, {p.foundation.concrete_fc_psi:,} psi or better, air-entrained. Let it run down beside the post, evenly on all sides, not against it.",
                "No concrete may spread out under the ring wider than the hole: frost would lift it there. Vibrate as it rises. Watch the post: fresh concrete pushes it aside and lifts it. The staked timbers and braces have to hold it.",
                f"Finish {c.pier.projection_in:g} in above the ground at the post, sloped away on all sides so that water runs off.",
                "Lay the gauge in again and check height and plumb **at once**, while the post can still be moved. Then leave the braces alone.",
                "Keep the concrete damp and above freezing. **Wait seven days** before loading the posts, longer in cold weather. Then take off the timbers, braces and rings, plug the vent hole and seal the joint between post and concrete."],
          check=["The measurements of step 4, before the truck leaves.", f"A pair of posts now stands by itself: even with a beam on it, the design wind bends it to about {bare_pair(p, c, g) / c.info_moment * 100:.0f} % of what the finished canopy does."]),
        P(title="Make up the three beams", group="Beams, on the ground", parts=[("C", every("C"), n["C"][2].split(",")[0]), ("4", every("4"), f"{screws_per_beam(c)} a beam")], draw=d_beam, confirm=["O-4", "E-6"],
          tools="four trestles, clamps, circular saw, impact driver, brush, marker",
          text=[f"Lay three 2x12 together on trestles. They must measure {fi(g.beam_w)} across, 1/8 in more at most, or they do not fit the saddles. Turn the bulging edge (the crown) of each one up. Mark that edge TOP and one end LOW. Ends flush.",
                f"Clamp, then screw: two rows, {rows} below the top edge. From the west face at {', '.join(fi(v) for v in bd.screws_west_in)} from the low end; from the east face at {', '.join(fi(v) for v in bd.screws_east_in)}. These places keep clear of all bolts, plates and angles.",
                f"Cut off both lower edges at 45 degrees, {frac(sd.beam_chamfer_in)} in, over 12 in at each saddle: {fi(g.post_u['S'] - 6)} to {fi(g.post_u['S'] + 6)} and {fi(g.post_u['N'] - 6)} to {fi(g.post_u['N'] + 6)} from the low end. Otherwise the beam sits on the welds and not on the plate.",
                "Brush every cut with wood preservative. Lay flashing tape along the top edge."],
          check=["Three beams alike, no gap between the planks, all screw heads flush."]),
        P(title="Bolt the angles to the beams", group="Beams, on the ground", parts=[("E", every("E"), ""), ("F", every("F"), ""), ("2", every("2"), "")], draw=d_angles, confirm=["E-25", "W-18"],
          tools="tape, square, drill with 11/16 in long bit, two wrenches, clamps",
          text=[f"Mark the middle of each crossbeam on the top edge, from the low end: **{marks}**.",
                f"Put an angle on each side of the beam, on the **low** side of the mark. Its corner is {fi(g.cross_w / 2)} from the mark. It stands square to the beam and reaches {fi(cl.above_beam_in)} above it. The end with one hole is up. The free leg points away from the beam, its flat face looking uphill.",
                "Clamp both angles, check them with the square, drill 11/16 in through the holes, half the way from each side.",
                f"Two {frac(cl.bolt_dia_in)} x 7 in bolts through angle, beam and angle. A washer at each end. Tight, but the washers must not sink into the wood.",
                "Drill the wood, not the steel: the bit must not widen the holes. Paint scratched zinc. The same in steps 9 and 11."],
          check=["Lay the three beams side by side: all marks and angles in line within 1/8 in.", "West angles (E) all on one side of the beam, east angles (F) on the other."]),
        P(title="Lift a beam into its saddles", group="Up in the air", parts=[], draw=d_lift, confirm=["W-16"],
          tools="backhoe or skid steer with two rated slings, tag line, lift or scaffold on each side",
          warn="Nobody under the beam. Keep the slings on until its four bolts are in (step 9): on this slope a loose beam slides. Not in wind.",
          text=["**One beam at a time: steps 8 and 9 for the west beam, then for the east beam, then for the middle one.**",
                f"Seven days after the pour, not before. A beam with its angles weighs about {round(k.beam_ready_lb, -1):.0f} lb.",
                "Sling it at two places so that it hangs with its low end down, at about the slope of the roof, LOW end to the south. The two legs of the sling are not equally long. Put the lower one 4 ft 0 in from the low end, just below the second pair of angles: they stop the beam from slipping through. The upper one goes at 9 ft 0 in, clear of the saddle.",
                f"Lower it between the side plates. Slide it until the middle of the south saddle is {fi(g.post_u['S'])} from the low end.",
                "It must sit on both seat plates. If the heights differ a little, put a galvanized plate under it, 1/2 in at most."],
          check=[f"The angle next to each north saddle must clear it. The gap is only {fi(gap)}.", "Beam flat on both seats, not on the welds."]),
        P(title="Line up the beam and bolt it", group="Up in the air", parts=[("1", every("1"), "")], draw=d_bolt, confirm=["E-25"],
          tools="string, drill with 13/16 in long bit, two wrenches, galvanized shims",
          text=[f"West beam: {fi(g.post_u['S'])} from its low end to the middle of the south saddle.",
                "East beam: slide it until the two diagonals agree, from the lowest mark on one beam to the highest mark on the other.",
                "Middle beam: stretch strings between the other two at the lowest and the highest marks, and slide it until its marks touch them.",
                "Close the 1/4 in of play in each saddle with galvanized shims, about 1/8 in on each side, so that the beam stands upright.",
                "Drill 13/16 in through the holes in the side plates, half from each side.",
                f"Two {frac(sd.bolt_dia_in)} x 7-1/2 in bolts in each saddle, a washer at each end. Snug, not more: the beam should be able to rock a hair. Only now take the slings off and go on to the next beam."],
          check=[f"Beams {fi(bay)} apart at both ends, middle to middle, within 1/2 in.", "All four rows of marks in line within 1/8 in."]),
        P(title="Lay on the crossbeams", group="Up in the air", parts=[("D", every("D"), n["D"][2].split(",")[0])], draw=d_cross, confirm=["W-16"],
          tools="saw, brush, flashing tape, backhoe or skid steer with two slings, two lifts or scaffolds",
          text=[f"On the ground: cut the pieces to {fi(g.cross_half - 0.125)}, one end truly square. Brush the cuts with preservative. Turn the bulging edge up and tape it.",
                f"Lift each piece (about {round(qn.cross_lb, -1):.0f} lb) with two slings and lay it on the beams, **standing on edge**, against the uphill side of the angles. The slope holds it there. Lowest line first.",
                "The square ends meet over the middle of the middle beam, about 1/4 in apart. The outer ends stick out " + f"{fi(g.cross_half - g.post_x[-1])} beyond the middle of the end beams. Trim the outer ends to a string if needed, never the joint."],
          check=["Every piece rests on two beams. It touches both angles at the end beam, and its own one at the middle beam.", "Go straight on to step 11: do not leave loose pieces overnight."]),
        P(title="Bolt the crossbeams", group="Up in the air", parts=[("3", every("3"), "")], draw=d_crossbolt, confirm=["E-25"],
          tools="drill with 11/16 in bit, two wrenches, clamps",
          text=["Clamp the crossbeam to its two angles so that it touches them over the full height.",
                f"Drill 11/16 in through the upper hole of each angle, square through the crossbeam. At the middle joint the hole must be at least {fi(g.beam_w / 2 + cl.gauge_in - 0.125)} from the end of the piece.",
                f"One {frac(cl.bolt_dia_in)} x 5 in bolt in each angle: head and washer on the angle, 2 in washer and nut on the timber.",
                "At the joint over the middle beam each piece has its own angle and its own bolt."],
          check=[f"{every('3')} bolts tight, two at every crossing.", "Sight along all four lines from the end: straight within 1/4 in."]),
        P(title="Screw on the rail feet", group="Rails and panels", parts=[("9", every("9"), ""), ("10", every("10"), "")], draw=d_feet, confirm=["E-17", "M-6"],
          tools="chalk line, tape, drill with 7/32 in bit, socket wrench, roofing sealant",
          text=[f"Snap a line along the middle of each crossbeam's top edge. Mark the feet: the first {fi(g.cross_half + g.foot_x[0])} from the end, then every {fi(g.foot_x[1] - g.foot_x[0])}, ten in a line.",
                "At each mark: 7/32 in hole, 4 in deep, plumb to the timber's edge and in its middle. Sealant in the hole, rubber pad, foot, lag screw.",
                "Turn all feet the same way. Their slots take up small differences in height, so that the four rails can lie in one plane."],
          check=["Feet in line within 1/8 in. No lag spins or splits the edge. A foot that does not hold is moved 2 in along, not re-used."]),
        P(title="Fit the rails", group="Rails and panels", parts=[("11", every("11"), ""), ("12", every("12"), ""), ("13", every("13"), "")], draw=d_rails, confirm=["M-6"],
          tools="torque wrench, metal saw, string",
          text=[f"Each line is {fi(g.rail_len)}: two full 14 ft rails and one cut to {fi(last)}, joined with two bonded splices. It reaches {fi(c.layout.rail_past_panels_in)} past the panels at each end, for the end clamps.",
                "Start every second line from the other end, so that the splices are not all in the same place. No splice right at a foot, or beyond the last foot.",
                f"Bolt the rails to the feet, string them straight, then tighten to {t.torque_rail_to_lfoot_in_lb:g} in-lb.",
                f"One grounding lug on each line: nut {t.torque_clamp_in_lb:g} in-lb, wire screw {t.torque_lug_terminal_in_lb:g} in-lb."],
          check=["All four rails in one plane: a string across them touches each within 1/8 in.", "Rail ends in line."]),
        P(title="Clamp the upper row of panels", group="Rails and panels", parts=[("15", p.layout.cols, "upper row"), ("16", 2 * (p.layout.cols - 1), ""), ("17", 4, "")], draw=lambda k, v: d_panels(k, v, 2), confirm=["M-10", "O-10"],
          tools="lift, torque wrench, gloves, caps for the panel leads",
          warn="A panel makes voltage whenever light falls on it. Keep the lead ends capped and apart. Stop when the wind is above 15 mph.",
          text=["Two people on a lift. If the electrician uses a shutdown unit on each panel, clip it to the frame on the ground first.",
                "Upper row first: then less has to be reached over glass. Start at the west end with two end clamps, then go east with two mid clamps between neighbours. The **long** sides of the panels run up and down the slope.",
                f"The panel's upper and lower edges stand {fi(p.layout.rail_from_panel_end_in)} past the middle of the rails. Tighten every clamp to {t.torque_clamp_in_lb:g} in-lb as you go. Never leave a panel unclamped.",
                "Do not join any leads."],
          check=["Row straight. Four clamps hold every panel."]),
        P(title="Clamp the lower row of panels", group="Rails and panels", parts=[("15", p.layout.cols, "lower row"), ("16", 2 * (p.layout.cols - 1), ""), ("17", 4, ""), ("14", every("14"), "")], draw=lambda k, v: d_panels(k, v, 1), confirm=["M-10"],
          tools="lift, torque wrench, wire clips",
          warn="The leads are live in daylight.",
          text=[f"The same for the lower row, {fi(p.layout.row_gap_in)} below the upper one.", f"The upper clamps of this row are about {fi(g.cross_u[1] + g.overhang)} up from the low edge. Reach them from the raised lift with a long socket extension. Nobody leans or kneels on glass.", "Clip the leads to the rails and frames. Nothing hangs or rubs.", "Fit the end caps on the rails."],
          check=["Twenty panels, every clamp tight.", "Go round once more: every bolt of steps 7, 9 and 11."]),
    ]
    for i, s in enumerate(out):
        s.n = i + 1
    return out


# ---- the pictures -------------------------------------------------------------------------------------------------------------
CAM = r3.Camera(150, 26)


def tip(v: Pic, s: str, y=None, x=1150):
    v.warning((x, y or v.below + 40 + 11 * s.count("\n")), s, 11.5)


def north(v: Pic, view, at):
    a, b = view.px(at), view.px((at[0], at[1] + 40, at[2]))
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    e = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    v.arrow(a, (a[0] + 60 * e[0], a[1] + 60 * e[1]), GREY, 2.5)
    v.text((a[0] + 76 * e[0], a[1] + 76 * e[1]), "N", 15, ha="center", weight="bold", color=GREY)


def d_setout(k, v):
    g, r = k.g, k.c.pier.dia_in / 2
    ys, yn = g.seat["S"][0], g.seat["N"][0]
    sol = [r3.Solid(f"h{x}{y}", r3.prism((x, y, -1), (x, y, 0), r, 40), "concrete", True) for x in g.post_x for y in (ys, yn)]
    sol += [r3.Solid(f"s{x}{y}", r3.box((x, y, 3), (1, 0, 0), (0, 0, 1), (4, 4, 6)), "mark") for x in g.post_x for y in (ys, yn)]
    view = v.view(sol, r3.Camera(180, 90), np.array([(-215, ys - 60, 0), (215, yn + 70, 0)]), (20, 150, 1090, 640))
    fi = feet_inches
    for a, b in zip(g.post_x, g.post_x[1:]):
        v.dim(view, (a, ys, 0), (b, ys, 0), (0, 110), fi(b - a))
    v.dim(view, (g.post_x[0], ys, 0), (g.post_x[0], yn, 0), (-90, 0), fi(yn - ys))
    for a, b in ((0, 1), (1, 0), (1, 2), (2, 1)):
        v.line(view.px((g.post_x[a], ys, 0)), view.px((g.post_x[b], yn, 0)), RED, 1.3, "--")
    m = view.px((g.post_x[0] / 2, (ys + yn) / 2, 0))
    v.text((m[0], m[1] - 95), "each diagonal " + fi(math.hypot(g.post_x[1] - g.post_x[0], yn - ys)), 13, ha="center", color=RED, weight="bold", box=True)
    north(v, view, (g.post_x[2] + 34, yn - 25, 0))
    v.note(view, (g.post_x[1], yn, 0), "north posts (tall)", (40, -90))
    v.note(view, (g.post_x[2], ys, 0), "south posts (short)", (-30, 150), ha="right")
    lane = k.p.layout.module_gap_ft * 12 + g.array_w - 2 * g.post_x[-1]
    v.text((40, 880), f"Second canopy: the same, on the same two lines. {fi(lane)} from the last post of this one to its first post.", 13, color=BLUE, weight="bold")
    tip(v, "One mark for all heights: a nail in a stake\nthat nobody will move.")


def _section(k, v, line, stage, rect=MAIN, top=8.0):
    g, c = k.g, k.c
    y0, r, d = g.seat[line][0], c.pier.dia_in / 2, c.pier.depth_in
    return v.view(cutaway(k, line, stage), r3.Camera(180, 9), np.array([(-r - 32, y0, -d - 14), (r + 32, y0 + 40, top)]), rect, margin=6), y0, r, d


def d_hole(k, v):
    view, y0, r, d = _section(k, v, "N", "hole")
    fi, ld = feet_inches, k.c.build.liner_depth_in
    v.dim(view, (-r, y0, 0), (r, y0, 0), (0, -60), f"{2 * r:g} in")
    v.dim(view, (r, y0, -d), (r, y0, 0), (150, 0), fi(d))
    v.dim(view, (-r, y0, -ld), (-r, y0, 0), (-140, 0), fi(ld))
    v.note(view, (-r + 8, y0 + r - 1, -ld + 8), "plastic, two layers", (60, 60))
    v.note(view, (0, y0 + r / 2, -d), "clean bottom, no loose soil", (-120, -70))
    v.text((60, 930), f"x {k.cnt['7'][0]}", 30, weight="bold")
    tip(v, "Nobody goes into a hole.\nCover every open hole.\nCut open here to show the inside.")


def d_prepare(k, v):
    g, fi = k.g, feet_inches
    sol, xs = [], {"S": 0.0, "N": 80.0}
    side = np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1]], float)  # north to the right
    for ln, dx in xs.items():
        y0 = g.seat[ln][0]
        for q in k.pt:
            if q.role in ("post", "saddle") and f"{ln}2" in q.name:
                s = k.sd.solid(q, "steel_new")
                sol.append(r3.Solid(s.key, [(f - np.array([0, y0, 0])) @ side + np.array([dx, 0, 0]) for f in s.faces], s.tone))
        sol += [bar((dx, -9, g.foot + 12), (dx, 9, g.foot + 12), 0.7, f"bar{ln}", "mark", 10), r3.Solid(f"wrap{ln}", r3.box((dx, 0, g.z_pier_top + (k.c.build.coat_above_in - k.c.build.coat_below_in) / 2), (1, 0, 0), (0, 0, 1), (6.6, 6.6, k.c.build.coat_above_in + k.c.build.coat_below_in)), "new")]
    view = v.view(sol, r3.Camera(200, 6), np.array([(-45, 0, g.foot - 6), (130, 0, g.post_top["N"] + 14)]), (20, 110, 1000, 870), margin=2)
    for ln, dx in xs.items():
        a, long = dx - 3, g.post_len[ln]
        v.dim(view, (dx + 3, 0, g.foot), (dx + 3, 0, g.foot + long), (70, 0), fi(long))
        v.dim(view, (a, 0, g.foot), (a, 0, g.z_pier_top), (-60, 0), fi(g.z_pier_top - g.foot))
    v.note(view, (0, 0, g.z_pier_top - 6), f"coat or wrap: {k.c.build.coat_below_in:g} in below to\n{k.c.build.coat_above_in:g} in above the top of the concrete", (-60, -110), ha="right")
    v.note(view, (xs["N"], -7, g.foot + 12), "bar, 12 in above the foot,\nsticks out alike on both sides", (130, -60))
    v.tag(view, (0, 0, g.post_top["S"] - 20), "A", (-60, -20))
    v.tag(view, (xs["N"], 0, g.post_top["N"] - 20), "B", (-60, -20))
    v.note(view, (xs["N"], 0, g.post_top["N"] + 4), "saddle: high side on the long side", (-60, -20), ha="right")
    tip(v, "Drawn upright; work on them lying down.\nVent hole under the saddle stays open\nuntil the concrete is in.")


def d_hang(k, v):
    g, c, fi = k.g, k.c, feet_inches
    sol = k.solids("post saddle", "post saddle") + braces(k)
    sol += [r3.Solid(f"h{x}{ln}", r3.prism((x, g.seat[ln][0], -1), (x, g.seat[ln][0], 0), c.pier.dia_in / 2, 40), "soil", True) for x in g.post_x for ln in "SN"]
    view = v.view(sol, CAM, np.vstack([k.sd.corners(q) for q in k.up if q.role in ("pier", "saddle")]), (20, 120, 1080, 470), margin=20)
    for ln, i, off, word in (("S", 0, (-100, 0), "south "), ("N", 2, (105, 0), "north ")):
        a = (g.post_x[i], g.seat[ln][0], 0)
        v.dim(view, a, (a[0], a[1], g.seat[ln][1]), off, word + fi(g.seat[ln][1]))
    v.note(view, (g.post_x[1] + 30, g.seat["S"][0], 32), "2x4 brace, two ways", (40, 125))
    s2, y0, r, d = _section(k, v, "N", "hang", (20, 610, 620, 370), 20.0)
    v.note(s2, (-46, y0 - 5, 12), "two timbers clamped to the post,\non blocks: they carry it", (-60, -50), ha="left")
    v.tag(s2, (r, y0 - 1, 3), "8", (110, 30))
    v.dim(s2, (r, y0, -d), (r, y0, g.foot), (60, 0), f"{g.foot + d:g} in", text_off=(36, 0))
    v.dim(s2, (-r, y0, -d), (-r, y0, 0), (-60, 0), fi(d))
    t = np.array([0.0, *g.pt(g.post_u["N"], 0)])
    v.magnify(view, t, sol, r3.Camera(110, 15), 17, (870, 790), 170)
    v.text((870, 975), "high side of the saddle to the north", 12, ha="center")
    tip(v, "Form ring first, then the post through it.\nHeights: from the one height mark\nto the middle of the seat.\nThe gauge must drop into both saddles\nbefore the concrete comes.")


def d_pour(k, v):
    g, fi = k.g, feet_inches
    view, y0, r, d = _section(k, v, "N", "pour", (20, 110, 1090, 860), 40.0)
    v.dim(view, (r + 12, y0, 0), (r + 12, y0, g.z_pier_top), (150, 0), f"{g.z_pier_top:g} in", text_off=(45, 0))
    v.dim(view, (r, y0, -d), (r, y0, g.foot), (120, 0), f"{g.foot + d:g} in", text_off=(45, 0))
    v.dim(view, (-r, y0, -d), (-r, y0, 0), (-120, 0), fi(d))
    v.note(view, (-10, y0, g.z_pier_top), "slope the top away from the post", (-170, -130))
    v.note(view, (r, y0 - 1, 3), "form ring", (190, 60))
    v.note(view, (r - 5, y0, -40), "concrete touches the soil here", (190, 40))
    v.text((60, 930), f"x {k.cnt['5'][0]}", 30, weight="bold")
    tip(v, f"{k.qn.concrete_yd3 / k.qn.posts:.1f} cubic yards in each hole.\nCheck height, plumb and twist again at once.\nSeven days before any load.")


def _beam_view(k, v, hot, rect, cam):
    src = [q for q in k.flat if (q.role == "beam" and q.name.startswith("beam 2")) or q.name.startswith(("angle 2", "crossing bolt 2"))]
    roles = "beam angle bolt hole" if "angle" in hot else "beam"
    g = k.f
    focus = np.array([(-6, -4, 22), (6, g.length + 4, 46)])
    return v.view(k.solids(roles, hot, src=src), cam, focus, rect, margin=3), src


def d_beam(k, v):
    c, g, f, fi = k.c, k.g, k.f, feet_inches
    b, half, top = c.build, g.beam_w / 2, g.beam_d / 2
    marks = lambda e, us: [r3.Solid(f"m{e}{u}{w}", r3.prism((e * half, u, f.pt(u, top - w)[1]), (e * (half + 0.4), u, f.pt(u, top - w)[1]), 0.8, 12), "mark", True) for u in us for w in b.screw_rows_in]
    for e, us, y, word, az in ((-1, b.screws_west_in, 170, "WEST face", 270), (1, b.screws_east_in, 560, "EAST face", 90)):
        src = [q for q in k.flat if q.name.startswith("beam 2")]
        view = v.view(k.solids("beam", "beam", src=src) + marks(e, us), r3.Camera(az, 0), np.array([(0, -6, 22), (0, g.length + 6, 38)]), (30, y, 1090, 250), margin=2)
        lo = "LOW end" if e > 0 else "HIGH end"
        v.text((60, y - 8), word + ", " + lo + " to the left", 14, weight="bold")
        zb = f.pt(0, -top)[1]
        for i, u in enumerate(us):
            q = view.px((e * half, u, zb))
            v.line(q, (q[0], q[1] + 22 + 22 * (i % 2)), BLUE, 0.8)
            v.text((q[0], q[1] + 32 + 22 * (i % 2)), fi(u), 10.5, ha="center", color=BLUE, weight="bold", box=True)
        for u in g.post_u.values():
            q0, q1 = view.px((e * half, u - 6, zb)), view.px((e * half, u + 6, zb))
            v.line(q0, q1, RED, 5)
    v.text((60, 510), "red line: cut off both lower edges here, over the saddles", 12.5, color=RED)
    # end view with the cut
    u = g.post_u["S"]
    ch = c.saddle.beam_chamfer_in
    planks = []
    for i in range(3):
        x0 = -half + 1.5 * i
        fc = r3.box((x0 + 0.75, u, f.pt(u, 0)[1]), (1, 0, 0), (0, 0, 1), (1.5, 6, g.beam_d))
        z = f.pt(u, -top)[1]
        if i == 0:
            fc = r3.clip(fc, (-half + ch, u, z), (-1, 0, -1))
        if i == 2:
            fc = r3.clip(fc, (half - ch, u, z), (1, 0, -1))
        planks.append(r3.Solid(f"p{i}", fc, "new"))
    w2 = v.view(planks, r3.Camera(180, 0), np.array([(-4, u, f.pt(u, -top)[1] - 1), (4, u, f.pt(u, top)[1] + 1)]), (1180, 560, 330, 360), margin=0.6)
    v.dim(w2, (-half, u, f.pt(u, top)[1]), (half, u, f.pt(u, top)[1]), (0, -28), fi(g.beam_w))
    v.note(w2, (half, u, f.pt(u, -top)[1] + 0.2), f"{frac(ch)} in cut", (-60, 45), ha="right")
    v.text((1345, 955), "at the saddles, seen from the low end", 12, ha="center")
    for i, w in enumerate(b.screw_rows_in):
        v.dim(w2, (half, u, f.pt(u, top)[1]), (half, u, f.pt(u, top - w)[1]), (40 + 45 * i, 0), fi(w), text_off=(38, 0))
    tip(v, "x 3. Bulging edge of every plank UP.\nTwo rows of screws from each face.")


def d_angles(k, v):
    c, g, f, fi = k.c, k.g, k.f, feet_inches
    view, src = _beam_view(k, v, "angle", (30, 130, 1080, 400), r3.Camera(118, 24))
    top = g.beam_d / 2
    v.tag(view, (3, f.pt(g.cross_u[0] - 4, 0)[0], 34), "F", (-20, 100))
    v.tag(view, (-4, f.pt(g.cross_u[1] - 3, 0)[0], f.pt(0, top + 5)[1]), "E", (-20, -90))
    v.tag(view, (3, g.cross_u[2] - 4, 28), "2", (20, 110))
    side = v.view(k.solids("beam angle bolt", "angle", src=src), r3.Camera(90, 0), np.array([(0, -6, 20), (0, g.length + 6, 46)]), (30, 560, 1080, 330), margin=2)
    zt, zb = f.pt(0, top)[1], f.pt(0, -top)[1]
    for i, u in enumerate(g.cross_u):
        v.dim(side, (2, 0, zb), (2, u, zb), (0, 28 + 34 * i), fi(u))
        a, b = side.px((2, u, zt + 9)), side.px((2, u, zb))
        v.line(a, b, RED, 1.2, "--")
    v.text((60, 575), "seen from the east; LOW end (south) to the left", 13, weight="bold")
    v.text((1090, 575), "red: middle of each crossbeam", 12.5, color=RED, ha="right")
    u = g.cross_u[1]
    r_ = v.view(k.solids("beam angle bolt", "angle", src=src, keep=lambda q: q.role == "beam" or "b" in q.name.split()[-1] or "2b" in q.name), r3.Camera(90, 0), np.array([(0, u - 10, zb - 1), (0, u + 5, zt + 8)]), (1180, 500, 380, 420), margin=1)
    v.dim(r_, (2.5, u - g.cross_w / 2, zt + 6.5), (2.5, u, zt + 6.5), (0, -25), fi(g.cross_w / 2), text_off=(40, -14))
    v.line(r_.px((2.5, u, zt + 7)), r_.px((2.5, u, zb)), RED, 1.4, "--")
    v.dim(r_, (2.5, u - 1.75, zt), (2.5, u - 1.75, zt + c.clip.above_beam_in), (95, 0), fi(c.clip.above_beam_in))
    v.text((1370, 955), "one crossing, enlarged", 12, ha="center")
    tip(v, "End with ONE hole up. Low side of the mark.\nFree leg points away from the beam.\nE and F are mirror images.")


def _main(k, v, roles, hot, cam=CAM, rect=MAIN, extra=(), keep=lambda q: True):
    sol = k.solids(roles, hot, keep) + list(extra)
    return v.view(sol, cam, k.box, rect), sol


def d_lift(k, v):
    g, fi = k.g, feet_inches
    noted = lambda q: "crossing" in q.name or q.role != "bolt"
    lifted = np.array([0, 0, 38.0])
    third = [P({**q, "center": q.center + lifted}) for q in k.up if q.role in ("beam", "angle", "bolt") and (q.name.startswith(("beam 3", "angle 3", "crossing bolt 3")))]
    third = [q for q in third if not (q.role == "bolt" and q.name.startswith("angle"))]
    rest = lambda q: noted(q) and (q.role in ("pier", "post", "saddle") or (q.name.startswith(("beam 1", "angle 1", "crossing bolt 1")) and not (q.role == "bolt" and q.name.startswith("angle"))))
    sol = k.solids("pier post saddle beam angle bolt", "", rest) + [k.sd.solid(q, "new" if q.role == "beam" else "steel_new" if q.role == "angle" else None) for q in third]
    view = v.view(sol, CAM, np.vstack([k.box, [(0, 60, 200)]]), MAIN)
    hook = np.array([g.post_x[2], g.pt(72, 0)[0], 230.0])
    for u in (48, 108):
        y, z = g.pt(u, 6)
        v.line(view.px((g.post_x[2], y, z + 38)), view.px(hook), INK, 2.0)
    v.arrow((view.px(hook)[0] + 60, view.px(hook)[1] + 20), (view.px(hook)[0] + 60, view.px(hook)[1] + 110), RED, 3)
    v.note(view, (g.post_x[2], g.pt(0, 0)[0], g.pt(0, 0)[1] + 38), "LOW end to the south", (40, 70))
    side = v.view([s for s in k.solids("post saddle beam angle", "", lambda q: q.role != "bolt" and (q.name.endswith("3") or " 3" in q.name or "S3" in q.name or "N3" in q.name))], r3.Camera(90, 0),
                  np.array([(168, -8, 66), (168, 150, 150)]), (1130, 560, 450, 330), margin=2)
    a, b = (170, *g.pt(0, -g.beam_d / 2)), (170, *g.pt(g.post_u["S"], -g.beam_d / 2))
    v.dim(side, a, b, (12, 34), fi(g.post_u["S"]), text_off=(30, 24))
    v.text((1355, 935), "along the beam, from the low end\nto the middle of the south saddle", 12, ha="center")
    tip(v, f"About {round(k.beam_ready_lb, -1):.0f} lb with its angles.\nNobody under it. Slings stay on\nuntil its four bolts are in.\nWest beam, east beam, then the middle one.")


def d_bolt(k, v):
    g, c = k.g, k.c
    keep = lambda q: not (q.role == "bolt" and q.name.startswith("angle"))
    view, _ = _main(k, v, "pier post saddle beam angle bolt", "", keep=keep)
    for u in (g.cross_u[0], g.cross_u[3]):
        y, z = g.pt(u, g.beam_d / 2)
        v.line(view.px((g.post_x[0] - 25, y, z)), view.px((g.post_x[2] + 25, y, z)), RED, 1.8, "--")
    y, z = g.pt(g.cross_u[3], g.beam_d / 2)
    v.note(view, (g.post_x[2] + 25, y, z), "string along the marks", (-20, -60), color=RED)
    t = np.array([g.post_x[2], *g.pt(g.post_u["S"], 0)])
    hot = k.solids("post saddle beam", "", keep) + k.solids("bolt", "bolt", lambda q: q.name.startswith("saddle bolt"))
    m = v.magnify(view, t, hot, r3.Camera(105, 14), 13, (1330, 690), 230)
    v.tag(m, (g.post_x[2] + 3.4, *g.pt(g.post_u["S"] - 3, -g.beam_d / 2 + c.saddle.bolt_above_seat_in)), "1", (-60, -70))
    v.text((1330, 945), "two bolts, 13/16 in holes", 12, ha="center")
    tip(v, "One beam at a time. West, east, middle:\nthe middle one goes to the strings.\nSame shims on both sides. Bolts snug, not more.")


def d_cross(k, v):
    g, fi = k.g, feet_inches
    keep = lambda q: not (q.role == "bolt" and q.name.startswith("angle"))
    view, _ = _main(k, v, "pier post saddle beam angle cross bolt", "cross", keep=keep)
    y, z = g.pt(g.cross_u[0], g.cross_h - 4)
    v.dim(view, (g.post_x[2], y, z), (g.cross_half, y, z), (-14, 60), fi(g.cross_half - g.post_x[2]))
    v.tag(view, (-90, *g.pt(g.cross_u[0], g.cross_h)), "D", (-40, 110))
    t = np.array([0.0, *g.pt(g.cross_u[1], g.beam_d / 2 + 3)])
    v.magnify(view, t, k.solids("beam angle cross", "cross", keep), r3.Camera(200, 42), 15, (1330, 700), 220)
    v.text((1330, 945), "joint over the middle of the middle beam", 12, ha="center")
    tip(v, "On edge, against the uphill side of the angles.\nLowest line first. Joint in the middle.")


def d_crossbolt(k, v):
    g, c = k.g, k.c
    view, _ = _main(k, v, "pier post saddle beam angle cross bolt", "")
    x = g.post_x[2]
    t = np.array([x, *g.pt(g.cross_u[1] - 2, g.beam_d / 2 + 1)])
    hot = k.solids("beam angle cross", "") + k.solids("bolt", "bolt", lambda q: q.name.startswith("angle")) + k.solids("bolt", "", lambda q: q.name.startswith("crossing"))
    m = v.magnify(view, t, hot, r3.Camera(150, 20), 13, (1330, 700), 235)
    v.tag(m, (x + g.beam_w / 2 + c.clip.gauge_in, *g.pt(g.cross_u[1] - 2.6, g.beam_d / 2 + c.clip.cross_bolt_above_in)), "3", (70, -50))
    v.text((1330, 958), "low side: heads. High side: 2 in washer, nut", 12, ha="center")
    tip(v, "One bolt in each angle, two at every crossing.")


def d_feet(k, v):
    g, fi = k.g, feet_inches
    view, _ = _main(k, v, "pier post saddle beam angle cross bolt foot", "foot")
    y, z = g.pt(g.cross_u[0], g.cross_h)
    e = -g.cross_half
    v.dim(view, (e, y, z), (g.foot_x[0], y, z), (-20, 60), fi(g.foot_x[0] - e), text_off=(25, 24))
    v.dim(view, (g.foot_x[4], y, z), (g.foot_x[5], y, z), (-22, 70), fi(g.foot_x[1] - g.foot_x[0]))
    t = np.array([g.foot_x[8], *g.pt(g.cross_u[0], g.cross_h + 4)])
    m = v.magnify(view, t, k.solids("beam angle cross bolt foot", "foot"), r3.Camera(160, 28), 11, (1330, 700), 220)
    v.tag(m, (g.foot_x[8], *g.pt(g.cross_u[0] - 1, g.cross_h + 6)), "9", (-70, -60))
    v.text((1330, 945), "simplified: the real foot has its own shape", 12, ha="center")
    tip(v, "Ten feet on each line.\n7/32 in hole, sealant, pad, foot, lag screw.")


def d_rails(k, v):
    g, fi = k.g, feet_inches
    view, _ = _main(k, v, "pier post saddle beam angle cross bolt foot rail", "rail")
    for j, u in enumerate(g.cross_u):
        e = 1 if j % 2 == 0 else -1
        for s in (168.0, 336.0):
            v.dot(view.px((e * (s - g.rail_len / 2), *g.pt(u, g.panel_h0))), 7, RED)
    y, z = g.pt(g.cross_u[0], g.panel_h0)
    a = -g.rail_len / 2
    for x0, x1 in ((a, a + 168), (a + 168, a + 336), (a + 336, -a)):
        v.dim(view, (x0, y, z), (x1, y, z), (-26, 85), fi(x1 - x0))
    v.tag(view, (-150, *g.pt(g.cross_u[3], g.panel_h0)), "11", (-30, -80))
    v.text((60, 930), "red dots: splices (12), at different places in neighbouring lines", 13, color=RED)
    tip(v, f"Each line {fi(g.rail_len)} long.\nRails 1-1/2 in past the panels at each end.\nOne grounding lug on each line.")


def d_panels(k, v, row):
    g, p, fi = k.g, k.p, feet_inches
    done = lambda q: q.role != "panel" or q.name.startswith("panel 2") or row == 1
    sol = k.solids("pier post saddle beam angle cross bolt foot rail", "") + [k.sd.solid(q, "panel_new" if q.name.startswith(f"panel {row}") else None) for q in k.up if q.role == "panel" and done(q)]
    view = v.view(sol, CAM, k.box, MAIN)
    h, top = g.panel_h0 + g.panel_t, []
    for u in g.cross_u[2 * (row - 1):2 * row]:
        for i in range(p.layout.cols + 1):
            x = -g.array_w / 2 + i * (g.panel_w + p.layout.col_gap_in) - (p.layout.col_gap_in / 2 if 0 < i < p.layout.cols else p.layout.col_gap_in if i else 0)
            top.append((view.px((x, *g.pt(u, h))), i in (0, p.layout.cols)))
    for q, end in top:
        v.dot(q, 5, RED if end else "#111111")
    v.tag(view, (30, *g.pt(g.cross_u[2 * row - 1], h)), "15", (-40, -100))
    v.text((60, 930), f"red dots: end clamps ({sum(e for _, e in top)}).  black dots: mid clamps ({sum(not e for _, e in top)}).", 13)
    if row == 2:
        u0 = -g.overhang + g.panel_h + p.layout.row_gap_in
        x = g.array_w / 2
        v.dim(view, (x, *g.pt(u0, h)), (x, *g.pt(g.cross_u[2], h)), (70, 25), fi(p.layout.rail_from_panel_end_in), text_off=(50, 10))
    tip(v, "Start at the west end with two end clamps.\nLeads capped, never joined." if row == 2 else "Same clamps. End caps on the rails at the end.\nLeads stay capped and apart.")


# ---- the document ---------------------------------------------------------------------------------------------------------------
def assumptions(p: P, c: P, g: P) -> list[list[str]]:
    fi = feet_inches
    return [
        ["Soil", "ordinary clay, the weakest natural soil in the code's table", "O-3, E-7", "2, 5"],
        ["Hole", f"{c.pier.dia_in:g} in wide, {fi(c.pier.depth_in)} deep, on the safe side: enough even without the higher soil pressure that the code allows for posts that may lean a little", "O-22, E-7", "2 to 5"],
        ["Frost", f"plastic liner over the top {fi(c.build.liner_depth_in)}, a little more than the frost depth", "E-26", "2"],
        ["Cage", "none: the steel post carries all the bending. A cage, if the engineers want one, goes into the hole before the post", "E-24", "4, 5"],
        ["Rust", "zinc, a coating at the concrete line, sloped concrete, sealant, a yearly look", "E-25", "3, 5"],
        ["Wind", f"{p.design_criteria.wind_speed_mph:g} mph, more than the current map probably asks for", "E-23", "all"],
        ["Lumber", "treated for ground contact and dried after treatment", "O-4", "6, 10"],
        ["Steel parts", "welded saddles and bolted angles as drawn", "E-25, O-23", "3, 7 to 11"],
        ["Temporary bracing", "timbers and 2x4 as in step 4 until the concrete is seven days old, none afterwards", "W-16", "4 to 11"],
        ["Shutdown and wiring", "by the electrical design; the electrician decides", "O-10, A-3", "14, wiring"],
    ]


def document(k: Kit, sts: list[P]) -> str:
    from .steel_doc import table

    p, c, g, n = k.p, k.c, k.g, k.cnt
    t = [f"""<!-- Generated by python -m canopy.steel. Do not edit: change design/steel_canopy.toml or canopy/steel_guide.py. -->
# Build guide: one canopy, step by step

> **Not for construction yet.** This waits for the family's engineers. It is not a stamped design and the author is not a licensed engineer. Nothing here has been tried on site.
> Where a question is still open, the guide uses a cautious assumption and says so. The plan itself is [here](plan.md).

![One canopy from two sides](overview.png)

{len(sts)} steps, one picture each, for one canopy. Build it completely, then the second one, which is the same. Drill and pour for both together if the truck and the auger are there anyway.

## Assumed for now, to be confirmed

Every number in this guide comes from the design inputs. When an answer changes one, the guide is written again with it. The codes point to the [open questions](../open_questions.md).

{table(["What", "Assumed", "To confirm", "Steps"], assumptions(p, c, g))}

**Do not order the steel, drill or pour before the first five and the steel parts are confirmed.** They cannot be changed afterwards.

## Before step 1

- **When it is confirmed, order the steel first.** It takes longest, and a post cannot be shortened on site without spoiling its saddle or its zinc.
- Order lumber that was dried after treatment, and store it on sticks, under cover, off the ground.
- Crew of three. One runs the machine, two guide and bolt.
- Machines: backhoe, skid steer with the {c.pier.dia_in:g} in auger, slings rated for 1,000 lb or more, a lift or two scaffolds. **People work from the lift or scaffold**, not from a bucket, a ladder against a post, or the timber itself.
- Helmets, gloves and eye protection. No lifting in wind.
- Buy from the [materials list](bom.csv): it covers both canopies and has spares. The counts below are exact, for one canopy.

## How to read the pictures

| On the picture | Means |
|---|---|
| Yellow timber, rails, coating and concrete; red steel; bright blue panels | New in this step |
| Grey | Already there |
| Green | Temporary, or the plastic liner |
| A letter in a yellow square, a number in a red circle | A part from the lists below |
| Blue figures | Measurements |
| A large circle joined to a spot | That spot, enlarged |

## The parts

![Parts of one canopy](guide/parts.png)

{table(["Code", "Part", "Number", "What it is"], [[a, v[1], v[0], v[2]] for a, v in n.items()])}

All bolts are hot-dip galvanized hex bolts. The washer under the nut must sit flat. Buy the lengths listed: a shorter one leaves thread in the joint, a longer one can run out of thread before it is tight.
Also at hand: galvanized shims, flashing tape, wood preservative, roofing sealant, zinc-rich paint."""]
    grp = ""
    for s in sts:
        if s.group != grp:
            grp = s.group
            t.append(f"## {grp}")
        b = [f"### Step {s.n}. {s.title}", f"![Step {s.n}: {s.title}](guide/step_{s.n:02d}.png)"]
        if s.get("warn"):
            b.append(f"**Warning:** {s.warn}")
        if s.parts:
            b.append("You need:\n\n" + table(["Number", "Code", "Part"], [[q, a, n[a][1] + (f", {x}" if x else "")] for a, q, x in s.parts]))
        b.append(f"Tools: {s.tools}.")
        b.append("\n".join(f"{i}. {x}" for i, x in enumerate(s.text, 1)))
        b.append("**Check before going on:**\n\n" + "\n".join(f"- {x}" for x in s.check))
        b.append("Still to confirm: " + ", ".join(s.confirm) + ".")
        t.append("\n\n".join(b))
    t.append("""## Wiring

This is an electrician's work and needs inspection. Follow the [electrical design](../calcs/electrical.md); its strings, wire sizes and grounding stay valid.

1. Fix the isolator and the conduit to a steel post with stainless band clamps. **Do not drill or weld the posts**: it breaks the zinc.
2. Ground rods, and the bond between rails, posts and rods, as in the electrical design. Whether the posts themselves count as grounding is for the inspector (A-3).
3. The strings stay disconnected at the panels until isolators and inverters are connected and checked.

## Afterwards

- **After the first summer** tighten every bolt again: the timber shrinks. The saddle bolts only snug. Repeat after the second summer.
- **Every spring** walk round it. Look at the concrete line of each post, the zinc, the sealant, the bolts, split timber, loose clamps, rubbing wires. Paint bare steel with zinc-rich paint.
- **After a storm** sight along the posts. If one leans or its concrete has a gap to the soil, keep away from the canopy and have it repaired: its neighbours then carry its share.
- **In winter** snow slides off the low side, the south. Keep people, vehicles and anything fragile out of that strip.
- Keep fertilizer and manure away from the posts. Hang nothing from the beams. Put a bollard or a big stone where a vehicle could hit a post (W-16).
""")
    return "\n\n".join(t)


def parts_picture(k: Kit) -> Pic:
    v, g = Pic(), k.g
    v.text((24, 24), "NOT FOR CONSTRUCTION - waiting for the engineers", 11, color=RED, weight="bold")
    v.text((24, 66), "Parts of one canopy", 21, weight="bold")
    sol, y = [], 0.0
    lab = []

    def lay(faces, key, tone, code, length):
        nonlocal y
        sol.append(r3.Solid(key, faces, tone))
        lab.append((code, y, length))
        y -= 30

    for code, ln in (("B", "N"), ("A", "S")):
        y0 = g.seat[ln][0]
        group = [k.sd.solid(q, "steel_new") for q in k.pt if q.role in ("post", "saddle") and f"{ln}2" in q.name]
        # lying down: up becomes east, north stays up on the page
        turn = lambda f, y0=y0, y=y: np.stack([f[:, 2] - g.foot, f[:, 1] - y0 + y, -f[:, 0]], axis=1)
        for s in group:
            sol.append(r3.Solid(s.key, [turn(f) for f in s.faces], s.tone))
        lab.append((code, y, g.post_len[ln]))
        y -= 34
    lay(r3.box(((g.cross_half - .125) / 2, y, 0), (1, 0, 0), (0, 0, 1), (g.cross_half - .125, 7.25, 3.5)), "D", "new", "D", g.cross_half - .125)
    lay(r3.box((g.length / 2, y, 0), (1, 0, 0), (0, 0, 1), (g.length, 11.25, 1.5)), "C", "new", "C", g.length)
    view = v.view(sol, r3.Camera(180, 70), np.array([(-14, 18, 0), (246, y + 14, 0)]), (20, 100, 1060, 560), margin=2)
    for code, yy, ln in lab:
        a = view.px((-6, yy, 0))
        v.badge((a[0] - 24, a[1]), code, 16)
        b = view.px((ln + (16 if code in "AB" else 4), yy, 3))
        v.text((b[0] + 6, b[1]), f"x {k.cnt[code][0]}\n{feet_inches(ln)}", 12.5, weight="bold")
    pair = [q for q in k.pt if q.role == "angle" and q.name.startswith("angle 2b")]
    w = v.view([k.sd.solid(P({**q, "size": (0.9, 0.9, 0.5), "center": q.center - q.z_dir * (k.g.cross_w / 2 + 0.19)}), "panel") for q in k.pt if q.role == "bolt" and q.name.startswith("angle 2b")] + [k.sd.solid(q, "steel_new") for q in pair] + [k.sd.solid(q) for q in k.pt if q.name == "crossing bolt 2b"], r3.Camera(150, 22), np.vstack([k.sd.corners(q) for q in pair]), (330, 690, 420, 280), margin=1)
    for e, code in ((-1, "E"), (1, "F")):
        q = next(q for q in pair if q.name.endswith("we"[e > 0]))
        v.tag(w, tuple(q.center), code, (e * 110, 30), 16)
    v.text((540, 984), f"x {k.cnt['E'][0]} of each, a pair at every crossing", 12.5, ha="center", weight="bold")
    v.parts_box([(f"{q} x", code, name) for code, (q, name, _) in k.cnt.items() if code.isdigit()], width=440, title="Hardware, rails and panels")
    return v


def _draw(n: int, moment: float) -> str:
    """Picture of step n, or of the parts (0), in a process of its own. Returns what is wrong with it."""
    p, c = steel.inputs()
    g = steel.geometry(p, c)
    c.info_moment = moment
    k = Kit(p, c, g, steel.quantities(p, c, g))
    if n:
        s = steps(k)[n - 1]
        pic, name = k.pic(s), f"step_{n:02d}.png"
        s.draw(k, pic)
    else:
        pic, name = parts_picture(k), "parts.png"
    pic.save(DIR / name)
    return f"{name}: " + "; ".join(pic.faults) if pic.faults else ""


def write(p: P, c: P, g: P, qn: P, info: P) -> None:
    c = P({**c})
    c.info_moment = info["top"]["moment"]
    k = Kit(p, c, g, qn)
    sts = steps(k)
    DIR.mkdir(parents=True, exist_ok=True)

    with ProcessPoolExecutor(min(8, os.cpu_count() or 2)) as ex:
        for fault in ex.map(_draw, range(len(sts) + 1), [c.info_moment] * (len(sts) + 1)):
            if fault:
                raise ValueError(fault)
    (OUT / "build.md").write_text(document(k, sts))
    data = {"canopies": p.layout.modules, "parts_for_one_canopy": {a: {"number": v[0], "name": v[1], "what": v[2]} for a, v in k.cnt.items()},
            "steps": [{"step": s.n, "group": s.group, "title": s.title, "picture": f"step_{s.n:02d}.png", "parts": [{"code": a, "number": q} for a, q, _ in s.parts], "tools": s.tools, "warning": s.get("warn", ""), "do": s.text, "check": s.check, "to_confirm": s.confirm} for s in sts]}
    (DIR / "steps.json").write_text(json.dumps(data, indent=1) + "\n")
