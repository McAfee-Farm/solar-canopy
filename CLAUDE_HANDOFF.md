# Claude implementation brief • Farm solar canopies

**Superseded on 2026-12-31, kept for the record.** The current design is [the plan](docs/plan/plan.md); to continue the work, start with [RESUME.md](RESUME.md).

**Please implement and test a buildable open-access timber canopy design in this repository.** Start with the wider layout below. Compare it with a braced alternative on equal terms. Return the calculations, drawings, costs and independent reviews for a second review by Astra before the family takes the design to their civil engineer relatives.

**Status on 2026-12-29 — design development only.** The current frame has unresolved wind and connection problems. The wider trial also exceeded ratings. Neither is ready for orders, excavation or construction. No owner ruling has been made on brace play.

## Start here

Read [AGENTS.md](AGENTS.md), [the proposal](docs/proposal.md), [review rounds 8–10](docs/review.md), [open questions](docs/open_questions.md) and [assumptions](docs/assumptions.md). Use the current working tree, including uncommitted review notes and new references. Preserve existing work. If you have only a fresh checkout, check that round 10 and O-18 are present before relying on the checkout for context.

The earlier experiments were run in memory. Their results are in the review log. **Recreate the experiments in versioned, repeatable code** so another reviewer can run them without this conversation or temporary scripts. Do not assume the current report already implements the trials.

## Owner's priorities and limits

- Retain two identical 20-panel timber canopies, the 40 owned panels, the existing inverter and battery equipment, the east-west layout, and due south at 22.5°. Keep wood above concrete, posts unnotched and the outdoor lane clear. Use the purchased equipment inventory. Keep the electrical work within the existing scope.
- The family will build with farm equipment. They have a backhoe and skid steer with a 36 in auger. Prefer repeatable cuts, inspectable connections, readily available stock and few unique drilling patterns. Verify machine reach, lifting capacity and erection stability separately.
- **Option C is preferred if the extra work and cost are reasonable.** Keep all three bays accessible and preserve an east-west route under each canopy. Option A is the comparison with two accessible stalls and a braced middle bay. Consider B, three stalls without east-west passage, if it materially simplifies the frame. These letters describe access only. Proposal section 3 uses the same letters for array arrangements.
- The New Holland tractor is the minimum. Housing the CAT 420F is optional and excluded from the first design pass. Keep an outdoor route for it. Avoid commissioning outside work during development. Preserve questions requiring professional judgment, manufacturer confirmation or authority decisions. Do not assume an agricultural exemption.
- Keep the owner's three-term base interaction rule and the separate stricter results. Seek useful reserve on strength checks. About 0.85 is an author's preference, not an owner limit. Do not relax checks, change materials on paper or enter a dated ruling to clear a warning.

## 1. Reproduce the starting point and test access

Record the baseline revision, local differences and test results. Use [design/params.toml](design/params.toml) for inputs, including clearly separated study variants. Retain a reproducible baseline. Change the selected design only after comparing variants. The values below identify experiments, **not approved construction dimensions**.

| Input | First wide trial | Follow-up |
|---|---|---|
| `frame.rafter_length_in` | 168 | Preserve panel field and tilt. Check exposed ends, rail offsets and actual stock. |
| `frame.rafter_blocking_u_in` | 43, 78, 121 | Along the rafter from its low end. Verify restraint, fasteners and clashes. |
| `foundation.pier_dia_in` | 36 | Compare full exposed rounds with a narrower formed top only if needed. Determine depth independently. |
| `frame.clear_height_in` | 90 to reproduce the trial | **Run 96 separately** as the south-entry objective, including all wind and fit checks. |
| `layout.rail_from_panel_end_in` | 477 mm converted to inches | Trial quarter point only. Compare with 15 in. Use only a verified clamp location in the selected design. |
| Post layout | Eight posts per canopy, three bays, existing beam setback | Recalculate all spacings, brace projections, post lengths and usable openings. |

Confirm the owner's “2410T” against the [New Holland T2410 sheet](references/datasheets/New_Holland_T2410_dimensions_p1.png). For screening, use 71.6 in **minimum** width on R4 tires, 91.4 in to upright rollover protection and 88.25 in to the cab. The existing 90 in south beam is too low for the upright bar. Never rely on folding rollover protection. The [CAT sheet](references/datasheets/Caterpillar_420F_AEHQ6846_00.pdf) gives about 11 ft 9 in to 11 ft 11 in transport height.

Generate dimensioned plan and section views showing the equipment path. At each height, find the permissible vehicle centreline interval after accounting for both sides of every obstruction. Intersect those intervals over the entire path. Include piers, braces, hardware, bollards, protective sleeves, turns, slope and steering allowance. Model actual tire, loader, implement and cab profiles when available. Show both geometric space and remaining operating room. Keep O-18 open for unmeasured dimensions.

Reproduction targets for 14 ft rafters and 36 in exposed piers are 124.73 in post-line spacing, 88.73 in between concrete faces and 85.22 in of straight rectangular passage at 8 ft height. These apply to the **90 in south-beam trial**. The end passage and south entry are different paths.

## 2. Resolve the frame before detailing it

Fix load placement and reporting first. Work in `canopy/loads.py`, `frame.py`, `design.py`, `geometry.py` and the corresponding tests. Check reactions against independent hand calculations and equilibrium in both directions.

1. Apply panel loads over the actual panel field. Preserve resultant force, line of action and windward/leeward split. Keep timber weight on the full members. Check actual rail reactions against the distributed approximation. Account for exposed rafter tails and direct wind on posts, beams and braces in both axes. Correct the horizontal sign heading identified in S8-1.
2. Reproduce the 0.30, 0.50 and full-exposure east-west rafter drag cases. Establish a defensible wind envelope, including empty and obstructed storage and the roof figure's applicability. Distinguish sensitivities from adopted design loads. Do not add ratios from different load cases.
3. Develop an open frame with a continuous load path from roof to foundations. Compare balanced beam and brace arrangements or a purpose-designed bearing and connector detail. Show how forces cross each beam splice and ply interface. Account for eccentricity, unequal engagement and post shrinkage. Give any roof bracing a real mounting plane, crossing clearances and engineered end connections. Assume no diaphragm strength from panels or rails.
4. Test stability without unverified base twist restraint. Model actual bending stiffness as well as the pinned comparison. Evaluate brace gaps in both directions, bolt deformation and the moment attracted by the post-top screw group together. Retain both post torsion runs and the prescribed stiffness cases. A pin in software does not make the installed base a hinge.
5. Recheck member strength, drift, splitting, wet-service factors, screw and bolt groups, ties, straps, buckling, bearing, corrosion compatibility and all geometry. Test the actual L-foot lag coordinates and orientations, including crossings with screws. Resolve M-6, M-10 and E-17 against the delivered panel revision. Mounting-hole spacings do not establish a continuous clamp zone.
6. Compare A using the same wind, soil and cost basis. Model real brace stiffness, added weight and drag, anchorage offsets and erection sequence. If using tension-only rods or cables, include reversal and slack. Round 9's ideal two-way diagonals do not establish their performance.

### Diagnostic results to explain

These are earlier screening results, not acceptance targets. Investigate significant differences. The load assumptions differ between rows.

| Trial | Earlier result |
|---|---|
| Filed design | Tight base 0.894, estimated with both directions of play 1.30. The pinned model still restrains twist. |
| Longer rafters alone with larger piers | Field and bent rafter ratios 1.269 and 1.081. |
| Wide trial with revised blocking and quarter-point rails | Rafters 0.832 and 0.794, tight base 0.986, play estimate 1.352. All 14 existing fit tests passed. |
| Actual panel footprint, added north-south post drag and 0.50 shelter factor | Tight base 1.164. North post, sway and beam joints also exceeded 1.00. |
| Same case plus ideal roof crosses | Base 1.087, beam splice transfer screws 1.611. Simply adding crosses overloads other connections. |
| Separate mirrored beam trial with full drag and base twist released | Tight base about 1.29. Directly mirroring the existing bolt layout leaves 0.22 in between axes of 0.75 in bolts. Redesign the connection. |

## 3. Design foundations and price the alternatives

Use concurrent reactions at each pier, including brace anchors and moments at grade. Check uplift with and without skin friction, groundwater and buoyancy, bearing, lateral resistance with and without doubling, frost, movement, concrete exposure, reinforcement, cover, breakout and drainage. Show the consequences if assumed soil properties are wrong. Keep wood inspectable above grade.

A 36 in auger establishes available equipment only. Check reach, extension, form outside diameter, excavation stability and the actual cage and base template. The old depth plus gravel meant 66 in excavation. Recalculate it. If changing the exposed pedestal, check the transition, frost effects and base manufacturer's requirements.

Compare C and A for **both canopies**. Show purchases, existing equipment, concrete volume, steel and timber counts, special orders, equipment days, crew effort, access and any energy impact. Price missing items as allowances or mark them unpriced. The round 10 widening trial added $2,049 at old unit rates, or $799 if the entire $1,250 auger allowance disappeared. Neither figure includes the lateral redesign or measures C's premium over A. Avoid crediting the same rental saving twice.

## 4. Deliver the implementation for review

- Keep each unresolved decision in [docs/open_questions.md](docs/open_questions.md) and findings in [docs/review.md](docs/review.md). Use existing IDs. Retain prior answers and dated decisions. Carry forward the round 8 electrical and procurement findings when updating quantities and instructions. Keep separate electrical approvals open.
- Provide one documented command to regenerate the comparison from stored inputs. Include machine-readable per-variant results, governing combinations, reactions, controlling member and connection IDs, assumptions and cost deltas. Keep failed alternatives visible and separate from the selected design.
- Update the calculation sources, parameter and sourcing files, tests, report, BOM, cut lists, drawings, STEP/DXF geometry, assembly sequence and illustrated guide consistently. Follow the repository's generation rules. Include temporary bracing and hold points. Recheck production and cable routing after geometry changes.
- Arrange independent review of changed members, connections and load paths. Have a separate reader inspect every changed guide picture and recompute dimensions and quantities. Record findings, fixes and repeat checks before claiming closure.
- Run the commands below in the project environment. Run the full report twice and compare generated file checksums and Git status per AGENTS.md. Include actual outputs and any failures. Do not commit or push.

```sh
python -m canopy.report
ruff check canopy tests
python -m pytest -q
python -m canopy.site
mkdocs build --strict
git diff --check
git status --short
```

**Return to Astra** with the changed working tree or a patch plus all new files, a short rationale for the recommended layout, the comparison command and results, the controlling load paths, the tractor clearance drawing, the cost comparison and the verification log. Identify any questions that still require measurements, manufacturer evidence or professional judgment by their register IDs.

If no option has a credible load path and adequate reserve, preserve the construction hold and return the best tested alternatives with the exact failure, location, load combination and trade-off. A useful adverse result is preferable to issuing unsupported build instructions.
