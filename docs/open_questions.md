# Open questions

Written by hand, like [review.md](review.md); `python -m canopy.report` does not touch this file.

This is the one list of what is not yet settled, sorted by who has to answer. Nothing here is answered by the design
package itself: each line needs a person outside it (the owner, an engineer, a manufacturer, an authority).

**How to use it.** When a question is answered, write the answer, who gave it and the date in the Status column, and keep
the line. If the answer changes the design, change [design/params.toml](../design/params.toml) or the code, regenerate,
and have the change reviewed ([AGENTS.md](../AGENTS.md)). Figures quoted here are those of the first draft, 2026-12-28; the
current ones are always in [calcs/checks.csv](calcs/checks.csv) and [assumptions.md](assumptions.md).

**State of the first draft (2026-12-28).** Every check row passes (107 structural, 13 electrical). The documents carry an
"open before building" notice because of question O-1. This is not a stamped design.

## 1. Decision waiting for the owner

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

Every other row passes with the bases taken as pins, so the frame does not need the bases' bending strength to stand.
The risk is a post base bent past its rating in a design wind, not collapse. Detail: [assumptions.md](assumptions.md)
("The post-base check assumes tight knee-brace joints") and [review.md](review.md), S5-1, S6-1, S6-2.

Options:

1. **Leave it to the engineer** as the first question (E-1), with the notice on the documents until they rule.
2. **Specify 1/32 in oversize holes for every knee-brace bolt now.** Estimates fall to about 1.0. A 25/32 in ship auger
   bit is not a common size, and the bolts are harder to drive.
3. **Have the base detail redesigned.** Most work; reopens rows that pass.

The notice comes off only when `base_play_ruling` in `design/params.toml` holds the owner's or the engineer's dated
ruling. The author does not set it.

## 2. Other items for the owner

| ID | Item | Needed before | Status |
|---|---|---|---|
| O-2 | Find an Ohio professional engineer to review and stamp; give them this repository. | Ordering lumber | Open |
| O-3 | Dig a test hole at the site: soil type, groundwater, fill or organics. Every foundation number assumes ordinary clay (IBC presumptive class 5). | Engineer's review | Open |
| O-4 | Get a written quote and lead time for kiln-dried-after-treatment (KDAT) 2x12, 4x6, 2x10 and 2x8. The bolt capacities depend on it; if it cannot be had, the bolted joints must be re-checked with the lower factor. | Ordering anything | Open |
| O-5 | Measure a hurricane tie (H10A) before cutting the south east-west braces. Its flange is assumed 1-3/4 in wide; stop if it reaches more than 2 in (S5-7). | Build step 9 | Open |
| O-6 | Decide with the engineer whether to raise the frame 6 in to get a full 8 ft under the south beam (the clear height there is about 7 ft 6 in; proposal section 2). | Ordering posts | Open |
| O-7 | Measure the trench route from the canopies to the inverters; then confirm the wire quantity. | Ordering wire | Open |
| O-8 | Read the jacket of the 8 AWG wire already bought (type, rating) and measure its diameter; the conduit fill uses an assumed diameter. | Ordering conduit | Open |
| O-9 | Check that the crimp tool matches the MC4 connectors bought. | Wiring | Open |
| O-10 | Choose the rapid-shutdown method with the electrician and the inspector (A-3, M-5). | Ordering shutdown parts | Open |
| O-11 | Confirm which utility serves the farm. | Interconnection application | Open |
| O-12 | Call 811 for locates. | Drilling or trenching | Open |
| O-13 | Get written quotes for the three special orders found while sourcing (2026-12-29): the 8x8 posts surfaced four sides to 7-1/2 in and treated UC4B (a rough-sawn 8x8 does not enter the post base); the kiln-dried 4x6 (no dealer lists it as stock) and 2x12 in 14 ft (one dealer lists only 10, 12 and 16 ft: buy 16 ft if so); and the 10 to 18 in bolts made with a 2 in thread. See [sourcing.md](sourcing.md). | Ordering anything | Open |
| O-14 | On the two isolators already owned: count the M25 push-outs top and bottom (the gland layout under each isolator assumes four two-wire entries), and check the terminal marking for 8 AWG stranded wire (M-7). | Ordering glands and pull boxes | Open |
| O-15 | Check the owned MC4 tool kit for Staubli's crimping pliers with the 8 AWG insert (PV-CZM-22100); the bill of materials carries an allowance in case it is not there. Replaces part of O-9. | Wiring | Open |

## 3. For the engineer of record

In the order the author would ask them. "Unfavourable figure" is the ratio if the answer goes against the design.

| ID | Question | Unfavourable figure, or what changes | Status |
|---|---|---|---|
| E-1 | Must the post bases be checked for play in the knee-brace bolt holes (O-1)? | 1.12 to 1.30 as specified; tight holes or another base detail | Open |
| E-2 | The screwed rafter-to-post joint: do its screws take the 0.7 wet-service factor or 0.4 (a reading of NDS Table 11.3.3)? Also the moment the screw group attracts, the end distance at the sloping post top, and the splitting rule applied to screws. | At 0.4: 0.89, 1.12 and 1.23 for its three rows; the joint needs another detail | Open |
| E-3 | May the post bases be relied on to resist twist about the post axis? The maker publishes no rating and the east-west stiffness depends on it (M-2). | Paired-beam alternative, or another east-west system | Open |
| E-4 | Is the standard three-term sum (axial + shear + moment) the right check for the post base, or one of the stricter readings? | 1.13 (each direction its own term), 1.21 (twist share added) | Open; owner decided 2026-12-27 to design to the standard sum and report the others |
| E-5 | The torsional stiffness assumed for the posts (0.35 of the full value) and torsion in the posts generally (the NDS gives no design value). | Post-base row 0.96 at half the assumed stiffness; east-west sway depends on it | Open |
| E-6 | Do the screwed beam plies act as one piece for lateral stability, and does the repetitive-member factor apply? | 0.80 as designed; 0.93, 0.92 or 1.04 without one, the other or both (S5-5) | Open |
| E-7 | Soil values, the 2x embedment increase for isolated posts, and pier uplift, which needs skin friction. | Embedment 5.75 ft instead of 4.99 ft without the increase | Open; needs O-3 |
| E-8 | Pier concrete design, including the maker's reinforced pedestal in a round pier (M-1). | Pier size and cage | Open |
| E-9 | The 0.3 shelter factor for east-west wind on the rafters behind the edge (ASCE 7 gives no value). | East-west brace, base and sway rows rise | Open |
| E-10 | The height/60 sway limit with bolt-hole slip (no code limit for an open shelter). | East-west sway row is at 0.85 | Open |
| E-11 | Sharing of load between the foot-block bolts, and the long bolts through brace, block and post (checked as two single-shear joints in series). | See assumptions.md | Open |
| E-12 | The 3 in bolt spacing across the beam grain at the east-west brace tops (S5-16), and the brace lap on the bent rafter. | Brace top detail | Open |
| E-13 | The beam plies and the tight butt joint at each strap. | Beam joint detail | Open |
| E-14 | The roof's height-to-length ratio is just above the range of the wind figure used. | Wind coefficients | Open |
| E-15 | Concrete durability: the piers are designed for 3,000 psi; is that enough for the freeze-thaw exposure class of pier tops outdoors (ACI 318 Table 19.3.2.1), or should a stronger exterior mix be specified? The sourcing guide tells the buyer to accept the plant's 4,000 to 4,500 psi exterior mix. | Mix specification; no check gets worse | Open (found while sourcing, 2026-12-29) |
| E-16 | The beam splice strap (MSTA36Z) on pressure-treated beams: the sourcing researcher reports that ESR-2105 puts use with preservative-treated lumber outside its scope (section 5.5) and limits moisture to 19 % (section 3.5.2). Is the ZMAX strap with hot-dip galvanized nails acceptable on Simpson's own recommendation? | Strap or another splice detail | Open (2026-12-29) |
| E-17 | The L-foot rating comes from IronRidge's letter for an L-foot on a flashing over roof decking. Here it sits on a rubber pad on the top edge of a treated rafter. Is the rating usable, and does IronRidge agree (M-6)? | L-foot row is at 0.85 | Open (2026-12-29) |

## 4. For manufacturers

| ID | Who | Question | Needed before | Status |
|---|---|---|---|---|
| M-1 | Simpson Strong-Tie | MPB88Z on a 30 in round pier with the Fig. 11A cage: acceptable? Drainage of the base sleeve. | Ordering bases | Open |
| M-2 | Simpson Strong-Tie | Any torsion capacity for the MPB88Z (E-3). | Ordering bases | Open |
| M-3 | Simpson Strong-Tie | Their written rule for combined uplift, shear and moment on an MPBZ (E-4, S5-4). Save the answer under `references/`. | Ordering bases | Open |
| M-4 | Simpson Strong-Tie | G185 coating (bases, ties, straps) and the SDS screw coating against UC4A and UC4B lumber outdoors; the flange width of the H10A (O-5). | Ordering hardware | Open |
| M-5 | EG4 | Start-up and curtailment at 464 V open-circuit; approved rapid-shutdown receivers and signal range; one stop contact for two inverters; arc-fault detection on 300 ft runs. | Ordering shutdown parts | Open |
| M-6 | IronRidge | XR100 rails, L-feet and clamps on a timber canopy: acceptance and bonding listing. | Ordering racking | Open |
| M-7 | IMO | SI32 isolator: the number of M25 entries on the 4-pole enclosure, and whether its terminals accept 8 AWG 19-strand PV wire directly or need ferrules (their table lists 12 to 6 AWG for flexible conductors only). | Ordering glands | Open (2026-12-29) |
| M-8 | Simpson Strong-Tie | Their general guidance recommends stainless steel for connectors and fasteners against UC4B-treated wood, the MPB88Z is not made in stainless, and neither is the 4-1/2 in SDS screw at the post tops (the base's own 3 in screw is: SDS25300SS, ESR-2236 Table 1). The SDS coating is recognized only up to ACQ at 0.40 pcf (ESR-2236 section 4.2). May the stainless 3 in screw be used in the base, and what do they recommend for a ZMAX MPB88Z on a UC4B 8x8 post outdoors (adds to M-4)? | Ordering bases | Open (2026-12-29) |
| M-9 | EG4 | Does the FlexBOSS18 have surge protection on its PV inputs, and of what rating (the manual lists "surge protection" without one)? Is a second stop contact needed for two inverters, or is the stop button wired to the master only as their rapid-shutdown wiring guide shows (adds to M-5)? | Ordering surge protectors and shutdown parts | Open (2026-12-29) |

## 5. For authorities and the utility

| ID | Who | Question | Needed before | Status |
|---|---|---|---|---|
| A-1 | County building department | Does the agricultural exemption (ORC 3781.06) cover a canopy built to carry a grid-tied array? Ask in writing. | Any site work | Open |
| A-2 | Township zoning inspector | Setbacks and any township rules on solar. | Any site work | Open |
| A-3 | Electrical inspector | Rapid-shutdown method, in writing; whether the pier cages must be used as grounding electrodes; whether a DC disconnect is wanted at the building. | Trenching | Open |
| A-4 | Utility | Level 1 or Level 2 application for 26 kW of inverters; AC disconnect; approval to modify the existing installation. | Energising | Open |

## 6. Open work on the package itself

| ID | Item | Status |
|---|---|---|
| W-1 | The build-guide corrections made after its first review (round 6, G-1 to G-30) have not been reviewed again. | Open |
| W-2 | Build-guide pictures still to draw or improve: ply-screw layout (G-6), temporary brace layout (G-14), hurricane tie (G-22), clamp and splice detail (G-23); smaller label points G-27, G-28, G-30. | Open |
| W-3 | No Simpson document for the three-term post-base sum is in `references/`; the documents call it this design's reading until M-3 is answered. | Open |
| W-4 | Prices are estimates, not quotes. Several were corrected on 2026-12-29 from sellers' pages (the estimate rose from about $37,800 to about $43,000); kiln-dried lumber, surfaced posts and made-to-order bolts still need quotes (O-13). | Open |
| W-5 | Sourcing guide: products whose page could not be read (most big-box sites refuse automated reading) are marked "not verified" in [sourcing.md](sourcing.md). Confirm each with the seller when ordering. | Open |
