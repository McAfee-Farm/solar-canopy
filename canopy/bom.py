"""Bill of materials, cut list and hardware schedule, derived from the geometry.

Prices are rough 2026 retail estimates for budgeting only, not quotes.
"""

from __future__ import annotations

import math
from collections import defaultdict

from . import foundation
from .params import P

KERF = 0.25
STOCK_FT = {"2x12": (8, 10, 12, 14, 16), "4x4": (8, 10, 12), "4x6": (8, 10, 12), "8x8": (8, 10, 12, 14, 16), "8x8 No.1": (8, 10, 12, 14, 16), "10x10": (8, 10, 12, 14, 16), "2x10": (8, 10, 12, 14, 16),
            "2x8": (8, 10, 12), "2x6": (8, 10, 12), "6x6": (8, 10, 12, 14, 16)}
PRICE_PER_FT = {"2x12": 3.60, "2x10": 2.85, "2x8": 2.10, "4x4": 1.60, "4x6": 3.30, "8x8": 9.00, "2x6": 1.10, "6x6": 5.20,
                "8x8 No.1": 13.00, "10x10": 35.00}  # the last two: study only, see docs/study/comparison.md section 8. KDAT for 2x and 4x
STUDY_ONLY = ("6x6", "8x8 No.1", "10x10")  # timbers only the comparison study uses: no entry in design/sourcing.toml
BOLT_STOCK_IN = (4, 4.5, 5, 5.5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20)
ROLE_NAMES = {
    "post_south": "South post", "post_north": "North post", "beam": "Beam ply", "seat_block": "Seat block ply (under the beam)",
    "foot_block": "Foot block ply (behind the east-west brace foot)", "rafter_bent": "Bent rafter (at posts)",
    "rafter_field": "Field rafter", "brace_ns": "Knee brace, north-south", "brace_ew": "Knee brace, east-west",
    "blocking_seat": "Seat blocking (over the beams)", "blocking": "Mid-span rafter blocking",
}
ROLE_CUTS = {
    "post_south": "top cut on the roof slope; no notches",
    "post_north": "top cut on the roof slope; no notches",
    "beam": "square ends; butt over interior posts; cut to the measured post spacing",
    "seat_block": "square ends; three plies screwed together",
    "foot_block": "square ends; three plies screwed together",
    "rafter_bent": "trim to length; birdsmouth at each beam; brace bolt holes drilled in place",
    "rafter_field": "trim to length; birdsmouth at each beam",
    "brace_ns": "length is to the long point; top end dapped and trimmed to drawing S-8",
    "brace_ew": "square ends; do not trim the corners (the bolts need the end distance)",
    "blocking_seat": "square; fit between rafters, standing on the beam",
    "blocking": "square; fit between rafters",
}


WASHER_T, PLATE_T = 0.15, 0.25  # thickness of a round washer and of a plate washer, in
PLATE_USES = ("Beam to post",)  # 3 in plate washer at both ends
PLATE_NUT_USES = ("E-W brace and block to post",)  # 3 in plate washer under the nut only: it takes up the long shank in one piece
THREAD_TOL = 0.2  # the last threads before the shank are incomplete and a bolt may be a little short: keep this much in hand (in)
SHRINK = 0.04  # a green post may lose this share of its thickness as it dries: the nut must still find thread


def bolt_thread(dia: float, ln: float) -> float:
    """Thread length of a standard hex bolt (ASME B18.2.1)."""
    return 2 * dia + (0.25 if ln <= 6 else 0.5)


def bolt_fit(b: P) -> P:
    """Stock length, nut end and washers for a hex bolt through a stack of pieces.

    The nut goes on the thicker of the two outside pieces. NDS 12.3.7: thread may bear on no more than a quarter
    of that piece's thickness, so the plain shank must reach that far. The shank must also end inside the washers
    under the nut, or the nut runs out of thread before it clamps: washers are added until it does, with room for
    a green post to shrink.
    """
    head_t = PLATE_T if b.use in PLATE_USES else WASHER_T
    t_nut = max(b.plies[0], b.plies[-1])
    for ln in BOLT_STOCK_IN:
        shank = ln - bolt_thread(b.dia, ln)
        if ln >= b.grip + 1.25 and shank >= head_t + b.grip - t_nut / 4 + THREAD_TOL:
            break
    else:
        raise ValueError(f"no stock bolt for a {b.grip} in grip")
    post_t = max(b.plies) if b.post else 0.0
    # washer stack needed under the nut. A post brings its own shrinkage allowance; without one, keep 0.1 in in hand
    need = shank - head_t - b.grip + SHRINK * post_t + (0.05 if b.post else 0.10)
    plate_nut = b.use in PLATE_USES or b.use in PLATE_NUT_USES
    if plate_nut:
        extra = max(0, math.ceil((need - PLATE_T) / WASHER_T - 1e-9))
        nut_washers, stack = f"3 in square plate washer{f' + {extra} round' if extra else ''}", PLATE_T + extra * WASHER_T
        n_round = extra
    else:
        n_round = max(1, math.ceil(need / WASHER_T - 1e-9))
        nut_washers, stack = f"{n_round} round washer{'s' if n_round > 1 else ''}", n_round * WASHER_T
    nut_on = "either end" if abs(b.plies[0] - b.plies[-1]) < 1e-9 else ("first piece listed" if b.plies[0] > b.plies[-1] else "last piece listed")
    return P(length=ln, shank=shank, thread_in_nut_piece=max(0.0, head_t + b.grip - shank), nut_piece_t=t_nut, nut_on=nut_on,
             head_washer="3 in square plate washer" if b.use in PLATE_USES else "1 round washer", nut_washers=nut_washers,
             round_washers=n_round + (0 if b.use in PLATE_USES else 1), plate_washers=2 if b.use in PLATE_USES else (1 if plate_nut else 0),
             nut_stack=stack, room_to_tighten=head_t + b.grip + stack - shank)


def bolt_length(b: P) -> float:
    return bolt_fit(b).length


def cut_list(g: P) -> list[dict]:
    """One row per group of identical pieces in one module."""
    groups = defaultdict(list)
    for m in g.members:
        if not m.section.startswith("steel"):  # the study's steel braces are counted with its steel parts
            groups[(m.role, m.section, round(m.length_in, 2))].append(m.id)
    rows = []
    for (role, sec, ln), ids in sorted(groups.items(), key=lambda kv: (list(ROLE_NAMES).index(kv[0][0]), -kv[0][2])):
        best = None
        for stock in STOCK_FT[sec]:
            per = int((stock * 12 + KERF) // (ln + KERF))
            if per >= 1:
                waste = stock * 12 / per - ln
                if best is None or waste < best[2] - 1e-9:
                    best = (stock, per, waste)
        stock, per, _ = best
        rows.append({"role": role, "name": ROLE_NAMES[role], "section": sec, "cut_length_in": ln, "qty_per_module": len(ids),
                         "stock_ft": stock, "pieces_per_stock": per, "stock_per_module": math.ceil(len(ids) / per),
                         "cuts": ROLE_CUTS[role], "member_ids": " ".join(ids)})
    return rows


def _fmt_len(inches: float) -> str:
    ft, rem = divmod(round(inches * 8) / 8, 12)
    return f"{int(ft)}'-{rem:g}\""


TIE_NAILS = 18  # connector nails in one hurricane tie
BLOCK_SCREWS = 8  # screws holding the plies of one post block together
BLOCKING_SCREWS = 6  # screws in one mid-span block, three each end


def quantities(p: P, g: P) -> P:
    """Exact counts for one canopy, without spares. The bill of materials and the build guide both start from these."""
    f, fd, cn, r = p.frame, p.foundation, p.connectors, p.rail
    q = P()
    q.posts = 2 * (f.bays + 1)
    groups = defaultdict(int)
    for bt in g.bolts:
        groups[(bt.use, bt.plies, bt.dia, bool(bt.post))] += 1
    q.bolt_groups = dict(groups)
    q.bolts_by_use, q.bolts_by_length, q.nuts, q.round_washers, q.plate_washers = {}, defaultdict(int), 0, 0, 0
    for (use, plies, dia, in_post), qty in groups.items():
        fit = bolt_fit(P(use=use, grip=sum(plies), plies=plies, dia=dia, post=in_post))
        q.bolts_by_use[use] = P(qty=qty, length=fit.length, round_washers=fit.round_washers * qty, plate_washers=fit.plate_washers * qty, fit=fit)
        q.bolts_by_length[fit.length] += qty
        q.nuts += qty
        q.round_washers += fit.round_washers * qty
        q.plate_washers += fit.plate_washers * qty
    q.bolts_by_length = dict(sorted(q.bolts_by_length.items()))
    q.sds_rafter, q.sds_ply = len(g.screws), len(g.ply_screws)
    q.straps = g.beam_splices
    q.strap_nails = g.beam_splices * 2 * cn.strap_nails_per_side
    q.bases = q.posts
    q.ties = len(g.field_rafter_x) * 2 * f.ties_per_field_seat
    q.tie_nails = q.ties * TIE_NAILS
    q.seat_blocking = sum(1 for m in g.members if m.role == "blocking_seat")
    q.nails_16d_rafters = len(g.rafter_x) * 2 * f.rafter_toe_nails
    q.nails_16d_bent_rafters = len(g.bent_rafter_x) * 2 * f.rafter_toe_nails
    q.nails_16d_blocking = q.seat_blocking * (2 * f.seat_blocking_end_nails + f.seat_blocking_toe_nails)
    q.ply_row_screws = sum((int((xb - xa) // 16) + 1) * 2 * 2 for xa, xb in zip(g.beam_breaks, g.beam_breaks[1:])) * 2
    q.post_blocks = sum(1 for m in g.members if m.role in ("seat_block", "foot_block")) // f.seat_block_plies
    q.block_screws = q.post_blocks * BLOCK_SCREWS
    q.blocking = sum(1 for m in g.members if m.role == "blocking")
    q.blocking_screws = q.blocking * BLOCKING_SCREWS
    q.lfeet = g.lfoot_count
    q.rail_lines = len(g.rail_u)
    q.rail_pieces_per_line = math.ceil(g.rail_len / r.stock_length_in)
    q.rail_pieces = q.rail_lines * q.rail_pieces_per_line
    q.rail_splices = q.rail_lines * (q.rail_pieces_per_line - 1)
    q.mid_clamps = q.rail_lines * (p.layout.cols - 1)
    q.end_clamps = q.rail_lines * 2
    q.lugs = q.rail_lines
    q.end_caps = q.rail_lines * 2
    q.panels = p.layout.rows * p.layout.cols
    q.rebar_verticals = q.posts * fd.rebar_vertical_count
    q.rebar_ties = q.posts * len(foundation.cage(p, g).tie_z)
    return q


# The entry of design/sourcing.toml (what to look for, a proposed model, an alternative) that each row is bought to.
# Matched on the start of the item text, first match wins. Rows bought to one specification share a key.
SOURCING_KEYS = [
    ("8x8 x 8 ft", "temporary_timber"), ("8x8", "lumber_post"), ("2x4", "temporary_timber"), ("2x", "lumber_kdat"), ("4x6", "lumber_kdat"),
    ("Hex bolt", "hex_bolt"), ("heavy hex nut", "hex_nut"), ("round washer", "round_washer"), ("plate washer", "plate_washer"),
    ("Simpson SDS", "sds_screw"), ("Simpson MSTA", "strap"), ("Strap nail", "nail_10d"), ("Simpson MPB", "post_base"),
    ("Simpson H10", "hurricane_tie"), ("connector nail", "connector_nail"), ("16d common nail", "nail_16d"),
    ("Structural wood screw", "structural_screw"), ("Wood preservative", "preservative"), ("Butyl flashing tape", "flashing_tape"),
    ("EPDM or butyl pad", "isolation_pad"), ("Polyurethane sealant", "sealant"),
    ("Concrete,", "concrete"), ("Form tube", "form_tube"), ("rebar ties", "rebar_tie"), ("rebar, grade", "rebar"), ("Tie wire", "tie_wire"),
    ("Concrete pad", "cage_support"), ("Bagged concrete", "cage_support"), ("Gravel", "gravel"),
    ("rail,", "rail"), ("bonded splice", "rail_splice"), ("L-foot", "l_foot"), ("Lag screw", "l_foot_lag"), ("UFO mid clamp", "mid_clamp"),
    ("End clamp", "end_clamp"), ("Grounding lug", "ground_lug"), ("Rail end cap", "rail_end_cap"),
    ("460 W bifacial module", "owned"), ("IMO SI32", "owned"),
    ("cable gland", "cable_gland"), ("8 AWG PV wire", "pv_wire"), ("Staubli", "mc4"), ("PV wire clips", "wire_clip"), ("AWG THWN-2", "ground_wire_insulated"),
    ("1-1/2 in Schedule 40", "pvc_conduit_40"), ("Schedule 80", "pvc_conduit_80"), ("1-1/2 in PVC fittings", "pvc_fittings"),
    ("Underground pull box", "handhole"), ("NEMA 3R pull box", "pull_box"),
    ("DC surge protective device", "surge_protector"), ("Ground rod clamp", "ground_rod_clamp"), ("Ground rod", "ground_rod"),
    ("AWG bare copper", "bare_copper"), ("Rebar ground clamp", "rebar_ground_clamp"), ("Underground warning tape", "warning_tape"),
    ("EMT or rigid metal conduit", "metal_conduit"), ("NEC labels", "labels"),
    ("Module-level rapid-shutdown", "rapid_shutdown_receiver"), ("Second normally-closed contact", "stop_contact"),
    ("Wood stakes", "stakes"), ("Plywood", "plywood"), ("Steel pipe bollard", "bollard"),
    ("Skid steer with", "rental_auger"), ("Telehandler", "rental_lift_posts"), ("Rough-terrain scissor lift", "rental_scissor_lift"),
    ("Concrete vibrator", "rental_vibrator"), ("Ship auger bit", "auger_bit_clamps"), ("Walk-behind trencher", "rental_trencher"),
]


def sourcing_key(item: str, description: str = "") -> str:
    for text, key in SOURCING_KEYS:
        if text in item or (key == "owned" and text in description):
            return key
    raise ValueError(f"no sourcing key for the bill-of-materials row {item!r}: add it to bom.SOURCING_KEYS and design/sourcing.toml")


def build(p: P, g: P, elec: P) -> P:
    f, fd, cn = p.frame, p.foundation, p.connectors
    qn = quantities(p, g)
    nm = p.layout.modules
    items: list[dict] = []

    def add(cat, item, desc, per_module, unit, unit_cost, owned=0, note="", total=None, key=None):
        """key: the part's entry in design/sourcing.toml (what to look for, a proposed model, an alternative).
        Rows that are bought to one specification share a key (the bolts of every length, the lumber of one treatment)."""
        qty = per_module * nm if total is None else total
        buy = max(qty - owned, 0)
        items.append({"category": cat, "item": item, "description": desc, "qty_per_module": per_module if total is None else "",
                          "qty_total": qty, "unit": unit, "owned": owned, "to_buy": buy, "unit_cost_usd": unit_cost,
                          "ext_cost_usd": round(buy * unit_cost, 2), "note": note, "sourcing_key": key or sourcing_key(item, desc)})

    # ---- lumber
    cuts = cut_list(g)
    stock = defaultdict(int)
    for c in cuts:
        stock[(c["section"], c["stock_ft"])] += c["stock_per_module"]
    kdat = "No.2 SYP, pressure treated (UC4A), kiln-dried after treatment (KDAT) or dried to 19 % or less before drilling"
    grade = {"8x8": "No.2 SYP timber, surfaced four sides to 7-1/2 x 7-1/2 in (rough-sawn posts do not enter the post base), pressure treated UC4B (ground contact, heavy duty); straight, measured at the yard"}
    for (sec, st), n in sorted(stock.items()):
        uses = ", ".join(sorted({c["name"].lower() for c in cuts if c["section"] == sec and c["stock_ft"] == st}))
        spare = 1 if (n >= 6 or sec == "4x6") and sec != f.post else 0  # the braces have long angled cuts: one spare of each length
        add("Lumber", f"{sec} x {st} ft", grade.get(sec, kdat), n + spare, "ea", round(PRICE_PER_FT[sec] * st, 2),
            note=uses + ("; includes one spare" if spare else ""), key="study" if sec in STUDY_ONLY else None)

    # ---- structural hardware
    npost = qn.posts
    d = f.brace_bolt_dia_in
    groups = defaultdict(int)
    for bt in g.bolts:
        assert bt.dia == d, "one bolt diameter throughout"
        groups[(bt.use, bt.plies, bt.dia, bool(bt.post))] += 1
    sched, by_len, nfast, n_plate, n_round, shank_min = [], defaultdict(int), 0, 0, 0, {}
    for (use, plies, dia, in_post), qty in groups.items():
        fit = bolt_fit(P(use=use, grip=sum(plies), plies=plies, dia=dia, post=in_post))
        sched.append({"use": use, "qty_per_module": qty, "dia_in": dia, "pieces_in": " + ".join(f"{t:g}" for t in plies), "grip_in": sum(plies),
                      "bolt_length_in": fit.length, "plain_shank_in": fit.shank, "nut_on": fit.nut_on, "under_head": fit.head_washer,
                      "under_nut": fit.nut_washers, "thread_in_nut_piece_in": round(fit.thread_in_nut_piece, 2)})
        by_len[fit.length] += qty
        shank_min[fit.length] = fit.shank
        nfast += qty
        n_plate += fit.plate_washers * qty
        n_round += fit.round_washers * qty
    for ln, qty in sorted(by_len.items()):
        add("Structural hardware", f"Hex bolt {d} x {ln:g} in", f"hot-dip galvanized ASTM A307 Grade A, plain shank {shank_min[ln]:g} in long (thread no longer than {ln - shank_min[ln]:g} in); not threaded rod, not carriage bolts",
            qty, "ea", round(2.2 + 0.72 * ln, 2), note="see hardware.csv for where each length goes, which end takes the nut and how many washers")
    add("Structural hardware", f"{d} in heavy hex nut", "hot-dip galvanized, tapped oversize for galvanized bolts", math.ceil(nfast * 1.05), "ea", 0.75, note="5 % spare included")
    add("Structural hardware", f"{d} in round washer, 2 in OD", "hot-dip galvanized; under every head and nut, with extra under the nut where hardware.csv says so",
        math.ceil(n_round * 1.15 / 5) * 5, "ea", 0.60, note="15 % spare: more go on when the bolts are re-tightened after the posts dry")
    add("Structural hardware", f"3 x 3 x 1/4 in plate washer for {d} in bolt", "hot-dip galvanized; both ends of every beam-to-post bolt, and under the nut of the long east-west brace bolts", n_plate, "ea", 6.00)
    nscrew = qn.sds_rafter + qn.sds_ply
    add("Structural hardware", f"{f.rafter_post_screw} structural screw", f"Strong-Drive SDS 1/4 x {f.rafter_post_screw_length_in:g} in, double-barrier coating; "
        f"{g.rafter_post.n} through each bent rafter into the post ({len(g.screws)}), and {2 * g.ply_screws_per_interface} through the beam plies at each beam end of a butt joint ({len(g.ply_screws)})",
        math.ceil(nscrew * 1.08 / 4) * 4, "ea", 1.10,
        note="8 % spare. Not the 3 in SDS screws that come with the post bases")
    add("Structural hardware", cn.strap, f"strap tie, 16 gauge, {cn.strap_length_in} in, ZMAX; across each beam butt joint, on the outer face at mid-depth", g.beam_splices, "ea", 4.50,
        note="the ZMAX (Z) version only: the plain G90 strap is not for treated lumber, and no hot-dip galvanized MSTA36 is made")
    add("Structural hardware", "Strap nail 0.148 x 2-1/2 in (10d x 2-1/2)", f"hot-dip galvanized; not the 3 in nail sold as 10d common; {2 * cn.strap_nails_per_side} per strap: every hole but the one nearest the joint on each side",
        math.ceil(qn.strap_nails * 1.25 / 10) * 10, "ea", 0.07, note="25 % spare")
    add("Structural hardware", f.post_base, "moment post base for 8x8, ZMAX, with (36) SDS 1/4 x 3 screws", npost, "ea", 300.0,
        note="fixed to a template before the pour; do not wet-set (ESR-3050). Ask Simpson about stainless screws for UC4B posts before ordering")
    ties = qn.ties
    add("Structural hardware", f.rafter_tie, "hurricane tie, ZMAX; at every field-rafter seat, one on each face of the beam", ties, "ea", 3.80)
    add("Structural hardware", "0.148 x 1-1/2 in connector nail", f"hot-dip galvanized, {TIE_NAILS} per tie", math.ceil(qn.tie_nails * 1.1 / 50) * 50, "ea", 0.06, note="10 % spare")
    nails = qn.nails_16d_blocking + qn.nails_16d_rafters
    add("Structural hardware", "16d common nail, 0.162 x 3-1/2 in", f"hot-dip galvanized; every rafter to every beam: {f.rafter_toe_nails} toe-nails; "
        f"seat blocking: {f.seat_blocking_end_nails} toe-nails each end and {f.seat_blocking_toe_nails} to the beam", math.ceil(nails * 1.2 / 50) * 50, "ea", 0.09, note="20 % spare")
    add("Structural hardware", "Structural wood screw 0.22 x 4 in", f"exterior coated for treated lumber (Simpson SDWS22400DB or equal); holds plies and blocks together, no rated value is claimed for it: "
        f"beam plies, 2 rows at 16 in from each face; post blocks, {BLOCK_SCREWS} from the outer face only (4 in stops short of the face that beds on the post); "
        "mid-span blocking, 3 each end (toe-screwed at the bent rafters)",
        math.ceil((qn.ply_row_screws + qn.block_screws + qn.blocking_screws) * 1.1 / 10) * 10, "ea", 0.65, note="10 % spare")
    add("Structural hardware", "Wood preservative, copper naphthenate", "at least 2 % copper as metal (AWPA M4 field treatment); brush on every cut end, dap, birdsmouth and bored hole", 1, "gal", 67.0)
    beam_top_ft = 2 * (g.beam_breaks[-1] - g.beam_breaks[0]) / 12
    add("Structural hardware", "Butyl flashing tape, 6 in x 50 ft", "over the beam tops, block tops, post tops, brace leaf tops and lap tops", math.ceil((beam_top_ft + npost * 3) * 1.4 / 50), "roll", 38.0, note="40 % allowance for laps and the brace tops")
    add("Structural hardware", "EPDM or butyl pad, 2 x 4 in", "under every L-foot: keeps aluminium off the copper-treated rafter", g.lfoot_count, "ea", 0.50)
    add("Structural hardware", "Polyurethane sealant, 10 oz", "L-foot lag holes", 2, "tube", 9.0)

    # ---- foundations
    pr = foundation.pier(p, g)
    cg = foundation.cage(p, g)
    yd3 = pr.volume_ft3 * npost / 27
    add("Foundations", f"Concrete, {fd.concrete_fc_psi} psi, air-entrained", f"{npost} piers, {fd.pier_dia_in} in dia x {fd.pier_depth_in + g.z_pier_top:.0f} in",
        round(yd3 * 1.12, 1), "yd3", 185.0, note="12 % allowance for over-size holes; ready-mix")
    tubes = math.ceil(npost * nm / (144 // fd.form_tube_length_in))  # sold in 12 ft lengths
    add("Foundations", f"Form tube, {fd.pier_dia_in} in dia x 12 ft", f"top {fd.form_tube_length_in} in of each pier: above grade and down below the frost line; {144 // fd.form_tube_length_in} pieces from each length",
        None, "ea", 264.0, total=tubes, note="widen the top of the hole to take the tube; brace it; fill round it with crushed stone")
    vert_len_ft = math.ceil(cg.vertical_len_in / 12 * 4) / 4
    n_ties = len(cg.tie_z)
    tie_len_ft = math.ceil((4 * fd.rebar_cage_square_in + 12) / 12 * 2) / 2
    add("Foundations", f"{fd.rebar_vertical} rebar, grade 60", f"{fd.rebar_vertical_count} verticals per pier, {cg.vertical_len_in:g} in long",
        npost * fd.rebar_vertical_count * vert_len_ft, "ft", 0.95, note=f"ESR-3050 Fig. 11A cage carried down the pier. This is the cut length: a 20 ft bar gives {int(240 // cg.vertical_len_in)} verticals, so buy {math.ceil(npost * nm * fd.rebar_vertical_count / int(240 // cg.vertical_len_in))} bars or have them cut to length")
    add("Foundations", f"{fd.rebar_tie} rebar ties, {fd.rebar_cage_square_in} in square, 135-degree hooks",
        f"{n_ties} per pier: {fd.rebar_tie_top_count} at {fd.rebar_tie_top_spacing_in} in from {fd.rebar_top_cover_in:g} in below the top, rest at {fd.rebar_tie_spacing_in} in ({tie_len_ft:g} ft of bar each)",
        npost * n_ties, "ea", 5.50)
    add("Foundations", "Tie wire, 16 gauge, 3.5 lb roll", "cage tying and hanging the cage from the template frame", 2, "roll", 9.0)
    add("Foundations", "Concrete pad, 16 x 16 in, 3 in thick, solid", f"one under each cage, on the gravel: gives the bars their {fd.rebar_cover_in} in of cover at the bottom. "
        f"A 12 in pad is too small: the bars of the {fd.rebar_cage_square_in} in cage would miss it. Cast on site a week ahead (retail patio stones are 2 in)", npost, "ea", 0.0)
    pad_bags = math.ceil(npost * nm * 16 * 16 * fd.rebar_cover_in / 1728 / 0.6 * 1.1)
    add("Foundations", "Bagged concrete mix, 80 lb", f"for the {npost * nm} cage pads (about 0.6 ft3 a bag, 10 % over); more is needed for the bollard footings and fill", None, "bag", 6.50, total=pad_bags,
        note="ordinary 4,000 psi bagged mix; not fast-setting post mix")
    add("Foundations", "Gravel, 3/4 in crushed", "6 in drainage layer at the base of each hole, tamped from the surface; and rodded into the gap round each form tube",
        round(npost * (pr.area_ft2 * fd.gravel_base_in / 12 + 2.5) / 27, 2), "yd3", 60.0, note="allows 2.5 ft3 per pier round the tube")

    # ---- racking
    r = p.rail
    lines, per_line = qn.rail_lines, qn.rail_pieces_per_line
    cols, rows_ = p.layout.cols, p.layout.rows
    add("Racking", f"{r.model} rail, {r.stock_length_in // 12} ft", f"{lines} rail lines of {_fmt_len(g.rail_len)}; {per_line} pieces per line", lines * per_line, "ea", 68.0)
    add("Racking", "XR100 bonded splice", "IronRidge BOSS bonded structural splice for XR100 (an internal splice with a bonding spring; no screws)", lines * (per_line - 1), "ea", 12.0, note="anywhere within a span, never in the end cantilever, 1 in clear of any clamp (IronRidge manual)")
    add("Racking", "L-foot with T-bolt and nut", "IronRidge slotted L-foot and its bonding T-bolt hardware (two part numbers), one per rail per rafter", g.lfoot_count, "ea", 6.30)
    add("Racking", f"Lag screw {r.lag_dia_in} x {r.lag_length_in:g} in, stainless", "into the rafter top edge, 7/32 in pilot hole", g.lfoot_count, "ea", 1.60)
    add("Racking", "UFO mid clamp", "between panels on each rail", lines * (cols - 1), "ea", 4.20)
    add("Racking", "End clamp for 35 mm frames", "IronRidge end clamp for 30 to 40 mm frames (the earlier clamp with a stopper sleeve is discontinued); one at each rail end", lines * 2, "ea", 5.80)
    add("Racking", "Grounding lug", "IronRidge lug for XR rails, tin-plated, for the 6 AWG bare copper; one per rail line", lines, "ea", 9.0)
    add("Racking", "Rail end cap", "for XR100; sold as left and right pairs, so these are half as many pairs", lines * 2, "ea", 1.35)

    # ---- electrical
    e = p.electrical
    npan = rows_ * cols * nm
    add("Electrical (owned)", p.panel.model, "460 W bifacial module", rows_ * cols, "ea", 0.0, owned=p.panel.count_owned)
    add("Electrical (owned)", "IMO SI32 DC isolator, 4-pole, 2-string", "one per canopy, on the north post nearest the lane, on the face away from the lane", 1, "ea", 0.0, owned=2)
    add("Electrical", "8 AWG PV wire, red", "string home runs, returns and leads", None, "ft", 1.33, owned=e.wire_owned_ft_per_color,
        total=math.ceil(elec.wire_needed_per_color_ft), note=f"buy {elec.wire_units_to_buy} more 500 ft red + 500 ft black set; {100 * e.wire_waste_frac:.0f} % waste included")
    add("Electrical", "8 AWG PV wire, black", "string home runs, returns and leads", None, "ft", 1.33, owned=e.wire_owned_ft_per_color,
        total=math.ceil(elec.wire_needed_per_color_ft))
    add("Electrical", "Staubli MC4 connector pair, 8 AWG", "field-made string ends", None, "pair", 5.65, owned=5, total=elec.mc4_pairs_needed + 2,
        note="4 needed; hold 2 spare. Crimp with the Staubli die for 8 AWG")
    add("Electrical", "Staubli crimping pliers with the 8 AWG insert (PV-CZM-22100)", "the 8 AWG MC4 barrel needs this tool; buy only if the owned tool kit does not have it", None, "ea", 450.0, total=1,
        note="allowance; check the owned kit first")
    add("Electrical", "PV wire clips, stainless, for 8 AWG and module leads", "about 4 per module plus the string returns at 24 in", None, "ea", 0.60,
        owned=100, total=4 * npan + nm * 2 * 12)
    add("Electrical", f"{e.egc_awg} AWG THWN-2 copper, green", "equipment ground, one in each conduit", None, "ft", 1.45,
        total=math.ceil(elec.egc_ft * 1.05))
    trench = e.run_trench_ft
    add("Electrical", "1-1/2 in Schedule 40 PVC conduit, 10 ft", f"{e.conduits} conduits in one trench, {e.burial_cover_in} in cover ({e.burial_cover_lane_in} in under the lane)",
        None, "ea", 19.5, total=math.ceil((e.conduits * trench + e.lane_crossing_ft) / 10) + 2)
    add("Electrical", "1-1/2 in Schedule 80 PVC conduit, 10 ft", "exposed risers at the canopies and the building", None, "ea", 31.0, total=2 * e.conduits + 1)
    add("Electrical", "1-1/2 in PVC fittings", "long sweeps, expansion couplings at every riser, couplings, cement, duct seal", None, "lot", 330.0, total=1)
    add("Electrical", "Underground pull box (handhole)", "polymer concrete, about 13 x 24 x 18 in, with a cover rated for occasional vehicles (ANSI/SCTE 77 Tier 22); mid-run, so no pull exceeds 360 degrees of bend", None, "ea", 425.0, total=1)
    add("Electrical", "NEMA 3R pull box, 8 x 8 x 4 in", "under each isolator: array leads in, conduit out", 1, "ea", 45.0)
    add("Electrical", "M25 two-hole cable gland for 8 AWG PV wire", "isolator entries, close-coupled to the pull box", 4, "ea", 9.0,
        note="confirm the entry count on the isolator enclosure")
    add("Electrical", "1-1/4 in Schedule 80 PVC conduit, 10 ft", "guards the string leads down the post to the pull box (NEC 690.31(A)); a protective sleeve, sized so four leads pull easily", 1, "ea", 24.0)
    add("Electrical", "DC surge protective device, UL 1449, 600 V DC", "listed for DC photovoltaic circuits; one per string at the canopy pull box and one per string at the building entry", None, "ea", 110.0,
        total=2 * e.strings, note="recommended, not required by code")
    add("Electrical", "Ground rod 5/8 in x 8 ft, copper clad", "two per canopy, 6 ft apart minimum", 2, "ea", 18.0)
    add("Electrical", "6 AWG bare copper", "rods and one pier cage per canopy to the rail lugs and the equipment ground; in PVC sleeve where exposed", 50, "ft", 1.30,
        note="keep bare copper off the aluminium rails; use the listed lugs")
    add("Electrical", "Ground rod clamp (acorn), direct burial", "", 2, "ea", 4.0)
    add("Electrical", "Rebar ground clamp, listed for concrete encasement, for #4 bar and 6 AWG", "ties the bare copper tail to the pier cage that serves as an electrode", 1, "ea", 12.0)
    add("Electrical", "Underground warning tape", "detectable, red, 'buried electric line'; 12 in above the conduits", None, "ft", 0.13, total=trench + e.lane_crossing_ft)
    add("Electrical", "EMT or rigid metal conduit, 1-1/2 in, with bonding bushings", "DC circuits inside the building (NEC 690.31(D), 250.97)", None, "lot", 180.0, total=1,
        note="length depends on inverter location")
    add("Electrical", "NEC labels beyond the owned pack, conductor tags", "see the label list in docs/calcs/electrical.md", None, "lot", 40.0, total=1)
    add("Rapid shutdown (allowance)", "Module-level rapid-shutdown receiver, 25 A", "25 A module-level receiver that EG4 approves for the inverter's built-in transmitter (see the sourcing guide for the current Tigo model)",
        None, "ea", 42.0, total=npan, note="only if the module-level option is chosen; see docs/calcs/electrical.md")
    add("Rapid shutdown (allowance)", "Second normally-closed contact block for the emergency-stop button, weatherproof enclosure", "one shutdown loop per inverter",
        None, "lot", 60.0, total=1, note="confirm with EG4")

    # ---- temporary works and rental (bought or hired once for both canopies)
    add("Site and temporary works", "2x4 x 14 ft, untreated", "post and tube braces, batter boards, template frames; reused on the second canopy", None, "ea", 8.5, total=20)
    add("Site and temporary works", "Wood stakes, 24 in, bundle of 25", "", None, "bundle", 18.0, total=2)
    add("Site and temporary works", "Plywood 3/4 in, 4 x 8 ft", "covers for open holes (two from a sheet, one for every hole of both canopies) and post-base templates", None, "sheet", 55.0, total=math.ceil(npost * nm / 2) + 2)
    add("Site and temporary works", "8x8 x 8 ft", "cut in half: two 4 ft plumbing masts, stood in each post base in turn to plumb it and lifted out before the pour",
        None, "ea", 72.0, total=1)
    add("Site and temporary works", "Steel pipe bollard, 4 in x 7 ft, concrete filled", "lane side of each canopy, protecting the posts and the conduit riser", None, "ea", 95.0, total=4)
    add("Equipment rental (allowance)", "Skid steer with 30 in auger and extension, 2 days", "16 holes to 66 in", None, "lot", 1250.0, total=1)
    add("Equipment rental (allowance)", "Telehandler or skid steer with lifting jib, 1 day per canopy", "standing the posts into the closed post bases; hook height 12 ft", None, "day", 450.0, total=nm)
    add("Equipment rental (allowance)", "Rough-terrain scissor lift, 26 ft, 4 weeks", "all work above 8 ft: beams, rafters, braces, rails, panels (about 8 working days per canopy, weekends included)",
        None, "lot", 2600.0, total=1)
    add("Equipment rental (allowance)", "Concrete vibrator, 1 day per pour", "consolidates the concrete around the cage and inside the post-base sleeve", None, "day", 60.0, total=nm)
    add("Site and temporary works", "Ship auger bit 13/16 in x 24 in, and six 24 in bar clamps", "the longest holes pass through 15-1/2 in of wood; clamps hold braces and blocks while drilling",
        None, "lot", 190.0, total=1)
    add("Equipment rental (allowance)", "Walk-behind trencher, 24 in, 1 day", "", None, "day", 250.0, total=1)

    cost = defaultdict(float)
    for it in items:
        cost[it["category"]] += it["ext_cost_usd"]
    assert (nfast, n_round, n_plate, dict(sorted(by_len.items()))) == (qn.nuts, qn.round_washers, qn.plate_washers, qn.bolts_by_length)
    return P(items=items, cut_list=cuts, hardware=sched, cost_by_category=dict(cost), cost_total=sum(cost.values()),
             concrete_yd3=yd3 * nm, fasteners_per_module=nfast, quantities=qn)
