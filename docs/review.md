# Independent reviews: findings and what was done

This file is written by hand and is not regenerated. It records every finding of the independent reviews and its present
state. Keep it current: when a finding is resolved, or a new review is run, change it here.

## How the reviews were run

- Each reviewer was a separate AI agent, given the inputs (parameters, manufacturer documents) and the outputs (calculations,
  drawings, tables, build steps), not the author's reasoning. Each was asked to recompute, not to read and agree.
- **None of the reviewers is a licensed engineer or electrician.** These reviews find errors; they do not replace the
  Ohio-licensed engineer's review, the electrician, or the inspector. Code values the reviewers quoted from memory are marked
  as such in the calculation documents.
- Round 1 (2026-12-27) reviewed the first complete design. Its structural and build reviews found that design unsound and
  unbuildable in several places, and the frame was redesigned.
- Round 2 (same day) re-checked the redesign. The structural reviewer found that it still did not pass: four joints failed
  checks that had not been run. Those joints were redesigned again.
- Round 3 (same day) re-checked only what round 2 changed, with one structural and one build reviewer. Neither found a
  failing check or a missing load path; the structural reviewer found three major points, one of them in a change the author
  had made without review (a seventh screw at the post tops), which was withdrawn.
- Round 4 (same day) was a narrow check of what round 3 changed: one structural reviewer. It found that the governing post-base check
  had been read too favourably in three ways. One of the three (the base's full stiffness) is a plain correction and is made.
  The other two are stricter ways of combining loads that no published rule requires; the owner decided they are reported
  for the engineer and not used as limits. On the maker's standard check the base was at 0.97.
- After round 4 the owner chose a panel tilt of 22.5 degrees in place of 25, to give the standard checks more margin, and the
  east-west knee braces were made longer. See [the change after round 4](#change-after-round-4-tilt-225-degrees-and-longer-east-west-braces).
  **Ratios quoted in rounds 1 to 4 below are those of the design as it stood at that review (25 degree tilt).** The present
  figures are in [calcs/checks.csv](calcs/checks.csv) and [assumptions.md](assumptions.md).
- Round 5 (2026-12-27 to 28) checked the 22.5 degree design: one structural reviewer with two helpers for geometry and
  documents. No blocker. One major point: the post-base row assumes brace joints with no play, and with the play the sway
  rows allow, the reviewer's estimate of the same sum is about 1.0 to 1.1. Thirteen minor points and five notes, mostly
  assumptions printed without their unfavourable figure, and fit details. See [Round 5](#round-5-check-of-the-225-degree-design).
- Round 6 (2026-12-28) had two reviewers. One made a narrow structural check of what was changed after round 5: no blocker,
  one major (the play estimate had left out the north-south braces, where it is worse). The other made the first review of
  the illustrated build guide, looking at every picture: the numbers were right, but one blocker and nine major points in the
  pictures and instructions (figures cut off at the picture edge, a wrong instruction for the north foot block, measurements
  missing from the brace steps). See [Round 6](#round-6-narrow-structural-check-and-first-review-of-the-build-guide).
- Where a later round replaced an earlier fix, the earlier row says so and points to the later one.

Status words used below:

| Status | Meaning |
|---|---|
| Closed | Fixed in the parameters, code, drawings or documents, and covered by a check row or a test where one applies |
| Open: engineer | Needs the engineer of record's judgment; the design states its assumption |
| Open: owner | A decision or a measurement only the family can make |
| Open: inspector / utility / maker | Needs an answer from the named party before the related work starts |

## Summary

| Review | Findings | Result |
|---|---|---|
| Round 1, structural | 2 critical, 5 major, 6 minor, 1 note | First design failed. Frame redesigned; all 14 addressed, 4 leave questions for the engineer |
| Round 1, electrical (DC side) | 1 critical, 3 major, 7 minor, 3 notes | String design confirmed. Rapid shutdown is an open decision; conduit, wiring and take-off redesigned |
| Round 1, build and documents | 4 critical, 15 major, 4 minor (in 20 numbered findings) | First package could not be built as drawn. Joints, drawings, steps and bill of materials rewritten |
| Round 2, structural | 4 major, 4 minor, 1 note | Redesign failed at four joints. Post-top joint, beam butt joints, thrust path and east-west brace foot redesigned; a splitting check added at every joint |
| Round 2, build and documents | 4 major, 9 minor | Buildable once four items were closed: three by rewriting steps, one (beam-end bolts) by the strap from the structural review |
| Round 3, structural re-check of the round-2 changes | 3 major, 8 minor, notes | No failing check and no missing load path. Screw pattern at the post tops changed back to six; screws added to tie the beam plies at each strap; nine check rows added or corrected; four questions left for the engineer |
| Round 3, build and documents | 2 major, 17 minor, 11 notes (grouped below as B3-1 to B3-14) | "No blocker; the frame can be built as drawn." Step order, tolerances and stale text corrected |
| Round 4, narrow structural check of the round-3 changes | 1 blocker, 3 major, 6 minor, 4 notes | The post-base check, reported at 0.96, was corrected: 0.97 on the maker's standard three-term check, 1.31 on the reviewer's strictest reading, which the owner decided to report and not to use as a limit. The changed timber details check out. See [Round 4](#round-4-narrow-check-of-the-round-3-changes) |
| Round 5, structural check of the 22.5 degree design | 1 major, 13 minor, 5 notes | Wind, snow, geometry, the worse-of-two envelope and fourteen rows reproduced. **The post-base row (0.89) holds only with tight brace joints: about 1.12 with 1/16 in play, 1.00 with 1/32 in (estimates). Open: engineer.** Other findings corrected or listed. See [Round 5](#round-5-check-of-the-225-degree-design) |
| Round 6, narrow structural check of the round-5 changes | 1 major, 6 minor, 5 notes | The changes are coded as described and the 38 in brace fits. **The play estimate must include the north-south braces: 1.27, and 1.30 for both directions, with holes as specified (the reviewer's closer solution: 1.15 and 1.19). Open: engineer and owner; the documents carry a notice.** |
| Round 6, build guide | 1 blocker, 9 major, 17 minor, 3 notes | Every count and dimension agreed with the reference documents. Cut-off labels, a wrong instruction and missing measurements corrected; a layout check now fails the build if lettering runs off a picture. Four picture improvements left open |

What the first round changed, in one list: the posts are no longer notched (the beam sits on a bolted seat block on the outer
post face); threaded rod became full-shank bolts; the bent rafters got a third bolt and a joint check for the real force; the
north-south braces went from 4x4 to 4x6; there is one east-west brace per post instead of two that collided; the rafter ties
carry uplift only and nailed blocking carries the thrust; the east-west wind load went up by about five times; the lumber other
than the posts is specified kiln-dried after treatment; the posts are stood with a telehandler and the roof work is done from a
scissor lift; the cost estimate and the time estimate both went up.

What the second round changed: the bent rafters are fastened to the posts with structural screws in place of the centreline
bolts (which would have split the post); a steel strap crosses each beam butt joint; roof thrust goes through toe-nails and the
birdsmouth heel, not the blocking; each east-west brace foot block has its own bolts; the calculation has a splitting row for
every joint that loads a member across the grain, and rows for twist in the beam and at the post base; sway is reported with
bolt-hole slip; the pier step, the lumber plan and the way marks are set on the posts were rewritten.
| Round 7, sourcing guide and the changes made with it | 3 major, 13 minor, 4 notes | No blocker. All 20 addressed: a lag-screw relaxation reversed, corrosion limits written into the screw and post entries, the bill and the guide brought into agreement. The corrections were checked by the author, not reviewed again |

What the third round changed: six screws in two lines at each post top, every pair 3 in apart, in place of a seven-screw
pattern that broke the maker's spacing rule in the rafter; eight rated screws through the beam plies at each beam end of a butt
joint; new rows for the moment the screw group attracts, for component wind on that joint, for the foot block, and for twist
added to the post-base interaction; brace forces from the posts' full torsional stiffness and sway from a reduced one; bolt
lengths with a tolerance on the thread. The claim that the post-top joint passes with either wet-service factor was withdrawn:
it passes with 0.7 and would not with 0.4 (1.10 then; the present figures are in [assumptions.md](assumptions.md)), and that
is now an open question for the engineer.

## Round 1: structural

Reviewer's verdict on the first design: "does not pass as drawn". Check rows named below are in
[calcs/checks.csv](calcs/checks.csv); ratios quoted are from the regeneration of 2026-12-27 and will move if parameters change.

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| S1 | Critical | The 4.5 in beam housing left a 3 in tongue of post, never checked: 2.4 to 2.8 times overstressed in bending at south posts, 1.17 at north posts, and 3.4 times in notched shear | Notch deleted. Posts are full section for their whole height; the three-ply beam bolts to the outer post face and bears on a three-ply 2x8 seat block. Post rows now use the concurrent axial force and moments at every node and the real net section at each bolt row (south post 0.90, north post 0.86). The beam's offset from the post adds bending and torsion, which have their own rows | Closed. Torsion design value: Open: engineer |
| S2 | Critical | Bolt capacities used the full 3/4 in diameter but the drawings and bill of materials called for threaded rod; with the root diameter four connections exceeded 1.0 | All through-fasteners are 3/4 in full-shank hex bolts bought by length ([bom/hardware.csv](../bom/hardware.csv), [calcs/bolts.csv](calcs/bolts.csv)). A test requires the plain shank to pass the last shear plane of every bolt and fails if threaded rod appears in the bill of materials | Closed |
| S3 (superseded by S2-1) | Major | Bent-rafter-to-post joint checked for horizontal shear only; the real force is a 3.4 to 4.0 kip resultant at an angle, with reduced end distance in uplift. Uplift was assigned to the beam bolts, which see little of it | Three bolts in a vertical row. Demand is the vector resultant taken from the frame model for every combination, with Hankinson's formula in both members and the geometry factor for the actual end distance (row "Bent rafter pair to post", 0.61). Beam-to-post rows use the model's beam-end forces | Closed |
| S4 | Major | Dapped end of the 4x4 brace: net section checked in pure tension; with the eccentricity of the leaf it was 1.05 | Braces are 4x6 with a 2 in leaf. Row "dapped end: axial force + bending from its eccentricity, net section" (0.54 south, 0.38 north). Cutting patterns on drawing S-8 | Closed. The single-shear lap between leaf and rafter and splitting at the dap's inside corner are not quantified: Open: engineer |
| S5 | Major | Wet-service factor 0.7 used for bolts, but lumber bolted wet with bolts spread across the grain gets 0.4; the three beam-end bolts spanned 6 in across the grain | 2x and 4x lumber is specified kiln-dried after treatment and metered before drilling (hold point in the assembly steps). Every bolt group in the green 8x8 posts is one vertical row. Beam ends have two bolts 4.5 in apart and bear on the seat block. The condition is stated in [assumptions.md](assumptions.md) | Closed, on condition that dry lumber is actually used |
| S6 (thrust path superseded by S2-3) | Major | Hurricane ties: uplift and lateral utilisation must be added (ESR-2613) and summed to 1.09 to 1.40; two ties on one 1.5 in rafter must go on opposite beam faces | Ties (H10AZ) carry uplift only, one on each beam face, checked with the edge-zone coefficient for the tie's own area (0.61). Thrust goes through 2x10 blocking that stands on the beam between rafters, nailed to rafters and beam (0.62 and 0.75) | Closed |
| S7 | Major | East-west wind taken as the 16 psf minimum: 3.3 to 4.7 times too low. Roof pressures for wind along the canopy not applied | East-west force from force coefficients on posts, braces, roof edge and rafters (ASCE 7-16 29.4), with the roof pressures of Fig. 27.3-7 by zone, in new load combinations. The north-line east-west braces were lengthened to control sway (0.76 of height/100) | Closed in the calculation. The 0.3 shelter factor on rafters behind the first is an assumption: Open: engineer |
| S8 | Minor | Knee-brace bolts 2.8 in from the post face (3.0 in needed); no group action factor | Brace bolts are a vertical row on the post centreline. Group action factor implemented (NDS Eq. 11.3-1) and tested against the published table | Closed |
| S9 | Minor | Snow exposure factor 0.9 assumes a fully exposed roof; the tree line makes it 1.0 | Ce = 1.0 (flat-roof snow 16.8 psf) | Closed |
| S10 | Minor | Embedment passes only with the code's 2x increase for isolated poles; uplift needs skin friction through the frost zone; frost jacking; pier concrete not designed; ESR-3050 asks for corrosion protection of the base | Skin friction counted below the frost line only; pier formed with a smooth tube down to the frost line. The documents state the required depth without the 2x increase (5.6 ft against 5 ft built) | Open: engineer (2x increase, pier concrete design). Open: maker (Simpson, on G185 with UC4B posts) |
| S11 | Minor | Self-weight in uplift combinations used 45 pcf; hardware weight 5 lb per canopy; 300 lb concentrated roof load never used; rails assumed simply supported; h/L slightly above 1.0 | Uplift combinations use 35 pcf; 2 lb of hardware per panel; a row for the 300 lb load on one rafter (0.38); L-foot reactions raised 15 % for rail continuity | Closed, except h/L = 1.02 against the figure's stated range of 0.25 to 1.0: Open: engineer |
| S12 (superseded by S2-6) | Minor | East-west braces modelled longer than built; sway excludes bolt-hole slip and pier rotation | Braces modelled as built, per line. Sway rows carry the note "bolt slip and pier rotation not included" | Open: engineer (slip could add 0.25 to 0.5 in) |
| S13 | Minor | Net factor scaled area and section modulus equally; notched shear rule missing; birdsmouth just over d/6; long-span branch of the beam stability length missing; lag thread length includes the tip | Net section moduli are passed explicitly; notched shear implemented with a row (0.56); birdsmouth reduced to a 3.5 in seat (0.79 of d/6); the 1.84 lu branch added. The lag tip has no effect: the IronRidge letter value (629 lb after the wet factor) governs over NDS withdrawal (1,031 lb) | Closed |
| S14 | Note | Water traps at the notch seat and beam top; bare aluminium on treated lumber; shrinkage of green posts; box-heart 4x4 braces | No notch; butyl tape on beam, block and post tops; EPDM or butyl pad under every L-foot; bolts re-tightened after the first season, then staked; 4x6 braces | Closed |

## Round 1: electrical (DC side)

Reviewer's verdict: string sizing, conductor ampacity and isolator rating hold; "not ready to trench" until rapid shutdown is
settled. Details are in [calcs/electrical.md](calcs/electrical.md).

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| E1 | Critical | Rapid shutdown (NEC 690.12) not designed. The arrays are exempt, the circuits on and in the main building are not, and as bought nothing de-energises them. The one-contact emergency-stop button cannot serve two inverters | Documented as the first decision before trenching, with three ways to comply. The bill of materials carries an allowance for module-level receivers on all 40 panels and a second contact block | **Open: owner and inspector**, with EG4 to say which receivers it approves |
| E2 | Major | Conduit fill checked for Schedule 40 only; the Schedule 80 risers were at 0.97 to 1.03 | Two 1-1/2 in conduits, one per inverter. Fill checked against Schedule 80 with a 6 AWG ground (0.54) | Closed. Wire diameter is assumed: Open: owner (measure it) |
| E3 | Major | No design for the wiring between panels, isolators and the lane: unguarded conductors within reach, lane crossing, isolator entries too small for conduit, wire take-off short, too few clips | Leads come down the post in conduit to a pull box under each isolator, with two-hole glands; lane crossing at 24 in cover; take-off redone (one more 500 ft pair of wire needed); clips added | Closed in the documents. Bench mock-up of the isolator entries is a build step |
| E4 | Major | Two 13 kW inverters are 26 kW, above the utility's 25 kW Level 1 limit; a utility-accessible AC disconnect and other items are required | Documented, with the list of what the application needs | Open: owner and utility |
| E5 | Minor | Open-circuit voltage is above the 440 V top of the MPPT range below about 0 C | Stated, with nine panels per string as the fallback | Open: maker (EG4) |
| E6 | Minor | Voltage drop computed without rear-side current | Uses 10 % rear gain: 2.2 % on the longest string | Closed |
| E7 | Minor | 75 C terminals assumed without evidence | 60 C column used (0.68) | Closed |
| E8 | Minor | 10 % bifacial allowance is not a bound | 25 % used in every current check | Closed |
| E9 | Minor | 10 AWG ground is the code minimum but thin for 300 ft; bare copper needs protection; pier cages may be electrodes that must be used | 6 AWG ground in each conduit; sleeved where it runs down a post; a copper tail tied to one cage per canopy before the pour | Closed. Whether the cages must be used as electrodes: Open: inspector |
| E10 | Minor | Surge protection left unspecified | 600 V DC Type 2 devices per string at the canopy and at the building entry, in the bill of materials as recommended | Closed |
| E11 | Minor | Termination details: ferrules, crimp die for 8 AWG, connector gland range | Written into the canopy wiring notes | Open: owner (check the crimp tool and the wire diameter) |
| E12 | Minor | Burial depth under the lane, sealing, bonding bushings, pull point, conductor tags | Written into the trench notes; a handhole is in the bill of materials | Closed |
| E13 | Note | Labels missing | Label list added; allowance in the bill of materials | Closed |
| E14 | Note | Manual and spec sheet differ slightly; -25 C minimum operating temperature; external DC disconnect; nameplate voltage; arc-fault detection on long runs | The more conservative values are used; the rest are listed as questions | Open: maker (EG4) and inspector |

## Round 1: build and documents

Reviewer's verdict on the first package: "cannot be built as drawn". Details of the present method are in
[assembly.md](assembly.md).

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| B1 | Critical | The two east-west braces at every interior post occupied the same space | One east-west brace per post, leaning toward the middle of the canopy. A test checks every pair of members for overlap | Closed |
| B2 | Critical | Post tongue at the notch unchecked (same as S1) | Notch deleted | Closed |
| B3 | Critical | No way given to stand a post in the closed sleeve of the post base | Step added: telehandler or skid steer with a jib, sling above the centre of gravity, tag line, trial fit of every post foot in a spare base, plane to fit | Closed |
| B4 | Critical | Work at 9 to 14 ft from a loader platform; lower panel row first traps the upper row | Rough-terrain scissor lift for all work at height; upper row first; wind limit for panel work; no panel left unclamped | Closed |
| B5 | Major | Post-top heights in the set-out table 1-3/4 in too long | Table now takes the low and high points of the slope cut from the geometry | Closed |
| B6 | Major | Brace foot fouled the east-west brace; blocking fouled the brace lap | Geometry changed; blocking lines moved clear of the laps; both conditions are tests | Closed |
| B7 | Major | Notches cut before base levels were known, too deep for the tools listed | No notches. Base levels are shot after the pour. The first fix still had the marks measured from each post's bottom; since round 2 (B2-4) one laser line per row sets the beam underside and the other marks are measured from it | Closed |
| B8 | Major | Pier step would not hold the base to tolerance: plumb, template on the tube, tube larger than the hole, cage spacing, hole position, auger depth, open holes | Post offcut used as a mast to plumb each base; template frame staked independently; tube and cage instructions rewritten; hole covers; hold point for hole position | Closed. The hole must be within about 3/4 in of its mark, or use a 36 in auger: Open: owner |
| B9 | Major | Brace dap not dimensioned | Drawing S-8: cutting pattern for both braces with shoulder, end and hole positions | Closed |
| B10 | Major | Rail splice rule could not be met with the rail lengths | Replaced with the maker's rule: anywhere in a span, not in the end overhang, 1 in clear of clamps | Closed |
| B11 | Major | Bare aluminium on treated rafters; a rail lag next to a brace bolt | Pad under every L-foot and sealant in the bill of materials; a test keeps lags 2 in from bolts | Closed |
| B12 | Major | "Cast into wet concrete" contradicted the code report | Reworded on the drawing, bill of materials and proposal: fixed to a template before the pour | Closed |
| B13 | Major | Set-out dimensions missing (posts across the lane, post line to panel edge, bolt heights) | Added to the set-out table and to drawings S-5 to S-7, with a bolt schedule | Closed |
| B14 | Major | Bill of materials short: rod, plate washers, temporary works, ply screws, concrete, rebar ties, spare lumber | Bolts by length from the model; plate washers on their own line; "site and temporary works" and "equipment rental" sections; concrete allowance 12 %; cage counted by the same function that draws it; one spare piece on the longer lumber lines | Closed |
| B15 | Major | Shrinkage across the beam bolt row; loss of bolt tension; water traps; holes bored at height not treated | Dry lumber, two bolts per beam end, re-tighten then stake the threads, tape on horizontal tops, swab every hole | Closed |
| B16 | Minor | Birdsmouth position ambiguous | Marks given along the bottom edge from the low end | Closed |
| B17 | Minor | Tie described as "one each side of the rafter", which the part cannot do | "One on each face of the beam" | Closed |
| B18 | Minor | Drawing errors; a false clearance claim in the proposal; link to this file, which did not exist | Drawings redone; the proposal states real openings (7.5 ft under the south beam, and what the braces take from each bay); this file written | Closed |
| B19 | Minor | Step order, missing torques, tool list, isolator exposed to traffic, winter snow slide | Cage tail moved to the pier step; torques from the IronRidge manual; tool list extended; isolator on the face away from the lane behind a bollard; winter note | Closed |
| B20 | Major | Time estimate half to a third of what it will take | 15 to 18 working days for the first canopy, 30 to 35 for the whole job | Closed |

## Round 2: structural

Reviewer's verdict on the redesign: "does not pass yet": three load paths failed a check nobody had run, and one joint rested
on an unproven assumption. Every bolt capacity the reviewer recomputed matched; statics closed; the east-west wind and the
column lengths were judged conservative. Ratios below are from [calcs/checks.csv](calcs/checks.csv) as it stands now, after
the round-3 changes as well.

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| S2-1 | Major | Post tops split under the three rafter bolts on the post centreline (NDS 3.4.3.3): 1,238 lb capacity against 1,974 lb, ratio 1.59 at the south interior posts | Staggered bolts were tried first and rejected: two rows in a green post take the 0.4 wet-service factor and failed. The joint is now 6 Simpson SDS 1/4 x 4-1/2 in screws through each rafter into the post face, on two plumb lines 1-1/2 in either side of the post centreline, every pair at least 3 in apart (ESR-2236 Tables 3 and 4A; pattern revised in round 3, S3-1). Rows: screws 0.63 at the 0.7 wet-service factor; post splitting 0.56 south, 0.49 north | Closed in the calculation at the 0.7 factor. **Open: engineer**: with 0.4 the joint would be at 1.10 (S3-1); the splitting rule is written for bolts and is applied to screws here |
| S2-2 | Major | Beam butt joints over interior posts: each beam end has to anchor its own brace, and its bolts are 1-7/8 in (2.5 diameters) from the beam end, where no value is allowed. The check had used the net force of both ends | Each beam end's force is taken separately from the model. A Simpson MSTA36Z strap (ESR-2105) on the outer beam face carries the whole pull of a beam end across the joint (0.89); the bolt row that bears away from its own end carries the rest (0.92). Round 3 added rated screws to take the pull from the strap's ply to the bolts (S3-3) | Closed in the calculation. Open: engineer (S3-3) |
| S2-3 | Major | The blocking that was to carry roof thrust would roll over: 9-1/4 in tall on a 1-1/2 in base, lowest nail at 2.0 | Thrust away from the birdsmouth heel goes through 4 x 16d toe-nails from each rafter into each beam (0.75); thrust toward the heel bears on the beam face (0.24). The blocking only stops the rafters rolling and is not counted | Closed |
| S2-4 | Major | East-west brace foot: one bolt pair through brace, loose block and post; as a loose spacer the bolts were at 2.8. The model had the brace 6 in off the post, as built 10 in; twist reaching the post base and the beam had no row | Each foot block has two bolts of its own to the post, above and below the brace bolts (brace to block 0.71, block to post 0.40). The model puts the brace force at the lap face, 8.25 in from the post centreline. New rows: beam twist at the brace top (0.62), brace lapped ends (0.33), post torsion with shear (0.39), and twist at the post base (0.17 by mechanics on the base's 36 screws; 0.96 when added to the base's rated interaction, S3-7) | Closed in the calculation. **Open: engineer and Simpson**: the base has no published torsion value and the frame's east-west stiffness depends on it. The alternative is a beam and brace on both faces of each post |
| S2-5 | Minor | Rafter at the north brace top was 49.7 in from the rafter end, inside five depths: 2.4 by rule (a). Rows missing for the beam at the east-west brace bolts and the rafter at the post | North brace run lengthened so its top bolts are 59 in from the end (0.55 by rule (b)). East-west brace top bolts set in a row along the brace, which raises the effective depth in the beam (0.11 to 0.48). Splitting rows added for every joint: 23 rows now, worst 0.64 | Closed |
| S2-6 | Minor | Sway with bolt slip exceeded the stated limit | Slip of 1/16 in per joint is converted to sway and added. Rows "with bolt slip, height/60": 0.92 south line, 0.80 north line, 0.76 north-south (round 3 added the give of the bolts under load and a reduced post torsional stiffness, S3-8 and S3-11) | Closed in the calculation. Open: engineer (height/60 is an assumed limit) |
| S2-7 | Minor | Foundation: embedment needs the code's 2x increase; uplift needs skin friction (1.27 without); friction was counted from 32 in though the smooth tube runs to 36 in; frost jacking | Friction is counted only below the tube (uplift 0.66). The other points are stated in the calculation and the assumptions | Open: engineer and owner (test hole) |
| S2-8 | Minor | 5 in bolts at the brace-to-rafter lap: with the nut on the rafter side the thread bears on more than a quarter of the rafter | The bolt schedule now chooses each length so the plain shank reaches within a quarter of the piece under the nut, says which end the nut goes on, and counts the washers needed for the nut to tighten after the post shrinks. A test enforces it | Closed |
| S2-9 | Note | Dapped leaf is 0.95 if it takes the whole lap eccentricity; splitting at the dap corner unquantified; two code details with no effect | The check takes the force at the lap face (0.64 south, 0.39 north); the upper bound (0.94) is stated in the assumptions | Open: engineer |

## Round 2: build and documents

Reviewer's verdict: no clash between members, bolts or lags in the redesigned frame; 15 of the 20 first-round findings fixed;
"a competent amateur crew could build from this package once findings 1 to 4 are closed".

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| B2-1 | Major | Beam-end bolts at interior posts 1-7/8 in from the beam end and from the post side: under the code minimums for the direction they were counted in | Same as S2-2: strap across the joint; each row counted only in the direction it bears away from its own end. The structural document no longer claims a blanket 4-diameter edge distance | Closed in the calculation. Open: engineer |
| B2-2 | Major | The dry-lumber condition had no workable plan: kiln-dried 4x6 and long 2x12 are special orders, wet 4x6 takes months to dry, pin meters read high in treated wood | Step 1.2 and proposal section 11: written quote and lead time first; metering method; store on stickers; **stop and have the engineer re-check if the lumber is above 19 % when it is time to drill**. "Wet-service values throughout" reworded so it cannot be read as permission to use wet lumber | Open: owner (availability is not confirmed) |
| B2-3 | Major | The plumbing mast filled the post-base sleeve during the pour, so concrete could not be placed or seen inside it | The mast is used to plumb the base, the base is fixed to the template through its form-board holes, and the mast is lifted out before the pour; the fill level inside the sleeve is stated | Closed |
| B2-4 | Major | Marks measured from each post's bottom carried every base-level error into the beam line | One laser line per row after the posts stand; other marks measured from it. Birdsmouths other than a pattern rafter are cut after the beam spacing is measured | Closed |
| B2-5 | Minor | 18 in bolts could not be tightened with the washers scheduled; 18 in auger bit and 12 in clamps too small | See S2-8 for the bolts. Tools: 24 in bit, six 24 in bar clamps | Closed |
| B2-6 | Minor | Seat blocking could not be nailed as described | Toe-nailed at both ends, nails kept low, blocks cut 1/8 in short; rafter toe-nails go in before the ties | Closed |
| B2-7 | Minor | S-8: north brace pattern drawn flipped; hand not stated; rounding; cut list pointed to the wrong sheet | Pattern axes corrected so the edge drawn at the top is the one that faces up; note on hands; cut list says S-8 | Closed, re-checked in round 3 |
| B2-8 | Minor | Drawings and set-out table differed by up to 1/8 in | Drawings round to 1/8 in like the table; the table governs and the drawings say so | Closed |
| B2-9 | Minor | Pier details: paver height against bar cover, ties inside the verticals, tube backfill, cage ground connection | Cage hung with a 3 in paver or chair under it; ties outside the verticals; backfill in layers; listed clamp | Closed |
| B2-10 | Minor | Tape order; brace leaf tops; sleeve drainage and stainless screws still open | Block tops taped before the beam goes on; leaf tops and lap tops taped | Closed, except the questions for Simpson (open items) |
| B2-11 | Minor | Bill of materials: no spare 4x6, no allowance on nails and screws, lift for 2 weeks, no vibrator | Spare 4x6, allowances, scissor lift 4 weeks, vibrator, paver, ground clamp, bit and clamps added | Closed |
| B2-12 | Minor | Rail passes 0.56 in over the north post tops; braces 1/8 in from block edges; temporary brace positions, choker release, overhead lines; floating dimensions on S-5 and S-6 | Post tops trimmed flush or up to 1/4 in low (hold point); blocks centred; step 5 rewritten; witness lines added | Closed |
| B2-13 | Minor | Proposal wording on brace heights and on the clear bay | Proposal states the lowest brace corner, the block height and the clear width at each bent at 7 ft and 8 ft | Closed |

## Round 3: re-check of the round-2 changes

### Build and documents

Reviewer's verdict: "no blocker; the frame can be built as drawn". Screw positions, the S-8 patterns, bolt heights and counts
all recomputed to within 1/16 in; no head or nut lands under another member; the smallest gap between crossing bolts is 4.55 in.
The findings are tolerances, step order and stale text.

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| B3-1 | Major | The strap has 1/4 in each side between the plate washers, and the bolts went in first: four hand-drilled 12 in holes per joint would each have to be within 1/4 in | Step 6 reordered: the strap is nailed first and the bolt holes are marked 1-3/4 in from its edges, washers set square. Drawing S-7 says the same | Closed |
| B3-2 | Major | "1/32 in over the sleeve is 1/4 in at the post top" was wrong: the sleeve is 7-1/4 in tall, so it is 0.5 in (south) and 0.7 in (north). The mast was loose in the sleeve and the hold point gave no plumb tolerance | Figures corrected from the code report's sleeve height; the mast is screwed into the sleeve while plumbing; hold point: 1/16 in on a 4 ft level, both ways | Closed |
| B3-3 | Minor | North posts: lowest screw 1.1 in (centres) above the top beam bolt; no way given to find the screw lines behind the rafter; top screw has no spare end distance if the post top is 1/4 in low | Step 7.2: lines given from the post's south face; sight the lowest screw against the bolt; post tops now flush to 1/8 in low, with an instruction if lower | Closed |
| B3-4 | Minor | SDS screws must be driven with a low-speed drill, not an impact tool (ESR-2236) | Tool list and steps changed | Closed |
| B3-5 | Minor | Bolt table: "head against the first piece listed" contradicted two rows | Pieces are now always listed head side first, nut on the last | Closed |
| B3-6 | Minor | Five washers under the nut of the 18 in bolts: workable (0.39 in of take-up) but untidy | One 3 in plate washer and three round washers under the nut; the bolt table and S-7 say the stack is intended (also S3-9) | Closed |
| B3-7 | Minor | S-7 allowed the east-west brace foot to be trimmed, which cuts the bolt end distance below the 7 diameters the check assumes | Drawing and cut list now say do not trim | Closed |
| B3-8 | Minor | Marks are set from the laser line but the table gave heights from the post bottom only; step 6.6 did not say what to measure | Set-out table gives each mark from the beam-underside line, the rise between the two rows, and the beam-to-beam and heel-to-heel distances | Closed |
| B3-9 | Minor | Pier step: cage listed after the base (it cannot pass it); a 12 in paver misses the bars of a 14 in cage; tamping soil in a 1 in gap round the tube; mast quantity and wording in the bill of materials | Order changed; 16 in paver or bar supports; crushed stone rodded round the tube (added to the gravel line); one stick for two masts | Closed |
| B3-10 | Minor | S-1 note still said "bolted"; step 5 released the sling before any base screw was in; step 7.1 said "post line" for "bent"; order of the two canopies not stated | All four corrected: screws on two faces before the sling comes off; all 16 piers first | Closed |
| B3-11 | Minor | Strap holes nearest the joint are about 3/4 in from the beam ends | 12 nails each side instead of 13, the hole nearest the joint left empty (strap row 0.89) | Closed |
| B3-12 | Note | Blocking stagger direction; tape quantity; no spare bolts; form tube sold in 12 ft lengths; plywood count; block screws could stand proud of the bedding face; wording on which way the birdsmouth heel bears; tools not in the bill of materials | Each corrected in the steps or the bill of materials. Tools are stated as not included | Closed |
| B3-13 | Note | Fit tests prove less than they appear to: bolts outside the posts were in no bolt-to-bolt test; the strap test checks the nominal gap; the foot-block washer clearance was measured the generous way | Test added for bolts outside the posts; washer clearance measured square to the brace (0.49 in). The strap gap is handled by the build order (B3-1) | Closed |
| B3-14 | Note | The governing post-base twist row shows 55 lb-ft while the proposal quotes 490 lb-ft | Both are right: the row's governing combination is decided by shear and uplift. The row note now gives both figures | Closed |

### Structural

Reviewer's verdict: "No blocker: no row fails on the author's own basis and no load path is absent. Three major, eight minor,
and notes." Recomputed and found correct: the screw value and its conditions, toe-nails and heel bearing, the east-west brace
foot statics and post torsion, beam twist, the base twist by mechanics, the slip geometry, pier uplift, and every row of the
bolt table. Ratios are from [calcs/checks.csv](calcs/checks.csv) after the fixes.

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| S3-1 | Major | The seven-screw pattern met ESR-2236 Table 4A in the post's grain direction only. In the sloping rafter four pairs of screws were 2.45 in apart along the grain and 0.51 in across it | Back to 6 screws on two plumb lines 1-1/2 in either side of the post centreline, every pair at least 3 in apart in any direction, which satisfies the table in both members. The fit test now measures every pair and both members. The joint is at 0.63 with the 0.7 wet-service factor and would be at 1.10 with 0.4 (1.38 with component wind on the whole roof); the earlier claim that it passes either way is withdrawn | Closed for spacing. **Open: engineer**: which wet-service factor applies to these screws. If 0.4, the joint needs a different detail |
| S3-2 | Major | The screw group is modelled as a pin but is a tight group next to bolted braces with play: it attracts moment, and rotation alone can use up the outer screws | New row: worst screw with its direct force plus the moment from the model's joint rotation and the NDS 11.3.6 slip modulus, added as vectors (0.86). The screw lines were moved from 2 in to 1-1/2 in off the centreline, which lowers the moment the group attracts. The case in which all the play in the brace bolt holes is taken up first is stated in the assumptions (a linear estimate gives 479 lb on the farthest screw against 392 lb allowable), not shown as a row | Row closed. **Open: engineer**: accept, or make the brace bolts the tight joints |
| S3-3 | Major | The strap is nailed to the outer beam ply; the bolts work at the inner ply. The pull had to cross two ply interfaces through unrated screws at no stated position | 8 Simpson SDS 1/4 x 4-1/2 in screws at each beam end of a butt joint: 4 from the outer face at 7 and 10 in from the joint, 4 from the inner face at 13 and 16 in, 4 in above and below mid-depth. Row "Beam plies at a butt joint" (0.90, each screw counted for one interface). On drawing S-7, in the set-out table and assembly step 6, with a fit test | Closed in the calculation. **Open: engineer**: beam ends are butted tight and strapped across a green post that shrinks between the two bolt rows; a gap at the joint was the reviewer's suggestion and was not adopted because it shortens the bolts' end distance |
| S3-4 | Minor | Splitting of the rafter at the post screws took the effective depth from the wrong edge in uplift: 0.52, not 0.32 | Two rows, one for each direction of the force (0.32 pushed up, 0.52 held down, south posts) | Closed |
| S3-5 | Minor | No row for the foot block itself, loaded across its grain by the brace: 0.47 to 0.94 depending on how the bolts share | Row "Foot block at the E-W brace bolts" (0.51 south, 0.46 north) with all four bolts sharing equally. With the reviewer's upper bound (brace bolts pass nothing to the post directly) and the larger brace force from S3-8 it would be 1.01; the brace bolts do pass through the post, so the lower figure is used and the upper one is stated in the assumptions | Closed in the calculation. Open: engineer (sharing; rule applied by analogy) |
| S3-6 | Minor | The post-top row used main-frame wind only; with the model's component-wind combinations it was 0.67 (1.18 at the 0.4 factor) | Second row with component pressure on the whole roof at once, as an upper bound (0.79) | Closed |
| S3-7 | Minor | The base twist row left out the moment the same screws carry; added to the rated interaction it was 0.98. The row note quoted the twist of the governing combination, not the largest | New row adds the twist share of the screws to the uplift + lateral + moment interaction of the spring-base model (0.96, now the highest ratio in the frame). Note gives both twist figures | Closed in the calculation. Open: engineer and Simpson (no published rule combines them; no torsion rating) |
| S3-8 | Minor | The model's post torsion constant was 36 % of the Saint-Venant value: low for forces (brace force up 7 % at the full value), and east-west sway fails at half the modelled value | Forces now come from a run with the full Saint-Venant constant; sway from a second run with 0.35 of it. Rows moved: east-west beam bolts 0.92, strap 0.89, brace bolts 0.71. Sway at half the assumed stiffness is printed in the assumptions (1.05 and 1.16 of the limit) | Closed in the calculation. **Open: engineer**: 0.35 is an assumption and the east-west sway depends on it |
| S3-9 | Minor | Two bolt lengths met the thread-bearing limit by 0.10 and 0.22 in, less than bolt tolerances; five washers on the 18 in bolts; plain-shank length not in the bill of materials | 0.2 in tolerance in the length choice (brace-to-rafter bolts are now 5-1/2 in with two washers under the nut); plate washer and three round washers on the 18 in bolts; plain-shank length in each bolt item and a note to tell the supplier | Closed |
| S3-10 | Minor | End distance of the top screw in the post is 4-1/4 in only along the grain at the screw; less to the low edge of the sloping cut | The reading (along the grain at the fastener) and the other two measurements (3.85 in square to the cut, 3.20 in below its low edge) are stated in the assumptions | Open: engineer |
| S3-11 | Minor | Elastic sway left out the give of the bolted brace joints under load, about 0.1 in on the south line | Added to the slip rows from the NDS load-slip modulus | Closed |
| S3-12 | Note | Toe-nails in kiln-dried pine beside the ties will split some rafters; the pier friction value is a sliding cohesion, on the safe side of the shaft limit | "1/8 in pilot holes" in the step and the row note; reference text corrected | Closed |

## Round 4: narrow check of the round-3 changes

Reviewer's verdict: "not ready to be called done". Recomputed and found correct: the six-screw pattern and its three rows, the
splitting rows at the post tops, the beam-ply screws and their load path, the sway rows with slip, the torsion constant, and
every row of the bolt table. The findings concern the post base and the way the frame shares sideways load with it.

| # | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| S4-1 | Blocker | The post-base rows used 0.75 x the base's published rotational stiffness. That reduction is for a post that has shrunk, and it lowers the moment the base attracts: it is the favourable case. At the full stiffness the governing row is 1.02 | The base and pier rows now use the full published stiffness; the reduced one is kept for sway only | Closed. The standard row is 0.97 |
| S4-2 | Major | Forces were taken only from the model with solid posts. With the reduced torsional stiffness that the design itself uses for sway, the base attracts more (0.96 becomes 1.00). The documents called that stiffness a serviceability matter | Every row is now the worse of the two models, and the documents say the stiffness is a strength input for the bases | Closed |
| S4-3 | Major | The moments about the two axes, and the two shears, were combined as a resultant, while the text called the check a straight-line sum. Added direction by direction the row is 1.15 | The text now says what the row does: uplift, resultant shear and resultant moment in a straight line. The direction-by-direction sum (1.22) and the same with twist added (1.31) are computed, held by a test and printed in the assumptions. **Owner's decision, 2026-12-27:** these are stricter than any published rule for this base and are reported for the engineer, not used as limits | Closed by the owner's decision. **Open: engineer** (which combination applies) |
| S4-4 | Major | The base rows assume brace joints with no play; the sway rows assume 1/16 in at each. With that play the bases would carry 14 to 49 % of the wind before the braces bear: about 1.07 to 1.10 before twist | Not addressed in the calculation. It is the reviewer's own rough estimate on the strict reading, and is recorded here for the engineer | **Open: engineer** |
| S4-5 | Minor | Foot block: equal sharing between four bolts is not assured in 1/16 in oversize holes; 1.01 is not an absolute upper bound; capacity counts three plies as one | All three stated in the assumptions, with the remedy: drill block and post together, holes no more than 1/32 in over the bolt | Open: engineer |
| S4-6 | Minor | The "worst screw" row at the post tops uses main-frame wind only; with the component-pressure loading of the row above it the same estimate gives 1.07 | The 1.07 is in the row note and the assumptions as two upper bounds combined; it is not a pass/fail row | Open: engineer |
| S4-7 | Minor | North posts: the nearest rafter screw is 2.31 in from the inside corner of the birdsmouth; no test or text covers it | Distance computed in the geometry (2.31 in north, 7.7 in south), stated in the assumptions, and held at 2 in or more by the fit test | Open: engineer |
| S4-8 | Minor | Assumptions quote 479 lb on the farthest screw in the brace-play case; that is the rotation part alone, 602 lb with the direct share | Both figures given | Closed |
| S4-9 | Minor | ESR-2236 section 4.1.3 classes the screw as No. 14 for withdrawal values only; the "with 0.4" figures leave out the third row (1.50) | Basis reworded to the shank diameter (section 3.2); the withdrawal-only classification is said; 1.50 added | Closed. The 0.7 or 0.4 question stays open: engineer |
| S4-10 | Minor | The SDS coating is recognised only up to a stated treatment retention; the posts are UC4B | The limit (ACQ-D to 0.40 pcf, or a less corrosive treatment) is stated in the assumptions | Open: owner (ask the treater for chemical and retention), Simpson |
| S4-11 | Note | Post splitting at the screws should use the 6 in the screws engage, not the full 7.5 in width: 0.70, not 0.56. The rafter pair gives the post top a torsional restraint the model leaves out. Thread tolerance 0.2 in against a recalled 0.25 in. Small stale wording in four places | Post splitting rows now count 6 in of width (0.70 south, 0.62 north). Wording corrected. The post-top restraint from the rafter pair and the 0.25 in thread tolerance are left as noted: the first is on the safe side for the base, the second would put two bolt types 0.03 in over the thread-bearing limit in the worst case | Closed, except the two items noted |

**Where this leaves the design.** On the maker's standard check the worst post base is at 0.97 ([calcs/checks.csv](calcs/checks.csv)): a
pass with little to spare. On the strictest reading it is **1.22, and 1.31 with twist added**. The rest of this section was
written while the strict reading was being treated as the limit, and is kept as the record of what was tried. The frame carries all of its wind through the knee braces when the bases are treated as
pins, and every timber row passes that way. But the bases are stiff, rated moment connectors, so they take a share of the wind
whether the calculation wants them to or not, and that share is more than their rating allows: about 0.9 of the moment rating
alone on the tall north line in east-west wind, before uplift and shear are added. Longer knee braces were tried in the model
and change the figure by 0.02. It is not a matter of adjusting a joint: the way the frame resists sideways load, east-west
above all, has to change, or an engineer has to rule that the moment in the bases is a secondary effect that may be exceeded.
The owner's decision (2026-12-27) was to design to the standard check, report the strict figures, and look for simple
changes that give the standard checks more margin.

**What was tried after round 4** (model runs by the author, not independently reviewed; figures are the corrected post-base
row with twist, worst of both torsion cases):

| Change tried | Post-base row | Comment |
|---|---|---|
| As drawn | 1.31 | East-west wind on the tall north line governs |
| Longer knee braces, both directions | 1.27 | Almost no effect |
| One full-height diagonal in the middle bay of each long side | 1.23 | The braced posts pick up more uplift and shear |
| Two (crossed) diagonals in the middle bay of each long side | 0.99 | North-south wind then governs; blocks the middle bay |
| Panel tilt 20 degrees instead of 25 | 1.14 | Costs production |
| Panel tilt 15 degrees | 0.98 | Costs more production |

Posts set in the ground were ruled out by the owner (rot at the ground line, and no way to inspect it). Wet-set steel
post-frame brackets were looked at as the other way to get a stronger base. The one made for an 8x8 (Perma-Column SWP88,
maker's design guide Table 15.1 and ICC-ES ESR-4239, both in `references/`) is rated for bending about one axis only, at
49,430 lb-in (4,120 lb-ft) for dry wood, before the wet-service reduction that the guide requires outdoors, and its stiffness
is about the same as the present base. This frame bends its bases about both axes. So that bracket is not an improvement
on the Simpson MPB88Z, and no other above-ground base for an 8x8 with a published two-way moment rating was found.

No single affordable change brings the row comfortably under 1.00. What is left is either an engineer's ruling that the
frame may be designed as pinned at the bases, with the base moment treated as a secondary effect (every timber check passes
that way, and the base's own moment is 0.90 of its rating; it is the straight-line sum with uplift, shear and twist that goes
over), or a combination of the changes above.

## Change after round 4: tilt 22.5 degrees and longer east-west braces

The owner asked for more than a bare pass on the standard checks, by changes that add no risk or complexity elsewhere
(2026-12-27). Of the changes tried above, only the tilt does that: the wind force on the roof falls with the tilt, and the
frame, the joints and the parts stay the same. The owner chose 22.5 degrees. The east-west knee braces were lengthened at the
same time because it costs nothing: the north ones now meet the post 63 in below the beam (60 before) and the south ones 39 in
(36 before). The south ones were to go to 42 in; the fit test showed the top of the brace would then run into four field
rafters, so 39 in is the limit there.

| | 25 degree tilt, as reviewed in round 4 | 22.5 degrees, longer braces |
|---|---|---|
| Post base, maker's three-term check (the pass/fail row) | 0.97 | 0.89 |
| Post base, each direction as its own term (reported, not a limit) | 1.22 | 1.13 |
| Post base, the same with the twist share added (reported, not a limit) | 1.31 | 1.21 |
| Highest timber or fastener strength row | 0.92 (beam bolts at an interior post) | 0.85 (the same bolts, and the rail lag screws) |
| Post-top screws with the 0.4 wet-service factor: main-frame wind, component wind, worst screw | 1.10, 1.38, 1.50 | 0.89, 1.12, 1.23 |
| Yearly production | about 0.6 % more | 27,207 kWh |

The row nearest its limit is now the pier diameter (0.94), which is a fit check of the post base's footprint on the 30 in
pier, not a strength check. The clear height under the south beam and the storage width between posts are unchanged. The
south brace feet were 3 in lower on the posts. The north brace feet are 8 in lower above grade than at round 4 (3 in from
the longer brace, 5 in because the lower tilt lowers the north beam): the north foot blocks now come down to 5'-8" above
grade (corrected after round 5, S5-11, which found this sentence saying 3 in).

The figures in the table are those sent to round 5. Round 5 then led to one more geometry change (south braces 38 in, not
39: S5-7); the present figures are in [calcs/checks.csv](calcs/checks.csv).

This change alters the wind loads and the brace geometry, so the changed design was sent for a fifth independent check.

## Round 5: check of the 22.5 degree design

One structural reviewer, with two helpers (geometry by their own oriented-box code; documents and drawings). Given the
parameters, the code, the generated documents and the manufacturer documents; not the author's reasoning. Verdict: **no
blocker; one major; the frame is buildable as modelled.**

What the reviewer reproduced independently: velocity pressure 24.43 psf and all sixteen free-roof coefficients at 22.5
degrees (the figure values from memory, stated as about 90 % sure); component pressures; snow 16.8 psf; the east-west wind
force; no 25 degree value left in code, tests, tables, CAD or drawings; all 136 members clear of one another; every
east-west brace distance; the screw pattern against ESR-2236; the post-base figures 0.894, 1.126 and 1.206 from their own
runs of the model; that all 107 structural rows are the worse of the two torsion cases; statics for four combinations with
loads totalled by hand; and fourteen rows above 0.75 by their own arithmetic.

What the reviewer did not check (their list): no independent frame model (the author's model, run and tested for statics by
the reviewer); rows for rafters, rails, toe-nails, north-south brace bolts, foot block, hurricane ties and pier bearing were
covered only by the envelope comparison; electrical beyond three figures; production; bill-of-materials quantities and
prices; the STEP model.

| ID | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| S5-1 | Major | **The post-base row (0.89) assumes the east-west brace joints have no play.** The sway rows allow 1/16 in at each of three joints. If the braces are idle until that play is taken up, the reviewer's estimate of the same straight-line sum is 1.12 (1.04 with play at the brace ends only; 1.00 with 1/32 in holes). This is S4-4 on the owner's standard reading. | The estimate is now computed by the package (`design._base_with_play`: linear models mixed, braces idle for the share of the load that takes up the slack) and gives the reviewer's figures: 1.12, 1.04, 1.00. It is printed beside the row in the proposal ("How hard the post bases work") and in assumptions.md, the row's note states the assumption, and a test checks the sentences (tightened after S6-11). **Round 6 found the estimate one-sided: with the north-south braces it is 1.27, and 1.30 for both (S6-1).** It is not a pass/fail row: it is an estimate with every joint slack in the worst direction at once. The documents no longer call the 0.89 margin, and carry an "open before building" notice. Ways to close it: the engineer rules the bending taken up while the braces bed in is secondary; or every knee-brace joint is made tight (drilled together in place, holes 1/32 in over), which brings the estimates to about 1.03 and no lower; or the base detail is changed. | **Open: engineer and owner** (see S6-1, S6-2 and the open items) |
| S5-2 | Minor | The post-base row rises as the posts soften in torsion; the half-stiffness figure was given for sway and not for the base. | Computed and printed in assumptions.md: 0.96 at half the assumed factor. | Closed (the factor itself stays Open: engineer) |
| S5-3 | Minor | Download was left out of the post-base sum; with it the worst sum is 0.892, level with the uplift case. | The axial term is now uplift or download, whichever uses more of its rating. The spring-base row is unchanged (0.894); the pinned-base row went from 0.40 to 0.44. Test added. | Closed |
| S5-4 | Minor | "The maker's standard three-term sum" has no source in `references/`: ESR-3050 has no combination rule. | Documents and AGENTS.md now call it this design's reading of the usual straight-line rule, and list the question for Simpson. | Open: maker (Simpson's written rule for combined loads on an MPBZ) |
| S5-5 | Minor | The beam row (0.80) rests on two favourable readings: the plies as one piece for lateral stability, and the 1.15 repetitive-member factor on both axes. Reviewer: 0.92, 0.91 and 1.03 without one, the other, both. | The three figures are computed and printed in assumptions.md (0.93, 0.92, 1.04 as the worse of the two torsion runs; first printed from one run only, S6-3). Reproducing them showed the member check left out the NDS 3.9.2 magnifier on weak-axis bending when there is no axial load; it is in now (the beam row moves in the third decimal; a hand-calculation test covers it). | Open: engineer (whether the screwed plies act as one piece for stability) |
| S5-6 | Minor | Timber missing from the model is about 1,260 lb, not "about 600 lb"; 10 % of dead plus snow. | The sentence is now computed from the member list (1,256 lb, 10 %) and names the gravity rows that have room for it. The model was not changed: leaving the weight out is the safe side for uplift, which governs. | Closed |
| S5-7 | Minor | The top corner of each south east-west brace is 1.5 in from the first field rafter, where a hurricane tie is nailed to the same beam face; the tie's flange (about 1.75 in, scaled from a figure) would overlap it. | South brace drop reduced from 39 to 38 in: 2.5 in to the rafter, 0.75 in beyond the assumed flange. The flange width is a parameter marked ASSUMED, a fit test holds the clearance, and the build guide and assumptions.md say to measure a tie before cutting. South-line rows rose by 0.003 to 0.028 (beam bolts at an interior post 0.85 to 0.87). | Closed in the model; **Open: owner** (measure a tie) |
| S5-8 | Minor (older) | Two 3 in plate washers on bolts 3 in apart at each east-west brace foot touch; "set square to the brace" would overlap them. | The steps now say: plates plumb, 1/4 in ground off the meeting edge of one of each pair, cut painted. "Square to the brace" removed. Fit test added. | Closed |
| S5-9 | Minor | Figures quoted in prose came from the solid-torsion run only and sat below the rows; the reactions behind the governing row were not published. | Quoted figures are now the worse of the two runs (the knee-brace forces and the beam alternatives only after S6-3 and S6-4); `calcs/reactions_spring_base.csv` holds the spring-base reactions for both torsion cases. | Closed |
| S5-10 | Minor | The proposal compared the 22.5 degree model with the 25 degree PVWatts run ("within 0.9 %"). | Compared at the same tilt: 1.6 %. | Closed |
| S5-11 | Minor | North brace feet are 8 in lower than at round 4, not 3 in; the north foot blocks are at head height and the proposal gave only the south figure. | This file corrected; the storage row gives both heights. | Closed |
| S5-12 | Minor | "Without the 2x increase 5.0 ft is required" is the pinned case; with the bases taking moment it is 5.75 ft, which fails. | Both depths printed; "which is conservative" removed. | Open: engineer (the 2x increase, as before) |
| S5-13 | Minor | Slope coordinates of points off the rafter centreline were off by up to 2.3 in; a blocking sentence was hand-typed from 25 degrees. | Coordinates corrected: the south brace's nearest bolt is 57.2 in from the rafter end, which is 1.0 in outside five rafter depths (56.25 in), so the row keeps the rule for joints away from the end. One inch is within cutting tolerance: with the rule for joints near the end the row would be 0.75 in place of 0.31 (round-6 reviewer's figure), passing either way. The blocking sentence is computed. (This cell first said "inside"; corrected after S6-6.) | Closed |
| S5-14 | Minor | Hand-typed figures in generated prose; h/L wording; 1/8 in between the lumber table and the set-out table. | Literals removed or computed; cut list carried to two decimals. | Closed |
| S5-15 | Note | Members in compression alone printed the square of their utilisation. | They now print fc / Fc' (north east-west brace 0.10 to 0.17). | Closed |
| S5-16 | Note | East-west brace bolts at the beam are 3.0 in apart across the beam grain; one reading of NDS Table 12.5.1D asks 3-1/8 in. The brace end must not be trimmed. | Listed in assumptions.md for the engineer; the guide and the cut list say not to trim. | Open: engineer |
| S5-17 | Note | The model's brace foot is 11 in higher than built (safe side for posts and brace). | None needed. | Noted |
| S5-18 | Note | Small document items (electrical rows missing from the "above 0.85" list; fit row shown as the governing post-base row; stiffness wording; a lower-case product name; a comment; a combination label). | All corrected. | Closed |
| S5-19 | Note | The sway-with-slip rows mix the two runs (safe side). | None needed. | Noted |

Geometry and calculation changed after this round (S5-3, S5-5, S5-7, S5-13, S5-15), so those changes were sent for a
narrow sixth check.

## Round 6: narrow structural check, and first review of the build guide

### Structural: what changed after round 5

One reviewer, given the list of changes (not the author's conclusions), the files and the round-5 table. Verdict: **no
blocker; one major, six minor, five notes.** Reproduced: all 107 rows from their own run; the 38 in brace by trigonometry
(2.50 in to the rafter, 0.75 in beyond the assumed tie flange, end distance 5.38 in, nothing else collides, no 39 in figure
left anywhere); three of the south-line rows from the model forces; the post-base sum with download; the NDS 3.9.2 reading
in both branches; the slope coordinates; the play figures 1.12, 1.04 and 1.00. The reviewer also solved the frame with each
brace as a spring with a gap, which is closer than the package's two-model mix. Not checked: no independent frame model; the
tie's real flange width; loads, rails, rafters, piers, quantities, drawings, electrical and production.

| ID | Severity | Finding | What was done | Status |
|---|---|---|---|---|
| S6-1 | Major | **The play estimate left out the north-south braces**, which have the same 1/16 in holes; the north-south wind case is level with the governing one (0.892 against 0.894). Reviewer: 1.15 by the gap solution, 1.27 by the package's own method; both directions slack 1.19, with the base moment alone over its rating; 0.99 to 1.04 with 1/32 in holes. | The package now computes the estimate for the east-west braces, the north-south braces and both: 1.12, 1.27, 1.30 with holes as specified; 1.00, 1.04, 1.03 with 1/32 in holes. Both tables (proposal section 6, assumptions.md) show all of them with the reviewer's closer figures beside them; the wording says "knee-brace joints", the remedy names both sets of bolts, and the documents carry an "open before building" notice. The rating is exceeded on estimate with the holes as specified. The frame stands without the bases' bending strength (every other row passes with the bases as pins), so this is damage to a base in a design wind, not collapse; it still has to be ruled on. | **Open: engineer and owner** |
| S6-2 | Minor | No dated owner's decision stands behind keeping the play estimate out of pass/fail: it is the standard sum, not a stricter combination. | Not decided by the author. The notice stays on every document until `base_play_ruling` in the parameter file holds the engineer's or the owner's dated ruling; the question is put to the owner. | **Open: owner** |
| S6-3 | Minor | The three alternative beam figures came from one torsion run. | Worse of the two runs: 0.93, 0.92, 1.04. | Closed |
| S6-4 | Minor | Knee-brace forces in prose were still from one run. | Enveloped like the other quoted figures. | Closed |
| S6-5 | Minor | The post-base row takes the brace joints as rigid once they bear; with the bolts' load-slip give and no play it is 0.905, not 0.894 (north-south 0.906). | Stated in assumptions.md with the reviewer's figure. The row is not changed: the play question above is the larger part of the same effect. | Open: engineer (with S6-1) |
| S6-6 | Minor | The S5-13 cell said "inside" the five-depth rule; the bolt is 1.0 in outside it. | Cell corrected, with the 0.75 figure for the other rule. | Closed |
| S6-7 | Minor | Two limits for the tie flange (guide 1-3/4 in, assumptions.md 2.50 in; the fit test asks 0.5 in clear). | One figure from one function in both: stop if the flange reaches more than 2 in. | Closed |
| S6-8 | Note | The package's east-west estimate is about 0.03 high against the gap solution (1.08, 1.02, 0.99). | Said beside the tables. | Noted |
| S6-9 | Note | The idle-brace model loses the braces' self-weight (under 0.001, safe side). | None. | Noted |
| S6-10 | Note | The new no-axial branch changes no row at present (the beam rows go through the compression branch, which has the same term). | None. | Noted |
| S6-11 | Note | The play test looked for a number, not the sentence; the washer test is trivial. | The play test now reads the paragraph, the proposal notice and the status sentence. The washer test stays as a guard on the spacing. | Closed |
| S6-12 | Note | "At about its rating" was soft for 1.12; section 4 still spoke of margin without a qualifier. | Reworded: "above their rating on this estimate"; section 4 qualified. | Closed |

### Build guide

One reviewer, as its reader: every one of the 31 pictures viewed (nine enlarged), every count summed over the steps and
compared with the bolt, screw, cut and hardware tables, every dimension recomputed from the parameters, the sequence and
hold points compared with assembly.md. Verdict: **the numbers are right; the pictures and a few instructions were not yet
safe to build from.** Not checked: structural adequacy, the makers' PDFs, drawings other than S-5, S-7 and S-8, the
strength of the temporary bracing.

| ID | Severity | Step | Finding | What was done | Status |
|---|---|---|---|---|---|
| G-1 | Blocker | 11 | Set-out labels ran off both edges of the picture and read as other numbers ("18-11/16 in down" showed as "6 in down"). | Labels wrapped; the marks are also listed in the step text. **Every picture is now checked when it is written: lettering that runs off the picture, or lies across a parts box, stops the build** (`guide_pic.Pic.save`, with a test). | Closed |
| G-2 | Major | 25 | The top rail position was cut to `5/8"` (11'-0 5/8"). | Label moved; the four positions are in the step text. | Closed |
| G-3 | Major | 12 | Every block was put "top on the laser line"; the north foot block is centred on the east-west brace mark. | Text and caption corrected, with the distance below the line. | Closed |
| G-4 | Major | 20 | No measurements for the east-west brace bolts. | Bolt groups 7-1/2 in from each brace end, 3 in apart at the foot, 38 or 63 in from the post centre at the top, 45 degrees: in the text and the captions; drawing S-7 shown under the picture. | Closed |
| G-5 | Major | 8, 19 | The north-south brace pattern was on drawing S-8 only, not shown; step 19 did not say most braces were still uncut. | S-8 is shown under steps 8 and 19. Step 8 cuts four pattern braces; step 19 tries them and cuts the other twelve. | Closed |
| G-6 | Major | 13, 14 | 232 ply screws with no layout, and their keep-clear rule one step late. | Rows and keep-clear zones (joints, post centrelines, brace bolt positions) given in step 13, with S-7 under the picture. No dedicated elevation was drawn. | Closed in text; picture **open: author** |
| G-7 | Major | 11 to 26 | Lift warning on one step only; lift missing from tool lists. | Standing rule before step 1 (no bucket, no forks, no ladder on a post, nobody on the frame); the lift is in every tool list from step 11. | Closed |
| G-8 | Major | 1 | No dimension between the two canopies. | 16'-4" across the lane and 86'-10" overall, in text and picture. | Closed |
| G-9 | Major | 19 | A callout covered two counts in the parts box. | Moved; the layout check covers it. | Closed |
| G-10 | Major | 6 | Trial fit of the post foot came after the bases were cast in. | Moved to step 4, on the ground with a loose base; planed faces treated. | Closed |
| G-11 | Minor | 7 | Beam spacing for the pattern rafter not given; label over a dimension. | 10'-4" heel to heel in the text; label moved. | Closed |
| G-12 | Minor | 9, 22 | Tie flange limit differed between documents; tight nailing beside a brace. | One figure (S6-7); hand nailing allowed there. | Closed |
| G-13 | Minor | 10 | "By hand only once the foot is in the sleeve" missing; braces and stakes not listed; box overflow. | Added and fixed. The lift itself is not drawn. | Closed |
| G-14 | Minor | 10 to 20 | Temporary braces as drawn leave no lane for the lift. | Text: braces of the middle posts run along the post line. The picture still shows them both ways. | Closed in text; picture **open: author** |
| G-15 | Minor | 3 | Copper tail "above grade" missing; counts could be read as per cage. | Added. One balloon still sits close to a label. | Closed |
| G-16 | Minor | 2, 4, 5 | How the paver is set, when the hole top is widened, how the base hangs, when the frame comes off. | One line each. | Closed |
| G-17 | Minor | 6 | Which way to adjust post length. | "High pier, shorter post; at the square bottom end." | Closed |
| G-18 | Minor | 12 to 25 | Tape, preservative, sealant, paint, grinder, tie wire, saw missing from lists. | Added. | Closed |
| G-19 | Minor | parts | Three look-alike screws. | Paragraph in the parts section; reminders in steps 7 and 14. | Closed |
| G-20 | Minor | 9 | Block screws can reach the bedding face. | "Check the back; file off any point." The eight positions are not drawn. | Closed |
| G-21 | Minor | 24 | Stagger not drawn. | Said in the step. | Closed in text |
| G-22 | Minor | 22 | Weakest picture: the hurricane tie is drawn as flat plates. | Not redrawn. The maker's figure is in ESR-2613 (`references/code_reports/`). | **Open: author** |
| G-23 | Minor | 26 to 28 | Clamps and splices not drawn; end caps a step early; lug torques and live leads missing. | Caps moved to step 28; torques and two live-lead warnings added. No clamp detail drawn. | Closed in text; picture **open: author** |
| G-24 | Minor | 7, 12 | Moisture check only at cutting. | Repeated at step 12, for every piece drilled from there on. | Closed |
| G-25 | Minor | bolt table | "Add a washer, never leave it loose" and the spare bolts missing. | Added. | Closed |
| G-26 | Minor | 9, 12 | Piece E has three names. | Said once in step 9 and again in step 12. | Closed |
| G-27 | Minor | several | Label faults that change no number. | Off-picture and over-the-box faults are now caught by the build; other overlaps are not. | Partly closed |
| G-28 | Minor | 14, 23 | "Seen from the south" true for one line; block position across the beam not stated. | "Centred on the beam top" added. The step 14 caption is unchanged. | Partly closed |
| G-29 | Note | 18 to 20 | If the engineer asks for tight brace joints, the order of steps 18 to 20 and the hole size change. | The guide is regenerated from the parameters; re-issue after the ruling (S6-1). | Open: engineer |
| G-30 | Note | all | Colour legend not followed everywhere; drawings not listed. | Drawings listed before step 1. Legend exceptions remain (new rebar and the mast are grey). | Partly closed |

The guide's corrections change no member, joint or load path. They were checked by the author against the same tables the
reviewer used, by the tests, and by looking at the corrected pictures; they have not been reviewed again.

## Round 7: sourcing guide and the changes made with it

One reviewer (2026-12-29), given the bill of materials, `docs/sourcing.md`, `bom/sourcing.csv`, `design/sourcing.toml`, the
changed documents and guide pictures and the folder `references/`; not the author's research notes or conclusions. Verdict:
**no blocker; three major, thirteen minor, four notes.** Checked and found correct: the gauge, size, fastener count and
finish of the MPB88Z, MSTA36Z, H10AZ and SDS25412 against their code reports; the IronRidge torques, clamp ranges and part
numbers against the maker's catalogue and cut sheets; the Simpson, FastenMaster, Staubli and Tigo part numbers; the
grounding clamps and the surge protector against their data sheets; the bill's arithmetic; the 1-1/4 in guard conduit; that
no instruction for the old 4-1/2 in wood screw, the stopper sleeve or the 1 in guard conduit remains. Not checked: pages
that refused the reviewer (Portland Bolt, both MPB88Z sellers, the Heyco catalogue), about a dozen linked seller pages, the
AWPA retention figures, the products marked "not verified" one by one, and most prices.

| ID | Severity | Finding | What was done |
|---|---|---|---|
| R7-1 | Major | The lag-screw entry accepted 2-1/2 in of thread; the L-foot rating and the calculation are for 3 in | The author's relaxation was wrong and is reversed: 3 in of thread is a must-have, and a lag with less is under "do not accept" |
| R7-2 | Major | The rated screws at the post tops go into UC4B posts with no corrosion warning; the post entry accepted ACQ at 0.60 pcf, above the limit of the screw's code report | Screw entry carries the limit (ESR-2236 section 4.2: ACQ-D to 0.40 pcf); the post entry asks for a copper azole treatment and excludes ACQ; the question to Simpson is M-8 |
| R7-3 | Major | The guide said the post base's screws are not made in stainless; the 3 in screw is (SDS25300SS) | Corrected in the guide and in M-8: the base is not listed in stainless, its 3 in screw exists in stainless, the 4-1/2 in screw does not; whether the stainless screw may be used in the base is a question for Simpson |
| R7-4 | Minor | "No rated value is claimed" for the 4 in wood screws hides that the beam and block rows read the screwed plies as one piece; the shorter screw holds the third block ply by 1 in | The entry's reason now names that reliance; `docs/assumptions.md` gives the 1 in hold and the ratios with the plies acting alone |
| R7-5 | Minor | The bill said 1 % copper for the preservative, the guide 2 % | 2 % (AWPA M4) in both |
| R7-6 | Minor | `electrical.md` asked for receivers of "at least 18 A", the guide for the maximum circuit current | One figure, computed, in both |
| R7-7 | Minor | A 2x4 form makes a 3-1/2 in pad and costs 1/2 in of cover on the bar tops | Form 3 in deep, in the guide entry and in build step 3 |
| R7-8 | Minor | Casting the pads was in no step and its concrete in no row | Bagged-concrete row in the bill; step 3 says to cast the pads a week ahead. The bollards' footing concrete stays in the bollard entry's text, not in the bill |
| R7-9 | Minor | The bolt entry gave exact counts without saying that spares are extra | Entry repeats the instruction to order two spare of each length |
| R7-10 | Minor | The bill asked for detectable warning tape; the proposed product was not | A detectable tape is proposed; the non-detectable alternative is dropped |
| R7-11 | Minor | The splice was described as coming with its own screws; it has none | Description corrected |
| R7-12 | Minor | The proposed pad strip is mostly SBR, which the entry itself rejects | Pads are cut on site from EPDM roofing membrane; no SBR product is proposed |
| R7-13 | Minor | The wire-clip range came from the more generous of two figures by the same maker | Entry says the maker's figures differ and to try one clip on the owned wire first |
| R7-14 | Minor | The second stop contact was "any product" with no listing or rating asked for | "Only an equal", with a listing and the rating of the inverter's shutdown circuit as must-haves; M-9 asks EG4 |
| R7-15 | Minor | Leftover "Type 2" wording for the surge protector in `electrical.md` | Uses the bill's wording |
| R7-16 | Minor | The pad had no number on the step-4 picture | Labelled |
| R7-17 | Note | Step 9 still said to file off a screw point; a 4 in screw cannot show | Reworded as a check that the right screw was used |
| R7-18 | Note | A Cantex part number was not the one in the maker's catalogue | A53BE12 and A53BC12 |
| R7-19 | Note | "16 ea" of end caps sold as pairs can be read as 16 pairs | Entry and bill say caps, and how many pairs that is |
| R7-20 | Note | Two category headings appeared twice | Entries are grouped by category before printing |

The corrections above were made after the review and checked by the author (regeneration, the tests, the pictures of steps
3 and 4 looked at). They have not been before a reviewer.

## Changes made by the author outside a review finding

- **Seventh screw at the post tops: withdrawn.** With six screws the joint passes only if the screws are given the 0.7
  wet-service factor (shank under 1/4 in); with 0.4 it is at 1.10. Before round 3 the author added a seventh screw in a
  staggered pattern so that it passed either way. The round-3 reviewer showed that pattern broke the maker's spacing rule in
  the rafter (S3-1). It was removed, and the question is listed as open instead.
- **Screw lines moved in.** After round 3 the two screw lines went from 2 in to 1-1/2 in either side of the post centreline,
  to lower the moment the group attracts (S3-2). This was checked in round 4.
- **Screw to beam-bolt clearance on the north posts.** A fit test written for the screws found the lowest screw 0.85 in above
  the upper beam bolt. Beam bolt spacing went from 5 to 4-3/4 in and the screw pattern up 1/8 in: now 1.1 in.
- **Reproducible drawings.** The DXF files differed from run to run (one section was written in random order). Fixed, with a test.
- **Sourcing research (before round 7).** Looking up real products changed the design's bill in these places; round 7
  reviewed them. The laminating screw became one 4 in structural wood screw for the plies, blocks and blocking (the
  4-1/2 in size first listed is not made). The retail paver under each rebar cage became a site-cast 16 x 16 x 3 in pad
  (retail pavers are 2 in). The conduit guard at the posts went from 1 in to 1-1/4 in Schedule 80 (four wires overfill
  1 in). The end clamp is the current IronRidge part, without stopper sleeves (discontinued). The 8x8 posts are specified
  surfaced to 7-1/2 in, which is what the post base takes. Prices were corrected to the pages read, and the estimate rose
  from about $37,800 to about $43,000.
- **L-foot lag thread: relaxed, then withdrawn.** While writing the guide the author accepted a lag with 2-1/2 in of
  thread, on a withdrawal figure of the author's own. The maker's rating is for 3 in (R7-1). Reversed.

## Open items

The open items, sorted by who has to answer, are kept in one place: [open_questions.md](open_questions.md). Answers are
recorded there with their date. A finding in the tables above that is marked open stays open until its line there is answered.
