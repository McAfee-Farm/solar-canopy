# Open questions

Written by hand, like [review.md](review.md); no command rewrites it.

This is the one list of what is not yet settled about [the plan](plan/plan.md), two canopies on steel posts, sorted by who has to answer.
Each question needs a person outside the design package. **Until the family's engineers have reviewed the plan, nothing is to be ordered, dug or built.**

**How to use it.** When a question is answered, write the answer, who gave it and the date in the Status column, and keep the line. If the answer changes the design, change
[design/steel_canopy.toml](../design/steel_canopy.toml), [design/params.toml](../design/params.toml) or the code, regenerate, and have the change reviewed ([AGENTS.md](../AGENTS.md)).
The plan's current figures are in [checks.csv](plan/checks.csv). In a row, what follows **Plan** is about the steel-post plan; earlier text in the same row was written for the timber designs.

## What to settle first

1. **How deep the 36 in auger drills** (O-22). The plan is drawn with 8 ft 6 in, on the safe side. If it reaches less, the engineers have to say what is enough.
2. **The soil** (O-3, E-7). The hole depth assumes ordinary clay.
3. **A fabricator's quote** (O-23). Steel is the largest cost nobody has quoted.
4. **The site's wind speed** (E-23), a free look-up in the ASCE Hazard Tool.
5. **A second look at the last corrections** (W-18), then the review by the family's engineers (section 2).
6. **Written answers from the county, the township and the utility** (section 4), before any site work.

## 1. For the owner

| ID | Item | Needed before | Status |
|---|---|---|---|
| O-22 | How deep can the farm's 36 in auger drill, with extensions? The plan is drawn with 8 ft 6 in, the safe assumption while the soil is unknown (7 ft before review round 18). | Fixing the hole depth and the length of the posts | Open (2026-12-31). If it reaches only about 7 ft, the engineers and a soil test have to say whether that is enough: see E-7 |
| O-3 | Dig a test hole at the site: soil type, groundwater, fill or organics. Every foundation number assumes ordinary clay (IBC presumptive class 5). | Engineer's review | Open **Plan (2026-12-31):** the plan's 7 ft holes rest on this assumption **Round 18 (2026-12-31):** holes are 8 ft 6 in now |
| O-23 | Get a quote and lead time from a local fabricator for the 12 posts with saddles and the 48 angles, hot-dip galvanized. Send drawings [P3](plan/drawings/P3_saddle.png), [P5](plan/drawings/P5_posts.png) and [P6](plan/drawings/P6_angle_pair.png), marked for pricing only. | Ordering the steel; the cost estimate | Open (2026-12-31) |
| O-2 | Confirm the review and seal requirements with the authorities. | Ordering lumber | Owner, 2026-12-29, plans a family build with farm equipment and review by civil engineer relatives after design development. Prefers to avoid commissioning an engineer. Required approvals and reviewer scope remain open. |
| O-4 | Get a written quote and lead time for kiln-dried-after-treatment (KDAT) 2x12, 4x6, 2x10 and 2x8. The bolt capacities depend on it; if it cannot be had, the bolted joints must be re-checked with the lower factor. | Ordering anything | Open **Plan (2026-12-31):** applies to the 2x12 and the 4x8 only; the bolts are calculated for lumber dried after treatment |
| O-11 | Confirm which utility serves the farm. | Interconnection application | Open |
| O-12 | Call 811 for locates. | Drilling or trenching | Open |
| O-7 | Measure the trench route from the canopies to the inverters; then confirm the wire quantity. | Ordering wire | Open |
| O-8 | Read the jacket of the 8 AWG wire already bought (type, rating) and measure its diameter; the conduit fill uses an assumed diameter. | Ordering conduit | Open |
| O-10 | Choose the rapid-shutdown method with the electrician and the inspector (A-3, M-5). | Ordering shutdown parts | Open |
| O-14 | On the two isolators already owned: count the M25 push-outs top and bottom (the gland layout under each isolator assumes four two-wire entries), and check the terminal marking for 8 AWG stranded wire (M-7). | Ordering glands and pull boxes | Open |
| O-9 | Check that the crimp tool matches the MC4 connectors bought. | Wiring | Open |
| O-15 | Check the owned MC4 tool kit for Staubli's crimping pliers with the 8 AWG insert (PV-CZM-22100); the bill of materials carries an allowance in case it is not there. Replaces part of O-9. | Wiring | Open |
| O-16 | Photograph labels for each delivered module revision, including connectors and ratings. Match to the correct sheet and manual before checking the layout and strings again (M-10). | Ordering racking or electrical parts | Open |

## 2. For the engineers

In the order the author would ask them.

| ID | Question | Unfavourable figure, or what changes | Status |
|---|---|---|---|
| E-24 | Steel-post plan: accept a pier without a cage, the post itself running nearly to the bottom and carrying all the bending? And the pole formula with doubled soil pressure for its depth (see E-7)? | Pier cost and depth | Open (2026-12-31) |
| E-7 | Soil values, the 2x embedment increase for isolated posts, and pier uplift, which needs skin friction. | Embedment Spring model requires 4.30 ft with doubling or 5.75 ft without it. Pinned model needs 4.99 ft without doubling | Open; needs O-3. **Round 13:** options A and B need the skin friction: their pier uplift is 1.05 and 1.03 of the pier's own weight (36 in x 6 ft). D is at 0.86 on weight alone, with embedment 0.74 doubled and 1.03 not doubled **Parking study:** 5.6 ft needed with the doubled pressure, 7.9 ft without, 6.5 ft drawn **Plan (2026-12-31):** 6.4 ft needed with the doubled pressure, 7 ft drawn, about 8.5 ft without it. Uplift is held by the pier's own weight (0.47), without friction **Round 18 (2026-12-31):** the piers of a pair stand 7 ft 6-1/2 in apart, 2.5 diameters: do they weaken each other's soil (IBC 1810.2.5 asks for it below 8 diameters, from memory)? And does the soil over the frost depth help? 8 ft 6 in covers either with the doubled pressure, both together, or plain table pressure alone ([plan](plan/plan.md)). 0.7 for the pair is assumed. With water up to the surface uplift would use about 0.65 of the pier's weight, the reviewer's method |
| E-26 | Steel-post plan: frost grip on a pier cast against the soil; the guide lines the top 3 ft of the hole with two layers of plastic (assumed). Is that enough, and bending in the plain concrete if the pier and not the post took it (reviewer in round 17: 39 psi against about 100). | Form or sleeve at the top of the pier; a cage | Open (2026-12-31) **Round 18 (2026-12-31):** the reviewer puts possible frost grip near 36,000 lb without the liner, against a pier of about 9,000 lb: the design relies on the liner sliding. A smooth form tube with compacted backfill is the alternative |
| E-27 | Steel-post plan: if one footing works loose, the canopy leans up to 1.5 in, a little over the sway limit set here (1.08 for an end south one). The other piers stay within their soil limit since the holes are 8 ft 6 in deep. Is repair on discovery acceptable? | Inspection rules | Open (2026-12-31) |
| E-25 | Steel-post plan: do the saddles let the beams rock as assumed (stuck ones pass too)? Accept the shop-welded saddle and the upright bolted angles, and the protection of the post at the concrete line for 20 years? | Ordering the steel | Open (2026-12-31) **Round 18 (2026-12-31):** the play in the bolt holes allows about four times the turn needed. If the beam could truly not rock, the saddle bolts and the timber there would fail on paper (reviewer: 1.1 to 3); that is why they are made snug only |
| E-23 | Design wind speed. We use 115 mph. An ASCE 7-16 hazard report for a nearby county and another nearby county's code sheet both give 107 mph for Risk Category II. Read the site's own value from the ASCE Hazard Tool (free; the owner can do it) and confirm the category: II is kept, I could be argued. | 107 mph lowers wind loads by 13 %; K22X goes from 0.90 to 0.79 | Open (2026-12-31). 115 mph stays until confirmed **Plan (2026-12-31):** at 107 mph the highest share stays 0.92, because a person on the crossbeam's end then governs |
| E-18 | Establish direct wind on exposed posts, beams and braces in both axes. Combine with roof cases, shelter, gap and torsion effects and check matching pier reactions (S8-1). | Two separate sensitivities put the tight base over 1.00. More east-west drag also affects the beam joint. **Round 11:** with north-south wind on posts, both beam lines and knee braces the filed design has 10 rows above 1.00, the post base at 1.42 (1.27 if the far beam line is sheltered to 0.30). Is that loading right, what of the ribs inside the roof depth (base 1.93 if all are counted), and may Fig. 27.3-4 be used above a height-to-depth ratio of 1.0 (1.04 to 1.07 with 96 in clear)? | Open; construction hold until settled **Parking study:** F15 has the post base at 0.98 without the ribs and 1.22 with them **Best guess (2026-12-31, research, no code sentence found either way):** a real but partial drag, about half of what the "ribs" case applies; range from friction alone to all of it. K22X stays under 1.00 with all of it **Plan (2026-12-31):** wind on posts, crossbeams, rails and panel edges is counted, both ways. Confirm that reading |
| E-9 | The 0.3 shelter factor for east-west wind on the rafters behind the edge (ASCE 7 gives no value). | East-west brace, base and sway rows rise | Open **Best guess (2026-12-31):** 0.50 for rafters this far apart, range 0.30 to 0.80. With 0.50 K22X has its base at 1.07 at 115 mph and 0.94 at 107 **Plan (2026-12-31):** half shelter is used (0.5); with none at all the highest share is 0.98 |
| E-10 | The height/60 sway limit with bolt-hole slip (no code limit for an open shelter). | East-west sway row is at 0.85 | Open **Plan (2026-12-31):** sway 0.4 in against 1.4 in allowed, 0.9 in with soft soil; there are no braces to slip |
| E-17 | The L-foot rating comes from IronRidge's letter for an L-foot on a flashing over roof decking. Here it sits on a rubber pad on the top edge of a treated rafter. Is the rating usable, and does IronRidge agree (M-6)? | L-foot row is at 0.85 | Open (2026-12-29) **Plan (2026-12-31):** the foot sits on a treated 4x8 crossbeam, with its uplift row at 0.89 |
| E-6 | Do the screwed beam plies act as one piece for lateral stability, and does the repetitive-member factor apply? | 0.80 as designed; 0.93, 0.92 or 1.04 without one, the other or both (S5-5) | Open **Plan (2026-12-31):** now three 2x12 planks a beam, highest share 0.44 with the repetitive factor of 1.15 |
| E-15 | Concrete durability: the piers are designed for 3,000 psi; is that enough for the freeze-thaw exposure class of pier tops outdoors (ACI 318 Table 19.3.2.1), or should a stronger exterior mix be specified? The sourcing guide tells the buyer to accept the plant's 4,000 to 4,500 psi exterior mix. | Mix specification; no check gets worse | Open (found while sourcing, 2026-12-29) **Plan (2026-12-31):** the plan's list says 3,000 psi or better, air-entrained |

## 3. For manufacturers

| ID | Who | Question | Needed before | Status |
|---|---|---|---|---|
| M-5 | EG4 | Start-up and curtailment at 464 V open-circuit; approved rapid-shutdown receivers and signal range; one stop contact for two inverters; arc-fault detection on 300 ft runs. | Ordering shutdown parts | Open |
| M-9 | EG4 | Does the FlexBOSS18 have surge protection on its PV inputs, and of what rating (the manual lists "surge protection" without one)? Is a second stop contact needed for two inverters, or is the stop button wired to the master only as their rapid-shutdown wiring guide shows (adds to M-5)? | Ordering surge protectors and shutdown parts | Open (2026-12-29) |
| M-6 | IronRidge | XR100 rails, L-feet and clamps on a timber canopy: acceptance and bonding listing. | Ordering racking | Open **Parking study:** also ask about rails running up the slope, slip of clamps and T-bolts along such a rail, and an open single-slope roof, which the certification letter does not cover |
| M-10 | Aptos | Confirm the actual revision, permissible clamp positions, hardware, torque and pressures both ways on XR100 with the specified clamps. Reconcile manual protection guidance with one unfused string per tracker. If the layout changes, repeat all fit and load checks (M-6, E-17). | Ordering racking or electrical parts | Open **Parking study:** also ask about panels laid sideways with clamps on the long edges at the quarter points |
| M-7 | IMO | SI32 isolator: the number of M25 entries on the 4-pole enclosure, and whether its terminals accept 8 AWG 19-strand PV wire directly or need ferrules (their table lists 12 to 6 AWG for flexible conductors only). | Ordering glands | Open (2026-12-29) |

## 4. For authorities and the utility

| ID | Who | Question | Needed before | Status |
|---|---|---|---|---|
| A-1 | County building department | Does the agricultural exemption (ORC 3781.06) cover a canopy built to carry a grid-tied array? Ask in writing. | Any site work | Open |
| A-2 | Township zoning inspector | Setbacks and any township rules on solar. | Any site work | Open |
| A-3 | Electrical inspector | Rapid-shutdown method, in writing; whether the pier cages must be used as grounding electrodes; whether a DC disconnect is wanted at the building. | Trenching | Open **Plan (2026-12-31):** there are no pier cages now; ask about the steel posts themselves and the bar through each foot |
| A-4 | Utility | Confirm the existing agreement and accepted export capacity including storage. If [Ohio rule 4901:1-22-06](https://codes.ohio.gov/ohio-administrative-code/rule-4901%3A1-22-06) applies, ask about Level 1 at or below 25 kW export subject to other screens, otherwise request the applicable review. Confirm disconnect and amendment requirements. | Modifying the installation | Open |

## 5. Open work on the package itself

| ID | Item | Status |
|---|---|---|
| W-17 | Steel-post plan: the corrections made after review round 17 had not been looked at by a second person. | Done, round 18 (2026-12-31): most confirmed, two incomplete, now corrected. See W-18 |
| W-18 | Steel-post plan and build guide: the corrections made after review round 18 have not been looked at by a second person. | Open (2026-12-31) |
| W-16 | Steel-post plan: bracing while it is being built, a vehicle hitting a post, bolts loosening over the years, earthing and conduit at the steel posts; a fabricator's quote. | Open (2026-12-31) **Plan (2026-12-31):** the quote is now O-23 |
| W-4 | Prices are estimates, not quotes. Several were corrected on 2026-12-29 from sellers' pages (the estimate rose from about $37,800 to about $43,000); kiln-dried lumber, surfaced posts and made-to-order bolts still need quotes (O-13). | Open **Plan (2026-12-31):** the steel is the largest item that nobody has quoted (O-23) |
| W-6 | ~~Correct the horizontal sign heading and utility review language in generated documents~~ (done 2026-12-29, round 11). Reconcile the wire take-off with continuous cuts, stock pricing, rebar and bollard concrete (B8-2). | Open |
| W-7 | Model actual L-foot lag offsets against bolts and screws. Check the post-top template at minimum spacing. Match trench width and depth to separation, pipe diameter, bedding and cover. Replace the single expected voltage range with an electrician-approved procedure for the chosen shutdown equipment and verify both inverters. | Open **Plan (2026-12-31):** the L-foot, trench and voltage points still apply; the post-top template does not |

## 6. Decided by the owner

| ID | Item | Needed before | Status |
|---|---|---|---|
| O-21 | Steel posts in concrete under a timber roof, without diagonals, instead of the all-timber K22X? A separate ground mount and garage was offered and declined (2026-12-31): the space under the panels must be usable. | Detailing either one | **Answered 2026-12-31 (owner): steel posts, two canopies of 20 panels, 6 ft 6 in clear at the low side.** It is [the plan](plan/plan.md) now |
| O-20 | Three stalls with about 24 in to get off (F15), or two with about 44 in (J15, cheaper by some $5,000 but with its post base over the limit)? Decide after trying it between strings and boxes. | Choosing a structural layout | Open. Not before the reviewer has checked the [parking study](study/parking/comparison.md) **Answered by the owner (2026-12-31):** heavy equipment will go into a later barn; narrower stalls are fine. Superseded by K22X |
| O-19 | May the tilt go from 22.5 to 15 degrees, for about 2.9 % less energy a year and about 8.5 % less from December to February? The parking layout without custom steel stays within its checks only at 15. | Choosing a structural layout | Open. Not before the reviewer has checked the [parking study](study/parking/comparison.md) **Answered by the owner (2026-12-31):** keep the steeper roof if more bracing allows it. It does: K22X, 22.5 degrees |
| O-17 | Can each canopy have two north-south equipment stalls with the middle bay braced and no east-west passage under the roof? If yes, develop S9-1. If no, compare the paired beam and brace option S9-3. | Choosing a structural layout | Owner, 2026-12-29, prefers C, all three bays open with east-west passage if the cost and effort are reasonable. Keep the braced alternatives for comparison. **Round 11 (author's finding, not an owner decision):** C has no load path that passes with parts found so far. New question to the owner: which of the two that can be developed, A (two stalls a canopy, middle bay closed to machines, the most reserve) or B (three stalls, needs a better east-west system)? Neither has an east-west passage under the roof. **Round 12 reviewer recommendation** (2026-12-30) is to defer that choice until W-10 and W-11 are rerun. Owner preference unchanged. **Round 13** (2026-12-30): rerun; the ranking of A over B is withdrawn (A is a mechanism unless the bases resist twist). An open frame that keeps the owner's preference, D, is possible on paper ([study](study/comparison.md) section 9). No choice is asked of the owner until the reviewer has checked it. **Superseded (2026-12-30):** the owner gives up drive-through access in exchange for practical tractor parking, simpler construction and lower cost ([brief](../CLAUDE_PARKING_HANDOFF.md)). Answered by the [parking study](study/parking/comparison.md); see O-19 |
| O-18 | Record the widest and tallest equipment profiles, turning paths and desired working room, plus auger reach and extension. | Selecting spacing and foundation options | Owner, 2026-12-29, identified New Holland “2410T” as the minimum and Cat 420F as optional, with backhoe and skid steer with 36 in auger on hand. Confirm T2410 designation, actual attachments, dimensions and auger reach (S10-1). **Round 11:** clearances are worked for the bare tractor at its minimum width of 71.6 in. At 96 in clear with 14 ft rafters the driving allowance is used up at 73.2 in (south stalls) and 74.3 in (passage). Measure the actual width over the tires and at the roll bar, and the fall of the ground along the canopy. **Parking study (2026-12-30):** use the [field sheet](study/parking/field_sheet.md), which says what each measurement would change **No longer decides the layout (2026-12-31)** |

## 7. Earlier timber designs only

**Nothing in this section needs an answer for the plan.** It is kept for the record, and counts again only if a timber design is taken up. "Open" here means that it was never answered.
These designs do not pass with wind counted on their own framing (round 11, 2026-12-29), or pass thinly. The figures are those of the first draft, 2026-12-28, unless a row says otherwise.

### Post-base play (O-1)

| ID | Question | Status |
|---|---|---|
| O-1 | **How is the post-base play question to be handled?** See below. | **Open.** Author's recommendation: option 1. |

The post-base row (0.89) assumes the knee braces carry wind from the first movement. The brace bolts sit in holes 1/16 in
oversize, so the frame moves a little before the braces bear, and for that movement the steel post bases resist the wind
alone. Estimates of the standard three-term sum with that play:

| Play taken up first in | Holes 1/16 in over (as specified) | Holes 1/32 in over | Reviewer's closer solution, 1/16 in |
|---|---|---|---|
| East-west braces | 1.12 | 1.00 | 1.08 |
| North-south braces | 1.27 | 1.04 | 1.15 |
| Both | 1.30 | 1.03 | 1.19 |

The pinned model releases bending but still restrains twist. It does not establish how the frame behaves after base damage. Detail: [assumptions.md](assumptions.md)
("The post-base check assumes tight knee-brace joints") and [review.md](review.md), S5-1, S6-1, S6-2.

Options:

1. **Leave it to the engineer** as the first question (E-1), with the notice on the documents until they rule.
2. **Ask the PE to evaluate 1/32 in oversize holes for every knee-brace bolt.** Estimates fall to about 1.0. A 25/32 in ship auger
   bit is not a common size, and the bolts are harder to drive.
3. **Have the base detail redesigned.** Most work; reopens rows that pass.

The notice comes off only when `base_play_ruling` in `design/params.toml` holds the owner's or the engineer's dated
ruling. The author does not set it.

### For the owner

| ID | Item | Needed before | Status |
|---|---|---|---|
| O-5 | Measure a hurricane tie (H10A) before cutting the south east-west braces. Its flange is assumed 1-3/4 in wide; stop if it reaches more than 2 in (S5-7). | Build step 9 | Open |
| O-6 | Decide with the engineer whether to raise the frame 6 in to get a full 8 ft under the south beam (the clear height there is about 7 ft 6 in; proposal section 2). | Ordering posts | Open **Parking study (2026-12-30):** a tractor that noses in from the north does not pass under the south beam, so 90 in is enough for it. Lowering it to 82 in was tried and gains almost nothing |
| O-13 | Get written quotes for the three special orders found while sourcing (2026-12-29): the 8x8 posts surfaced four sides to 7-1/2 in and treated UC4B (a rough-sawn 8x8 does not enter the post base); the kiln-dried 4x6 (no dealer lists it as stock) and 2x12 in 14 ft (one dealer lists only 10, 12 and 16 ft: buy 16 ft if so); and the 10 to 18 in bolts made with a 2 in thread. See [sourcing.md](sourcing.md). | Ordering anything | Open |

### For the engineers

| ID | Question | Unfavourable figure, or what changes | Status |
|---|---|---|---|
| E-1 | Must the post bases be checked for play in the knee-brace bolt holes (O-1)? | 1.12 to 1.30 as specified; tight holes or another base detail | Open |
| E-2 | The screwed rafter-to-post joint: do its screws take the 0.7 wet-service factor or 0.4 (a reading of NDS Table 11.3.3)? Also the moment the screw group attracts, the end distance at the sloping post top, and the splitting rule applied to screws. | At 0.4: 0.89, 1.12 and 1.23 for its three rows; the joint needs another detail | Open |
| E-3 | May the post bases be relied on to resist twist about the post axis? The maker publishes no rating and the east-west stiffness depends on it (M-2). | Paired-beam alternative, or another east-west system | Open |
| E-4 | Is the standard three-term sum (axial + shear + moment) the right check for the post base, or one of the stricter readings? | 1.13 (each direction its own term), 1.21 (twist share added) | Open; owner decided 2026-12-27 to design to the standard sum and report the others |
| E-5 | The torsional stiffness assumed for the posts (0.35 of the full value) and torsion in the posts generally (the NDS gives no design value). | Post-base row 0.96 at half the assumed stiffness; east-west sway depends on it | Open |
| E-8 | Pier concrete design, including the maker's reinforced pedestal in a round pier (M-1). | Pier size and cage | Open |
| E-11 | Sharing of load between the foot-block bolts, and the long bolts through brace, block and post (checked as two single-shear joints in series). | See assumptions.md | Open |
| E-12 | The 3 in bolt spacing across the beam grain at the east-west brace tops (S5-16), and the brace lap on the bent rafter. | Brace top detail | Open |
| E-13 | The beam plies and the tight butt joint at each strap. | Beam joint detail | Open |
| E-14 | The roof's height-to-length ratio is just above the range of the wind figure used. | Wind coefficients | Open |
| E-16 | The beam splice strap (MSTA36Z) on pressure-treated beams: the sourcing researcher reports that ESR-2105 puts use with preservative-treated lumber outside its scope (section 5.5) and limits moisture to 19 % (section 3.5.2). Is the ZMAX strap with hot-dip galvanized nails acceptable on Simpson's own recommendation? | Strap or another splice detail | Open (2026-12-29) |
| E-19 | What stiffness should a post base be given that is sold as a pin, and how is the moment it still attracts checked? No base found carries the open frame's moment about both axes in wet service ([study](study/comparison.md) section 7). | Whether option C can exist in timber on surface bases at all | Open (round 11, 2026-12-29). **Round 13:** option D needs no moment from a base; its rows were run with hinged bases and with the posts held in the east-west plane. The question remains for any bought base used in its place |
| E-21 | Option D only: design and seal the steel parts (rocking post base, post-head sleeve, brace brackets and plates, beam hangers) and their anchors, or say what to use instead. Is a hinge that rocks on a 3 in bar acceptable, and may the timber frame be taken as braced by knee braces alone in both directions ([study](study/comparison.md) section 9)? | Whether D can be developed. The author has first calculations only | Open (round 13, 2026-12-30). Round 14 reproduced the revised plate arithmetic. Joint behavior and fabrication remain open (W-13) |
| E-22 | Parking study: is a beam held by bolts in level slots, with screwed cleats bearing on the sides of a green post, acceptable? Uplift then bears on a slot (outside the NDS hole rules), and as the post dries a gap of about 0.15 in opens. Is re-shimming enough? | With that play the post base is estimated at 1.08 to 1.10, tight 0.98 (review F15-8) | Open before building **K22X:** estimated at about 1.00 at 115 mph, slightly over with slip of the screws. Simpson lowers the base stiffness by a quarter for 3 % shrinkage (C-C-2021 p. 81, note 10), which helps; not counted |
| E-20 | The two rafters of a bent pair are checked as sharing the load equally. The continuous rails hand the inner rafter of the end pairs up to 1.8 times an equal share of the roof load. What sharing is to be assumed (F11-12)? | Bent rafter, brace-to-rafter and post-top rows; not evaluated. Applies to the filed design too | Open (round 11, 2026-12-29) |

### For manufacturers

| ID | Who | Question | Needed before | Status |
|---|---|---|---|---|
| M-1 | Simpson Strong-Tie | MPB88Z on a 30 in round pier with the Fig. 11A cage: acceptable? Drainage of the base sleeve. | Ordering bases | Open |
| M-2 | Simpson Strong-Tie | Any torsion capacity for the MPB88Z (E-3). | Ordering bases | Open |
| M-3 | Simpson Strong-Tie | Their written rule for combined uplift, shear and moment on an MPBZ (E-4, S5-4). Save the answer under `references/`. | Ordering bases | Open **Found (2026-12-31):** catalog C-C-2021 p. 81, footnote 9: the shares of uplift or download, moment and lateral load add up to at most 1.0. Confirm that the current edition still says so |
| M-4 | Simpson Strong-Tie | G185 coating (bases, ties, straps) and the SDS screw coating against UC4A and UC4B lumber outdoors; the flange width of the H10A (O-5). | Ordering hardware | Open |
| M-8 | Simpson Strong-Tie | Their general guidance recommends stainless steel for connectors and fasteners against UC4B-treated wood, the MPB88Z is not made in stainless, and neither is the 4-1/2 in SDS screw at the post tops (the base's own 3 in screw is: SDS25300SS, ESR-2236 Table 1). The SDS coating is recognized only up to ACQ at 0.40 pcf (ESR-2236 section 4.2). May the stainless 3 in screw be used in the base, and what do they recommend for a ZMAX MPB88Z on a UC4B 8x8 post outdoors (adds to M-4)? | Ordering bases | Open (2026-12-29) |
| M-11 | Simpson Strong-Tie, Perma-Column | Is there a base for an 8x8 surfaced to 7-1/2 in with published moment about both axes, wet service and stiffness? For the one-axis bases (PFMB, SWP88): the rating about the other axis, the wet-service factor, and whether the 7-1/2 in post fits the pocket. | Only if an open frame is pursued | Open (round 11, 2026-12-29) |

### Work on the package

| ID | Item | Status |
|---|---|---|
| W-1 | The build-guide corrections made after its first review (round 6, G-1 to G-30) have not been reviewed again. | Open |
| W-2 | Build-guide pictures still to draw or improve: ply-screw layout (G-6), temporary brace layout (G-14), hurricane tie (G-22), clamp and splice detail (G-23); smaller label points G-27, G-28, G-30. | Open |
| W-3 | No Simpson document for the three-term post-base sum is in `references/`; the documents call it this design's reading until M-3 is answered. | Open |
| W-5 | Sourcing guide: products whose page could not be read (most big-box sites refuse automated reading) are marked "not verified" in [sourcing.md](sourcing.md). Confirm each with the seller when ordering. | Open |
| W-8 | Before family review, develop the selected framing concept through actual connections, joint slip, brace stability, roof load transfer, pier and anchor design, equipment clearance, and temporary bracing for the available machines. Recheck all load cases, fit, procurement and erection sequence independently. | Open. Round 11 compared the options on one loading ([study](study/comparison.md)): none is ready, so no option was detailed. Best tested directions: A and B, a diagonal in every bent, on the posts' centreline and anchored to the pier. Still to design: that anchor and the diagonals' end joints, the post-top joint, the piers for the higher shear; for B also a better east-west system **Parking study (2026-12-30):** F15 is the direction proposed for review ([study](study/parking/comparison.md)) |
| W-9 | In the 96 in clearance trial the middle bay fails the south driving allowance for the box profile. The two south east-west braces leave 77.7 in at roll-bar height for a 71.6 in tractor. Change the south east-west bracing together with W-8. | Open for B and C. **Round 13:** option D has short braces in the posts' plane and every south entry passes with the allowances |
| W-10 | Re-run the frame comparison after removing absent knee braces and their restraint and drag. Correct diagonal loads, member checks, effective lengths, moment extrema, pier torque and stock take-off. Test both post stiffnesses, base twist and top grip assumptions against independent reactions. | Rerun, round 13 (2026-12-30): F12-1 to F12-4 corrected, F12-5 partly (the hardware where two diagonals share a post is not designed). Two reviewers checked the rerun; their findings are in [round 13](review.md). On hinged bases free to twist A is a mechanism; B is at 1.54 when only the twist is free. Round 14 confirmed negligible lateral stiffness for A with hinged bases free to twist. Shared joint and remaining checks still open. |
| W-11 | Generate green vehicle positions and plan envelopes from the allowed centreline intervals. Export both intervals and correct proposal and study descriptions of floor space, headroom, beam height, erection stability and load basis. | Done, round 13 (2026-12-30). **Waiting for the reviewer.** |
| W-12 | Option D only: get quotes for the fabricated steel and ask a yard for treated No.1 8x8 surfaced to 7-1/2 in and treated 10x10. The study's prices for these are guesses: about $73,500 for both canopies with 8x8 posts, $30,000 more than the filed design. Work out the erection stages, temporary braces and when they come off. | Open (round 13, 2026-12-30). Not before the reviewer has checked D Superseded unless D is taken up again |
| W-13 | If D continues, reconcile actual steel weights and locations in both dead-load cases, beam and brace offsets in the buckling and 3D models, tube lengths, saddle restraint, socket clearance and shared bolt counts. Repeat strength, stability, reaction and sensitivity checks before relying on the results. | Open (round 14, 2026-12-30). See F14-2 through F14-4 and E-21. |
| W-14 | Parking study: have the last joint corrections (F15-8 to F15-13) checked by a second person. Then check the turning at the diagonals' screw groups, plies and straps of the beam, cage and anchors in the 20 in top, bracing during erection, and guards for the diagonals. | Open (2026-12-30) |
| W-15 | K22X: places of the packing's own screws and of the screws where the diagonals cross; the turning of the outer planks' ends (packing puts them 3 in off the post); erection order; second look at the corrections of round 16. | Open (2026-12-31) |

### Order of decisions recommended in round 8 (2026-12-29)

**Keep the two identical frames and the present tilt as the starting point. Hold orders and site work.**
The following choices are recommendations for discussion. Every decision below remains with the person named.
See [round 8](review.md) for the calculations.

1. **Confirm the use and site first (O-3, O-6, O-11, O-12, A-1, A-2).** Mark pier circles, brace corners and bollards
   above ground and measure the largest machine with attachments, mirrors and rollover protection in working position.
   Check the turning path as well as the parked position. Between rows there is only 72½ in at tire level at each bent.
   Prefer the lower frame if it fits. If only headroom fails, price access from the high side against raising the frame
   and repeating the wind checks. If the tires conflict, change the route or have the layout redesigned.
   Ask zoning about an agricultural-use certificate under [ORC 3781.061](https://codes.ohio.gov/ohio-revised-code/section-3781.061)
   describing both storage and grid-tied generation. Obtain written building and electrical determinations.
   Complete locates including private services before even a test hole.
2. **Develop a self-build option first (O-1, O-2, O-17, E-1 to E-18).** Compare the open layout with the braced stalls in [rounds 9 and 10](review.md). Establish
   the wind envelope, then check joint play, twist, screw loads and pier reactions together. Request a written basis
   for each assumed resistance. If the present connections work only with tight tolerances, compare a controlled drilling
   and inspection plan with a bracing detail that reduces dependence on base twist. If the assumed soil resistance
   cannot be justified, compare site testing with redesigned piers that take less or no credit for it.
   Neither a smaller drill bit nor an owner decision supplies missing capacity.
3. **Get product answers alongside quotes (O-4, O-5, O-13, M-1 to M-4, M-6, M-8, M-10).** Send the exact
   treatment, moisture, hardware, cage and connection drawings. Seek a compatible assembly in writing. If the
   specified dry stock or coatings cannot be supplied, price a reviewed change before accepting substitutions.
4. **Settle shutdown and routing together (O-7 to O-10, O-14 to O-16, M-5, M-7, M-9, A-3, A-4).** First seek
   confirmation of a listed module-level system for both inverters, including cold starts, signal reach, stop
   contacts and testing. If separate transmitter groups require Tigo's 8 in separation, allow a wider excavation
   or separate routes. Alternatively have the electrician present a listed string-level design to the inspector.
   Resolve the electrodes before concrete and obtain utility approval before modifying the installation.
5. **Buy to a cut list (O-7, W-4).** At the assumed route, use the two owned reels per colour for the two long runs.
   Compare two new measured cuts per colour for the two shorter runs with two more full reel sets. Allow pull tails,
   waste and terminations on each run. Check returns and leads against the remnants. Avoid adding buried joints to
   save a reel. Update the quote after measuring both routes.
