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
- Rounds 8 to 10 and 12 are the independent reviewer's own reviews of the design and of the study. Rounds 11 and 13 (2026-12-29 and 30) are the author's answers, each
  with two reviewers for the changed work. **Round 13 withdraws round 11's preference for option A.** See [Round 13](#round-13-2026-12-30-corrections-after-round-12-and-an-open-frame-on-hinged-bases).
- Round 14 is the independent reviewer's. Round 15 (2026-12-30) is the [parking study](study/parking/comparison.md) and its reviews. Round 16 (2026-12-31) is the layout followed since, K22X.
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
| Round 8 to 10, decision review and framing trials | see the rounds | Hold on construction; trials now stored as code |
| Round 11, frame, loads and study | 6 major, 6 minor, wording | **The filed design fails with wind on its framing; no alternative is ready.** The study's first conclusions were wrong in three places and were corrected: option A has the most reserve, one-sided diagonals do not work, and the reliance on base twist is a range. See round 11 below and the [study](study/comparison.md) |
| Round 11, access study | 2 major, 3 moderate, 2 minor | Every opening reproduced. The drawing no longer calls a bay passable without driving room |
| Round 15, parking study: frame (twice), and parking, cost and field sheet | 7 confirmed, then 6 on the corrections; 10 on parking and documents | The first version of F15 failed a check that had not been run (post splitting at the beam bolts). Joint redesigned. **All rows of F15 are at or under 1.00 again, but the post base is estimated at about 1.1 while the cleats have play. Open before building** |
| Round 16, K22X: 22.5 degrees with crossed bracing | 6 confirmed | Strength result stands (highest 0.90). Outer diagonals were too slender without a tie; tie added. **Not looked at again since** |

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
| S5-4 | Minor | "The maker's standard three-term sum" has no source in `references/`: ESR-3050 has no combination rule. | Documents and AGENTS.md now call it this design's reading of the usual straight-line rule, and list the question for Simpson. | **Closed 2026-12-31:** the rule is in Simpson C-C-2021 p. 81, footnote 9. Before: open, maker (Simpson's written rule for combined loads on an MPBZ) |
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

## Round 8 (2026-12-29) — decision review

**Keep the two-canopy concept for design development. Hold structural orders, excavation and construction.**
Three independent AI reviews covered the frame, electrical and production calculations, and selected build details.
The lead repeated the wind and energy sensitivities below. This was a desk review, without a site visit, professional
approval or a complete second pass through the guide pictures. The [decision register](open_questions.md) gives the
options. No input, rating or owner decision changed.

### Wind and foundations

**S8-1 — wind on exposed framing (open, E-9, E-14, E-18).** In [frame.py](../canopy/frame.py), north-south
wind loads the sloping roof. Only east-west wind includes separate drag on exposed members. The following are
independent stress tests of the present model, each starting from the design as filed, with tight joints and the
worse of both post stiffnesses. They illustrate sensitivity. The PE must set the actual load cases.

| Change tested | Highest MPB88Z three-term sum | Other result |
|---|---|---|
| None | 0.894 | Play in both directions gives an estimated 1.30 separately |
| Raise the fraction of full drag on sheltered rafters from 0.30 to 0.50 | 1.032 | Interior beam bolts 1.049, splice strap 1.010, screws between plies 1.018 |
| Add direct north-south drag on all posts only, using the east-west member coefficient | 1.028 | D+0.6W180CA governs at both stiffnesses |

To repeat the first change, run `design.run` with only `design_criteria.ew_shielding_factor` changed to 0.50.
For the second, before solving each spring model, apply uniform global FZ to every post in every north-south
wind case. In lb/in use `qh_psf * G * ew_cf_member * post_w / 144`, positive for 0 degrees and negative for
180 degrees. This assumes fully exposed posts and adds no beam or brace drag. Envelope the reactions with
`design._base_env`. Do not add these ratios to the play estimate. A combined analysis needs compatible reactions
at each post, including the load passed to the pier. Separately, the horizontal resultant table in
[structural calculations](calcs/structural.md) says positive south where [loads.py](../canopy/loads.py)
reports positive north. The frame uses positive Z south (W-6).

**S8-2 — the pinned model has limits (open, E-1 to E-5, E-7, E-13).** The base still restrains rotation about
the post axis (`RY`). The pinned run does not demonstrate the consequences of losing that restraint. The play
estimate in [assumptions](assumptions.md) also puts 555 lb on a post-top screw against 392 lb allowable
(1.42 in that linear estimate). Review the base and screw group together. At the strapped joint, if the PE requires
0.4 in place of 0.7 across the green post, simple capacity scaling puts the interior beam bolt row at
0.8655 × 0.7 / 0.4 = 1.51. This is a sensitivity pending the joint classification.
The dry pier uplift ratio without friction is 2,698 / (0.6 × 3,915) = 1.15. The 4.99 ft depth in the old E-7
comparison was for pinned bases. The current spring comparison is 4.30 versus 5.75 ft.

### Panels and energy

**P8-1 — mounting evidence (open, M-6, M-10, W-7).** [Parameter validation](../canopy/params.py) treats two
mounting-hole spacings as bounds of a continuous clamp zone. The [Aptos manual](../references/datasheets/Aptos_M10_single_glass_installation_060925.pdf)
pp. 3–4 recommends quarter points or system approval, prints an impossible interval with identical endpoints
and identifies other test hardware. The design uses 381 mm from the end versus a nominal 477 mm quarter point.
Neither location is established here for this assembly. Verify design loads in both directions (43.83 psf down,
40.39 psf up), torque, bonding and the L-foot on timber. Step 25 offsets the lag from the rail centre, but
[the fit test](../tests/test_fit.py) checks the centre. Moving rails without checking the lag paths could create a clash.

**P8-2 — revision and energy (open identification, O-16).** The [later sheet](../references/datasheets/Aptos_DNA-120-BF10-460W_datasheet_Ref01052026.pdf)
p. 2 gives 41.60 V open circuit versus 41.18 V in the design for the same model designation. Keep the purchased
modules and identify their revision before relying on either sheet. With the filed inputs, `solar.simulate` reproduces
27,205 kWh/year. Changing only `bifacial=False` gives 25,421 kWh/year. The 1,784 kWh difference shows what
storage shading could put at stake. Neither case predicts metered savings or accounts for curtailment.
The 27,260 kWh tilt-table figure excludes tree shade by design.

### Buying and building

**B8-1 — wheel paths (open, O-6).** From the [set-out](assembly.md), at the projecting pier tops the opening
between post lines at a bent is 102½ − 30 = 72½ in. Along a post line it is 141 − 30 = 111 in.
Across the lane it is about 196 − 30 = 166 in before bollards. Post clearances alone overstate usable space.
Changing only `frame.clear_height_in` from 90 to 96 in in `design.run` raises the tight base ratio from 0.894
to 0.952 and the worst play estimate from 1.30 to 1.33. It leaves the wheel openings unchanged.

**B8-2 — quantities (open, O-7, W-4).** Per colour, two home runs are 302 ft and two are 327 ft.
Even the shortest pair exceeds a 500 ft reel. [The take-off](../canopy/electrical.py) divides total footage by
reel length, and the BOM prices only the shortage. The stated trench limits are aggregate estimates.
For the vertical bars, 128 × 61½ in gives 656 ft installed. The BOM prices 672 ft, while 43 whole 20 ft bars
require buying 860 ft (another $178.60 at the estimate rate). The cage-pad concrete excludes bollard mix.

**B8-3 — field checks (open, W-1, W-7).** A 24 in cut cannot leave 24 in above the conduit.
Step 18 already requires minimum screw spacing. Two marks each within ⅛ in can still be ¼ in too close.
Use the actual minimum as the acceptance check.

**D8-1 — electrical decisions (open, M-5, M-10, A-3, W-7).** The [inverter manual](../references/datasheets/EG4_FlexBOSS18_user_manual_v1.1.3.pdf)
start-up procedure calls for 120–440 V. Establish how that applies before tracking on a cold morning.
Four nine-panel strings would leave four modules unused. The Aptos manual pp. 1–2 and model table need
reconciliation with the unfused design. The assembly voltage expectation also depends on receiver state.
See [Tigo voltage testing](https://support.tigoenergy.com/hc/en-us/articles/12367980351379-TS4-F-TS4-2F-String-Voltage-Testing-and-Troubleshooting)
and [transmitter group separation](https://support.tigoenergy.com/hc/en-us/articles/360034793973-Design-Essentials-for-Rapid-Shutdown-using-TS4-F-MLPE).

**D8-2 — interconnection (open, A-4, W-6).** Effective July 20, 2026, [Ohio rule 4901:1-22-06](https://codes.ohio.gov/ohio-administrative-code/rule-4901%3A1-22-06)
uses export capacity for the Level 1 size test. The two inverter nameplates alone do not settle the review track.

## Round 9 (2026-12-29) — self-build framing options

**Concept study only. No change to the drawings, instructions, load ratings or construction hold.**
The aim is a repeatable frame the family can erect with farm equipment and have checked by relatives with
civil engineering experience. Keep both canopies, the roof geometry, the eight above-ground posts per canopy
and the outdoor lane. The important trade is access under each roof.

### S9-1. Separate equipment stalls (preferred for further analysis if the access works)

Plan view of **one** canopy. An X on an edge represents a vertical braced plane. The roof also has independent
diagonal bracing over each bay. The panels and rails carry no assumed diaphragm shear.

```text
                         NORTH
             open         X          open
          +----------+----------+----------+
          X          X          X          X
          X  stall   X  braced  X  stall   X
          X          X   bay    X          X
          +----------+----------+----------+
             open         X          open
                         SOUTH
```

Equipment enters from the high or low side in either outer bay. There is no through route east-west under
the roof. Treat the middle bay as lost for equipment and check maintenance access. The open lane between
the canopies remains. This option trades the existing short knee braces for a much larger number of long
diagonals and demanding end connections. Long diagonals also shade the backs of the modules. The benefit
is a direct path from the roof to the footings in both directions even if the bases provide no twist restraint.

**Calculation experiment.** Start with [frame.build](../canopy/frame.py) using spring bases, both post stiffnesses
and both knee-brace sets idle. Release base RY. Apply round 8 post drag and give sheltered rafters full drag.
Add two crossing pin-ended axial members between opposite corners of each marked plane and each roof bay,
using the model post base and top nodes. Leave crossings unconnected. Release local Rx at one end of every
diagonal including idle braces, as recommended in independent review, to avoid artificial torsion.
Use the existing east-west brace section as a stiffness reference only. Vary its axial area while keeping the
modulus fixed. Envelope all frame combinations. The figures use the project's three-term interaction reading.

| Effective axial stiffness per diagonal vs reference | All reaction through post base | Separate brace anchorage, post base only | Peak net uplift at one pier | Peak horizontal movement at a post top |
|---|---:|---:|---:|---:|
| 100% | 0.736 | 0.302 | 3,703 lb | 0.037 in |
| 25% | 0.742 | 0.326 | 3,649 lb | 0.128 in |
| 10% | 0.800 | 0.384 | 3,539 lb | 0.291 in |
| 5% | 0.928 | 0.577 | 3,377 lb | 0.519 in |

The first ratio assigns all support forces to the base at an ideal common point. The second assumes brace
anchors deliver force directly to the same concrete at that point. Subtracting the brace end forces reproduced
the first post segment's end forces independently. **Both cases put the entire reaction into the foundation.**
Neither gives a connector detail. Real offsets, anchor spacing, concrete breakout and local post forces matter.

**S9-2. The present footings cannot be carried over on these figures.** Peak uplift uses 84% of the
4,391 lb assumed resistance, including soil friction. It exceeds the 2,349 lb allowed from dry concrete weight
alone by 58%. Peak resultant shear is about 1,753 lb. Even ignoring base moment,
[the project's embedment calculation](../canopy/foundation.py) with that shear at the existing pier top and
without doubled lateral resistance gives about 7.3 ft versus the present 5 ft. This is a warning, not a depth
specification. Compare enlarged isolated foundations with a reinforced concrete tie between loaded footings.
Check buoyancy, actual soil, frost, simultaneous overturning and uplift, reinforcement and the wheel paths.

**Limits.** The new diagonals have ideal joints, carry both tension and compression, and have no added wind
or self-weight. The old knee-brace wind allowance remains. Reducing stiffness does not simulate slack or buckling.
A rod or cable X needs a separate tension-only analysis in both wind directions. No actual diagonal stock,
anchor, crossing, collector, post-top connection, erection stage or fit has been verified. Retaining active
knee braces changes the force distribution. Do not retrofit the sketch over the current frame or remove
braces from it. See O-17 and W-8 in [open questions](open_questions.md).

### S9-3. Preserve access across all bays (alternative for development)

Use paired load paths on both faces of the posts to reduce the eccentricity of the long-side braces.
Compare a repeatable bearing or rated steel connection at the brace ends with the current bolts. Model
each face separately, including uneven engagement, wet timber shrinkage and the actual clearance. This needs
new beam seats, fastener layouts and checks at the rafter seats. It preserves more access but has no verified
capacity yet. The closer holes alone still leave estimates above 1.00.

An extra bent is a poor first choice. The trial fitting four equal bays into nearly the same length needed
shorter north east-west braces and a changed north-south connection. It cut between-pier wheel clearance
along the row to 75 in. The reduced-torsion trial alone exceeded 1.00 with play even at half clearance.
Adding piers or deepening them alone does not resolve the steel base interaction.

## Round 10 (2026-12-29) — open access and the farm auger

**Develop C first if the equipment fits. Keep A as the comparison.** The owner prefers travel in both directions
if the work and cost are reasonable. The farm has a backhoe and skid steer with a 36 in auger. The auger size
does not determine the foundation design. These trials leave the adopted design and construction hold unchanged.

### S10-1. What can pass under the roof?

All widths below are inches. Wheel clearance is between the exposed concrete faces across one bent.
The other columns are the maximum width of a rectangular load on a single straight east-west path.
They include the knee braces. They allow **no** room for steering, uneven grade, hardware or construction
tolerance. A vehicle with a narrower cab needs a separate profile check on a common centreline.

| Rafter stock | Exposed concrete width | Wheel opening | 7 ft tall | 7½ ft tall | 8 ft tall |
|---|---:|---:|---:|---:|---:|
| 12 ft, current | 30 | 72.6 | 72.6 | 70.5 | 66.1 |
| 12 ft | 36 | 66.6 | 66.6 | 66.6 | 63.1 |
| 12 ft | 22 square | 80.6 | 78.8 | 74.4 | 70.1 |
| 14 ft | 36 | 88.7 | 88.7 | 88.7 | 85.2 |
| 14 ft | 30 | 94.7 | 94.7 | 92.6 | 88.2 |
| 14 ft | 22 square | 102.7 | 101.0 | 96.6 | 92.2 |

For each side take the larger of half the concrete width and the brace reach at the top of the load
(the [proposal calculation](../canopy/docs.py), function `ns_reach`). Subtract both from the post spacing.
The post lines move from 102.56 to 124.73 in apart with the longer rafters. At 8 ft the south brace projects
21.51 in and the north post face 3.75 in. The original **south entry is still only 7½ ft high**.
A wider aisle does not raise it. The outside lane and north entry are separate paths.

The smaller tops on a 36 in shaft are clearance studies only. The transition, frost and water exposure, cage,
base edge distances, placement tolerances and concrete strength all need verification. A nominal 36 in bore
also leaves no allowance for the outside of a 36 in form. Verify actual bore and depth with the equipment
available. The original 60 in embedment plus 6 in gravel requires 66 in of excavation before any redesign.

**Equipment check (O-18).** Interpreting the owner's “2410T” as the [New Holland T2410](../references/datasheets/New_Holland_T2410_dimensions_p1.png),
the maker gives 71.6 in minimum width on R4 tires, 91.4 in to the rollover bar and 88.25 in to the cab.
Use the upright rollover protection. At 91.4 in the current layout admits a 69.4 in wide rectangle. The
narrower upper structure of a real tractor may help, but only 0.96 in total would remain between the piers
at the stated minimum width if the tires use that width. The south beam is 1.4 in too low for the bar.
With 14 ft rafters and 36 in exposed rounds, 88.6 in is available at that height, leaving 17.0 in total
at minimum width. An 8 ft high by 85.2 in wide rectangle leaves 13.6 in total width and 4.6 in overhead
relative to the tractor dimensions. These are geometric differences, not operating allowances. Check the
actual loader, implements, tires, rollover protection, grade, approach and steering before relying on them.

The [Cat 420F](../references/datasheets/Caterpillar_420F_AEHQ6846_00.pdf) is about 91.4 in wide in the
reference configuration, with buckets up to 95 in in the table. Transport height is 11 ft 9 in with standard
stick or 11 ft 11 in with extendible stick. Keep the outdoor lane clear for it. Housing it would require
a different building envelope and wind review. The owner identified it as optional.

### S10-2. The cost of space, across both canopies

Running [the BOM](../canopy/bom.py) in memory with the wider trial below gives the following changes against
the committed estimate. Both retain the same unverified unit prices and the original depth.

| Item | Change |
|---|---:|
| Rafter stock and one extra line of blocking | +$489.60 |
| Blocking screws | +$78.00 |
| Foundations, including 25.8 instead of 18.0 yd³ of ready-mix | +$1,481.40 |
| Subtotal | +$2,049.00 |
| If the entire auger rental allowance can be removed | +$799.00 net |

This is the cost of widening the current layout with full round piers. It is **not** the premium over A.
The model still prices form tubes at the old rate. It omits fuel, wear, extension needs, changed cages,
any added depth and the lateral redesign. Using the same shafts for two alternatives cancels that rental
saving in their comparison. Backhoe availability helps with access and excavation but does not establish
lifting capacity or a safe erection method.

For scale, A in round 9 replaces the knees with 36 long diagonals across both roofs and walls. C with a
second matching beam and brace line would add 36 beam plies and 16 more short braces to the original frame,
plus 12 roof diagonals if each roof bay has an X. Duplicating just the beam and east-west brace stock from
the current cut list costs about $2,150 before spares, blocks, hardware or roof bracing. A requires its own
anchor and foundation estimate. B uses the transverse frames for bracing and loses east-west passage.
It must still resist long-side wind without blocking entrances. None has a complete comparable price.

### S10-3. Wind still governs

The 14 ft trial kept 22.5 degrees, the panel field, beam setback and 90 in south clearance. The exposed
rafter ends project about 8.4 in along the slope beyond the modules at either end. Check weathering and drag.
The following are screening results using both torsion runs.

- With 168 in rafters and 36 in piers alone, field and bent rafter interaction rose to 1.269 and 1.081.
  Trial blocking at 43, 78 and 121 in along the rafters and nominal quarter-point rail positions (477 mm)
  brought these to 0.832 and 0.794. The 14 existing fit tests passed for the revised geometry. The rail
  position still needs M-10 and actual lag offsets. The tight spring base was 0.986 and the play estimate
  reached 1.352. **This layout is not a solution on its own.**
- The normal frame code spreads the panel load over the full rafter. For the longer rafters, restrict each
  distributed roof load to the panel field, preserving its resultant and windward/leeward split. Leave timber
  self-weight alone. With the round 8 post drag and a 0.50 shelter factor the field and bent rafter ratios
  were 0.937 and 0.949. The tight spring base reached 1.164. The north post, drift and beam connections
  also exceeded 1.00. The revised footprint is still an approximation of transfer through the rails.
- Adding only ideal crossed diagonals between the post tops in each roof bay reduced that base figure to
  1.087 but raised the beam splice transfer screws to 1.611. The roof now sends force into joints intended
  for a different distribution. This rules out a simple roof brace retrofit. No load was assigned to the
  panels as structural bracing. These ideal diagonals intersect the rafters, blocking and each other.
  They require a separate mounting plane and checks for the resulting offsets.
- A separate exploratory model mirrored the long beams and braces inside the post lines, freed base twist
  and took no shelter credit. Even with ideal roof crosses and tight joints the spring base reached 1.29.
  The model used ideal links, the original distributed pressure convention and omitted new member weight and
  drag. East-west wind still entered at the outer beams. This is a different loading scenario from the two
  above. A direct copy of the bolt pattern clashes. The two beam centrelines are 12 in apart across the
  slope, shifting bolt elevations by 4.97 in. With 4.75 in between bolts the nearest axes are only 0.22 in
  apart for 0.75 in bolts. Both beam seats and fastener patterns need redesign.
  A numerical release of bending in that model is
  not evidence that an installed base can be treated as a pin. A centred single-line trial produced a singular
  model and supplied no usable result.

**Decision.** The space is attainable geometrically. Simply buying more of the present hardware has no
demonstrated benefit sufficient to justify the labour. For C, compare a purpose-designed braced timber frame
with documented base rotation behaviour and connections carrying roof forces directly to each braced frame,
against the long diagonals and concentrated foundation forces of A. Include gaps, torsion, both wind directions,
real connection offsets, the effect of the equipment on wind flow and rear-side light, and temporary stability.
See O-17, O-18 and W-8 in [open questions](open_questions.md).

## Round 11 (2026-12-29) — design development after the hand-over

The hand-over asked for the trials of rounds 8 to 10 as repeatable code, one defensible wind loading, and a comparison of the open
frame (C) with braced stalls (B, A). The result is [study/comparison.md](study/comparison.md), regenerated by `python -m canopy.study`.
**No option passes with adequate reserve. The construction hold stays, and no option was detailed:** the bill of materials, cut lists,
drawings, STEP model and build guide still describe the design as filed and now carry the hold.

### What was done

- The trials are stored variants ([design/variants.toml](../design/variants.toml)). All the reported figures come back (post base within 0.001), except the
  mirrored-beam trial of S10-3: 1.32 here against "about 1.29", because its description leaves the model open.
- Wind on the framing (S8-1) is a model option and part of the loading adopted for development. On it the filed design has 10 rows
  above 1.00 and the post base at 1.42. The filed figures on the filed loading are unchanged (0.894; play 1.30).
- [canopy/access.py](../canopy/access.py) works out vehicle clearances and draws them ([A1_access](../cad/drawings/A1_access.png),
  [wide trial](study/A1_access_c_wide96.png)).
- The sign heading and the interconnection text of W-6 are corrected (S8-1, D8-2).

### Where the author departs from rounds 8 to 10

| Point | Earlier rounds | Round 11 |
|---|---|---|
| North-south wind | Posts only (S8-1) | Posts, both beam lines and knee braces. Posts alone are less than half of it |
| Height-to-depth ratio | Filed frame just above 1.0 (E-14) | 96 in clear takes it to 1.04 to 1.07, further outside Fig. 27.3-4. Raising the frame is not free (E-18) |
| East-west drag at the beam lines | All of it | The posts' share acts along the posts |
| Round 9 stalls | Ideal X in every bent from the post bases to the post tops | One real 6x6 per plane. It works only on the posts' centreline and anchored to the pier; the round 9 figures assumed both without saying so |
| Middle bay | Counted as an open stall | Not enterable from the south with a T2410 while the east-west knee braces stay (W-9) |
| Mirrored beams and braces (S9-3, S10-3) | A route for C | Does not help C on this loading: north-south wind governs (post base 1.78) |
| Cost of C | $1,115 over the filed design | The same arithmetic, but not the price of a working C, which was not found |
| Cat 420F bucket | 95 in | 95.47 in by the sheet's millimetre column (2425 mm) |

### Independent review of the frame, loads and study (F11)

One reviewer (separate AI agent, given the code and outputs) rebuilt the load totals and equilibrium by hand and ran the frame model
separately. Load placement, signs, equilibrium, rail reactions and the pier arithmetic were confirmed. The review changed the study's conclusions.

| ID | Severity | Finding | Status |
|---|---|---|---|
| F11-1 | Major | The post-base rows of the pier-anchored variants included the diagonal's own foot force: A was reported at 1.06 | Closed. Base rows use the base's own reaction, pier rows everything. A is now 0.63 |
| F11-2 | Major | Sway with the bases free to twist came from an arbitrary 1 % sideways stiffness of the rafters | Closed as a range (`..._twist_free` and `..._twist_free_grip`); the truth is open (E-3) |
| F11-3 | Major | Diagonals were modelled on the posts' centreline while the text described a lapped joint | Closed. Lapped variants added: post base 1.26 (B) and 1.33 (A). A one-sided diagonal does not work |
| F11-4 | Major | "Play" figures of the braced variants were not play estimates | Closed. Shown as "not evaluated" or "east-west only". The play of the diagonals' own bolts is not estimated |
| F11-5 | Major | Rows about knee braces that a variant leaves out counted as passes; joints of the diagonals have no rows | Closed for the count (`applies`); the missing checks are named beside the table and stay open (W-8) |
| F11-6 | Major | The 0.3 shelter on the far beam line is not defensible: the beams are 10 ft apart and at different heights | Closed. No shelter adopted; 0.30 kept as a sensitivity (E-18) |
| F11-7 | Minor | Edge wind on the diagonals left out; missing knee braces still charged | Closed. East-west wind still counts the missing knee braces (safe side, stated) |
| F11-8 | Minor | Uplift table used only the spring-base model | Closed. Worse of both base models |
| F11-9 | Minor | The paired variant was priced as if nothing was added | Closed. Not priced |
| F11-10 | Minor | "No base on the market carries the moment" overstated | Closed. Reworded: no base found carries the moment with the axial load and shear |
| F11-11 | Major | The hold was missing from drawings, tables, guide data and the electrical document, and the report ended without an error | Closed. All carry it; the report writes its files and then exits with an error while the hold stands |
| F11-12 | Minor | The two rafters of a bent pair are assumed to share equally; the rails load the inner one of an end pair more | Open: engineer (E-20). Applies to the filed design too |
| F11-13 | Wording | Nine statements (unlike wind figures compared, unbraced post lengths, pier area, diagonal weight and others) | Closed |

### Independent review of the access study (A11)

A second reviewer recomputed every opening with separate code from the member coordinates: all agreed.

| ID | Severity | Finding | Status |
|---|---|---|---|
| A11-1 | Major | The drawing called the middle bay "fits" though no driving room is left | Closed. Three states: passes with driving room, too tight to drive, does not fit. A test holds it |
| A11-2 | Major | "Works" rested on the tractor's minimum width without saying so | Closed in the text and on the drawing; measuring the tractor is O-18 |
| A11-3 | Moderate | The 2 % slope is not taken off the headroom | Closed by statement: clear height is to be held above the highest ground on the path. The fall of the site is not known (O-18) |
| A11-4 | Moderate | Headroom was printed where the vehicle is too wide to stand | Closed. Left empty |
| A11-5 | Moderate | A's end stalls were shown with knee braces it does not have | Closed. They have 18.9 in of side room left, not 1.6 |
| A11-6 | Minor | Closed paths still carried numbers | Closed |
| A11-7 | Minor | Labels, stall depth, stepped against box figures, the paired variant's geometry | Closed |

### Verification (2026-12-29, before commit)

| Command | Result |
|---|---|
| `python -m canopy.study` | 37 variants stored; 35 in one run, the last two (option A's sensitivities) added after it |
| `python -m canopy.report` | Exits with an error by design: 107 structural and 13 electrical rows pass on the filed loading, 10 rows are above 1.00 on the adopted one |
| The report again, other hash seed, separate folder | `docs/`, `bom/` and `cad/` identical, except the STEP files, whose internal numbering differs in a fresh write. The repository's STEP files are unchanged |
| `ruff check canopy tests` | Clean |
| `python -m pytest -q` | 119 passed (run in five parallel groups) |
| `python -m canopy.site`, `mkdocs build --strict` | Built, no broken link |
| `git diff --check` | Clean |

### What is not reviewed

The corrections above were checked by the author, by the tests and against the reviewer's own figures for the same cases. The reviewers did not look at them
again. The post-base ratings in section 7 of the study were read by a research agent; the author could not open the PDFs to check them, because the dev container has no PDF renderer (`poppler-utils`: please add it, AGENTS.md rule 8).

## Round 12 (2026-12-30) — independent check of the round 11 corrections

**Keep the construction hold. Defer the A/B decision.** The filed frame and wide C fail under the study's
adopted wind assumptions. The evidence for recommending A depends on how the frame resists twist.
The comparison needs a correction before the family gives up the middle bay or the east-west passage.

Three independent reviewers examined the frame, comparison and access. The lead repeated selected solves
in memory and checked the access intervals against the code. This review changes no design input, ruling,
model, generated file or manufacturer rating. It is a desk review. The alternative base PDFs in study section 7
remain unverified by the lead. See [open questions](open_questions.md) for ownership and status.

### What reproduced

With the [stored variants](../design/variants.toml), both post stiffnesses and the spring bases, taking the
three-term interaction directly from the foot of each post reproduced 1.422 for the filed design with adopted
loads and 1.574 for wide C. Both govern at D+0.6W180CA. The results for B and A with restrained twist
reproduced at 0.982 and 0.631. For the centreline anchor cases the sum of the post and diagonal end reactions
matched the total support reaction to numerical precision. This supports F11-1. The anchor itself has no design.

### F12-1. Omitted braces still resist twist (major, W-10)

[frame.build](../canopy/frame.py) represents a missing knee brace with one millionth of its area but its
full torsion constant. The member still connects rotations at both ends unless local Rx is released.
Physically absent members must contribute no stiffness. Keep the analysis of an installed brace with
clearance separate. These are post-base ratios with the study's wind loads held fixed to isolate the change.

| Study case | Round 11 | Remove the omitted knee members | Governing combination after removal |
|---|---:|---:|---|
| A, base twist restrained | 0.631 | 0.631 | D+0.6W180CA |
| A, free twist | 1.282 | 2.205 | 0.6D+0.6WW− |
| A, free twist with rigid grip at the top | 0.6305 | 2.376 | D+0.6WE+ |
| B, base twist restrained | 0.982 | 0.979 | D+0.6WW+ |

The 2.376 case governs at PS1_0 with full post stiffness, the 2.205 case at PN2_0 with reduced stiffness.
These are different restraint assumptions from the 0.631 case. The results do not establish the actual
stiffness of the base. Even the favourable cases retain the reported post-top screw problems and omitted
connection checks. The two free-twist runs do not support treating grip at the top as the cure.

**Reproduction.** For each variant use `study.variant_params`, `geometry.build` and
`frame.build(p, g, base_spring=True, post_j_factor=j)` for both j values. Before `analyze_linear`, delete
each member named in `meta.braces_ns` if `knee_ns_idle` and each in `meta.braces_ew` if `knee_ew_idle`.
For each removed KE member also remove its outboard foot node and stub. Leave beam-node wind unchanged
in this diagnostic. For every frame combination and each post take entries 0, 1, 2, 3, 5 of the first post
segment's global i-end force vector at the base and apply `design._base_inter`. Compare against a second
implementation releasing local Rx at one end of **only** the omitted braces. That gives 2.205 and 2.375
for A's free-twist cases, and changes B's free-twist result from 1.415 to 1.596. Changing the global flag
for B also changes the surviving braces. Adding the ideal roof crosses at full reference area to the deletion
trial still gave 1.860 for twist-free A and 1.581 for twist-free B without rigid top grip.

### Other structural and purchasing findings

| ID | Finding and required follow-up | Status |
|---|---|---|
| F12-2 | [frame.py](../canopy/frame.py) uses vertical rise for wall diagonal drag even for wind perpendicular to the diagonal's plane. The bent diagonal presents about 173 in of length versus 140 in of rise to east-west wind. The long-side diagonals present about 171 and 199 in versus 97 and 140 in to north-south wind. Their east-west edge contribution is missing. The east-west total retains drag from omitted knees and the summary omits the separately applied diagonal loads. Rebuild projected areas for both axes and check actual force and moment sums. | Corrected in round 13, awaiting the reviewer (E-18 stays open) |
| F12-3 | [design.py](../canopy/design.py) still derives post effective lengths from knee-brace elevations even where those braces are absent. The station check assumes straight moment diagrams between nodes despite distributed drag. Use actual restraint points in each axis and check interior extrema with concurrent forces. | Corrected in round 13, awaiting the reviewer |
| F12-4 | [study.py](../canopy/study.py) checks peak compression using the length of the largest absolute-force diagonal and a fixed duration. Check each wall member for combined bending, axial force, stability and shear by combination. A's WLN is 198.5 in, so the study's own stock rule gives 20 ft versus the priced 18 ft. Price removed knees by purchased cuts and spares. The quoted $72 difference between A and B has no decision value at this precision. | Corrected in round 13, awaiting the reviewer (W-4 stays open) |
| F12-5 | The offset pier transfer includes bending from vertical force but omits vertical-axis torque from horizontal reactions. At PS1_0 in the lapped A model for 0.6D+0.6W180CA the anchor term alone, (dz × Fx − dx × Fz) / 12, is −1,133 lb-ft with full post stiffness. Preserve signed moments through the pier check. In centreline A, WB1 and WLS share the PS1 foot, and WB1 and WLN share the PN1 top. Show how the hardware fits, including real offsets, splitting and slip. | Partly corrected in round 13: the shared top joint in A is not solved. Open, W-8, W-10 |
| F12-6 | Study section 8 asserts stability immediately after raising a braced bent while also saying erection stability is unverified. Withdraw the assurance until the erection stages, temporary restraints and release criteria have been checked. | Assurance withdrawn in round 13; the stages are still to be worked out. Open, W-8 |

### A12-1. The driving interval and the green drawing disagree (W-11)

In [access.py](../canopy/access.py), `drawing_shapes` uses the bare vehicle's midpoint even when green
is determined from the enlarged vehicle. For the wide C box profile at the west south entry, the drawn
centre is −134.168 in. The driving interval is −133.168 to −131.534 in, centred at −132.351 in.
The east end mirrors this. The path exists in the ideal geometry but the depicted centre misses it by
1 in. Export both intervals, draw the allowed swept path, and assert that every green centre is inside it.

The 2.67 in passage and 1.63 in south end-bay figures are **total available centreline ranges after
allowances**, not extra room on each side. The 77.7 in middle opening at roll-bar height applies to the
96 in case. Lowering the beam to 90 in reduces it to about 65.7 in. In the filed proposal distinguish
wood-to-wood spacing from the 72.6 in between projecting piers, clear headroom from brace obstructions,
and original-loading results from adopted-loading failures. Keep O-18 open for the actual tractor and grade.

## Round 13 (2026-12-30) — corrections after round 12, and an open frame on hinged bases

The author's answer to round 12. **The round 11 recommendation of A over B is withdrawn. The construction hold stays, and no choice between A and B
is asked of the owner.** Results: [study/comparison.md](study/comparison.md). This round is for the reviewer to check; the author's word that a finding is
corrected is not a review of the correction.

### Round 12 findings

The reviewer's figures came back exactly on the round 11 code before anything was changed: A 0.631 held, 2.205 free to twist and 2.376 with rigid grip;
B 0.979 held and 1.596 free.

| ID | What was done | Where to check |
|---|---|---|
| F12-1 | Parts a variant leaves out are not built at all, nor their nodes, loads or feet. An installed brace that is idle until its play is taken up stays a separate option | [frame.py](../canopy/frame.py), [test_round12.py](../tests/test_round12.py) |
| F12-2 | Wind on a member uses its length projected square to the wind, both ways, wall diagonals included. A test balances all loads and reactions in force and moment | as above |
| F12-3 | Post effective lengths come from the restraints that exist, each axis for itself. Moments are taken at the extremes inside each member with the forces acting there | [design.py](../canopy/design.py) |
| F12-4 | Every diagonal is checked by combination for bending, axial force, buckling and shear, and priced at its own length. Omitted knees leave the cut list with their spares. The A to B price difference is not used | [study.py](../canopy/study.py) |
| F12-5 | **Partly.** Pier moments keep their signs and the twist about the pier's axis is included; feet are placed where they clear the base. **The shared top joint of two diagonals in A is not solved**, nor splitting and slip there | study section 5; W-8, W-10 |
| F12-6 | The erection assurance is withdrawn. No bent of any option is claimed to be stable while it is raised | study section 8; W-8, W-12 |
| A12-1 | Green outlines are drawn from the allowed driving interval, both intervals are exported, and a test holds every green centre inside its interval | [access.py](../canopy/access.py), [access.csv](study/access.csv) |

### Results on the adopted loading

| Option | Post base, bases hold twist | Bases free to twist | Rows above 1.00 | Pier uplift / weight alone | Both canopies |
|---|---:|---|---|---:|---:|
| Filed frame | 1.42 | not run | 10 | 1.63 | $43,045 |
| C, filed kind of bracing | 1.57 | 1.59 | 18; 24 free | 1.03 | $44,160 |
| B | 0.95 | 1.54; 1.06 if the rafters grip rigidly | 1; 8 free; 4 with grip | 1.03 | $45,300 |
| A | 0.65 | **a mechanism on hinged bases** (1.94 and 2.03 on the bases' bending stiffness alone) | 1 | 1.05 | $44,080 |
| D, 8x8 No.1 posts | no moment base | designed for it | 0 of its own list | 0.86 | $73,530 |
| D, 10x10 No.2 posts | no moment base | designed for it | 0 of its own list | 0.85 | $83,308 |

- The figures differ from round 12's because loads, diagonal feet, effective lengths and pier moments changed as well, not only the omitted braces.
- A and B pass uplift only with skin friction from soil nobody has tested (E-7, O-3). Their post-top screws are at 1.48 and 1.36 even with the bases holding.
- **D** puts beams, braces and posts in one plane with fabricated steel joints, so the wind no longer turns the posts. All three bays and the passage pass for the bare
  tractor with the driving allowances. The highest row is the field rafter at 0.96. It costs about $30,000 more than the filed design at a guessed $7 per pound of steel.
- **D's reserve is limited.** With wind on every rib one row reaches 1.07 with 8x8 posts (none with 10x10); No.2 8x8 posts fail at 1.28; if one of the two post-head bolts takes
  all the load, that joint is at 1.12 (8x8). Embedment is at 0.74 with the doubled soil pressure and 1.03 without.

### Independent review of the corrected model

One reviewer (separate AI agent, given code and outputs) re-solved the frames with its own code. It confirmed the F12 corrections, with F12-5 partly done, and showed the
mechanism directly: under 1,000 lb east-west on hinged bases A moves about 47,000 in, B 1.11, C 1.08 and D 0.18.

| ID | Severity | Finding | Status |
|---|---|---|---|
| N13-1 | Major | A diagonal's foot moved clear of the base raises pier uplift above the pier's own weight | Closed in the model; the result is reported. Uplift now rests on E-7 |
| N13-2 | Moderate | A's free-twist ratios charged the diagonal's force to the post base | Closed: 1.94 and 2.03 are the base alone |
| N13-3 | Moderate | Two different answers for the same pier embedment | Closed: one row in the study, from shear and moment acting together. The report on the filed design keeps its own two rows |
| N13-4 | Moderate | Second-order sway was checked for D only | Closed: a counted row for every variant, limit 0.10. B free to twist is at 0.143 |
| N13-5 | Minor | D called the only option not resting on an unpublished property | Closed: reworded to the limits checked |
| N13-6 | Minor | Wrong sentence on floor space in the proposal | Closed |
| N13-7 | Minor | Basis of D's extra cost not stated | Closed: the auger credit is stated |
| N13-8 | Minor | This section was missing | Closed |

### Independent review of D's joints

A second reviewer checked the steel joints three times. **The first set did not work; do not use any earlier drawing of it.**

| Pass | Findings | Status |
|---|---|---|
| First issue | Brace plates 1.1 in off the brace; joint could not be assembled; brace ends too near the bolts; no room for the hanger's bolts; head bolts too near the edge; base plate size inconsistent; rafters and beam ends in the same space; south post buckling length short; smaller errors | Redrawn. `open_frame.placements` now lists 51 distances and clearances and a test fails if one is short |
| Second issue | Upper bolt of the east-west post plate blocked by the tube (1.04 with one bolt); tube past the end of the saddle; welded ends treated as pins; hanger 0.07 in from the rafters | Redrawn: two tubes with a slot, longer saddle, lower hanger, welded end's moment counted |
| Second issue | Hanger nuts at interior posts cannot be retightened; the north-south brace needs shims | Open: listed as not checked in study section 9 (E-21) |
| Third check, narrow | Both bolts can be fitted. Bending of the post plate understated: 0.76 printed, 0.85 to about 0.95 found | Arm and working width corrected, plate made 1/2 in: 0.64. **Not seen by a reviewer** |

### Verification (2026-12-30)

| Command | Result |
|---|---|
| `python -m canopy.study` | All variants run; the six D variants were run again after the last plate change |
| `python -m canopy.report`, twice, different hash seeds | Exits with an error by design (10 rows above 1.00 on the adopted loading). Checksums of `docs/`, `bom/` and `cad/` identical |
| `python -m pytest -q` | 140 passed (one process per file) |
| `ruff check canopy tests`; `git diff --check` | Clean |
| `python -m canopy.site`, `mkdocs build --strict` | Built, no broken link |

Three tests of round 11 described behaviour this round replaced (the diagonal's foot sharing the base's support, the old embedment rows) and failed first. They were rewritten to the new behaviour.

### What is not reviewed or not done

- The last post-plate correction of D, and D's sensitivity runs with the redrawn joints.
- D's welds, prying, anchor rods and concrete breakout, tolerances, erection stages and temporary bracing. D's roof seats and ties are taken from the wide C frame, not run on D.
- For A and B: the end joints of the diagonals, their slip, and the pier anchors.
- The makers' PDFs behind study section 7: not opened by the author, for want of `poppler-utils` in the container.
- D's prices: guesses, no quote.

## Round 14 — Astra, 2026-12-30

Focused check of the revised handoff. The construction hold remains. No design inputs or owner decisions changed.
This review did not repeat the full sensitivity study or verify vehicle drawings.

| Finding | Evidence and disposition |
|---|---|
| F14-1 Lateral stability | With hinged bases free to twist, a horizontal test load distributed over the post tops confirms negligible east-west stiffness for A even with top grip. Reject that arrangement. D has finite stiffness in the ideal model. This does not establish that the rocking shoe or knee joints provide the modeled behavior. See W-10 and E-21. |
| F14-2 D gravity and geometry | The steel list totals about 2,337 lb per 8x8 canopy including shoes at supports. The frame uses timber density even for the east-west brace proxy and does not assign the individual steel weights. The 8x8 plane buckling lengths reproduce, but the south beam axis in the plane model is about 11 in below the 3D model axis (beam centre versus rafter axis). Open under W-13. |
| F14-3 D brace ends | The revised south plate ratio of 0.64 reproduces under the stated assumptions. The tube length in welded_end and plates exceeds the clear length in placements by about 1.24 in. End rotations can cancel in the fixed-end expression. Check partial and released saddle restraint too. The nominal socket has only 0.075 in each side before welds, coatings and tolerances. Open under W-13 and E-21. |
| F14-4 D cost | The hanger and east-west brace bolt allowances each count 36 per canopy. Each appears to require 24 beam bolts and 16 shared post bolts. The difference across both canopies is 16 bolts, about $144 at the study allowance. Open under W-13. |

## Round 15 (2026-12-30) — parking study: braced sheds entered from the north

The owner gave up drive-through access for practical tractor parking, simpler construction and lower cost. The author's answer is
[study/parking/comparison.md](study/parking/comparison.md), from `python -m canopy.parking_report`. Three reviews by two separate AI reviewers followed: the frame,
the frame again after its corrections, and parking, cost and the field sheet. They were given inputs and outputs, not the author's conclusions. None is a licensed engineer.
**The construction hold remains. The design as filed is unchanged.**

### Frame, first look

| Finding | What was wrong | Status |
|---|---|---|
| F15-1 | No splitting check on the posts at the beam bolts under east-west force: 1.30 as modelled, about 2 with the joint modelled right (NDS 3.4.3.3, one bolt row on the centreline near the post's end) | Joint redesigned: bolts in level slots carry lift only, cleats screwed to the beam bear on the post's sides. Holds only while the bolts stay clear of the slot ends |
| F15-2 | The end posts and beams worked as a stiff portal that three bolts cannot give (bolts at 6.2) | Corrected: hinge about the bolts, at the beam's real height |
| F15-3 | "Bases hold" was not run with rafters that give: post base 0.96 became 1.02 | Run added. Partition diagonals changed to 2x8 with two rows of screws, so that their foot sits lower: 0.98 |
| F15-4 | Bolts 2-5/8 in from the loaded beam edge, 3 in needed | Spacing 2-5/8 in, geometry factors applied, placement test corrected |
| F15-5 | Splitting at the diagonals counted the post's whole breadth, though the screws do not cross it | Only the breadth reached is counted. Longer screws east-west |
| F15-6 | The turning that tight post-top screws attract was left out | Runs and row added: 0.94 |
| F15-7 | East-west force left out of the rafter seats | Added: 0.80 |

### Frame, second look at the corrections

| Finding | What was wrong | Status |
|---|---|---|
| F15-8 | Green posts shrink away from the cleats (0.15 in a side). The reviewer estimates the post base at 1.10, the author at 1.08 | **Open before building** (E-22). Printed beside the row in the study; shims after drying |
| F15-9 | Cleat bearing assumed even pressure while the screws assumed a push 2 in off the middle: 2.06 | Corrected: full-height end, pressure on the part that bears: 0.78 |
| F15-10 | Slots had almost no spare length; a bolt that touches brings the splitting back (1.87) | Slots 3/8 in each way with a placement test that adds up the movements. Uplift on a slot is outside the NDS hole rules (E-22) |
| F15-11 | Post tops held, with rafters giving, was not run: 0.94 | Run added |
| F15-12 | Turning on the beam bolts not checked | Row added: 0.48 |
| F15-13 | Beam axial force taken 11 in too high | Added to the beam's moment: 0.77 |

The changes for F15-8 to F15-13 have not been looked at by a second person. Still open from both looks: side load on the piers without the doubled soil pressure needs about 7.9 ft
against 6.5 ft (E-7); turning held by the screws at the diagonals' ends; the MPB88Z on a 20 in square top (M-1); the code reports' PDFs could not be opened by the reviewer.

### Parking, cost, energy and documents

| Finding | What was wrong | Status |
|---|---|---|
| P15-1 | Room to get off was given as 29 in with the tractor partly inside a pier. Real figures: 24 in to the partition, 19 in at the piers. Bears on the choice between three narrow and two wide stalls | Corrected everywhere |
| P15-2 | A plank "at the nose stop" stops the tire, not the nose | Field sheet corrected, nose-to-tire measurement added |
| P15-3 | Cars were said to fit the width of F15; with the allowances they do not | Corrected |
| P15-4 | Field limits rounded up; no limits for the turn | Rounded down; radius and apron limits added; the turn is drawn |
| P15-5 | The sheet said "no digging" and asked for a hole | Test hole moved to later, on the engineer's word |
| P15-6 | Trees were said to cost winter sun; they stand north of the array | Corrected |
| P15-7 | The ground mount included auger hire that the canopies leave out | Corrected |
| P15-8 | Wrong question numbers; missing round 15 | Corrected |
| P15-9 | Drawings: wrong diagonal size, unclear boxes, crossed lettering | Corrected; joint sheet and J15 elevations added |
| P15-10 | L-feet over-counted, about $336 | Corrected |

## Round 16 (2026-12-31) — K22X: present tilt, ten posts, crossed diagonals

The owner prefers the steeper roof and gives up parking large equipment. A separate AI reviewer, not a licensed engineer, was given the code and results of K22X.
**The hold remains.** The corrections below have not been looked at by a second person.

| Finding | What was wrong | Status |
|---|---|---|
| K16-1 | The outer diagonals had no spacers but were checked as if they had three. Free over 115 in they are more slender than NDS 3.7.1.4 allows (77 against 50) | Corrected: both pairs are screwed to a spacer where they cross; own rows; a placement row for the limit |
| K16-2 | "Each foot takes half the push" is false. The south feet take about 16 %. The outer pair works by propping the tall north post, whose base then bends less | Text corrected |
| K16-3 | Losing an outer or a roof diagonal also takes the frame over 1.00 (1.15; 1.09 to 1.18) | Case added, text corrected: no diagonal is a spare |
| K16-4 | Outer pair's screw row carried the wrong screw and source | Corrected |
| K16-5 | Bays are 3 in wider than stated | Corrected: 89 in |
| K16-6 | 6 in screws priced as 3-1/2 in, packing screws left out | Corrected |

Concerns kept open: with the drying gap and slip of the screws the base is at 1.01 to 1.03 at 115 mph (E-22); the outer planks' screws at 264 lb might be 225 lb by an NDS footnote (row 0.35 to 0.41, no effect on the result); W-15.
The reviewer's hand sums of base shear and overturning agree with the model.

## Round 17 (2026-12-31) — the plan on steel posts

Two separate AI reviewers, not licensed engineers, were given inputs, code and outputs of [the plan](plan/plan.md): one for the structure, one as builder and fabricator. **The hold remains.** The corrections have not been looked at by a second person.

| Finding | What was wrong | Status |
|---|---|---|
| P17-1 | Weight and snow were put on the crossbeam's middle; the panels lie about 7 in higher, so they tip it downhill. Bearing row 0.52 would be 1.04 as it was written | Corrected: the tipping is in the model. Downhill the crossbeam leans on the angles, uphill the bolts hold it; new row for the lean. Bearing 0.51 with the angles carrying the tipping |
| P17-2 | Arm of the uplift on the beam bolts 2.25 in, should be 4 in | Corrected: 0.58 to 0.77 with P17-1 |
| P17-3 | The weld inside the saddle keeps the beam from sitting down (both reviewers) | Corrected: the beam's lower edges are cut off 3/8 in at the saddles; bearing row counts the narrower width |
| P17-4 | No case without shelter, with wind from two sides, or with beams stuck in their saddles | Added: 0.98, 0.93, 0.92 |
| P17-5 | Text claimed the harsher reading of both wind questions | Corrected: half shelter is said |
| P17-6 | Sway given for stiff ground only; a loose footing also leans | Both given |
| P17-7 | Nothing mechanical holds the post in the concrete; water in the tube | Bar through the foot; vent hole plugged |
| P17-8 | Doubled soil pressure is IBC 1806.3.4, not 1807.3.4 | Corrected |
| B17-1 | People were to work at the bottom of a 7 ft hole | Corrected: nobody enters a hole, the post hangs from timbers |
| B17-2 | Lifting, tolerances, drill sizes, places without screws, holding posts down in the pour were missing | Added |
| B17-3 | Rails ended flush with the panels: no room for end clamps | 1-1/2 in longer at each end |
| B17-4 | Fabricator had no drawing of the post; left and right angles not shown; "all alike" in the list | P5 and P6 added, list corrected |
| B17-5 | Beam bolts 6-1/2 in had thread in the shear plane; no spares | 7 in; spares added |
| B17-6 | Lower row of panels first means reaching over glass | Upper row first |

Passed on to the engineers: bending on plain concrete if the pier and not the post took it (reviewer: 39 psi against about 100), frost grip on a pier without a smooth form (E-26), the assumption that a saddle lets the beam rock.
The reviewer's own sums of loads and reactions agree with the model.

## Round 18 (2026-12-31) — the build guide, and a second look at round 17

The owner asked for the full build guide on safe assumptions, with the open questions left to confirm. Two separate AI reviewers, not licensed engineers: one read [the guide](plan/build.md) as a builder, with every picture,
one checked the corrections of round 17 and recomputed the highest rows. **The hold remains.** The corrections below have not been looked at by a second person (W-18).

| Finding | What was wrong | Status |
|---|---|---|
| S18-1 | The two piers of a pair stand 2.5 diameters apart, and the soil over the frost depth was counted in full. Either could take the 7 ft pier over its limit (1.06) | Holes now 8 ft 6 in: enough without the doubled soil pressure, or with it and both effects together. Table in the plan, test added. The frost depth is the 32 in of `params.toml`; with 36 in lost and the pair effect together 8.51 ft would be needed, a hair more than drawn |
| S18-2 | "Beams stuck" was said to pass, but the saddle itself was not checked for the moment it would then carry (1.1 to 3 on paper) | Wording corrected; new row: the play in the holes allows about four times the turn needed. The case table leaves out rows that are the same in every case, which had hidden 0.89 |
| S18-3 | The model twisted the crossbeams' end joints, and no row checked it (bolts would be at 1.16) | Released in the model, where the play in the holes allows it. Crossbeam 0.76 to 0.80 |
| S18-4 | Uplift on the crossbeam's bolts left out 1.75 in of arm; butt joint bearing without the gap; welds without the push at the bolts' height | Corrected: 0.43 to 0.57, 0.50 to 0.53, 0.12 to 0.16 |
| S18-5 | Loose footing: with the deeper holes the neighbours stay within the soil limit; the lean is 1.5 in | Text corrected |
| G18-1 | Hole depth measured from the height mark: too shallow where the ground is lower | Measured from the ground at each hole; ground level within 3 in; coating 4 in longer |
| G18-2 | The form ring could not be fitted once the post hung in the hole | Ring goes on before the post |
| G18-3 | Three beams would have had to hang in slings at once | One beam at a time, bolted before the slings come off: west, east, middle |
| G18-4 | The tolerances for twist and line did not guarantee that the beam enters the saddles | Tighter, and a gauge laid through both saddles before and after the pour |
| G18-5 | Braces could not be fixed to a steel post; sling through 13/16 in holes; panel direction read wrong; hole that shows which end of an angle is up not drawn; four marks, not three | Corrected |
| G18-6 | Timbers, rods, vent plugs, zinc paint, sealant and other small parts were in no list | Added |

One suggestion was not followed: slings on the uphill side of an angle. They go below it, so that the angle stops the beam. The reviewers' own figures for set-out, heights, weights, screw places, pier depth, bolts and posts agree with the files.

## Open items

The open items, sorted by who has to answer, are kept in one place: [open_questions.md](open_questions.md). Answers are
recorded there with their date. A finding in the tables above that is marked open stays open until its line there is answered.
