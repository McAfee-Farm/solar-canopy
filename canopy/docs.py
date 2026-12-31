"""Markdown documents. All numbers come from the calculation modules; the prose is fixed."""

from __future__ import annotations

import math

from . import bom, foundation, geometry, loads, timber
from .params import P

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# From the order confirmation e-mail (kept outside the repository).
OWNED_EQUIPMENT = [
    {"item": "Aptos DNA-120-BF10-460W bifacial module", "qty": 40, "unit": "ea", "status": "delivered, not installed", "used_in_this_design": "all 40"},
    {"item": "8 AWG PV wire, 500 ft red + 500 ft black (SKU 1534056)", "qty": 2, "unit": "set", "status": "delivered", "used_in_this_design": "all; one more set needed"},
    {"item": "Staubli MC4 connector pair for 8 AWG", "qty": 5, "unit": "pair", "status": "delivered", "used_in_this_design": "4, one spare"},
    {"item": "IMO SI32-PEL64R-4 DC isolator, 4-pole, 2-string", "qty": 2, "unit": "ea", "status": "delivered", "used_in_this_design": "both, one per canopy"},
    {"item": "PV wire management clips", "qty": 100, "unit": "ea", "status": "delivered", "used_in_this_design": "all"},
    {"item": "EG4 GridBOSS", "qty": 1, "unit": "ea", "status": "installed in the main building", "used_in_this_design": "existing, unchanged"},
    {"item": "EG4 FlexBOSS18 hybrid inverter", "qty": 2, "unit": "ea", "status": "installed in the main building", "used_in_this_design": "one per canopy, 2 strings each"},
    {"item": "EG4 14.3 kWh battery", "qty": 2, "unit": "ea", "status": "installed in the main building", "used_in_this_design": "existing, unchanged"},
    {"item": "EG4 emergency-stop / rapid-shutdown button", "qty": 1, "unit": "ea", "status": "delivered", "used_in_this_design": "rapid-shutdown initiator"},
    {"item": "MC4 tool kit and NEC label pack", "qty": 1, "unit": "set", "status": "delivered", "used_in_this_design": "yes"},
]


def table(headers: list[str], rows: list[list]) -> str:
    def cell(v):
        if isinstance(v, float):
            return f"{v:,.2f}"
        return str(v).replace("|", "/").replace("\n", " ")

    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def frac(v: float) -> str:
    """Inches as a shop fraction: 0.8125 -> 13/16, 4.5 -> 4-1/2."""
    whole, rem = divmod(round(v * 16), 16)
    if rem == 0:
        return f"{int(whole)}"
    den = 16
    while rem % 2 == 0:
        rem, den = rem // 2, den // 2
    return f"{int(whole)}-{int(rem)}/{den}" if whole else f"{int(rem)}/{den}"


def ftin(inches: float) -> str:
    total = round(inches * 8) / 8
    ft, rem = divmod(total, 12)
    whole, frac = divmod(rem, 1)
    fr = {0.0: "", 0.125: " 1/8", 0.25: " 1/4", 0.375: " 3/8", 0.5: " 1/2", 0.625: " 5/8", 0.75: " 3/4", 0.875: " 7/8"}[frac]
    return f"{int(ft)}'-{int(whole)}{fr}\""


def _at_04(d) -> str:
    """What the post-top screw rows would be with the 0.4 wet-service factor, as one sentence fragment."""
    pt = d.info.post_top
    main, cc, rot = float(pt.ratio_at_04), float(pt.ratio_at_04_cc), float(pt.ratio_at_04_rot)
    verdict = ("all three would still pass" if max(main, cc, rot) <= 1.0 else
               "the first would still pass and the other two would not" if main <= 1.0 else "none would pass")
    return (f"{main:.2f} under main-frame wind, {cc:.2f} with component wind pressure on the whole roof at once, and {rot:.2f} for the worst "
            f"screw with the group moment: {verdict}")


FIT_CHECKS = ("diameter to contain", "side cover for", "cover to the corner bars", "depth below frost")  # a dimension that must contain another


def _is_fit(r) -> bool:
    return any(k in r.check for k in FIT_CHECKS)


def _worst(rows, group):
    return max((r for r in rows if r.group == group and not _is_fit(r)), key=lambda r: r.ratio)


def brace_tie_gap(p: P, g: P) -> float:
    """From the top corner of a south east-west brace, on the beam face, to the face of the nearest field rafter beyond it."""
    f = p.frame
    reach = g.brace_ew.S.drop + (g.brace_ew.lap + timber.SECTIONS[f.brace_ew][1] / 2) * math.cos(math.radians(g.brace_ew.angle_deg))
    corners = [xp + dr * reach for xp, dr in zip(g.post_x, g.brace_ew.dirs)]  # each brace leans toward the middle of the canopy
    return min((xr - xc) * dr for xc, dr in zip(corners, g.brace_ew.dirs) for xr in g.field_rafter_x if (xr - xc) * dr > 0) - timber.SECTIONS[f.rafter][0] / 2


TIE_ROOM = 0.5  # in: least room kept between a hurricane tie's flange and the brace beside it (tests/test_fit.py holds it)


def blocking_stagger_note(p: P, g: P) -> str:
    """Which way the lower line of mid-span blocking is staggered, and how close the other way would come to the south braces."""
    t_r = timber.SECTIONS[p.frame.rafter][0]
    gap = g.brace_ns.S.lap_u[0] - (min(g.blocking_u) + 1.5 * t_r)
    other = "the other way runs into the lap of the south braces" if gap < 1 / 16 else f"the other way comes within {frac(gap)} in of the south braces"
    return f"On the lower line, stagger toward the low end of the rafters: {other}."


def _check_table(rows) -> str:
    return table(["Item", "Check", "Demand", "Capacity", "Unit", "Ratio", "Governing combination", "Reference"],
                 [[r.item, r.check, float(r.demand), float(r.capacity), r.unit, float(r.ratio), r.combo or "", r.ref] for r in rows])


HEADER = "<!-- Generated by `python -m canopy.report` from design/params.toml. Edit the parameters or canopy/docs.py, not this file. -->\n\n"


# --------------------------------------------------------------------------------------
def proposal(c: P) -> str:
    p, g, d, e, b, s = c.p, c.g, c.d, c.e, c.b, c.sol
    f, fd, lay, cn = p.frame, p.foundation, p.layout, p.connectors
    geo = c.geo
    n_mod = lay.modules
    n_pan = lay.rows * lay.cols
    kw = n_mod * n_pan * p.panel.pmax_w / 1000
    dc = p.design_criteria
    bp_ = d.info.base_play
    play_rows = [["East-west braces (foot, top and beam joint)", float(bp_.three_joints.ratio), float(bp_.half_play.ratio)],
                 ["North-south braces (foot and top)", float(bp_.ns.ratio), float(bp_.ns_half_play.ratio)],
                 ["Both", float(bp_.both.ratio), float(bp_.both_half_play.ratio)]]
    t25 = next(r for r in s.tilt if r["tilt_deg"] == lay.tilt_deg)
    groups = []
    for grp in dict.fromkeys(r.group for r in d.rows):
        w = _worst(d.rows, grp)
        groups.append([grp, f"{w.item}: {w.check}", float(w.ratio), w.combo or ""])
    tl = c.taller
    if tl.failing:
        taller_verdict = f"fails {len(tl.failing)} of the checks (first: {tl.failing[0].item}, {tl.failing[0].ratio:.2f})"
    else:
        taller_verdict = (f"still passes every check, with less in hand: the highest ratio that moves is {tl.worst.item} ({tl.worst.check}), "
                          f"from {tl.worst_before:.2f} to {tl.worst.ratio:.2f}")
    taller_txt = (f"**You asked for about 8 ft.** The south beam is at {f.clear_height_in / 12:.1f} ft to keep reserve in the south posts; under the rafters it is "
                  f"{geo['clear_in_lane_at_south_posts_ft']:.1f} ft or more north of that beam, except where the knee braces and the north beam come lower. Raising the whole frame {tl.clear_in - f.clear_height_in:g} in, "
                  f"for {tl.clear_in / 12:.1f} ft under the south beam, {taller_verdict} **on the loading as filed**; with wind on the framing neither height passes (construction hold). Stock lengths do not change. It is one number in the parameter file: "
                  "decide it with the engineer.")
    cost_rows = [[k, f"${v:,.0f}"] for k, v in b.cost_by_category.items() if v > 0] + [["**Total to buy**", f"**${b.cost_total:,.0f}**"]]
    opt_rows = [[o["option"], o["layout"], f"{o['length_ft']:.0f} ft", f"{o['depth_ft']:.0f} ft", f"{o['high_edge_ft']:.1f} ft", o["mutual_shading"], o["verdict"]]
                for o in c.opts]
    tilt_rows = [[f"{r['tilt_deg']:g}", f"{r['annual_kwh']:,.0f}", f"{r['annual_vs_best_pct']:+.1f} %", f"{r['dec_kwh']:,.0f}", f"{r['winter_vs_best_pct']:+.1f} %"]
                 for r in s.tilt]
    pr = d.info.pier
    bew = g.brace_ew.S

    def ew_reach(h):  # how far the south east-west brace reaches from the post centreline at height h
        return (h - bew.z_post) + geometry.SECTIONS[f.brace_ew][1] / 2 * math.sqrt(2) if h > bew.z_post - 4 else g.post_w / 2

    open_end = f.bay_in - g.post_w / 2 - ew_reach(72)
    open_mid = f.bay_in - 2 * ew_reach(72)
    knd = geometry.SECTIONS[f.brace_ns][1]

    def ns_reach(line, h):  # how far a north-south brace reaches from its post centreline at height h (to the brace underside)
        bn = g.brace_ns[line]
        a_ = math.radians(bn.angle_deg)
        return max((h - bn.z_post + knd / 2 / math.cos(a_)) / math.tan(a_), g.post_w / 2)

    def ns_clear(h):  # clear width between the south and north braces of one bent at height h
        return g.post_spacing_ns - ns_reach("S", h) - ns_reach("N", h)

    bs_ = g.brace_ns.S
    ns_low = bs_.z_post - math.sin(math.radians(bs_.angle_deg)) * bs_.lap_bot - math.cos(math.radians(bs_.angle_deg)) * knd / 2  # lowest corner of a south N-S brace
    ew_low = g.seat_block.S.blocks[0][1]  # underside of the block behind the south east-west brace
    rp = g.rafter_post
    struct_rows = [r for r in d.rows if r.unit != "in" or "drift" in r.check]
    worst_struct = max((r for r in d.rows if r.group != "Post bases and piers" or r.unit in ("lb", "ratio", "ft", "psf")), key=lambda r: r.ratio)
    _ = struct_rows
    return HEADER + f"""# Solar canopy for the farm: engineering proposal

**Site:** {p.site.address} (field about 250 ft southwest of the main building)

**Scope:** two timber canopies carrying the {n_mod * n_pan} panels already bought, with the DC wiring back to the existing inverters.

## 1. Summary

![Both canopies, seen from the south-west](guide/overview_site.png)

Build **two identical {n_pan}-panel canopies end to end on one east-west line**, with a {lay.module_gap_ft} ft lane between them. Each is
{geo['array_width_ft']:.1f} ft long and {geo['array_plan_depth_ft']:.1f} ft deep in plan, faces due south at **{lay.tilt_deg} degrees**, and stands on eight 8x8 posts.
The low (south) edge of the panels is {geo['low_edge_height_ft']:.1f} ft above grade and the high edge {geo['high_edge_height_ft']:.1f} ft.

| | |
|---|---|
| Array | {n_mod * n_pan} x {p.panel.pmax_w} W = {kw:.1f} kW DC, 4 strings of {p.electrical.panels_per_string}, one string per MPPT input |
| Expected production | **{s.base.annual_kwh:,.0f} kWh per year** ({s.base.specific_yield:,.0f} kWh per kW); December {s.base.monthly_kwh[11]:,.0f} kWh, June {s.base.monthly_kwh[5]:,.0f} kWh |
| Structure, per canopy | 8 posts {f.post} on {f.post_base} moment bases and {fd.pier_dia_in} in x {fd.pier_depth_in // 12} ft concrete piers; {f.beam_plies}-ply {f.beam} beams; {geo['rafter_count']} rafters {f.rafter}; {f.brace_ns} knee braces both ways |
| Storage | {geo['clear_under_south_beam_ft']:.1f} ft clear under the south beam, {geo['clear_under_north_beam_ft']:.1f} ft under the north beam. Between the two post lines: {geo['lane_clear_width_ft']:.1f} ft from timber to timber, but {(g.post_spacing_ns - fd.pier_dia_in) / 12:.1f} ft ({g.post_spacing_ns - fd.pier_dia_in:.1f} in) between the concrete pier tops, which stand {g.z_pier_top:g} in above grade; {geo['clear_in_lane_at_south_posts_ft']:.1f} ft under the rafters, less at the knee braces (section 2) |
| Design loads | ASCE 7-16: 115 mph wind (Risk Category II, Exposure C), 20 psf ground snow, 32 in frost |
| Structural result | **On the loading as filed (north-south wind on the roof only):** {len(d.rows)} checks, all pass. **With wind on the posts, beams and braces as well: {sum(1 for r in c.adopted.rows if r.ratio > 1.0)} fail** (the hold at the top of this page). As filed: highest stress or connection utilisation {float(worst_struct.ratio):.2f} (the post bases, **on the assumption that the knee-brace joints are tight**; estimates with the play in their bolt holes taken up first are {float(d.info.base_play.three_joints.ratio):.2f} to {float(d.info.base_play_worst):.2f}, above the rating: open, section 6). The first two frame designs each failed an independent review and were corrected (section 6 and [review.md](review.md)) |
| Electrical result | {len(e.rows)} checks, all pass; coldest-day string voltage {e.voc_cold:.0f} V against a {p.inverter.vdc_protect} V limit. Rapid shutdown at the building is an open decision (section 7) |
| Materials and rental | about **${b.cost_total:,.0f}** (estimate, not a quote), including one more 500 ft + 500 ft set of 8 AWG PV wire, a rapid-shutdown allowance and equipment rental |

**Status.** This is a complete design proposal with calculations, not a stamped design. I am not a licensed engineer. Have an Ohio
professional engineer review it before you build, and confirm the items in section 11 first. Independent reviews (structural, electrical, and
build) were run in six rounds. The first two rounds each found the frame unsound at several joints; those joints were redesigned
and re-checked. The reviews also left open items that only an engineer, the inspector, the utility or a manufacturer can close
([open_questions.md](open_questions.md)). The package is laid out so that review
is quick: every number traces to [design/params.toml](../design/params.toml) and the calculation code.

## 2. How the design answers your priorities

| Priority | What the design does |
|---|---|
| Maximum production | Due south, no shading between canopies, {p.site.trees.setback_ft} ft minimum from the tree line, bifacial rear side left open. {lay.tilt_deg} degrees gives up {abs(t25['annual_vs_best_pct']):.1f} % of the best possible annual energy (section 4). |
| Durable and robust | Designed for the wind and snow a house would be (Risk Category II), with timber and fastener strengths reduced for wood that gets wet in service. Posts stand on galvanized moment bases above the concrete, so no wood is in the ground, and the posts are not notched. Every joint that carries wind load is through-bolted with full-size bolts or made with rated structural screws, straps and ties, except the roof's push along the slope at the rafter seats, which goes through toe-nails checked to the timber code. None relies on friction. |
| Simple to build | One repeated bent. Square cuts everywhere except the rafter birdsmouths, the sloped post tops and the lapped top of the north-south braces. One bolt diameter. No trusses, no welded steel, no notches in the posts. The heaviest piece (a 14 ft 8x8) is 250 to 330 lb fresh from treatment and needs a machine to stand it; beams go up one ply at a time. Build one canopy, then repeat. |
| Storage underneath | Open on all four sides: three bays {ftin(f.bay_in - g.post_w)} wide between posts, {geo['clear_under_south_beam_ft']:.1f} ft high under the south beam and {geo['clear_under_north_beam_ft']:.1f} ft under the north beam. The knee braces take the top corners. Along the post lines, at 6 ft above grade an end bay is {ftin(open_end)} clear and the middle bay {ftin(open_mid)}; the blocks behind the east-west braces come down to {ftin(ew_low)} above grade on the south posts and {ftin(g.seat_block.N.blocks[-1][1])} on the north posts (head height: mark them). Between the post lines there are {geo['lane_clear_width_ft']:.1f} ft from timber to timber, but only {g.post_spacing_ns - fd.pier_dia_in:.1f} in between the concrete pier tops at each bent, which stand {g.z_pier_top:g} in above grade: that is what limits a vehicle's wheels (see [the access drawing](../cad/drawings/A1_access.png)); higher up, at each of the four bents, the north-south braces narrow the space between the timbers to {ns_clear(84) / 12:.1f} ft at 7 ft above grade and {ns_clear(96) / 12:.1f} ft at 8 ft, and the lowest corner of a brace is {ftin(ns_low)} above grade. {taller_txt} |

![One canopy seen from the north-east: the frame and the room underneath](guide/overview_under.png)

## 3. One canopy or two

Four ways to arrange 40 panels were compared at the chosen tilt:

{table(["", "Layout", "Length", "Depth", "High edge", "Shading of one by the other", "Verdict"], opt_rows)}

Two modules end to end is the same lumber and hardware as one long canopy, cut into two builds that each feed one inverter.
The lane between them is free: nothing structural spans it, so its width ({lay.module_gap_ft} ft here) can be changed on the day you set out.

## 4. Tilt and direction

Hourly simulation with typical-year weather for the site (details in [calcs/solar.md](calcs/solar.md)):

{table(["Tilt (deg)", "kWh per year", "vs best", "December kWh", "Winter (Dec-Feb) vs best"], tilt_rows)}

Production is flat between 25 and 40 degrees. Wind load is not: a steeper roof catches more wind and every extra degree raises
the high edge. **{lay.tilt_deg:g} degrees** costs
{abs(t25['annual_vs_best_pct']):.1f} % of annual energy and {abs(t25['winter_vs_best_pct']):.0f} % of midwinter energy against the best tilt for each, and keeps the frame to
sawn lumber. The design stood at 25 degrees until the fourth review. The owner chose {lay.tilt_deg:g} to give the post bases and several
joints more margin: it gives up {100 * (1 - t25['annual_kwh'] / next(r for r in s.tilt if r['tilt_deg'] == 25)['annual_kwh']):.1f} % of the energy of 25 degrees, and the highest strength check is now {max(float(r.ratio) for r in d.rows if r.unit != 'in' and not _is_fit(r)):.2f}
(the figures at 25 degrees are in [review.md](review.md)). That figure is the post bases with tight brace joints; with play in the
brace bolt holes they are estimated above their rating at either tilt (section 6).
If winter backup energy matters more than the summer surplus, 30 degrees is the alternative; the frame has not been checked at that tilt.

Facing: due south. Turning 15 degrees either way loses under 1 %; 30 degrees loses about 2 %.

## 5. Where to put it

![Site layout](../cad/drawings/C1_site_plan.png)

- **Tree line.** The trees to the north cost almost nothing at {p.site.trees.setback_ft} ft ({next(r['loss_pct'] for r in s.setback if r['setback_ft'] == 60):.1f} % a year, assuming {p.site.trees.height_ft} ft trees);
  at 30 ft the loss is {next(r['loss_pct'] for r in s.setback if r['setback_ft'] == 30):.1f} %. Keep the high edge at least {p.site.trees.setback_ft} ft from the drip line; that also keeps
  falling limbs off the glass. Measure the tree height on site; it is assumed.
- **Line.** Set the low edges on a true east-west line (not magnetic: magnetic north is about 6 degrees west of true here).
- **Ground.** Pick ground that drains. The soil survey shows silt loams over clay till with seasonal perched water; avoid any spot that
  holds water in spring. Grade a slight crown under each canopy and gravel the storage area.
- **Overall footprint:** {ftin(g.site_length)} east-west by {ftin(g.plan_depth)} north-south, plus working room.

## 6. The structure

![One canopy, finished, with its main dimensions](guide/cover.png)

![South elevation](../cad/drawings/S2_south_elevation.png)
![Section](../cad/drawings/S3_section.png)

Per canopy:

- **Piers:** 8 round concrete piers, {fd.pier_dia_in} in diameter, {fd.pier_depth_in} in below grade, {g.z_pier_top} in above, with a rebar cage. A {f.post_base} galvanized
  moment base is fixed in the form before the pour.
- **Posts:** {f.post} pressure-treated Southern Pine No.2, **not notched**. South line {geo['post_south_length_ft']:.1f} ft long (10 ft stock), north line {geo['post_north_length_ft']:.1f} ft (14 ft stock),
  at {ftin(f.bay_in)} centres east-west and {ftin(g.post_spacing_ns)} north-south.
- **Beams:** {f.beam_plies} plies of {f.beam} on each post line, bolted to the **outer face** of the posts and sitting on a {f.seat_block_plies}-ply {f.seat_block}
  seat block that is itself bolted to the post. Each ply is a simple span butted over the interior posts.
- **Rafters:** {f.rafter} x 12 ft, {geo['rafter_count']} per canopy. One is fastened to each side of every post with {rp.n} structural screws
  ({f.rafter_post_screw}, 1/4 x {f.rafter_post_screw_length_in:g} in); these pairs, with the posts and braces, form the four bents that resist north-south wind.
  Field rafters at {geo['rafter_spacing_max_in']:.0f} in maximum sit between them. Every rafter is seated on the beams with a shallow birdsmouth and toe-nailed
  to them; the field rafters are also held down by two hurricane ties at each beam. {f.seat_blocking} blocking stands on each beam between the
  rafters to stop them rolling, and two more lines of blocking brace the rafters in the span.
- **Knee braces:** {f.brace_ns}. North-south, a pair at every post, bolted through the post at the foot and lapped onto the rafters at the top.
  East-west, one per post, on the outer face of the beam, leaning toward the middle of the canopy; longer on the north line, where the
  posts are tall. Behind each east-west brace foot is a block with its own bolts to the post.
- **Beam joints:** the beam plies butt over the two interior posts of each line. A {cn.strap} steel strap nailed across each joint keeps
  the beam line in one piece when a brace pulls on it, and {2 * g.ply_screws_per_interface} structural screws through the plies at each beam end take that pull
  from the strap's ply to the bolts.
- **Bolts:** {f.brace_bolt_dia_in} in hot-dip galvanized hex bolts with a full plain shank. Threaded rod is not a substitute: the thread cuts the
  bearing diameter and the calculated capacities no longer hold.
- **Lumber moisture:** the 2x and 4x lumber must be at 19 % moisture or less when it is drilled, which in practice means buying it
  kiln-dried after treatment (KDAT); and every bolt group in the (green) 8x8 posts is a single row along the grain. Both are conditions
  of the bolt capacities used ([assumptions.md](assumptions.md)). KDAT 4x6 and long 2x12 are usually special orders: get a written quote
  and lead time before anything else is bought (section 11).
- **Racking:** {len(g.rail_u)} lines of {p.rail.model} rail across the rafters on L-feet, panels in portrait, 2 rows of {lay.cols}, held by top clamps.

![Connections at a south post](../cad/drawings/S5_bent_detail.png)

How load gets to the ground: wind on the panels goes through the clamps into the rails, through the L-feet and lag screws into the
rafters, into the beams (field rafters) or straight into the posts (bent rafters), down the posts, through the moment bases into the
piers, and into the soil by pier weight, skin friction below the frost line and lateral bearing. Sideways force is carried by the
knee-braced bents north-south and the knee-braced post-and-beam lines east-west. The moment bases add stiffness and a second line of
defence, but every timber member and brace also passes with the bases treated as pins.

**What independent review changed.** The first version of this frame let the beams into a 4-1/2 in notch in each post and used threaded
rod. An independent structural review showed that the notch left too little post to carry the wind moment (stress about 2.5 times the
allowable), that rod does not have the bolt capacity assumed, that the hurricane ties were overloaded when uplift and thrust act
together, and that wind along the canopy was underestimated several times over. A separate build review found that the east-west braces
ran into each other at the interior posts. The frame was redesigned: no notches, seat blocks, full-shank bolts in single rows,
4x6 braces, one east-west brace per post, and the larger east-west wind.

A second structural review, of the redesign, found that it still did not pass. Three bolts on the centreline of each post top would
have split the post under the sideways force from the rafters (a check that had not been run); the beam butt joints could be pulled
apart by the braces; the blocking that was meant to carry roof thrust would have rolled over; and the block behind each east-west
brace was loose. The frame above has the fixes: screws from each rafter into the post in place of the centreline bolts, a strap
across each beam joint, toe-nails for thrust, and bolts of its own for each foot block. A check for splitting at every bolted joint
is now part of the calculations.

A third review, of those fixes, found no failing check and no missing load path. It did find that a seven-screw pattern tried at the
post tops broke the screw maker's spacing rule in the sloping rafter, that the strap held only the outer beam ply while the bolts
work at the inner one, and that the tight group of screws attracts some bending that the model ignored. The pattern went back to
{rp.n} screws in two lines, {2 * g.ply_screws_per_interface} screws now tie the plies at each beam end, and the new checks are in the list. A fourth, narrow
check of those changes then corrected the post-base check, which is the subject of round 4 in the review log. Every finding and what was done about it is in [review.md](review.md).

### Structural results

{table(["Part of the structure", "Governing check", "Utilisation", "Load combination"], groups)}

A utilisation of 1.00 means demand equals allowable capacity. Dimensional fits are left out of this table (the closest is the pier
diameter around the base's reinforced pedestal, {max(float(r.ratio) for r in d.rows if _is_fit(r)):.2f}). The full list of {len(d.rows)} checks is in [calcs/structural.md](calcs/structural.md)
and [calcs/checks.csv](calcs/checks.csv). Deflections: under design wind the post tops sway {float(d.defl.drift_ns):.2f} in north-south with pinned
bases ({float(d.info.drift_spring):.2f} in with {p.connectors.mpb_stiffness_shrinkage_factor:g} of the bases' published stiffness) and {float(d.defl.drift_ew):.2f} in east-west on the tall north line. Play in the bolt
holes could add about {float(d.info.sway_slip['NS']):.1f} in north-south and up to {max(float(d.info.sway_slip['EW_N']), float(d.info.sway_slip['EW_S'])):.1f} in east-west. That is visible movement in a gale, not a strength
problem; the limit used for it is an assumption for the engineer to accept ([assumptions.md](assumptions.md)).

**One thing this frame depends on that no product rating covers.** The east-west brace is bolted to the outer face of the beam and its
foot block, {g.brace_ew.face_offset:g} in off the post centreline, so it twists the post. The post base resists that twist
({float(d.info.base_twist_lbft):,.0f} lb-ft at most). Simpson publishes uplift, shear and moment values for the base but none for twist. Checked by hand on the
base's 36 screws the demand is a small fraction of their capacity, but the engineer or Simpson must confirm it. If they will not, the
alternative is a beam and a brace on both faces of each post, which removes the twist.

**How hard the post bases work.** The bases are stiff, so they take a share of the wind even though the braces could carry it
all. Adding the shares used of the base's axial, shear and bending ratings in a straight line, the worst base is at {max(float(r.ratio) for r in d.rows if "moment interaction, spring-base model" in r.check):.2f}.
(The code report gives the three ratings and no rule for combining them; the straight-line sum is this design's reading and
Simpson should be asked for theirs.) A stricter way of adding the two bending directions and the twist, which no published rule
requires, gives {float(d.info.base_strict.with_twist):.2f}. The owner has chosen to design to the straight-line check and to put the stricter figure to the engineer.

**That {max(float(r.ratio) for r in d.rows if "moment interaction, spring-base model" in r.check):.2f} assumes the knee braces work from the first movement.** Their bolts sit in holes {frac(dc.bolt_slip_in)} in over size.
Until that play is taken up the bases resist the wind on their own. Estimates of the same sum with the play taken up first:

{table(["Play taken up first in", f"Holes {frac(dc.bolt_slip_in)} in over (as specified)", "Holes 1/32 in over"], play_rows)}

The fifth and sixth reviews raised this. The estimates are rough and on the high side (the sixth reviewer's closer solution
gave about 0.03 to 0.12 less), but they are above the rating with the holes as specified. What it means: the frame does not need
the bases' bending strength to stand (every other check passes with the bases taken as pins), but a base bent past its rating
in a design wind could be damaged. The extra bending comes from the frame moving, not from more load, and stops growing once
the braces bear. Whether it may be discounted for that reason, whether the brace joints must be made tight, or whether the
detail must change, is **open: for the engineer and the owner**. Until it is settled the post bases are above their rating on
this estimate, not within it ([assumptions.md](assumptions.md)).

**One joint that depends on how a table is read.** The {rp.n} screws that fasten each bent rafter to its post are given the wet-service
factor of 0.7, because their shank is under 1/4 in and the timber code gives that factor to small fasteners whatever the moisture of
the wood when they are driven. If the engineer reads the table the other way (0.4, as for bolts in more than one row in a green
post), its three checks would be at {_at_04(d)}.
There is no room for more screws, so a ruling of 0.4 would mean accepting the main-frame figure or changing the detail. The same
joint is the one most affected by play in the brace bolt holes ([assumptions.md](assumptions.md)). It is the first thing to put to the engineer.

## 7. Electrical

![One-line diagram](../cad/drawings/E1_one_line.png)

- **Strings.** Four strings of {p.electrical.panels_per_string}, two per canopy, each on its own MPPT input ({p.inverter.mppt_count} per inverter). At the design low of
  {p.electrical.t_min_c} C a string reaches {e.voc_cold:.0f} V; the inverter protects at {p.inverter.vdc_protect} V and is rated {p.inverter.vdc_max} V. Eleven would also fit, twelve would not.
  With one string per input there is nothing to combine and no string fuses are needed.
- **Wire.** 8 AWG copper PV wire as bought. Voltage drop at full power is {e.vdrop_pct:.1f} % on the longest string. The take-off is
  {e.wire_needed_per_color_ft:,.0f} ft of each colour for a {p.electrical.run_trench_ft} ft trench; you have {p.electrical.wire_owned_ft_per_color:,} ft of each. **Buy one more 500 ft + 500 ft set and measure the
  route before trenching:** with that set the trench can be at most {e.trench_max_after_purchase_ft:.0f} ft.
- **Conduit.** Two 1-1/2 in PVC conduits in one trench, one per canopy and inverter, each with four conductors and a {p.electrical.egc_awg} AWG ground.
  {p.electrical.burial_cover_in} in minimum cover, {p.electrical.burial_cover_lane_in} in under the lane.
- **Disconnects.** One IMO isolator per canopy (already bought) on the north post nearest the lane, on the face away from traffic and behind a bollard, above a small pull box; plus the disconnect built into each inverter.
- **Rapid shutdown: not yet solved by the equipment on hand.** The canopies are exempt (NEC 690.12, Exception No. 2), but the circuits
  must de-energise where they reach the building, and nothing bought so far does that. The most defensible fix is a shutdown receiver on
  each panel working with the transmitter already inside the inverters (about ${sum(i['ext_cost_usd'] for i in b['items'] if i['category'].startswith('Rapid')):,.0f}, included below as an allowance); two cheaper
  routes depend on the inspector. See [calcs/electrical.md](calcs/electrical.md). Settle this before trenching.
- **Grounding.** Rails bonded through the listed clamps and lugs, a ground wire in each conduit, ground rods at each canopy, surge protectors recommended at both ends.
- **Utility.** Adding the array needs the serving utility's approval. Two {p.inverter.ac_max_w / 1000:.0f} kW inverters total {e.ac_nameplate_kw:.0f} kW of nameplate. The Ohio rule in force
  since July 2026 sizes the simplified (Level 1) review by export capacity, up to 25 kW, so the nameplates alone do not settle the review track. Ask the utility (question A-4).

## 8. Expected production

{table(["Month"] + MONTHS + ["Year"], [["kWh"] + [f"{v:,.0f}" for v in s.base.monthly_kwh] + [f"{s.base.annual_kwh:,.0f}"]])}

Rear-side gain from the bifacial panels is {100 * s.base.rear_gain:.0f} % of front-side energy; without it the figure would be {s.monofacial.annual_kwh:,.0f} kWh.
Wiring loss is {100 * s.base.wiring_loss:.1f} %. The two inverters ({p.inverter.ac_max_w / 1000:.0f} kW each) never clip: the array peaks at {s.base.peak_ac_kw:.1f} kW AC.
NREL's PVWatts calculator, set up the same way (bifacial, {s.pvwatts_losses_pct:.0f} % system losses) at {s.pvwatts_tilt:g} degrees, gives {s.pvwatts_kwh:,.0f} kWh;
this model at that tilt, before tree shading, is within {abs(100 * (s.crosscheck.annual_kwh / s.pvwatts_kwh - 1)):.1f} % of it. Expect year-to-year swings of about 5 %.

## 9. Cost

{table(["Category", "Estimate"], cost_rows)}

Prices are rough late-2026 retail figures for budgeting. Lumber is priced as ordinary wet treated stock: kiln-dried-after-treatment lumber and surfaced 8x8 posts cost more and need a
quote, and the long bolts are made to order (also a quote). Rental of an auger, a machine to
stand the posts, a scissor lift and a trencher is included as an allowance. Not included: the PE review, permits and fees, gravel
for the floor, and labour. What each part has to be, with a proposed product and an alternative, is in the
[sourcing guide](sourcing.md). The full list is in [bom/bom.csv](../bom/bom.csv), with the lumber cut list in
[bom/cut_list.csv](../bom/cut_list.csv) and bolt lengths in [bom/hardware.csv](../bom/hardware.csv). Concrete: {b.concrete_yd3:.1f} yd3 for all
{2 * (f.bays + 1) * n_mod} piers before waste ({pr.volume_ft3:.0f} ft3 each).

## 10. Building it

[build_guide.md](build_guide.md) shows the build one picture at a time; [assembly.md](assembly.md) gives the full sequence with tolerances and hold points. In outline: set out and drill; cage, base and pour
the piers; stand and brace the posts; seat blocks and beams; bent rafters and knee braces; field rafters, ties and blocking; rails;
panels; wiring. Two things need hired machines: the posts must be lowered plumb into closed post bases (a telehandler or a skid
steer with a jib), and everything above 8 ft is done from a scissor lift, not from a loader bucket. Allow a crew of three about
15 to 18 working days for the first canopy (8 to 10 of them after the concrete has cured), 12 to 14 for the second, and 3 to 4 for
the trench and wiring: about 30 to 35 working days in all.

## 11. Before you build

The full list of what is not yet settled, with who has to answer each point and where the answer is recorded, is
[open_questions.md](open_questions.md). The main points:

1. **Engineer's review.** Give an Ohio PE this folder. The points most worth their time are listed in [assumptions.md](assumptions.md).
2. **Soil.** Every foundation number assumes ordinary clay (IBC presumptive class 5). Have the PE confirm from a test hole; if the
   holes hit fill, organics or standing water, stop.
3. **Permits.** Ohio exempts agricultural buildings from the building code (ORC 3781.06), but whether a grid-tied solar canopy
   qualifies is for Greene County Building Regulations and the township zoning inspector to say. The electrical work
   will need inspection for the utility in any case. Ask before ordering lumber.
4. **Utility.** Confirm the serving utility and file the interconnection application.
5. **Lumber.** Before buying anything else, get a written quote and lead time for the 2x12, 4x6, 2x10 and 2x8 kiln-dried after
   treatment (KDAT). The bolt capacities depend on that lumber being at 19 % moisture or less when drilled. Air-drying wet treated
   4x6 to that level takes months under cover, and a pin meter reads high in treated wood, so "dry it ourselves" is a fallback, not a
   plan. If KDAT cannot be had, stop and have the engineer re-check the bolted joints with the lower factor before building.
   Order hex bolts by the lengths in the hardware schedule.
6. **Rapid shutdown and wire.** Agree the rapid-shutdown method with the electrician and inspector; measure the trench route; then order wire.
7. **Post bases.** Ask Simpson Strong-Tie, and the engineer, whether the {f.post_base} may be relied on to resist twist about the post
   axis (section 6). No published value covers it. Ask at the same time about the round pier, the coating against treated posts, and
   their rule for adding uplift, shear and bending on one base. **Ask the engineer first** whether the bases must be checked for the play in the
   knee-brace bolt holes (section 6, "How hard the post bases work"): on that estimate they are above their rating. If the answer is yes,
   the brace joints have to be made tight or the base detail changed before anything is ordered.
8. **Racking.** Ask IronRidge to confirm the XR100 and its clamps are acceptable (and listed for bonding) on a timber canopy; their
   published span tables cover roofs, so the rail check here is from first principles.
9. **Locates.** Call 811 before drilling or trenching.

## 12. What changed from the first draft

| | First draft | This proposal | Why |
|---|---|---|---|
| Panels | 20 | 40 in two canopies | Uses everything bought; fills both inverters |
| Tilt | 33 degrees | {lay.tilt_deg:g} degrees | {abs(t25['annual_vs_best_pct']):.1f} % less energy than the best tilt, much less wind on the frame, lower high edge |
| Post bases | Standoff bases (pinned) | {f.post_base} moment bases, fixed in the pier form before the pour | A standoff base for an 8x8 is rated near 2,600 lb uplift; design uplift here is {d.info.base_pinned.uplift[0]:,.0f} lb with lateral load at the same time |
| Rafters | 2x10 at 24 in | {f.rafter} at {geo['rafter_spacing_max_in']:.0f} in maximum, doubled at posts | Fewer, deeper pieces; the pair at each post makes the bent |
| Beams | Triple 2x12 | Triple 2x12 on the outer post face, on bolted seat blocks | Bearing on wood, not on bolts, without cutting into the post |
| Bracing | Knee braces | {f.brace_ns} knee braces, bolted, both directions, sized for the wind forces | Lighter braces and their bolts were overloaded in the analysis |
| Rails | IronRidge XR100 | The same | Checked for canopy wind pressures |

## 13. What is in this folder

| Path | Contents |
|---|---|
| [design/params.toml](../design/params.toml) | Every input. Change a value, run `python -m canopy.report`, and everything below regenerates. |
| [docs/calcs/](calcs/) | Structural, solar and electrical calculations; `checks.csv`, `reactions.csv`, `members.csv`, `results.json` for tools |
| [docs/build_guide.md](build_guide.md) | Illustrated build guide: one picture per step, parts and fasteners for each |
| [docs/assembly.md](assembly.md) | Build sequence, set-out table, tolerances and hold points |
| [docs/sourcing.md](sourcing.md) | What to look for when buying each part: required properties, a proposed product, an alternative |
| [docs/assumptions.md](assumptions.md) | Assumptions and open items for the engineer |
| [docs/review.md](review.md) | Independent reviews and what was done about each finding |
| [docs/open_questions.md](open_questions.md) | Everything not yet settled, by who has to answer; answers are recorded there |
| [bom/](../bom/) | Bill of materials, cut list, hardware schedule, equipment already owned (CSV) |
| [cad/](../cad/) | `canopy_module.step` and `canopy_site.step` (millimetres), OpenSCAD source, drawings as DXF, SVG and PNG |
| [references/](../references/) | Data sheets, code reports and weather data the design relies on |
| [canopy/](../canopy/) | The Python that produces all of the above; [tests/](../tests/) checks it against hand calculations |
"""


# --------------------------------------------------------------------------------------
def structural(c: P) -> str:
    p, g, d = c.p, c.g, c.d
    f, fd, dc, cn = p.frame, p.foundation, p.design_criteria, p.connectors
    w, sn, dl = d.wind, d.snow, d.dead
    pat_rows = [[q.name, "onto the high (north) edge" if q.gamma == 0 else "onto the low (south) edge", q.flow, q.case, float(q.cnw), float(q.cnl),
                 float(q.pw_psf), float(q.pl_psf)] for q in w.patterns]
    res_rows = [[r.name, f"{r.vertical_lb:+,.0f}", f"{r.horizontal_lb:+,.0f}"] for r in c.lsum.resultants]
    cc_rows = [[z[-1], float(v.cn_pos), float(v.cn_neg), float(v.p_pos_psf), float(v.p_neg_psf)] for z, v in w.cc.items()]
    sections = []
    for grp in dict.fromkeys(r.group for r in d.rows):
        sections.append(f"### {grp}\n\n" + _check_table([r for r in d.rows if r.group == grp]))
    bp, bs = d.info.base_pinned, d.info.base_spring
    pr, rp = d.info.pier, g.rafter_post
    # timber that is built but is not in the frame model: every member at the model's density, less the timber the model weighs
    density = timber.materials().general.density_pcf
    timber_missing = sum(m.b_in * m.d_in * m.length_in for m in g.members) / 1728 * density - (float(d.info.weight_lb) - dl.total_lb)
    ds_total = sum(float(v[1]) for v in d.info.reactions["D+S"].values())
    br = d.info.brace
    stat = d.info.reactions
    sum_d = sum(v[1] for v in stat["D"].values())
    sum_w = sum(v[1] for v in stat["D+0.6W0CA"].values())
    sum_wz = sum(v[2] for v in stat["D+0.6W0CA"].values())
    r0 = next(r for r in c.lsum.resultants if r.name == "W0CA")
    notes = "\n".join(f"- **{r.item}, {r.check}:** {r.note}" for r in d.rows if r.note)
    return HEADER + f"""# Structural calculations

One {p.layout.rows * p.layout.cols}-panel canopy; the second is identical and structurally separate. Units: inches, pounds, psf unless noted.
Method: allowable stress design. Code basis: 2024 Ohio Building Code (IBC 2021), ASCE 7-16, NDS 2018, ACI 318-19 for cover.
These calculations have not been reviewed by a licensed engineer.

Source: [canopy/loads.py](../../canopy/loads.py), [canopy/frame.py](../../canopy/frame.py), [canopy/timber.py](../../canopy/timber.py),
[canopy/foundation.py](../../canopy/foundation.py), [canopy/design.py](../../canopy/design.py). Machine-readable results: [checks.csv](checks.csv),
[reactions.csv](reactions.csv) (pinned bases, solid posts), [reactions_spring_base.csv](reactions_spring_base.csv) (the model behind the post-base row, both torsion cases), [results.json](results.json).

## 1. Design criteria

| | Value | Source |
|---|---|---|
| Risk category | II | ASCE 7-16 Table 1.5-1. A farm shelter could be I; II is used for margin |
| Basic wind speed V | {dc.wind_speed_mph} mph | ASCE 7-16 Fig. 26.5-1B, Greene County OH |
| Exposure | {dc.exposure} | Open farmland |
| Kd, Kzt, Ke, G | {dc.kd}, {dc.kzt}, {dc.ke}, {dc.gust_factor} | ASCE 7-16 26.6, 26.8, 26.9, 26.11 |
| Ground snow pg | {dc.ground_snow_psf} psf | ASCE 7-16 Fig. 7.2-1 |
| Ce, Ct, Is | {dc.snow_ce}, {dc.snow_ct}, {dc.snow_is} | Partially exposed (tree line to the north); open unheated structure |
| Roof live load | {dc.roof_live_psf} psf | Maintenance loading on rafters and beams |
| Frost depth | {dc.frost_depth_in} in | Greene County |
| Seismic | SDS = {dc.seismic_sds}, R = {dc.seismic_r} | Design Category B; does not govern |
| Soil | {fd.soil_bearing_psf} psf bearing, {fd.soil_lateral_psf_per_ft} psf/ft lateral, {fd.soil_cohesion_psf} psf cohesion | IBC Table 1806.2 class 5, **assumed, no soil report** |
| Lumber | Southern Pine No.2, pressure treated, wet service. 2x and 4x lumber dry (19 % or less) when drilled; 8x8 posts green | NDS Supplement; [design/materials.toml](../../design/materials.toml) |
| Bolts | {f.brace_bolt_dia_in} in hex bolts, ASTM A307, hot-dip galvanized, full shank; threads outside every shear plane | NDS 12.3.7; bending yield strength 45,000 psi |
| Screws at the post tops | {f.rafter_post_screw} (SDS 1/4 x {f.rafter_post_screw_length_in:g} in), {cn.sds_wood_lateral_lb} lb reference value through a 1-1/2 in side member | ICC-ES ESR-2236 Table 3, spacing per Table 4A |
| Beam splice strap | {cn.strap}: {cn.strap_steel_lb:,} lb (steel), {cn.strap_nail_lb} lb per 10d nail where nails govern | ICC-ES ESR-2105 Table 3 |

## 2. Geometry

{table(["Dimension", "Value"], [[k.replace("_", " "), v] for k, v in c.geo.items()])}

Member end coordinates are in [members.csv](members.csv); the same geometry drives the STEP model and the drawings.

## 3. Loads

### Dead

Panels {dl.panels_lb:,.0f} lb + rails {dl.rails_lb:,.0f} lb + hardware {dl.hardware_lb:,.0f} lb = {dl.total_lb:,.0f} lb on {g.area_ft2:.0f} ft2 = {dl.psf:.2f} psf on the slope.
Timber self-weight is added by the frame model at 45 pcf, and at 35 pcf in the 0.6 D combinations where weight resists uplift.
The blocks, the blocking and the member ends beyond the model's nodes ({timber_missing:,.0f} lb per canopy) are not in the model. Leaving them out is on the safe side
for uplift. For gravity it leaves out {100 * timber_missing / ds_total:.0f} % of the dead-plus-snow load; the gravity rows have room for it (base download {next(float(r.ratio) for r in d.rows if r.check == "download"):.2f}, pier bearing
{max(float(r.ratio) for r in d.rows if "bearing" in r.check and r.item == "Concrete pier"):.2f}). Weight of one canopy above the piers as modelled: {float(d.info.weight_lb):,.0f} lb.

### Snow (ASCE 7-16 chapter 7)

pf = 0.7 Ce Ct Is pg = {sn.pf_psf:.2f} psf. Cs = {sn.cs:.2f} (the slippery-surface reduction to {sn.ps_slippery_psf:.2f} psf is available for glass
at this slope but is not taken). ps = {sn.ps_psf:.2f} psf on the horizontal projection.

### Wind (ASCE 7-16 chapter 27.3.2, open building, monoslope free roof)

Mean roof height h = {w.h_ft:.2f} ft, Kz = {w.kz:.3f}, qh = 0.00256 Kz Kzt Kd Ke V2 = **{w.qh_psf:.2f} psf**.
Net pressure p = qh G CN, with CN interpolated from Fig. 27.3-4 for {p.layout.tilt_deg} degrees. Positive is toward the top surface.
Both clear flow and obstructed flow (equipment stored below) are designed for.

{table(["Pattern", "Wind direction", "Flow", "Case", "CNW", "CNL", "Windward half (psf)", "Leeward half (psf)"], pat_rows)}

Resultants on one canopy at allowable level (0.6 W), for scale:

{table(["Pattern", "Vertical (lb, + up)", "Horizontal (lb, + north)"], res_rows)}

**Wind along the canopy (east-west).** Two effects act together.

Horizontal force, F = qh G Cf A, with Cf = {dc.ew_cf_member} for square posts and flat-sided members (ASCE 7-16 29.4, upper value of Fig. 29.4-1):

{table(["Part", "Area (ft2)", "Share counted", "Force (lb)"], [[q.name, float(q.area_ft2), float(q.factor), f"{q.force_lb:,.0f}"] for q in w.ew_parts])}

Total {w.ew_cf_lb:,.0f} lb ({0.6 * w.ew_cf_lb:,.0f} lb at 0.6 W), against {w.ew_min_lb:,.0f} lb from the {dc.min_wind_psf} psf minimum of 27.1.5 on the projected area
({w.ew_projected_ft2:.0f} ft2). The rafters behind the windward one are counted at {dc.ew_shielding_factor} of the full force each, an assumed shelter factor
(ASCE 7 gives none); with every rafter at full force the total would be {sum(q.force_lb / q.factor for q in w.ew_parts):,.0f} lb. The force is applied at the two beam lines.

Roof pressure for wind along the canopy (Fig. 27.3-7), the worse of clear and obstructed flow, by distance from the windward end
(h = {w.h_ft:.1f} ft): CN = {w.ew_roof.cn_neg[0]} / {w.ew_roof.cn_pos[0]} within h, {w.ew_roof.cn_neg[1]} / {w.ew_roof.cn_pos[1]} from h to 2h, {w.ew_roof.cn_neg[2]} / {w.ew_roof.cn_pos[2]} beyond.
Four patterns: wind from each end, with the roof pressure upward (-) or downward (+).

Components and cladding (Fig. 30.7-1), a = {w.cc_a_ft:.1f} ft, for effective area up to a2:

{table(["Zone", "CN +", "CN -", "p + (psf)", "p - (psf)"], cc_rows)}

Coefficients are reduced with effective wind area as the figure allows for rails, rafters and beams.

### Seismic

Cs = SDS / (R / Ie) = {d.info.seismic.cs:.3f}; V = {d.info.seismic.v_lb:,.0f} lb strength level ({d.info.seismic.v_asd_lb:,.0f} lb at 0.7 E) against
{float(d.info.wind_base_shear_asd):,.0f} lb from wind. Wind governs.

### Combinations (ASCE 7-16 2.4.1)

D; D + S; D + Lr; D + 0.6 W; D + 0.75 (0.6 W) + 0.75 S; 0.6 D + 0.6 W, for each of the eight north-south wind patterns and the four
east-west patterns: {len(d.fe.combos)} combinations. Load duration factors: 0.9 (D), 1.15 (S), 1.25 (Lr), 1.6 (W).

## 4. Analysis model

A 3D frame in Pynite: posts, beams (simple spans between posts), all rafters, knee braces (pin-ended) and post bases.

- Members and braces are designed with **pinned** post bases. The frame is then stable only through the knee braces, which is the
  conservative case for posts, braces and their bolts.
- The post base and pier embedment are also checked with a **rotational spring** at each base equal to the {f.post_base}'s published
  stiffness (ESR-3050 Table 11). A green post is tight in the sleeve, and the stiffer the base the more moment it attracts, so
  the full value is used for those rows. Sway with spring bases uses the stiffness x {cn.mpb_stiffness_shrinkage_factor} (the report's allowance for post
  shrinkage). Uplift, shear and moment that act together on a base are added in a straight line, with shear and moment each taken
  as the resultant of its two directions. Stricter readings are reported in [../assumptions.md](../assumptions.md).
- The beams sit beside the posts, {g.beam_ecc:g} in off the post centreline. Each beam end is joined to its post by its own stiff link, so the
  beam reaction bends the post with that eccentricity and the force in each beam end is known separately.
- The east-west brace foot is joined to the post by a stiff stub {g.brace_ew.face_offset:g} in long: it reaches the face where the brace bolts hand
  their force to the foot block. That puts torsion into the post. The post base is taken to hold the post against twisting; with the
  base free to twist the model sways about four times as far east-west, so the frame depends on that restraint (section 6).
- Post torsional stiffness. The frame is analysed twice: with the solid section's Saint-Venant constant ({timber.torsion_constant(g.post_w, g.post_w):.0f} in4 for the {f.post}),
  and with {dc.post_torsion_sway_factor:g} of it, an allowance for the checks that open along a seasoned boxed-heart timber. The stiff post attracts more
  twist and brace force; the soft one sways further and sends more moment to the post bases. Every row is the worse of the two,
  and its note says so when the soft case governs. The allowance is an assumption ([../assumptions.md](../assumptions.md)).
- The bent rafters are pinned to the post tops and all of their load is sent through their screws; their bearing on the beam is ignored.
  The screw group is in fact tight and resists the small rotation between rafter and post. A separate row estimates the moment
  it attracts, from the model's joint rotation and the screws' load-slip modulus, and adds it to the worst screw.
- Beams are modelled at the rafter centreline level. The east-west brace keeps its true slope and drop below the beam line, so it
  meets the post about a foot higher than as built: more post bending and more brace force than the real geometry.
- Rafter weak-axis stiffness is released so that roof thrust goes where the connections can take it: into the beams, bending them
  sideways between posts. The three beam plies are not counted as composite for that bending.
- Posts are checked with the axial force and the two bending moments that occur together at each joint level, not with the envelope.
- Statics check, dead load: sum of vertical reactions = {sum_d:,.0f} lb = model weight. Pattern W0CA: vertical reactions change by
  {sum_w - sum_d:+,.0f} lb (hand resultant {r0.vertical_lb:+,.0f} up) and horizontal reactions sum to {abs(sum_wz):,.0f} lb (hand {abs(r0.horizontal_lb):,.0f}).

Deflections under D + 0.6 W: post-top sway north-south {float(d.defl.drift_ns):.2f} in (pinned bases), {float(d.info.drift_spring):.2f} in (spring bases);
east-west {float(d.defl.drift_ew_line['S']):.2f} in on the south line and {float(d.defl.drift_ew_line['N']):.2f} in on the north line. These are elastic figures. Play in the
bolt holes ({dc.bolt_slip_in:g} in at each joint), with the give of the bolts under load (NDS 11.3.6 load-slip modulus), could add {float(d.info.sway_slip['NS']):.2f} in north-south, {float(d.info.sway_slip['EW_S']):.2f} in east-west on the south line and
{float(d.info.sway_slip['EW_N']):.2f} in on the north line; the checks below compare the sum with height / {dc.sway_limit_with_slip}. Pier rotation is not included.

Knee brace forces: north-south, per pair, south line {float(br.S['pair_c']):,.0f} lb compression / {float(br.S['pair_t']):,.0f} lb tension, north line
{float(br.N['pair_c']):,.0f} / {float(br.N['pair_t']):,.0f}; east-west, per brace, south line {float(br.EW['S']['c']):,.0f} / {float(br.EW['S']['t']):,.0f}, north line {float(br.EW['N']['c']):,.0f} / {float(br.EW['N']['t']):,.0f}.

Post base reactions (worst post, allowable level): uplift {float(bp.uplift[0]):,.0f} lb ({bp.uplift[1]}), download {float(bp.down[0]):,.0f} lb,
shear {float(bp.shear[0]):,.0f} lb; with spring bases, moment {float(bs.moment[0]):,.0f} lb-ft.

## 5. Checks

Ratio = demand / capacity; 1.00 is the limit. Timber checks follow NDS 2018 with CD, CM (wet service), CL, CP, CF and Cfu as applicable.
Bolts use the yield-limit equations of NDS 12.3 with the full bolt diameter (full-shank bolts, threads outside the shear planes), the
Hankinson formula for load at an angle to grain, the group action factor of NDS 11.3.6, geometry factors for end distance and spacing
(NDS 12.5.1) and a 0.7 wet-service factor.

Conditions that the bolt values depend on:

- **Moisture.** NDS Table 11.3.3 gives 0.7 for connections wet in service, but 0.4 for lumber that is bolted wet and then dries,
  unless the bolts are a single row parallel to the grain. So: the 2x and 4x lumber must be at 19 % moisture or less when drilled
  (KDAT, or dried and checked with a meter), and every bolt group in the green 8x8 posts is one vertical row on the post centreline.
  At interior posts the two beam ends each have their own row and are separate pieces, which the table also permits.
- **Bolts, not rod.** Threaded rod has a root diameter of about 0.63 in and would lose 15 to 30 % of these capacities.
- **Edge and end distances** are built into the geometry and asserted in the code: 4 diameters to a loaded edge, 7 diameters to a
  loaded end for full value (reduced in proportion down to 3.5), 4 diameters between bolts in a row.

**Splitting at bolted joints (NDS 3.4.3.3).** Where bolts load a member across its grain, the member's shear beside the joint is
carried only by the wood between the loaded edge and the farthest bolt (the effective depth de), and within five member depths of
the member's end the capacity is cut again by (de/d)^2. There is a row for every such joint: posts at the rafter screws, at the
brace bolts, at the beam bolts and at the foot blocks; bent rafters at the post and at the brace tops; beams at the east-west brace
bolts and at their own end bolts. This rule is why three choices were made:

- **Screws, not bolts, at the post tops.** Bolts through rafter, post and rafter would have to sit on the post centreline to stay
  one row (de = {g.post_w / 2:g} in: capacity {timber.connection_shear_allow(f.post, 1.6, g.post_w / 2, True):,.0f} lb against {max(r.demand for r in d.rows if "post at the rafter screws" in r.item):,.0f} lb), or be staggered, which makes two rows in a green post and
  brings the 0.4 factor. {rp.n} screws through each rafter, on {len(rp.lines)} plumb lines {max(rp.columns):g} in either side of the post centreline, give
  de = {rp.de_post:g} in. Every pair of screws is at least {rp.min_pair:g} in apart, so the spacing of ESR-2236 Table 4A is met whichever way the grain
  runs: plumb in the post, on the slope in the rafter. Their unthreaded shank is {cn.sds_shank_dia_in} in (ESR-2236 section 3.2; the thread
  is larger): NDS Table 11.3.3 gives dowel fasteners under 1/4 in a factor of 0.7 whether or not the wood dries in place, and that
  is the factor used. With 0.4 the three rows below would be at {_at_04(d)}.
  For the engineer to rule on. Three rows cover the group: the main-frame
  force; the same with component wind pressure on the whole roof at once, which is an upper bound; and the worst screw with the
  moment the tight group attracts when the rafter turns against the post (an elastic estimate).
- **The north brace top is {g.brace_ns.N.rafter_end_dist:.0f} in from the rafter's high end,** just past five rafter depths ({5 * g.rafter_d:g} in).
- **The east-west brace's two bolts in the beam are in a row along the brace,** one above and one below the beam's mid-depth, which
  raises de in the beam from {g.beam_d / 2:g} to {g.brace_ew.de_beam:g} in.

**Beam butt joints.** Each beam end's force on its post comes from the model separately. A beam end that anchors a brace in tension
pulls away from the joint; its bolts are only {g.beam_bolt_end_dist_interior:g} in from its end and may not bear that way. The strap carries
the whole pull ({float(d.info.strap.tension):,.0f} lb, {d.info.strap.combo}) to the next beam, whose bolts bear away from its own end.
The strap is nailed to the outer ply and the bolts work at the inner ply, against the post. So {g.ply_screws_per_interface} {f.rafter_post_screw} screws cross
each of the two ply interfaces inside the strap's length at every beam end: {g.ply_screws_per_interface} driven from the outer face and {g.ply_screws_per_interface} from the inner face,
beyond the post. Each screw is counted only for the interface nearest its head.

{chr(10).join(s + chr(10) for s in sections)}

### Notes on individual checks

{notes}

## 6. Post base and pier

{f.post_base} allowable loads are the lesser of ICC-ES ESR-3050 Table 11 (cracked concrete) and its wet-service Table A:
uplift {cn.mpb_uplift_lb:,} lb, lateral {cn.mpb_lateral_lb:,} lb, download {cn.mpb_download_lb:,} lb, moment {cn.mpb_moment_lbft:,} lb-ft.

- The lateral and moment values are valid only with the reinforced pedestal of ESR-3050 Fig. 11A: at least {cn.mpb_pedestal_square_in} in square,
  with {fd.rebar_vertical_count} {fd.rebar_vertical} verticals and {fd.rebar_tie} ties at {fd.rebar_tie_top_spacing_in} in. A {fd.pier_dia_in} in round pier contains that square
  (diagonal {cn.mpb_pedestal_square_in * math.sqrt(2):.1f} in), so the pier top is detailed as the pedestal and the cage is carried down the pier.
- ESR-3050 gives no interaction equation. A straight-line sum of the axial, lateral and moment ratios is used (the axial term is uplift
  or download, whichever uses more of its rating). That is this design's reading; stricter readings, and what play in the brace
  bolt holes does to the sum, are in [assumptions.md](../assumptions.md).
- The report makes the foundation the designer's responsibility ("foundation design by others"). The pier checks here cover soil
  bearing, uplift and lateral embedment (IBC 1807.3.2.1, with the 2x increase of 1806.3.4 for isolated poles); the pier's own
  flexural and shear strength is left for the engineer of record, as is the reinforcement below the pedestal.
- The embedment check depends on that 2x increase, which the code allows where 1/2 in of movement at the ground is acceptable.
  Without it the required depth is {d.info.embed_req_single_ft:.2f} ft with pinned bases and {d.info.embed_req_spring_single_ft:.2f} ft with the bases taking moment, against
  {fd.pier_depth_in / 12:.0f} ft provided: the second does not pass. The engineer should confirm the increase applies.
- Skin friction is counted only below the bottom of the form tube ({pr.no_grip_in:g} in below grade), which is below the frost line
  ({dc.frost_depth_in} in). The pier is formed with a smooth tube that far so that frozen ground has less grip on it. Frost jacking of the
  tube length is not otherwise analysed. Without any skin friction the uplift check would be {bp.uplift[0] / (0.6 * pr.weight_lb):.2f}: it depends on the assumed soil.
- **Twist.** ESR-3050 gives no torsion value for the base. The offset east-west brace puts up to {float(d.info.base_twist_lbft):,.0f} lb-ft of twist into a post
  base. The row "twist about the post axis" shares it, with the shear and uplift that act at the same time, among the base's {cn.mpb_screws}
  screws at their ESR-2236 lateral value: mechanics, not a published rating. **For the engineer or Simpson to confirm.**
- A {fd.pier_dia_in} in round pier contains the {cn.mpb_pedestal_square_in} in square only if the hole is within about 3/4 in of its mark. The assembly
  sequence has a hold point for this.

![Pier detail](../../cad/drawings/S4_pier_detail.png)

## 7. Not covered, for the engineer of record

See [../assumptions.md](../assumptions.md) and the open questions in [../open_questions.md](../open_questions.md). In short: soil values, pier concrete
design, the shelter factor used for east-west wind, torsion in the posts (the NDS gives no design value; the shear value is used) and
at the post bases (no published rating), the long bolts through brace, foot block and post (checked as two single-shear joints in
series), the wet-service factor for the screws at the post tops and the moment that screw group attracts, the torsional stiffness
assumed for the posts, the sharing of load between the bolts of the foot block, the sway limit with bolt slip, the racking manufacturer's acceptance
of this use, and erection-stage stability.
"""


# --------------------------------------------------------------------------------------
def solar_doc(c: P) -> str:
    p, s = c.p, c.sol
    sl = p.solar
    loss_rows = [[k.replace("dc_loss_", "").replace("_", " "), f"{100 * sl[k]:.1f} %"] for k in sl if k.startswith("dc_loss_")]
    tilt_rows = [[f"{r['tilt_deg']:g}", f"{r['annual_kwh']:,.0f}", f"{r['specific_yield']:,.0f}", f"{r['annual_vs_best_pct']:+.1f} %", f"{r['winter_kwh']:,.0f}",
                  f"{r['winter_vs_best_pct']:+.1f} %", f"{r['dec_kwh']:,.0f}", f"{r['jun_kwh']:,.0f}"] for r in s.tilt]
    az_rows = [[r["azimuth_deg"], f"{r['annual_kwh']:,.0f}", f"{r['vs_best_pct']:+.1f} %"] for r in s.azimuth]
    sb_rows = [[r["setback_ft"], f"{r['annual_kwh']:,.0f}", f"{r['loss_pct']:.2f} %"] for r in s.setback]
    mon_rows = [[MONTHS[i], f"{s.base.monthly_kwh[i]:,.0f}", f"{s.base.monthly_kwh[i] / [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][i]:.0f}"] for i in range(12)]
    kw = s.base.dc_kw
    return HEADER + f"""# Solar production calculations

Source: [canopy/solar.py](../../canopy/solar.py). Monthly results: [solar_monthly.csv](solar_monthly.csv).

## Method

- **Weather:** NSRDB typical meteorological year for the site (hourly direct, diffuse, temperature, wind, albedo), saved in
  [references/weather/](../../references/weather/). Global horizontal irradiance {s.base.ghi_kwh_m2:,.0f} kWh/m2 per year.
- **Model:** pvlib. Perez sky model, incidence-angle losses, rear-side irradiance from pvlib's row model with the row treated as
  isolated, cell temperature for an open rack, DC power from the datasheet temperature coefficient ({p.panel.tc_pmax_pct_per_c} %/C), wire
  resistance, and inverter efficiency {100 * p.inverter.cec_efficiency:.0f} % with clipping at {p.inverter.ac_max_w / 1000:.0f} kW per inverter.
- **Rear side:** bifaciality {p.panel.bifaciality} (assumed; the datasheet gives a range), multiplied by {sl.rear_shading_factor} for the rafters, rails and stored
  equipment shading the back of the panels.
- **Trees:** modelled as a wall {p.site.trees.height_ft} ft high (assumed) along a line bearing {p.site.trees.line_bearing_deg} degrees, {p.site.trees.setback_ft} ft north of the high edge.
  Direct sun is blocked when the sun is behind it; diffuse light is not reduced.

DC losses applied:

{table(["Loss", "Value"], loss_rows)}

## Result at the design ({p.layout.tilt_deg} degrees, due south, {kw:.1f} kW DC)

| | |
|---|---|
| Annual AC energy | {s.base.annual_kwh:,.0f} kWh |
| Specific yield | {s.base.specific_yield:,.0f} kWh per kW |
| Winter (Dec-Feb) | {s.base.winter_kwh:,.0f} kWh |
| Front-side irradiance on the panels | {s.base.poa_front_kwh_m2:,.0f} kWh/m2 |
| Rear-side gain | {100 * s.base.rear_gain:.1f} % |
| Wiring loss | {100 * s.base.wiring_loss:.1f} % |
| Loss to the tree line | {100 * (1 - s.base.annual_kwh / s.unshaded.annual_kwh):.2f} % |
| Peak AC power | {s.base.peak_ac_kw:.1f} kW of {p.inverter.count * p.inverter.ac_max_w / 1000:.0f} kW available |

{table(["Month", "kWh", "kWh per day"], mon_rows)}

## Cross-check

NREL PVWatts v8, same location, {kw:.1f} kW, {s.pvwatts_tilt:g} degrees, due south, bifaciality {p.panel.bifaciality}, {s.pvwatts_losses_pct:.0f} % system losses:
{s.pvwatts_kwh:,.0f} kWh ([saved response](../../references/weather/pvwatts_v8_crosscheck_tilt25.json)). This model at the same tilt, without tree
shading, gives {s.crosscheck.annual_kwh:,.0f} kWh ({100 * (s.crosscheck.annual_kwh / s.pvwatts_kwh - 1):+.1f} %). With the rear side switched off it gives {s.crosscheck_mono.annual_kwh:,.0f} kWh.
The comparison is of the two models, so it is made at the tilt of the saved response{"" if abs(s.pvwatts_tilt - p.layout.tilt_deg) < 1e-9 else f", not at the design tilt of {p.layout.tilt_deg:g} degrees; the site was not sent to the service a second time"}.

## Tilt study (no tree shading, so the tilts compare cleanly)

{table(["Tilt", "kWh/yr", "kWh/kW", "vs best", "Winter kWh", "Winter vs best", "Dec kWh", "Jun kWh"], tilt_rows)}

## Direction study

{table(["Azimuth (180 = south)", "kWh/yr", "vs best"], az_rows)}

## Distance from the tree line

{table(["Setback of the high edge (ft)", "kWh/yr", "Loss"], sb_rows)}

## Two rows instead of one line

If the canopies were placed one behind the other, the front one's shadow at midday on the winter solstice reaches {s.row_spacing_ft:.1f} ft
behind its high edge. End to end, neither shades the other at any time.

## What would change the answer

- Real tree height and distance. Measure them; the loss rises quickly inside 40 ft.
- Rear-side gain is the least certain number. It depends on what is parked underneath and on the ground surface; light gravel helps.
- Snow cover on the panels is taken as {100 * sl.dc_loss_snow:.0f} % of annual energy. At {p.layout.tilt_deg} degrees snow slides off within a day or two of sun.
"""


# --------------------------------------------------------------------------------------
def electrical_doc(c: P) -> str:
    p, e = c.p, c.e
    el, pn, inv = p.electrical, p.panel, p.inverter
    cc = e.ccc_per_conduit
    return HEADER + f"""# Electrical calculations (DC side)

Scope: strings, DC conductors, conduit, disconnects and grounding from the panels to the PV inputs of the two existing
{inv.model} inverters. The AC side, batteries and GridBOSS are existing and unchanged. Code basis: NEC 2023 (in force in Ohio).
Source: [canopy/electrical.py](../../canopy/electrical.py). Data sheets: [references/datasheets/](../../references/datasheets/).

This is design input for a licensed electrician and the inspector, not a permit drawing. NEC section numbers are cited from memory
of the 2023 edition and should be confirmed against the code book.

![One-line diagram](../../cad/drawings/E1_one_line.png)

## Decisions to make before trenching

1. **Rapid shutdown** (section below). The array is exempt; the circuits where they reach the building are not. The method changes
   what is bought and where the conduits come up, and needs the inspector's agreement.
2. **Measure the trench route.** With one more wire set the route can be at most {e.trench_max_after_purchase_ft:.0f} ft; the wire on hand alone reaches {e.trench_max_with_owned_ft:.0f} ft.
3. **Read the wire jacket and measure its diameter.** The listing (PV wire or USE-2, 600 V or higher, wet rated 90 C, sunlight
   resistant), stranding and diameter of the wire bought are not documented by the seller.

## Equipment data used

| | Value | Source |
|---|---|---|
| Module | {pn.model}: Voc {pn.voc_v} V, Isc {pn.isc_a} A, Vmp {pn.vmp_v} V, Imp {pn.imp_a} A | Aptos datasheet |
| Temperature coefficients | Voc {pn.tc_voc_pct_per_c} %/C, Pmax {pn.tc_pmax_pct_per_c} %/C | Aptos datasheet |
| Inverter PV input | {inv.mppt_count} MPPTs, {inv.mppt_rated_a} A usable and {inv.mppt_isc_a} A short-circuit per MPPT | EG4 spec sheet |
| Inverter voltage | {inv.vdc_max} V maximum, protects at {inv.vdc_protect} V, full power {inv.mppt_full_power_v[0]}-{inv.mppt_full_power_v[1]} V | EG4 spec sheet |
| Design temperatures | low {el.t_min_c} C (ASHRAE extreme annual minimum), record low {el.t_record_min_c} C, high {el.t_max_c} C | Wright-Patterson AFB |

The datasheet's Voc values are not monotonic across the power classes; check the nameplate on a module. Even 41.9 V would give
{10 * 41.9 * (1 + pn.tc_voc_pct_per_c / 100 * (el.t_min_c - 25)):.0f} V on the coldest day, still inside the limit.

## Arrangement

{el.strings} strings of {el.panels_per_string}. The west canopy carries strings 1 and 2 to inverter 1 (MPPT 1 and 2); the east canopy carries strings 3 and 4 to inverter 2.
In each canopy one string is the lower row of panels and one the upper row, so a string sees uniform light and the upper row keeps
producing while snow clears from the lower. The inverter manual limits paralleled strings to 13 A each; these panels exceed that, so
strings are **not** paralleled: one per MPPT, and no fuses or combiner.

Each canopy has its own isolator and its own conduit to the building ({cc} conductors and a ground in each). Separate conduits keep
the fill and ampacity derating low, leave room for a control cable, and keep the two inverters' circuits apart.

## Checks

{_check_table(e.rows)}

Largest string that fits the voltage limit: {e.max_panels_per_string} panels.

**To confirm with EG4:** below about {round(e.t_voc_above_mppt_c) + 0} C the open-circuit voltage of a string is above the {inv.mppt_full_power_v[1]} V top of the MPPT range, though below the
{inv.vdc_protect} V protection level. The operating voltage (Vmp) stays inside the range. Ask EG4 to confirm the inverter starts, and curtails when the batteries
are full, with {e.voc_cold:.0f} V on the input. If not, the fallback is nine panels per string.

## Conductors

- Rear-side current is taken as {100 * el.bifacial_current_gain_max:.0f} % of front for every current check (the datasheet tabulates gains to 25 %; snow on the ground can produce
  them). Maximum circuit current: {pn.isc_a} x {1 + el.bifacial_current_gain_max:.2f} x 1.25 = {e.i_max:.1f} A (690.8(A)); x 1.25 again for conductor and switch sizing = {e.i_conductor:.1f} A.
- 8 AWG copper, 90 C insulation: 55 A x {e.temp_adj} ({el.t_max_c} C ambient) x {e.fill_adj} ({cc} current-carrying conductors) = {e.ampacity_derated:.1f} A.
- Terminals are taken at {el.terminal_temp_c} C because neither the isolator nor the inverter manual gives a rating.
- Voltage drop, longest string (west canopy): {e.loop_ft:.0f} ft loop x {el.r_ohm_per_kft} ohm per 1000 ft = {e.loop_ohm:.3f} ohm; {e.vdrop_v:.1f} V at Imp with {100 * el.bifacial_current_gain:.0f} % rear gain
  = {e.vdrop_pct:.1f} % of {e.vmp_stc:.0f} V. Over a year the wiring loses {100 * c.sol.base.wiring_loss:.1f} % of the energy.
- Conduit fill per conduit: {e.conduit_fill_in2:.2f} in2 against {el.conduit_fill_area_40pct_in2} in2 (40 % of 1-1/2 in Schedule 80, the smaller bore). Wire diameter {el.wire_od_in} in is assumed.

## Wire take-off

| | Feet per colour |
|---|---|
| Home runs: {el.strings} x ({el.run_trench_ft} ft trench + {el.run_extra_ft} ft at the building + 12 ft riser) | {el.strings * e.home_run_one_way_ft:,.0f} |
| Lane crossing, west canopy: {el.strings // 2} x {el.lane_crossing_ft} ft | {el.strings // 2 * el.lane_crossing_ft:,.0f} |
| String returns and leads: {el.strings // 2} x ({el.string_return_ft} + {el.string_lead_ft}) ft | {el.strings // 2 * (el.string_return_ft + el.string_lead_ft):,.0f} |
| Net | {e.wire_net_per_color_ft:,.0f} |
| **With {100 * el.wire_waste_frac:.0f} % waste** | **{e.wire_needed_per_color_ft:,.0f}** |
| Owned | {el.wire_owned_ft_per_color:,} |
| **Short** | **{e.wire_short_per_color_ft:,.0f}** (buy {e.wire_units_to_buy} more 500 ft + 500 ft set) |

Every 10 ft of trench is 40 ft of each colour. MC4 pairs for field-made ends: {e.mc4_pairs_needed} needed, 5 owned. The 8 AWG barrel needs Staubli's
crimp die for that size; check the tool kit. The connector gland takes cable up to 8.56 mm (0.337 in).

## At each canopy

- String leads run in the rail channels and clips, with each return jumper routed beside its own string (small loop area).
  Nothing over 30 V may be within reach unguarded (690.31(A)): bring the four leads down the post inside Schedule 80 conduit into a
  NEMA 3R pull box at about 4 ft.
- The IMO isolator (owned) mounts directly above the pull box at about 5 ft, under the panels. Its enclosure is small with M25
  entries: use two-hole glands close-coupled to the box. Mock this up on the bench before mounting.
- Wire each string through one pole in the positive and one in the negative; in that configuration the switch is rated
  {el.isolator_rating_a} A at 600 V DC. Terminal torque 1.7 to 1.8 N m. The manual lists 8 AWG for flexible conductors; use ferrules if the wire is
  fine-stranded, here and at the inverter (the inverter manual asks for them; strip 13 to 17 mm).
- Surge protectors (recommended): one UL 1449 listed 600 V DC photovoltaic device per string at the pull box, and again at the building entry.
- The conduit leaves the bottom of the pull box. The west canopy's conduit crosses the lane at {el.burial_cover_lane_in} in cover to join the east
  canopy's in one trench.

## Trench and building entry

- {el.conduits} x 1-1/2 in Schedule 40 PVC, {el.burial_cover_in} in minimum cover to the top of the conduit ({el.burial_cover_lane_in} in under the lane and any vehicle crossing; deeper
  where the field is tilled). Warning tape 12 in above. Schedule 80 and an expansion fitting on every riser.
- No more than 360 degrees of bend between pull points: with a sweep at each end that leaves none to spare, so one handhole mid-run is included.
- Seal the conduits at the building end, and arrange the entry so water in the conduit cannot run into equipment.
- Inside the building: metal raceway (690.31(D)), bonding bushings (circuits over 250 V to ground), labelled every 10 ft.
- Tag every conductor at both ends before pulling. Eight identical red and black wires make it easy to put two strings in series,
  which would be 930 V.

## Rapid shutdown (NEC 690.12)

The canopies are detached, non-enclosed structures, so the arrays themselves are exempt (690.12, Exception No. 2). The circuits where
they run on or in the main building are not exempt: they are outside the array boundary and must drop to 30 V within 30 seconds of
shutdown being initiated. **As bought, the equipment does not do this.** The inverter has a built-in shutdown transmitter (Tigo
protocol, per the manual) and the emergency-stop button is the initiator, but with no receivers at the array nothing de-energises
the home runs: 464 V stays on the conductors in the building for as long as the sun shines.

Ways to comply, to be agreed with the inspector in writing:

| Option | What it takes | Comment |
|---|---|---|
| A. Module-level receivers | A receiver on each of the 40 panels, rated for at least {e.i_max:.1f} A short-circuit current (the maximum circuit current; the 15 A and 20 A versions are too small for these panels); the built-in transmitters and the emergency-stop button do the rest | Works with what is installed and is the least open to argument. Budgeted in the bill of materials as an allowance. Ask EG4 which receivers they approve, whether the 220 m round trip is within the signal's range, and whether two transmitters may share a trench |
| B. Shutdown contactor at the canopies | A listed string-level rapid-shutdown switch in each pull box, held closed by a control circuit from the building | Fewer parts on the roof; needs a control cable (the two-conduit trench has room) and a listed device rated 600 V DC and 22 A |
| C. End the PV circuits outside the building | Listed DC disconnects on the outside wall at the point of entry, with the inverters directly inside | Some inspectors accept this for ground-mounted arrays; others do not, since the conductors past the disconnect are still on or in the building. Only with written agreement |

The emergency-stop button bought has one normally-closed contact; each inverter has its own shutdown loop. Add a second contact
block or confirm with EG4 that one contact may serve both. It needs a weatherproof enclosure if mounted outside.

The inverter manual also asks for an external DC disconnect. The isolators at the canopies are 250 ft away; if option C is not
used, ask the inspector whether the inverters' built-in PV switches satisfy this or a disconnect is wanted at the building too.

## Grounding and bonding

- Module frames bond to the rails through the IronRidge clamps (this module is on IronRidge's listed-compatible list); each rail
  line gets a grounding lug; splices are the bonded type.
- A {el.egc_awg} AWG copper equipment grounding conductor runs in each conduit from the lugs to the inverters' ground bar. 10 AWG would meet the
  code minimum; 6 AWG is chosen for a 300 ft run across open ground.
- Two 8 ft ground rods at each canopy, bonded to the rails and the equipment ground with 6 AWG bare copper, sleeved in PVC where it
  runs down a post. Keep bare copper off the aluminium rails; terminate in the listed lugs.
- The rebar cage in each pier may count as a concrete-encased electrode that must be used if present. Ask the inspector; the cheap
  answer is to tie a 6 AWG bare copper tail to one cage per canopy before the pour and bring it out above grade.
- The timber frame itself needs no bonding.

## Labels

Maximum DC voltage ({e.voc_cold:.0f} V) at the DC disconnects; "PV system disconnect" with line and load energised warnings on each isolator;
PV circuit labels on raceways and boxes every 10 ft; the rapid-shutdown placard and switch label; a directory at the service showing
where the arrays and their disconnects are. Check the owned label pack against this list.

## Utility

The existing system is grid-tied through the GridBOSS. Adding PV changes what the utility approved, and its standard requires approval
before an existing installation is modified. Check the bill for the utility's name: parts of Greene County are served by a
co-operative with its own process. If it is AES Ohio (documents in [references/permitting/](../../references/permitting/)):

- The review track is open (question A-4). [Ohio rule 4901:1-22-06](https://codes.ohio.gov/ohio-administrative-code/rule-4901%3A1-22-06), in force since
  July 20, 2026, applies the 25 kW Level 1 limit to export capacity. Two inverters at {inv.ac_max_w / 1000:.0f} kW are {e.ac_nameplate_kw:.0f} kW of nameplate: ask what export
  capacity the utility accepts, storage included, and which review follows from it. AES documents saved here may predate the rule.
- Required with the application: a one-line diagram and site plan showing a utility-accessible, visible-break, lockable AC
  disconnect; battery details; proof of electrical inspection and of insurance; written approval for operating islanded.

## Other open items

- Arc-fault detection is built into the inverter; its behaviour on 300 ft home runs is not documented. Ask EG4.
- The inverter's minimum operating temperature is -25 C; the record low here is {el.t_record_min_c} C. This matters only if the building is unheated.
"""


# --------------------------------------------------------------------------------------
def assembly(c: P) -> str:
    p, g, b = c.p, c.g, c.b
    f, fd, lay = p.frame, p.foundation, p.layout
    cs, sn_ = math.cos(g.theta), math.sin(g.theta)
    bs, bn, be = g.brace_ns["S"], g.brace_ns["N"], g.brace_ew
    diag = math.hypot(g.post_x[-1] - g.post_x[0], g.post_spacing_ns)
    hole = f.brace_bolt_dia_in + 1 / 16
    npost = 2 * (f.bays + 1)
    cage = foundation.cage(p, g)
    lane_posts = lay.module_gap_ft * 12 + 2 * (g.array_w / 2 - g.post_x[-1])
    overall_posts = g.site_length - 2 * (g.array_w / 2 - g.post_x[-1])
    rd = g.rafter_d

    def from_base(z):
        return ftin(z - g.z_post_bot)

    def bottom_mark(y):  # distance along the rafter's bottom edge from its low end to the point above plan position y
        return (y - rd / 2 * sn_) / cs

    rp, cn = g.rafter_post, p.connectors

    def line_name(q):
        return "on the post centreline" if abs(q.y) < 1e-9 else f"{frac(abs(q.y))} in {'south' if q.y < 0 else 'north'} of the post centreline"

    screw_lines = "; ".join(f"{line_name(q)}, {len(q.depths)} screws at {', '.join(frac(v) for v in q.depths)} in" for q in rp.lines)

    def blocks_txt(line):
        blks = g.seat_block[line].blocks
        if len(blks) == 1:
            return f"one block {frac(blks[0][2] - blks[0][1])} in long, top at the beam underside (seat block and foot block in one piece)"
        return (f"seat block {frac(blks[0][2] - blks[0][1])} in long, top at the beam underside; foot block {frac(blks[1][2] - blks[1][1])} in long, "
                "centred on the E-W brace bolt group")
    setout = [
        ["Post spacing along each line", ftin(f.bay_in)],
        ["Post line to post line (centres)", ftin(g.post_spacing_ns)],
        ["Diagonal, corner post to corner post (centres)", ftin(diag)],
        ["Across the lane, last post of one canopy to first post of the next (centres)", f"{ftin(lane_posts)} for a {lay.module_gap_ft} ft lane between panel edges"],
        ["First post to last post, both canopies (centres)", ftin(overall_posts)],
        ["South post line to the low edge of the panels, in plan", f"{ftin(g.y_post_s - g.y_low_edge)} (panels overhang to the south)"],
        ["North post line to the high edge of the panels, in plan", ftin(g.y_high_edge - g.y_post_n)],
        ["Pier top above finished grade", f"{g.z_pier_top} in, all {npost} level with each other"],
        ["South post: bottom to top of the slope cut, low (south) side / high (north) side", f"{from_base(g.z_post_s_top_low)} / {from_base(g.z_post_s_top)}"],
        ["North post: bottom to top of the slope cut, low (south) side / high (north) side", f"{from_base(g.z_post_n_top_low)} / {from_base(g.z_post_n_top)}"],
        ["South / north post: bottom to underside of beam (top of seat block)", f"{from_base(g.z_beam_s_bot)} / {from_base(g.z_beam_n_bot)}"],
        ["Blocks on the outer face of each post", (f"{f.seat_block_plies} plies of {f.seat_block}, centred on the post face (south face of south posts, north face of north posts). "
                                                   f"South posts: {blocks_txt('S')}. North posts: {blocks_txt('N')}")],
        ["From the beam-underside line (step 5.4), south / north post", (f"down to the centre of the E-W brace bolt group {frac(g.z_beam_s_bot - be['S']['z_post'])} / {frac(g.z_beam_n_bot - be['N']['z_post'])} in; "
                                                                         f"down to the centre of the N-S brace bolt group {frac(g.z_beam_s_bot - bs.z_post)} / {frac(g.z_beam_n_bot - bn.z_post)} in; "
                                                                         f"up to the post top on its high (north) side {frac(g.z_post_s_top - g.z_beam_s_bot)} / {frac(g.z_post_n_top - g.z_beam_n_bot)} in. "
                                                                         f"The north row's line is {ftin(g.z_beam_n_bot - g.z_beam_s_bot)} above the south row's")],
        ["Seat block bolts", f"{len(f.seat_block_bolts_in)}, at {' and '.join(frac(v) for v in f.seat_block_bolts_in)} in below the beam underside, on the post centreline"],
        ["South / north post: bottom to centre of the E-W brace bolt group", (f"{from_base(be['S']['z_post'])} / {from_base(be['N']['z_post'])}; {f.brace_bolts_per_end} bolts through brace, block and post, "
                                                                              f"{frac(f.bolt_spacing_in)} in apart, one above the other on the post centreline")],
        ["Foot block bolts (block to post only)", (f"{len(f.foot_block_bolts_in)}, at {frac(max(f.foot_block_bolts_in))} in above and below the centre of the E-W brace bolt group, "
                                                   "on the post centreline, clear of the brace")],
        ["South / north post: bottom to centre of the N-S brace bolt group", f"{from_base(bs.z_post)} / {from_base(bn.z_post)}; two bolts, {frac(f.bolt_spacing_in)} in apart, one above the other"],
        ["Screws, bent rafter to post", (f"{rp.n} {f.rafter_post_screw} (1/4 x {frac(f.rafter_post_screw_length_in)} in) through each rafter into the post, on {len(rp.lines)} plumb lines. Depths are measured plumb down "
                                         f"from the rafter's top edge on that line: {screw_lines}. The rows follow the rafter's slope. Drawings S-5 and S-6")],
        ["Beam-to-post bolts", f"{f.beam_bolts_per_end} per beam end, {frac(f.beam_bolt_spacing_in)} in apart about the beam's mid-depth; at interior posts {frac(g.post_w / 4)} in each side of the post centreline, at end posts on it"],
        ["Rafter length", f"{ftin(f.rafter_length_in)} exactly: trim the stock, both ends square"],
        ["Birdsmouth, south: along the BOTTOM edge from the low end", f"plumb (heel) cut at {ftin(bottom_mark(g.y_seat_s[0]))}, end of the level seat at {ftin(bottom_mark(g.y_seat_s[1]))}"],
        ["Birdsmouth, north: along the BOTTOM edge from the low end", f"plumb (heel) cut at {ftin(bottom_mark(g.y_seat_n[0]))}, end of the level seat at {ftin(bottom_mark(g.y_seat_n[1]))}"],
        ["Birdsmouth size", f"{frac(f.rafter_seat_in)} in level seat, {g.birdsmouth_plumb:.2f} in plumb cut ({g.birdsmouth_depth:.2f} in deep measured square to the rafter; do not cut deeper)"],
        ["Rafter: low end to rail centres, along the top edge", ", ".join(ftin(u) for u in g.rail_u)],
        ["Rafter: low end to mid-span blocking lines, along the top edge", ", ".join(ftin(u) for u in g.blocking_u)],
        ["Rafter positions from the west post centre", ", ".join(f"{x - g.post_x[0]:+.1f}" for x in g.rafter_x[:5]) + " in, then repeating each bay"],
        ["N-S brace, south / north", f"{ftin(bs.pattern.overall)} / {ftin(bn.pattern.overall)} long point; cutting patterns on drawing S-8"],
        ["E-W brace, south / north line", (f"{ftin(be['S']['length'] + 2 * be.lap)} / {ftin(be['N']['length'] + 2 * be.lap)} overall, 45 degrees; "
                                           f"{f.brace_ew_drop_south_in} / {f.brace_ew_drop_north_in} in down the post from the beam's mid-depth and the same along the beam; "
                                           f"bolt groups centred {frac(be.lap)} in from each end. Foot: bolts in a plumb row. Top: bolts in a row along the brace, "
                                           f"{frac(be.top_spacing)} in apart, so one is {frac(f.bolt_spacing_in / 2)} in above the beam's mid-depth and one the same below")],
        ["Beam joint strap", (f"{cn.strap} ({cn.strap_length_in} in), on the outer face of the beam at mid-depth, centred on each butt joint over an interior post; "
                              f"{cn.strap_nails_per_side} 10d x 2-1/2 in nails each side of the joint (every hole but the one nearest the joint)")],
        ["Beam ply screws at a butt joint", (f"{2 * g.ply_screws_per_interface} {f.rafter_post_screw} at each beam end, {frac(f.beam_end_ply_screw_z_in)} in above and below the beam's mid-depth: from the outer face at "
                                             f"{' and '.join(frac(v) for v in f.beam_end_ply_screws_outer_x_in)} in from the joint, from the inner face at {' and '.join(frac(v) for v in f.beam_end_ply_screws_inner_x_in)} in. Drawing S-7")],
        ["Beam to beam, for the birdsmouths (step 6.6)", (f"{ftin(g.y_seat_n[0] - g.y_seat_s[0])} level between the south faces of the two beams (plumb down from the north beam). The two heel cuts "
                                                           f"are then {ftin((g.y_seat_n[0] - g.y_seat_s[0]) / cs)} apart along the rafter's bottom edge: the level distance x {1 / cs:.4f}")],
        ["Bolt holes", f"{frac(hole)} in for {frac(f.brace_bolt_dia_in)} in bolts (1/16 in oversize, no more)"],
    ]
    cut_rows = [[r["name"], r["section"], ftin(r["cut_length_in"]), r["qty_per_module"], f"{r['stock_ft']} ft", r["stock_per_module"], r["cuts"]] for r in b.cut_list]
    hw_rows = [[h["use"], h["qty_per_module"], h["pieces_in"], f"{h['grip_in']:g}", f"{h['bolt_length_in']:g}", f"{h['plain_shank_in']:g}", h["nut_on"],
                h["under_head"], h["under_nut"]] for h in b.hardware]
    longest = max(b.hardware, key=lambda h: h["grip_in"])
    return HEADER + f"""# Assembly

For one canopy; the second is identical. Read with the drawings in [cad/drawings/](../cad/drawings/): S-1 plan, S-2 and S-3 elevations,
S-4 pier, S-5 and S-6 connections at a south and a north post, S-7 beam line and east-west brace, S-8 brace cutting patterns; and the
3D model [cad/canopy_module.step](../cad/canopy_module.step). The same sequence, one picture per step with the parts for that step, is in
[build_guide.md](build_guide.md); this document is the reference behind it.

**Hold points** (marked HOLD) are places to stop and check before going on, because the next step makes the error permanent.

Nothing here has been checked by a licensed engineer or tried on site. Treat the first canopy as the prototype: where a piece does
not fit as drawn, stop and work out why before cutting the rest.

## Crew, equipment, time

- **Crew:** three people.
- **Holes:** skid steer with a {fd.pier_dia_in} in auger and an extension (the holes are {fd.pier_depth_in + fd.gravel_base_in} in deep), long-handled tamper, concrete vibrator.
- **Setting out:** laser or builder's level, 100 ft tape, string, batter boards, stakes.
- **Standing posts:** a telehandler, or a skid steer with a lifting jib, with about 12 ft of hook height; slings and a tag line.
  The posts weigh 250 to 330 lb and must be lowered plumb into a closed steel sleeve. They cannot be tilted up by hand.
- **Work above 8 ft:** a rough-terrain scissor lift (or towable boom). **Do not work from a loader bucket or a platform on forks**:
  there is no guardrail and the hydraulics drift, and this job has long holes to drill and 50 lb glass panels to handle at up to 14 ft.
- **Drilling:** a 1/2 in right-angle or stud-and-joist drill, a {frac(hole)} in ship auger bit 24 in long (the longest holes are {frac(longest['grip_in'])} in
  and the bit must clear its chips), and a drill guide block (a hardwood block bored square on a drill press) to start each hole true.
- **Cutting and fixing:** circular saw, beam saw or sharp handsaw for the 8x8 slope cuts, chisel and mallet for the brace daps, impact wrench for the bolts,
  a low-speed 1/2 in drill with a 3/8 in hex driver for the 1/4 in structural screws (their code report says low speed, not
  overdriven: not an impact driver), palm nailer for the connector and strap nails, torque wrench for the racking,
  six 24 in bar clamps (a brace pair on a post is 14-1/2 in), moisture meter with insulated pins.
- **Time, first canopy:** set-out and drilling 1.5 to 2 days; cages, tubes, templates, bases and pour 2.5 to 3; timber preparation 3 to 4
  (during the cure; this is cutting time and assumes the lumber arrives dry); posts 1; blocks and beams 1.5; bents and braces 2.5 to 3;
  field rafters, ties and blocking 1; rails 1; panels and array wiring 1.5. About 15 to 18 working days for three people; the second
  canopy about 12 to 14. The lift is needed for about 8 of those days on each canopy.
- **Order of the two canopies:** drill, cage and pour all 16 piers first (one auger hire, one or two pours), then frame one canopy
  completely before starting the other. Hand and power tools are not in the bill of materials.

## Set-out dimensions

Heights on the posts are given from the bottom of a post of drawn length (the top of the post-base standoff plate). They are for
checking and for cutting the posts. **On site the marks are not measured from each post's bottom:** once the posts stand, one laser
line per row sets the beam underside and every other mark on that row is measured from it (step 5.4). The two canopies are set out
from one string line so that their low edges line up.

If a drawing and this table differ, this table governs.

{table(["Dimension", "Value"], setout)}

![Framing plan](../cad/drawings/S1_framing_plan.png)

## Lumber, per canopy

{table(["Piece", "Section", "Cut length", "Qty", "From stock", "Stock pieces", "Work"], cut_rows)}

The south-post brace needs almost the whole of an 8 ft stick ({ftin(bs.pattern.overall)}): check each piece is a full 96 in before cutting.

## Bolts, per canopy

All {frac(f.brace_bolt_dia_in)} in hot-dip galvanized hex bolts (ASTM A307) with a plain shank and a heavy hex nut. **Do not substitute threaded rod or
carriage bolts.**

- The head goes against the first piece listed and the nut on the last. Bolt lengths are chosen so that the plain shank
  reaches almost through the last piece: thread may bear on no more than a quarter of it.
- That leaves the shank ending close to the nut, so the washers under the nut matter. The number in the table lets the nut tighten
  with room left for a wet post to shrink. If a nut still runs out of thread, add a washer; never leave it loose.
- The table assumes standard thread lengths: {bom.bolt_thread(f.brace_bolt_dia_in, 6):g} in of thread on bolts up to 6 in long, {bom.bolt_thread(f.brace_bolt_dia_in, 12):g} in on longer ones. Tell the
  supplier the plain-shank length in the table when ordering: long galvanized bolts are often stocked with 6 in of thread, which
  will not do.
- The {longest['bolt_length_in']:g} in bolts take a {longest['under_nut'].replace(" + ", " and ")} washers under the nut. That stack is intended: the plate
  spreads the load on the post face and the round washers take up the plain shank that stands out of the post. Set the plates
  plumb. The two bolts are {frac(f.bolt_spacing_in)} in apart and the plates are 3 in square, so they meet edge to edge: saw or grind 1/4 in off the
  meeting edge of one plate of each pair and paint the cut with zinc-rich paint.
- Order two spare bolts of each length. They are not in the counts.

{table(["Use", "Qty", "Pieces joined, head side first (in)", "Grip (in)", "Bolt length (in)", "Plain shank (in)", "Nut on", "Under the head", "Under the nut"], hw_rows)}

The bent rafters are fastened to the posts with screws, not bolts: {len(g.screws)} {f.rafter_post_screw} per canopy (set-out table and step 7.2).

## Steps

### 1. Before anything else

1. Engineer's review done, permits settled, 811 locates marked (see the proposal, section 11).
2. Order the 2x and 4x lumber kiln-dried after treatment (KDAT), with a written quote and lead time, before anything else is bought.
   The 8x8 posts will be wet; that is allowed for in the design. The 2x and 4x lumber is not allowed to be: the bolt capacities
   assume 19 % moisture or less when it is drilled.
   - Check every bundle on delivery with a pin meter: insulated pins driven to a quarter of the thickness, three readings per
     piece, corrected for species and temperature. Preservative salts make a meter read high, so a reading of 19 % or less can be trusted;
     a higher one needs a second look, not a shrug.
   - Store it on stickers under cover, off the ground.
   - Wet 4x6 takes months, not days, to dry on stickers. **If the lumber is above 19 % when it is time to drill, stop** and have
     the engineer re-check the bolted joints for wet lumber before building.
3. Trial-fit the foot of every post in a post base on the ground. The sleeve is 7-9/16 in inside and a wet 8x8 can measure 7-5/8 in:
   plane the bottom 8 in of any tight post to 7-1/2 in, and treat the planed faces.

### 2. Set out

1. Stake the south post line true east-west (magnetic north is about 6 degrees west of true here). Offset the north line {ftin(g.post_spacing_ns)}.
2. Mark the {f.bays + 1} post centres on each line at {ftin(f.bay_in)}.
3. Square it: the two corner-to-corner diagonals must each measure {ftin(diag)}.
4. Set batter boards and strings outside the work so the centres can be recovered after drilling.

**HOLD: diagonals equal within 1/4 in, spacing within 1/4 in.** The cast-in bases fix the posts; nothing can be adjusted afterwards.

### 3. Piers

![Pier detail](../cad/drawings/S4_pier_detail.png)

1. Drill {npost} holes, {fd.pier_dia_in} in diameter, {fd.pier_depth_in + fd.gravel_base_in} in deep. Clean out loose soil from the surface. **Nobody goes into a hole.** Cover
   every open hole with plywood until it is poured. If a hole takes water or shows fill, stop and call the engineer.

**HOLD: the centre of each hole within 3/4 in of its mark.** The reinforced top of the pier has to contain a 20 in square centred on
the post. If a hole has wandered further, widen it by hand on the short side.

2. Tamp {fd.gravel_base_in} in of crushed stone into the bottom with a long-handled tamper.
3. Tie the cages: {len(cage.tie_z)} {fd.rebar_tie} square ties, {fd.rebar_cage_square_in} in out-to-out, wrapped around the outside of {fd.rebar_vertical_count} {fd.rebar_vertical} verticals {frac(cage.vertical_len_in)} in long
   (one vertical in each corner of the ties, the rest spaced between). First tie at the top of the bars, {fd.rebar_tie_top_count} ties at {fd.rebar_tie_top_spacing_in} in, the rest at
   {fd.rebar_tie_spacing_in} in. If the inspector wants the cages used as grounding electrodes, fix a 6 AWG bare copper tail to one cage per canopy now with a
   clamp listed for rebar and for concrete encasement (tie wire is not a connection), and bring it out above grade.
4. Widen the top of each hole and set a form tube {fd.form_tube_length_in} in long, top edge level at {g.z_pier_top} in above grade, braced so it cannot move.
   Level all eight tops to each other. Fill the gap around the outside of the tube with crushed stone and rod it down: loose
   soil here lets the pier top move.
5. Stake a 2x4 frame over each hole, **independent of the tube**. In this order:
   - lower the cage into the hole first (it will not pass the base afterwards) onto a 16 x 16 in solid concrete pad 3 in thick, so
     the bars stop {fd.rebar_cover_in} in above the stone. A 12 in pad is too small (the bars would miss it) and a 2 in patio stone is too thin;
   - hang the {f.post_base} from the frame, exactly on the string lines, square to them, at its embedment mark with its 1 in standoff
     above the finished concrete, fixed through the form-board holes in its flanges;
   - centre the cage on the base (not on the hole) and tie it off to the frame: bar tops {frac(fd.rebar_top_cover_in)} in below the top of the tube, at least
     1/2 in clear of the base and {fd.rebar_cover_in} in clear of the soil at the sides;
   - stand a 4 ft length of 8x8 in the base as a mast and fix it with two of the base's screws so it cannot rock in the sleeve.
     Plumb it both ways with a 4 ft level to **1/16 in over the level**, brace the **base** (not the mast) so it cannot move, and
     check again. Then take the screws out and **lift the mast out before the pour**. The sleeve holds only the bottom {cn.mpb_sleeve_height_in:g} in
     of the post, so 1/32 in out over the sleeve is about {(g.z_post_s_top - g.z_post_bot) / cn.mpb_sleeve_height_in / 32:.1f} in at the top of a south post and {(g.z_post_n_top - g.z_post_bot) / cn.mpb_sleeve_height_in / 32:.1f} in at the top of a north post.
   The base goes in **before** the pour: its code report does not allow it to be pushed into wet concrete.

**HOLD: before the truck comes, check every base for position (1/8 in), square, level, height, and plumb (1/16 in on a 4 ft level,
both ways, with the mast in).**

6. Pour {fd.concrete_fc_psi} psi air-entrained concrete ({b.concrete_yd3 / lay.modules * 1.12:.0f} yd3 per canopy with allowance). Vibrate around the base, and fill and rod the inside of
   its sleeve: with the mast out you can see it. The concrete inside the sleeve finishes at the embedment line, 1 in below the
   standoff plate; too low leaves a hollow under the post, too high buries the standoff. Slope the pier top away from the post.
7. Put the mast back for a moment and re-check each base against the strings and for plumb while the concrete is wet. Cure a week
   before loading; keep it damp or covered.
8. Shoot the level of all eight standoff plates and write the differences on the piers. The moment bases cannot be shimmed, so
   each post is cut to suit: the aim is beam undersides in one level line on each row.

### 4. Prepare the timber on the ground

1. Check moisture (step 1.2). Trim every rafter to {ftin(f.rafter_length_in)}.
2. Cut posts to length with the top on the roof slope ({lay.tilt_deg} degrees, high side to the north), adjusting each for its base level
   (step 3.8). No notches. Do not mark the bolt positions yet: they are set from a laser line once the posts stand (step 5.4).
3. Cut **one** pattern rafter from the bottom-edge marks in the table and try it on two offcuts set at the drawn beam spacing. Leave
   the birdsmouths of the others until the beams are up (step 6.6), so that they are cut to the spacing actually built. The seat is
   shallow on purpose; do not deepen it to make a rafter sit.
4. Cut the north-south braces to drawing S-8: dap the lapped face {frac(bs.pattern.dap)} in deep (several saw kerfs, then chisel flat), leaving {frac(bs.pattern.leaf)} in.
   Each post takes one brace as drawn and one mirror image (dap on the other face): the dapped face always goes against the
   rafter. Make one of each hand for each post line, offer them up on the first bent (step 7), then cut the rest.
5. Make the post blocks (lengths in the set-out table): three plies, 8 structural screws driven flush from the face that will
   be outermost, clear of the bolt positions. Nothing may stand proud of the face that beds on the post.
6. Flood every cut end, dap and birdsmouth with copper naphthenate. This matters more than anything else for how long the frame lasts.

### 5. Posts

1. Look up before lifting anything: no overhead line may be within reach of the machine or of a post on its hook. Rig each post
   with a choker above its centre of gravity so that it hangs plumb, slope cut up, with a tag line. Lift it with the telehandler or
   jib, turn it so the high side of the slope cut faces north, and lower it into its base. **Nobody under the load;** guide it
   with the tag line and by hand only once the foot is inside the sleeve.
2. Plumb both ways and brace to stakes with 2x4s in two directions. Fix the temporary braces to the **east and west faces, or
   the inner face, below 4 ft**: the outer face is where the blocks go and the upper part of the side faces is where the rafters
   and braces go.
3. With the sling still on, drive the base's SDS screws on two adjacent faces. Then slacken the choker and release it from the
   lift, and drive the rest: all {cn.mpb_screws} screws supplied with each base, with a low-speed drill, no predrilling.
4. Set the laser to the beam underside of the south row: the height in the table on the post with the highest base. Mark that line
   on every post in the row; the north row's line is {ftin(g.z_beam_n_bot - g.z_beam_s_bot)} higher, from the same set-up. Then measure the other marks on
   each post up or down from its line (set-out table), not from its bottom. Square each mark around the post.

**HOLD: posts plumb within 1/4 in over their height; one level beam-underside line on each row. Check each post top against the
table: it finishes flush with the rafter tops, or up to 1/8 in below (the rails pass about 1/2 in over them). Trim a high top
now. A top more than 1/8 in low leaves the top screws short of the 4 in of post they need above them: tell the engineer.**

### 6. Seat blocks and beams

![Beam line](../cad/drawings/S7_beam_line_detail.png)

1. Tape the top of each block with butyl flashing tape. Clamp the block to the outer face of its post, centred on the face
   (1/8 in of post shows each side), top on the beam-underside line. Drill through block and post with the drill guide and fit the
   {len(f.seat_block_bolts_in)} seat bolts. On the north posts fit the separate foot block the same way at the east-west brace height. Fit the {len(f.foot_block_bolts_in)} foot-block bolts
   ({frac(max(f.foot_block_bolts_in))} in above and below the centre of the brace bolt group) on every post now; the two brace bolts between them go in with the
   brace. Swab each hole with preservative before the bolt goes in.
2. Measure the post spacing at beam height and cut the beam plies to it. Lift the first ply onto the seat blocks of one bay and clamp
   it to the posts; then the second and third. Plies butt on the centreline of the interior posts and run {frac(g.beam_end_ext)} in past the centre
   of the end posts.
3. Screw the plies together with the 4 in structural wood screws (not the SDS screws), two rows at 16 in, from both faces.
4. With the beams still clamped, nail a {cn.strap} strap across each butt joint **before drilling for the bolts**: on the outer face of
   the beam at mid-depth, centred on the joint, {cn.strap_nails_per_side} 10d x 2-1/2 in hot-dip galvanized nails each side, in every hole except the
   one nearest the joint (it is too close to the beam end). The strap is what stops a brace pulling a beam end off its bolts. Do
   not leave it out, and do not use shorter nails. Then drive {2 * g.ply_screws_per_interface} {f.rafter_post_screw} screws (the 1/4 x {frac(f.rafter_post_screw_length_in)} in screws used at the post tops) through
   the plies at each beam end of the joint, {frac(f.beam_end_ply_screw_z_in)} in above and below the beam's mid-depth: from the outer face at {' and '.join(frac(v) for v in f.beam_end_ply_screws_outer_x_in)} in from the
   joint, and from the inner face, beyond the post, at {' and '.join(frac(v) for v in f.beam_end_ply_screws_inner_x_in)} in. They carry the strap's pull from the outer ply to the inner one, where
   the bolts work. Low-speed drill, heads bedded, not sunk. Keep the ordinary ply screws of step 3 at least 3 in from them.
5. Drill through beam and post and fit {f.beam_bolts_per_end} bolts at each beam end with 3 in plate washers set square to the beam. At a joint,
   mark the bolts from the strap: {frac(f.beam_bolt_spacing_in / 2 - cn.strap_width_in / 2)} in above its top edge and the same below its bottom edge, which leaves the washers
   1/4 in clear of it. Where two beam ends meet on an interior post each has its own row, {frac(g.post_w / 4)} in from the joint: no closer to
   the beam end than that. End posts: same spacing about mid-depth, on the post centreline.
6. At each rafter position measure the level distance between the south faces of the two beams, with a plumb line from the north
   beam ({ftin(g.y_seat_n[0] - g.y_seat_s[0])} as drawn). Multiply by {1 / cs:.4f} for the distance between the two heel cuts along the rafter's bottom edge
   ({ftin((g.y_seat_n[0] - g.y_seat_s[0]) / cs)} as drawn). Cut the rest of the birdsmouths from the pattern rafter, adjusting the distance between the heels
   to what was measured.
7. Cover the beam tops and post tops with butyl flashing tape.

### 7. Bents (the four frames that resist wind)

![Connections at a south post](../cad/drawings/S5_bent_detail.png)
![Connections at a north post](../cad/drawings/S6_bent_detail_north.png)

1. At each bent (each pair of posts, south and north), clamp a rafter to each side of the two posts, birdsmouths tight on both
   beams, top edge flush with (or just above) the sloped post tops. A cleat screwed to the post under each rafter helps hold it
   while it is clamped. Toe-nail each rafter to each beam: {f.rafter_toe_nails} 16d nails in 1/8 in pilot holes (kiln-dried pine splits), two from each side (the two between the rafters go
   in through the {frac(g.post_w)} in gap; a palm nailer fits).
2. Drive {rp.n} {f.rafter_post_screw} screws (1/4 x {frac(f.rafter_post_screw_length_in)} in) through each rafter into the post, {2 * rp.n} at each post. Mark {len(rp.lines)} plumb lines on the
   rafter and measure down each from the rafter's top edge: {screw_lines}.
   The rows follow the rafter's slope. To find the lines, square the post's south face up
   onto the rafter: they are {' and '.join(frac(g.post_w / 2 + q.y) for q in rp.lines)} in north of it. No predrilling. Drive each screw square to the face with a
   low-speed drill until the washer head beds, no further. Keep to the marks within 1/8 in: the screws must stay {cn.sds_spacing_in:g} in apart and
   the top screw has only {frac(rp.end_dist_post - cn.sds_end_in)} in more than the {cn.sds_end_in:g} in of post it needs above it. **On the north posts** the lowest screw passes about 1 in above
   the top beam bolt: sight it against the bolt before driving.
3. Fit the north-south braces, one on each side of each post: foot flat against the post, dapped top lapping the outside of the
   rafter, top end flush with the rafter top (nothing may stand above the rafters: the rails pass 1/2 in over them). Tape the
   trimmed top of the leaf and the top of the lap. Clamp; drill through brace, post and brace and fit {f.brace_bolts_per_end} bolts at the foot;
   drill through the lapped top and the rafter at the pattern marks and fit {bs.n_top} bolts per brace on the south line (in a row along
   the brace) and {bn.n_top} on the north line (in a row along the rafter), nut on the brace side.
4. Fit the east-west braces, one per post, on the outer face of the beam and the block, leaning toward the middle of the canopy
   (drawing S-1). Foot: {f.brace_bolts_per_end} bolts through brace, block and post, one above the other, between the two foot-block bolts already in.
   Top: {f.brace_bolts_per_end} bolts through brace and beam, **in a row along the brace** (drawing S-7), not one above the other.
5. Swab every hole with preservative before its bolt goes in. Snug every nut until the washer just beds. Do not crush the wood.

**HOLD: all four bents braced both ways and bolted before the temporary post braces come off.**

### 8. Field rafters, ties and blocking

1. Set the field rafters at the spacing on drawing S-1, birdsmouths tight, heel hard against the beam.
2. Toe-nail every rafter to each beam **first**: {f.rafter_toe_nails} 16d hot-dip galvanized nails, two from each side, started about 1-1/8 in up the rafter
   at 30 degrees. These nails carry the roof's push toward the low edge, which happens when wind lifts the roof; the birdsmouth
   heels take the push the other way. The ties in the next step cover some of the places the nails go, so the nails go in first.
3. Nail {f.ties_per_field_seat} {f.rafter_tie} ties at every field-rafter seat: the tie straddles the rafter, **one on each face of the beam**, every hole filled
   with the 0.148 x 1-1/2 in connector nails.
4. Stand a {f.seat_blocking} block on the beam between each pair of rafters, on both beam lines. Cut each 1/8 in short of the gap.
   {f.seat_blocking_end_nails} 16d toe-nails at each end into the rafter, kept in the lower part of the block (2 in or more below its top, clear of the tie
   flanges and of the rail lag above), and {f.seat_blocking_toe_nails} 16d toe-nails into the beam top. These blocks stop the rafters rolling over; they carry no
   roof thrust.
5. Fit the two lines of {f.rafter} blocking at the marks, staggered a rafter thickness so each end can be screwed through the rafter;
   toe-screw at the bent rafters. {blocking_stagger_note(p, g)}

### 9. Rails

1. Snap lines across the rafter tops at the four rail positions in the table, offset by the L-foot's own offset (measure the part).
2. At every crossing put an EPDM or butyl pad under the L-foot, bore a 7/32 in pilot hole in the centre of the rafter edge, fill it
   with sealant and drive a {frac(p.rail.lag_dia_in)} x {p.rail.lag_length_in:g} in stainless lag. {g.lfoot_count} per canopy. Keep every lag at least 2 in along the rafter
   from any bolt; turn the L-foot to the other side of the rail if needed.
3. Assemble each rail line from three 14 ft lengths with bonded splices; trim to {ftin(g.rail_len)} after the panels are on if the clamp
   gaps differ from the drawing. A splice may sit anywhere within a span, never in the {g.rail_cantilever:.0f} in end overhang, and 1 in clear of any clamp.
4. Bolt rails to L-feet; string the top of each rail straight before tightening. Torques from the IronRidge manual in
   [references/racking/](../references/racking/): rail to L-foot {p.rail.torque_rail_to_lfoot_in_lb} in-lb, panel clamps and grounding-lug nuts
   {p.rail.torque_clamp_in_lb} in-lb, grounding-lug terminal screws {p.rail.torque_lug_terminal_in_lb} in-lb. Check them against the sheet packed with the parts.

### 10. Panels

1. Work from the scissor lift. If module-level rapid-shutdown receivers are used, clip one to each panel frame on the ground first.
2. **Upper row first, then the lower row**, so that no clamp has to be reached over glass. Start at one end with the end clamps,
   then mid clamps between panels.
3. Leave the gap the clamps set between panels and 1 in between the two rows. Torque every clamp as you go; never leave a panel unclamped.
4. Stop panel work when the wind is above 15 mph.
5. Clip leads to the rails and panel frames; nothing hangs or rubs.

### 11. Wiring

Follow [calcs/electrical.md](calcs/electrical.md) and the one-line diagram E-1. This is electrician's work and needs inspection.
Mount the isolator and riser on the face of the post away from the lane and set the bollards before the lane is used.
Trench {p.electrical.burial_cover_in} in minimum cover to the top of the conduits ({p.electrical.burial_cover_lane_in} in under the lane); warning tape 12 in above; expansion fittings on every riser.
Strings stay disconnected at the panels until the isolators and inverters are terminated and checked. Measure each string's
open-circuit voltage and polarity at the isolator before closing it: expect roughly {c.e.voc_stc * 0.93:.0f} to {c.e.voc_cold:.0f} V depending on temperature.

### 12. Afterwards

- **After the first summer:** re-tighten every structural nut and check the post-base screws, the rafter-to-post screws and the
  strap nails. The posts shrink and the joints loosen.
  Repeat after the second summer, then stake each thread with a centre punch.
- **Each spring:** walk it. Look for loose nuts, split brace ends, rust on connectors, soil washing from the piers, heaved piers,
  cracked glass, wire rubbing. Re-coat any checked end grain.
- **In winter:** snow slides off the low edge. Keep people, vehicles and anything fragile out of the strip south of it.
- Never store anything against the knee braces, keep fertiliser and manure away from the post bases, and do not hang loads from the rafters.
"""


# --------------------------------------------------------------------------------------
def assumptions(c: P) -> str:
    p, d, g = c.p, c.d, c.g
    f, fd, dc, cn = p.frame, p.foundation, p.design_criteria, p.connectors
    rp, pr = g.rafter_post, d.info.pier
    h_n = g.z_beam_n_bot + g.beam_d / 2
    tie_gap = brace_tie_gap(p, g)
    bp_ = d.info.base_play
    play_rows = [["East-west braces: foot, top and beam joint", float(bp_.three_joints.ratio), f"{float(bp_.three_joints.moment):,.0f}", bp_.three_joints.combo, float(bp_.half_play.ratio)],
                 ["North-south braces: foot and top", float(bp_.ns.ratio), f"{float(bp_.ns.moment):,.0f}", bp_.ns.combo, float(bp_.ns_half_play.ratio)],
                 ["Both", float(bp_.both.ratio), f"{float(bp_.both.moment):,.0f}", bp_.both.combo, float(bp_.both_half_play.ratio)]]
    play_status = (f"**Ruling recorded: {dc.base_play_ruling}**" if dc.base_play_ruling else
                   "**Open: for the engineer and the owner. No ruling has been recorded, and the documents carry a notice until one is.**")
    close = sorted((r for r in list(d.rows) + list(c.e.rows) if r.ratio >= 0.85), key=lambda r: -r.ratio)
    close_rows = [[r.item, r.check, float(r.ratio), r.combo or ""] for r in close]
    return HEADER + f"""# Assumptions, limits and open items

For the reviewing engineer and for anyone changing the design. Items marked **confirm** have no evidence behind them yet.

## Site

| Assumption | Value | Basis | Effect if wrong |
|---|---|---|---|
| Soil | IBC class 5 clay: {fd.soil_bearing_psf} psf, {fd.soil_lateral_psf_per_ft} psf/ft, {fd.soil_cohesion_psf} psf cohesion | Soil survey shows silt loam over clay till in this part of the county; **no test hole. Confirm** | Pier depth and diameter |
| Groundwater | Not in the pier depth | **Confirm.** The survey notes seasonal perched water | Uplift resistance, constructability |
| Frost depth | {dc.frost_depth_in} in | County practice | Piers are {fd.pier_depth_in} in, so margin is large |
| Exposure | C | Open fields all round | B would lower wind loads about 25 % |
| Tree line | {p.site.trees.height_ft} ft tall, bearing {p.site.trees.line_bearing_deg} degrees | Read from the aerial image; **height is a guess. Confirm** | Production only |
| Grade | Level across each canopy | **Confirm.** | Post lengths; step the pier tops, not the frame |
| Trench length | {p.electrical.run_trench_ft} ft | Scaled from the map; **measure** | Wire quantity, voltage drop |

## Loads

- Risk Category II is used although an agricultural shelter could be I. This is deliberate margin (about 17 % on wind pressure).
- Obstructed-flow wind cases are included because equipment will be stored underneath.
- The free-roof wind figures of ASCE 7-16 are given for a height-to-depth ratio h/L from 0.25 to 1.0. This canopy is at
  {c.g.mean_roof_height / c.g.plan_depth:.2f}, {"at the top of that range" if c.g.mean_roof_height / c.g.plan_depth <= 1.0 else "just past the top of that range"}. **For the engineer** to accept or adjust.
- The slippery-surface snow reduction is not taken. Unbalanced and drift snow do not apply to a free-standing monoslope.
- Sliding snow lands south of the low edge. Keep that strip clear of people and anything fragile.
- No allowance for tornado, vehicle impact on posts, or loads hung from the frame. Four bollards at the lane-side posts are in the bill of materials.
- Snow exposure factor Ce = {dc.snow_ce}: the tree line to the north shelters the roof, so the fully-exposed reduction is not taken.
- **East-west wind.** The horizontal force uses a force coefficient of {dc.ew_cf_member} on the posts, braces and windward roof edge, plus
  {dc.ew_shielding_factor} of that on each of the rafters behind the edge. That shelter factor is **an assumption** (ASCE 7 has no value for
  ribs under a roof); the engineer should confirm it. The roof pressures of Fig. 27.3-7 act at the same time.

## Timber

- All lumber No.2 Southern Pine, pressure treated; design values from the NDS Supplement with the wet-service factors (the
  reductions for wood that is wet in use) applied to every member and fastener. That is a strength allowance for rain and dew
  after the frame is built. It does **not** mean the 2x and 4x lumber may be wet when it is drilled: see the next item but one.
- 8x8 posts use the "timbers" values (lower than dimension lumber). Treatment: UC4B for posts, UC4A for everything else.
- **Moisture when bolted.** The bolt capacities use the 0.7 wet-service factor of NDS Table 11.3.3. That is valid only if (a) the 2x
  and 4x lumber is at 19 % moisture or less when drilled (KDAT, or dried and metered), and (b) every bolt group in the green 8x8 posts
  is a single row parallel to the post grain, which the drawings provide. Lumber bolted wet with bolts spread across the grain would
  get 0.4 instead, and several joints would fail the check. KDAT 4x6 and long 2x12 are usually special orders: **availability is
  not confirmed**, and without it this frame needs re-checking before it is built.
- **Screws at the post tops: the wet-service factor.** Each bent rafter is fastened to its post with {rp.n} {f.rafter_post_screw} screws on {len(rp.lines)} lines,
  which is more than one row in a green post. The 0.7 factor is used for them because their unthreaded shank is {cn.sds_shank_dia_in} in
  (ESR-2236 section 3.2) and NDS Table 11.3.3 gives 0.7 to dowel fasteners under 1/4 in whatever the moisture when installed.
  The product is sold as a 1/4 in screw, its thread is larger than 1/4 in, and ESR-2236 classes it as a No. 14 wood screw only
  for withdrawal values, so that is a reading of the table. With 0.4 the joint's three rows would be at
  {_at_04(d)}. The lap of
  rafter on post has no room for more screws at the spacing below. **For the engineer to rule on.** If the answer is 0.4, the joint
  needs a different detail, not more of these screws.
- **Screws at the post tops: spacing.** ESR-2236 Table 4A asks for {cn.sds_spacing_in:g} in between screws in a row and between rows, {cn.sds_edge_in:g} in to an edge and
  {cn.sds_end_in:g} in to an end. The grain is plumb in the post and on the slope in the rafter, so "row" means different things in the two
  pieces; the pattern keeps every pair of screws at least {rp.min_pair:g} in apart in any direction, which satisfies the table in both.
  Edge distances are {frac(rp.edge_dist_post)} in in the post and {rp.edge_dist_rafter:.2f} in in the rafter. End distance in the post: {frac(rp.end_dist_post)} in measured along the grain from
  the sloping cut above the screw, which is how this design reads the table; measured square to the cut it is {rp.end_dist_post_square:.2f} in, and the
  top screw of the south line is only {rp.end_dist_post_low_edge:.2f} in below the low edge of the cut. In the rafter, the nearest screw is
  {rp.birdsmouth_dist["N"]:.2f} in from the inside corner of the birdsmouth at the north posts ({rp.birdsmouth_dist["S"]:.1f} in at the south posts); the table's end distance
  is {cn.sds_end_in:g} in to the end of a member, and a notch corner is not an end, but the grain below that screw is cut short there.
  **For the engineer to accept.**
- **Screws at the post tops: the group is not a pin.** The frame model pins the rafters to the post, but {rp.n} tight screws resist
  rotation. A row estimates the moment they attract from the rotation in the model and the NDS 11.3.6 load-slip modulus, with
  rigid brace joints; the worst screw is then at {float(d.info.post_top.rot_ratio):.2f} under main-frame wind. With component wind pressure on the whole roof at
  once (an upper bound on the force, combined with an upper bound on the rotation) the same estimate gives {float(d.info.post_top.rot_ratio_cc):.2f}; that is
  stated here and not shown as a row. The brace bolts, also, sit in holes 1/16 in oversize. If all of that play
  had to be taken up before the braces bore, the angle between post and rafter would change by about {max(d.info.slip_rotation.values()):.4f} rad, and the
  same linear estimate would put {float(d.info.post_top.slip_rot_lb):,.0f} lb on the farthest screw from the rotation alone, {float(d.info.post_top.slip_total_lb):,.0f} lb with its direct share,
  against {float(d.info.post_top.screw_allow_lb):,.0f} lb allowable. The real joint is not linear: the
  screws bend and bed in long before they break, and the braces then carry the load, so this is not shown as a failing check.
  It does mean the screws work hard in the first gale until the braces bear. **For the engineer:** accept, or call for the
  brace bolts to be the tight joints (brace and post drilled together with 1/32 in clearance and tightened before the screws
  are driven).
- **Beam plies at the butt joints.** The strap is on the outer ply; the bolts work at the inner ply. {g.ply_screws_per_interface} rated screws cross each ply
  interface at each beam end, each counted only for the interface nearest its head, at the ESR-2236 Table 3 value for a 1-1/2 in
  side member. The 4-1/2 in screw is as long as the beam is thick, so its point reaches the far face. The beam ends are drawn butted
  tight. The two rows of beam bolts at a joint are {frac(g.post_w / 2)} in apart across a green post that will shrink by about 1/8 in between them;
  NDS Table 11.3.3 treats the two beam ends as separate pieces, but butted and strapped they are less free to follow. **For the
  engineer:** accept, or call for a gap at the joint (which shortens the end distance of the beam bolts and needs a re-check).
- **Foot blocks.** The east-west brace's two bolts pass through the brace, the foot block and the post; the block has two more
  bolts of its own. The level part of the brace force crosses the block's grain. The check takes all {f.brace_bolts_per_end + len(f.foot_block_bolts_in)} bolts to share the
  transfer to the post equally, so the block carries a quarter of it between neighbouring bolts ({max(float(r.ratio) for r in d.rows if r.item.startswith("Foot block at the E-W brace bolts")):.2f}). If the brace bolts passed
  nothing to the post directly the row would be at {max(float(d.info.brace["EW"][k].block_upper) for k in "SN"):.2f}. They do pass through the post, so the lower figure is used; NDS 3.4.3.3 is
  written for beams, and is applied to the block by analogy. Two more things the row assumes: the three plies of the block act
  as one piece (they are tied by the four bolts and the laminating screws only; a 4 in screw from the outer face reaches 1 in into the back ply, so there the bolts do the work), and the bolts share equally, which holes
  1/16 in oversize do not guarantee (if one brace bolt bore alone the block would be far over). Drilling the block and the post
  together, with the holes no more than 1/32 in over the bolt, makes the sharing real. **For the engineer to confirm.**
- **Torsional stiffness of the posts.** The frame is analysed with the solid section's Saint-Venant stiffness and again with
  {dc.post_torsion_sway_factor:g} of it, because an 8x8 with the pith in it checks along its length as it dries and loses
  torsional stiffness; {dc.post_torsion_sway_factor:g} is **an assumption**, not a measured or published value. The east-west sway depends on it: with half
  that stiffness the elastic sway would be {d.info.drift_ew_half_j["S"]:.2f} of the limit on the south line and {d.info.drift_ew_half_j["N"]:.2f} on the north line. It is
  also a strength input for the post bases: the softer the posts in torsion, the more moment the bases attract, so every row is
  taken as the worse of the two stiffnesses. With half the assumed stiffness the post-base check would be at {float(d.info.base_spring_half_j):.2f}. **For the engineer to accept.**
- **Splitting (NDS 3.4.3.3)** is checked wherever fasteners load a member across its grain. The rule is written for bolts, lag
  screws and split rings; it is applied to the screwed joint as well.
- **Bolts.** Full-shank hex bolts with the thread outside the shear planes. Threaded rod is not allowed for.
- Bolted joints assume 1/16 in oversize holes and the end, edge and spacing distances drawn; the code asserts them.
- **Sway with play in the bolt holes.** Each bolted joint in a brace can slip {dc.bolt_slip_in:g} in before it bears, and then gives a little more
  under load (NDS 11.3.6 load-slip modulus). The sway that adds is worked out from the brace geometry and added to the elastic sway, and the total is held to height / {dc.sway_limit_with_slip} (about {h_n / dc.sway_limit_with_slip:.1f} in at the north
  beam). No code sets that limit for an open shelter: it is **an assumption**, chosen as movement that looks alarming but does
  not damage glass panels held in clamps on rails. **For the engineer to accept.** Tight holes and re-tightening after the first
  summer (assembly step 12) keep the real figure lower.
- **North-south brace tops.** The brace is cut down to a {frac(g.brace_ns.S.pattern.leaf)} in leaf where it laps the rafter, so its force enters off-centre. The
  check takes the force at the lap face (half the leaf from its centre). If it is taken at the middle of the rafter instead, the
  worst leaf is at {max(float(d.info.brace[k].leaf_ratio_upper) for k in "SN"):.2f}: still passing, with little to spare.
- Posts are checked as columns with an effective length of 2.1 x the height to the higher knee brace, with the brace reactions, the
  beam eccentricity and the torsion from the east-west brace applied. The NDS has no design value for torsion; the shear value is used.
- The three beam plies are given the repetitive-member factor (1.15), on both bending axes, and are not counted as composite for
  sideways bending, but they are counted as one {f.beam_plies * timber.SECTIONS[f.beam][0]:g} in piece for lateral stability. The beam row ({max(float(r.ratio) for r in d.rows if r.group == "Beams" and r.check == "combined bending and axial"):.2f}) rests on those
  readings. With each ply on its own for stability it would be {float(d.info.beam_alt.ply_stability):.2f}; without the 1.15 factor, {float(d.info.beam_alt.no_cr):.2f}; without either, {float(d.info.beam_alt.neither):.2f}.
  The demand in that row is itself an upper bound (component wind pressure on the whole roof at once, all roof thrust carried
  sideways by the beam). The plies are fastened together by the screw rows in the assembly steps; **for the engineer** to say
  whether that makes them one piece for stability.
- The long bolts through the east-west brace, block and post are checked as two single-shear joints in series: brace to block, then
  block to post, where the block's own {len(f.foot_block_bolts_in)} bolts share the load. **For the engineer:** confirm that treatment, and the bearing of a
  15-1/2 in bolt across three members.
- **Twist from the east-west brace.** The brace sits {g.brace_ew.face_offset:g} in off the post centreline. Its force twists the post
  (checked with the shear value, above) and the post base (next section), and twists the beam where the brace top bolts on
  (checked as torsion in the three plies acting separately).

## Connectors and foundations

- {p.frame.post_base} values are the lesser of ESR-3050 Table 11 (cracked concrete, Fig. 11A reinforcement) and its wet-service table.
  ESR-3050 shows the base on a 20 in square pedestal; using a {fd.pier_dia_in} in round pier that contains that square is this design's
  reading, **to be confirmed by the engineer or Simpson**.
- **How the loads on a post base are combined.** ESR-3050 gives separate allowable values for uplift, shear and moment and no
  equation for combining them. The check adds the three ratios in a straight line, as is usual for a rated connector, with the
  base's full published stiffness and the worse of the two post-torsion cases. Shear and moment are each the resultant of their
  two directions; the axial term is uplift or download, whichever uses more of its rating. No document from Simpson for this
  sum is in `references/`: it is this design's reading, and **Simpson should be asked** for their rule for combined loads on an MPBZ. Two stricter readings are possible, and neither is prescribed by the code report: counting each
  direction of shear and of moment as its own term gives {float(d.info.base_strict.each_way):.2f}, and adding the twist share of the base's screws on top of that
  gives {float(d.info.base_strict.with_twist):.2f}. The fourth independent review used those readings and called the base overloaded. **The owner decided
  (2026-12-27) that they are reported here for the engineer and not used as limits.** The standard check is the one in
  [calcs/checks.csv](calcs/checks.csv). **For the engineer to rule on**, together with the twist itself (below).
- **The post-base check assumes tight knee-brace joints, in both directions.** The frame model has no play at the brace bolts, so
  the braces share the wind with the bases from the first movement. The sway rows of this same package allow {frac(dc.bolt_slip_in)} in of play at each
  joint. If that play has to be taken up before the braces bear, the bases resist the wind alone over that movement. An estimate,
  made by mixing linear models (braces idle until the post tops have moved by the slack, then the frame as designed), puts the
  standard straight-line sum above 1.00 instead of at {max(float(r.ratio) for r in d.rows if "moment interaction, spring-base model" in r.check):.2f}:

{table(["Play taken up first in", f"Sum with holes {frac(dc.bolt_slip_in)} in over", "Base moment, lb-ft", "Combination", "Sum with holes 1/32 in over"], play_rows)}

  The base's moment rating is {cn.mpb_moment_lbft:,} lb-ft. With east-west play at the two brace ends only (not the beam joint) the
  first figure is {float(d.info.base_play.two_joints.ratio):.2f}. 1/32 in is the least oversize the timber code allows. These are estimates, not check rows: every
  joint is taken slack in the unfavourable direction at once, the rafter-to-post joint is a pin, and no credit is taken for the base
  softening as it turns. The sixth reviewer's closer solution of the same model (each brace a spring with a gap) gave about 1.08
  east-west, 1.15 north-south and 1.19 for both with holes as specified, and about 0.99 with 1/32 in holes: lower, and still above
  1.00 as specified. The model's brace joints are also rigid once they bear; the give of the bolts under load adds about 0.01 to
  the row itself (sixth review, S6-5). What the figures mean: every other row passes with the bases taken as pins, so the frame
  does not need the bases' bending strength to stand; but a base bent past its rating in a design wind may be damaged. Ways to
  close it: (a) the engineer rules that bending taken up by the bases while the braces bed in is a secondary effect that ends when
  the braces bear; (b) every knee-brace joint, north-south and east-west, is made tight (brace, block or rafter and post drilled
  together in place, holes 1/32 in over, bolts tightened before the post-top screws go in), which brings the estimates to about
  {float(d.info.base_play.both_half_play.ratio):.2f} and no lower; (c) the base detail is changed. {play_status}
- **Room for the hurricane ties beside the south east-west braces.** The top of each south brace ends {tie_gap:.2f} in from the face of
  the first field rafter, where a tie is nailed to the same beam face. The tie's flange is taken as {cn.h10a_flange_in:g} in wide (**assumed**:
  scaled from the figure in ESR-2613, which gives no dimension), leaving {tie_gap - cn.h10a_flange_in:.2f} in. **Measure a tie before cutting the south braces.**
  If its flange reaches more than {frac(tie_gap - TIE_ROOM)} in from the rafter, shorten the drop of the south braces in the parameter file and regenerate; do not
  trim the brace end. The tie beside a brace is nailed by hand: a palm nailer may not fit.
- **Bolt spacing where the east-west brace meets the beam.** The two bolts are {frac(g.brace_ew.top_spacing)} in apart along the brace, which is {frac(f.bolt_spacing_in)} in along
  and {frac(f.bolt_spacing_in)} in across the beam grain. Read as one row on the line of the brace force they meet the spacing rule; read as two
  one-bolt rows across the beam grain, NDS Table 12.5.1D would ask for {frac((5 * timber.SECTIONS[f.brace_ew][0] + 10 * f.brace_bolt_dia_in) / 8)} in between them ((5 l + 10 D) / 8 for a {timber.SECTIONS[f.brace_ew][0]:g} in side member). The brace end stands above the beam top
  and must not be trimmed: its end distance ({g.brace_ew.end_dist_top:.2f} in) depends on the square cut. **For the engineer.**
- ESR-3050 asks for corrosion protection of exposed portions of the base per the building code. The base is G185 galvanized and used
  outdoors by design; with UC4B treated posts, **confirm with Simpson** whether G185 is sufficient or stainless fasteners are required.
- The pier's structural design (flexure, shear, development of the cage) is not done here; soil checks are.
- **Twist at the post base.** The frame model holds each post base against twisting, and the east-west stiffness depends on it:
  with the bases free to twist the model sways about four times as far. The largest twist is {float(d.info.base_twist_lbft):,.0f} lb-ft. ESR-3050 publishes no
  torsion value. The check shares the twist among the base's {cn.mpb_screws} screws at their ESR-2236 lateral value, together with the
  shear and uplift acting at the same time. That is mechanics, not a rating. **To be confirmed by the engineer or Simpson.** The
  alternative that removes the question is a beam and an east-west brace on both faces of each post, so the brace forces
  balance about the post centreline; it costs a second beam line of lumber and is not designed here.
- Hurricane tie values are from ESR-2613 with a 0.7 wet-service factor on the fasteners. The ties are used for uplift only, one on
  each face of the beam, because the report requires uplift and lateral utilisation to be added and the ties fail that sum. The
  roof's push down the slope goes through {f.rafter_toe_nails} 16d toe-nails at each rafter seat (NDS 12.5.4 toe-nail factor 0.83, wet-service 0.7) and
  through the birdsmouth heel bearing on the beam. The blocking between rafters carries none of it.
- **Beam joint straps.** {cn.strap} values are from ESR-2105 Table 3: {cn.strap_steel_lb:,} lb on the steel and {cn.strap_nail_lb} lb per 10d x 2-1/2 in nail, reduced
  by the 0.7 wet-service factor. The strap is G185 (ZMAX) galvanized, as are the ties; **confirm with Simpson** that G185 is
  enough outdoors against this treatment, or use the stainless version. The same question applies to the SDS screws, whose
  coating is recognised in ESR-2236 (section 4.2) for wood treated with ACQ-D up to 0.40 pcf retention, or a less corrosive
  treatment. Posts treated to UC4B may carry more than that: **ask the treater** for the chemical and retention, and Simpson
  for the screw to use if it is higher. There is no stainless SDS in this length.
- Skin friction on the piers is counted only below the bottom of the form tube ({pr.no_grip_in:g} in below grade), which is below the frost
  line. The lateral embedment check relies on the 2x increase of IBC 1806.3.4.
- A {fd.pier_dia_in} in round pier contains the 20 in square pedestal only if the hole is within about 3/4 in of its mark; a 36 in auger removes
  that constraint at the cost of about 45 % more concrete.

## Racking and panels

- The panel's rated test load (5400 Pa front, with the manufacturer's 1.5 safety factor) is compared with components-and-cladding
  pressure at the corner zones. Clamp positions are inside the datasheet's clamping zone.
- IronRidge's certification letters cover roof mounting. The XR100 is checked here as a continuous aluminium beam using published
  section properties; the weak-axis section modulus is not published and is estimated. **Confirm with IronRidge** that the rail,
  L-foot and UFO clamps are acceptable and remain listed (UL 2703) on a timber canopy.
- L-foot capacity is from IronRidge's letter for a 5/16 in lag in the rafter edge, with NDS withdrawal and wet-service factors.

## Electrical and production

- Wire diameter and listing are assumptions noted in the electrical calculations. Rear-side current is bounded at {100 * p.electrical.bifacial_current_gain_max:.0f} % for safety checks.
- Bifaciality {p.panel.bifaciality} and rear shading factor {p.solar.rear_shading_factor} are assumed. They affect production by a few percent, nothing structural.
- Weather is a typical year for the NSRDB grid cell at the site. The site coordinates were sent once to NREL's public PVWatts service to
  obtain it; they are not kept in this repository, which records the location only as the county. The sun's position is computed
  for a point rounded to 0.1 degree, which changes the annual production by well under 0.1 %.

## Checks above 0.85

These are the places with least reserve, structural and electrical. All pass, but they are where a change in loads or grade would
bite first. The post-base row is here on its stated assumption of tight brace joints; with play it is estimated above 1.00 (see above).

{table(["Item", "Check", "Ratio", "Combination"], close_rows)}

## Not designed here

- AC side, batteries, GridBOSS, utility metering: existing.
- Lightning protection beyond grounding and bonding.
- Floor slab, gutters, enclosure. Adding walls or siding would change the wind loading completely and is not covered.
- Erection-stage stability beyond the temporary bracing called for in the assembly steps.

## Legal and permitting, as understood

- Ohio Revised Code 3781.06 exempts buildings used for agricultural purposes from the state building code, and the Ohio Building
  Code repeats it. Whether a structure whose main job is to carry a grid-tied PV array counts is not settled by the text. **Ask**
  Greene County Building Regulations and the township zoning inspector, in writing.
- Zoning setbacks and any township rules on solar still apply to exempt agricultural buildings.
- Ohio enforces NEC 2023. The utility will want proof of electrical inspection before it grants permission to operate.
"""


def failing_banner(c: P) -> str:
    """A notice for the top of each document while any check is above 1.00. Empty when everything passes."""
    bad = sorted((r for r in list(c.d.rows) + list(c.e.rows) if r.ratio > 1.0), key=lambda r: -r.ratio)
    if not bad:
        return ""
    lines = "\n".join(f"> - {r.item}: {r.check} = **{float(r.ratio):.2f}** ({r.combo})" for r in bad)
    return ("> **NOT READY TO BUILD: this design fails its own checks.** A ratio above 1.00 means the load is more than the allowable\n"
            "> capacity. Do not order materials or build from this package until these rows pass or an engineer has ruled on them.\n"
            "> What is being done about them is in [review.md](review.md), round 4.\n>\n" + lines + "\n\n")


def open_notice(c: P) -> str:
    """A notice for the top of each document while an estimate that no check row covers is above 1.00 and nobody with the
    authority to do so has ruled on it. At present: the post bases with play in the knee-brace bolt holes."""
    d, dc = c.d, c.p.design_criteria
    worst = d.info.get("base_play_worst", 0.0)
    if worst <= 1.0 or dc.base_play_ruling:
        return ""
    bp_ = d.info.base_play
    row = max(float(r.ratio) for r in d.rows if "moment interaction, spring-base model" in r.check)
    return (f"> **OPEN BEFORE BUILDING: the post bases.** Every check row passes on the loading as filed, but the post-base row ({row:.2f}) assumes the knee-brace bolts have\n"
            f"> no play in their holes. With the holes as specified ({frac(dc.bolt_slip_in)} in over the bolt), estimates of the same check are\n"
            f"> {float(bp_.three_joints.ratio):.2f} (play in the east-west braces), {float(bp_.ns.ratio):.2f} (north-south braces) and {float(bp_.both.ratio):.2f} (both); with 1/32 in holes, about {float(bp_.both_half_play.ratio):.2f}.\n"
            "> Neither the engineer nor the owner has ruled on this. Do not order the post bases or build until one has:\n"
            "> see [assumptions.md](assumptions.md), \"The post-base check assumes tight knee-brace joints\".\n\n")


def hold_notice(c: P) -> str:
    """The construction hold: the same frame checked with wind on its own framing (the `adopted_loads` of design/variants.toml).
    `c.adopted` is that run. Empty when every row of it passes."""
    bad = sorted((r for r in c.adopted.rows if r.ratio > 1.0), key=lambda r: -r.ratio)
    if not bad:
        return ""
    lines = "\n".join(f"> - {r.item}: {r.check} = **{'far above 1.00' if math.isinf(r.ratio) else format(float(r.ratio), '.2f')}** ({r.combo})" for r in bad)
    return ("> **CONSTRUCTION HOLD: do not order, dig or build from this package.** The check rows in these documents put north-south wind on the\n"
            f"> roof only. With wind on the posts, beams and knee braces as well, {len(bad)} rows of this same design are above 1.00:\n>\n{lines}\n>\n"
            "> **It is superseded: the plan followed since 2026-12-31 is [two canopies on steel posts](plan/plan.md).** See also [review.md](review.md).\n"
            "> This package describes the first, all-timber design. It is kept as the baseline, not as something to build. Its production, string and wire calculations stay valid.\n\n")


def hold_line(c: P) -> str:
    """The construction hold in one line, for drawings, tables and data files. Empty when there is none."""
    n = sum(1 for r in c.adopted.rows if r.ratio > 1.0)
    return (f"CONSTRUCTION HOLD - NOT FOR CONSTRUCTION OR ORDERING: {n} check rows are above 1.00 with wind on the framing (docs/study/comparison.md)" if n else "")


def notices(c: P) -> str:
    """Everything that has to stand at the top of a document people might build or buy from."""
    return hold_notice(c) + failing_banner(c) + open_notice(c)


def build_all(c: P) -> dict[str, str]:
    _ = (geometry, loads)
    banner = notices(c)
    out = _build_all(c)
    if banner:
        for name in ("proposal.md", "calcs/structural.md", "calcs/electrical.md", "assembly.md", "assumptions.md"):
            head, sep, rest = out[name].partition("\n\n")  # the "Generated by" comment stays first
            title, sep2, body = rest.partition("\n\n")
            out[name] = head + sep + title + sep2 + (banner.replace("](review.md)", "](../review.md)").replace("](study/", "](../study/").replace("](plan/", "](../plan/").replace("](assumptions.md)", "](../assumptions.md)") if name.startswith("calcs/") else banner) + body
    return out


def _build_all(c: P) -> dict[str, str]:
    return {
        "proposal.md": proposal(c),
        "calcs/structural.md": structural(c),
        "calcs/solar.md": solar_doc(c),
        "calcs/electrical.md": electrical_doc(c),
        "assembly.md": assembly(c),
        "assumptions.md": assumptions(c),
    }
