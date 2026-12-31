# Claude implementation brief — solar canopies with tractor parking

**Superseded on 2026-12-31, kept for the record.** The current design is [the plan](docs/plan/plan.md); to continue the work, start with [RESUME.md](RESUME.md).

30 December 2026 · New direction after review round 14 · Design study only

Please implement and test a lower-cost timber canopy study in the farm solar repository. Return a recommendation and reproducible evidence for Astra and the family's civil engineer relatives to review. Keep the construction hold in force. No orders, excavation, fabrication, external messages, commits or pushes.

## What the owner changed

> If we can fit the tractor at all (as well as potentially other large equipment/vehicles/cars), I think we can sacrifice the drive-through quality.

A usable parking space for the New Holland is the minimum. The operator may enter and reverse out through the same opening. You may put braces across former travel routes. There is no requirement to drive through the canopy in either direction or to reach every bay from both sides. Preserve the outdoor lane for the CAT 420F. Give credit for additional sheltered equipment or car spaces where practical. Do not let an unspecified vehicle determine the cost of the frame.

The family wants 25+ years of service and a straightforward self-build with a backhoe and skid steer with a 36 in auger. Favor stock timber, ordinary repeatable cuts and commercially rated connectors. The owner considers D's extensive custom steel hard to justify. Keep D as a cost benchmark. A simple repeated custom part may be priced separately if it offers a clear advantage. No budget ceiling, tilt change, reduction in design loads or final layout has been approved.

## Starting on another machine

This brief supersedes the access priorities in CLAUDE_HANDOFF.md and the next steps in RESUME.md. ASTRA_HANDOFF.md records Claude's previous results. The review requested there is now in docs/review.md, round 14. Read AGENTS.md first, then docs/proposal.md, docs/review.md rounds 12–14, docs/open_questions.md including O-17, O-18 and W-8 through W-13, docs/study/comparison.md and design/equipment.toml.

The transfer ZIP includes the working files and references as of this brief, including uncommitted work on design-development based on 50de594. Extract into a separate directory. It contains no Git history or private scratch files. If working in another checkout, compare before merging and preserve newer changes. Check for round 14, W-13, canopy/open_frame.py, design/variants.toml, docs/study/rows.csv and the equipment and Aptos references. A checkout of the base commit alone is incomplete. Use the project dev container and README. If you have only this brief and an older checkout, obtain the snapshot before editing the design.

The filed design still has ten failing rows under the revised loading. A lacks usable lateral stiffness on hinged bases free to twist. B and C fail checks. D has preliminary passing rows at about $73,530 for both canopies versus $43,045 for the failing filed design. Its custom joints, steel dead loads, brace geometry, erection and anchors remain unresolved. Do not spend the next iteration refining D. Do not reuse A with a new name.

## Prove parking before optimizing the frame

1. Confirm the equipment identity when possible. The owner said “2410T”. The working proxy is a New Holland T2410, bare, 71.6 in minimum width, 91.4 in to the upright rollover bar and 137.3 in long. These are provisional catalog dimensions. Model attachments, actual tire setting, mirrors, grade and maneuvering room as separate unknowns. Never rely on folding the rollover bar.
2. Start with one real tractor stall and report how many usable stalls each canopy provides. Prefer two identical structures. Show the approach, entry, fully parked position, operator exit and backing out. Check the whole vehicle at each position against sloping braces, beam undersides, piers, posts, bollards and rear bracing. Use the existing driving allowances and identify any changes. Include the turning apron and grade assumptions.
3. Dimension the clear parking depth separately from roof projection. Show what remains outside the drip line, including implements. Report any overhang explicitly. Do not count a vehicle that fits only partway in as a full fit. Show how much additional length, width and height are available, so the family can check other machines. For cars include mirror and door-opening room. Give simultaneous parking counts with independent access. Do not promise dry storage under gapped panels.
4. Provide a simple field measurement sheet and a stake-out plan for the family. Continue the comparison with labeled assumptions pending measurements. Flag exactly which measurements could reverse the recommendation.

## Compare these concepts

Keep the two 20-panel timber structures, owned equipment, south-facing array, above-ground unnotched posts, outdoor lane and existing electrical scope. Keep the approved 22.5° design as the baseline. Study other tilts and arrangements as alternatives only.

| Study | Layout | Purpose |
|---|---|---|
| E | Current two rows of ten portrait panels. Try high-side parking, a braced rear and braced partitions. | Find the simplest change that works at the current tilt. Then test 20° and 15° if useful. |
| F | Four rows of five landscape panels per canopy, first at 15° and 20°. | Test whether added depth makes practical tractor parking possible at reasonable cost. |
| G | Cheapest credible arrangement with a tractor stall, allowing extra posts, braced bays and remaining space for smaller equipment or supplies. | See how much additional stalls actually cost. Allow a different entry direction if site access or depth favors it. |

Start with E as the control and F as the preferred investigation. With existing nominal gaps, E projects about 37.6 × 11.6 ft at 22.5°, barely longer front-to-back than the bare tractor. F projects about 31.5 × 14.6 ft at 15°. Recalculate from inputs. These are panel footprints, not clear stalls. For F, verify the exact Aptos model, permitted clamp zones, load ratings, rail orientation, spans, bonding, wire reach and stock lengths early. If incompatible, document why and continue with E and G.

The saved unshaded solar study suggests roughly 0.8% less annual energy at 20° and 2.7% less at 15° relative to 22.5°. Recompute annual and winter production, shading and snow assumptions for the actual layouts. Compare the value of the extra depth with the cost of longer rafters, rails and connections.

## Structural and cost comparison

- Show how wind in either direction reaches the ground. Investigate full-height bracing in both end planes, partitions and the rear line, with a separately designed roof-plane bracing system and collectors. Account for twisting caused by an open front and offset rear restraint. Do not rely on modules or rails as a diaphragm or on unpublished base restraint. Test stability with realistic releases before detailing hardware.
- Retain the repository's Risk Category II wind and snow basis, wet-service timber rules, three-term base interaction where applicable, adverse sensitivities and construction warnings. Recalculate wind for each geometry, including framing drag and empty versus obstructed storage. Verify the applicability of coefficients. Include real connection weights, offsets, slip, load reversal, uplift, anchors, soil uncertainty and temporary stability. Do not credit unverified soil resistance as established. Follow AGENTS.md for checks and fit tests.
- For promising frames, detail the critical joints and foundations sufficiently to demonstrate a complete load path and realistic price. Check whether the available auger, lifting equipment and temporary bracing can actually support the sequence. Address durability through drainage, accessible post ends, compatible treated wood and hardware, inspection and replaceable components.
- Compare costs for both canopies on the same scope. Separate common electrical and solar costs, timber, hardware, concrete, excavation, rentals, fabrication and family labor. Distinguish estimates from quotes. Show the incremental cost of extra usable stalls. If practical, price a conventional ground mount for the owned panels as a benchmark for the storage premium. Keep comparisons explicit about missing work.

## What to return

Implement reproducible study variants without replacing the filed design. Eliminate unworkable layouts early. For each survivor return a dimensioned plan and sections showing parked equipment and braces, force paths, governing ratios and assumptions, comparable quantities, cost, solar yield and erection constraints. Identify the cheapest credible choice and what the family gives up or gains by spending more. If none works, report the governing failure and the smallest change worth testing next.

Run the affected tests, the full test suite, Ruff and the study generator. Record commands, baseline failures, new failures and independent review findings. Keep the single open-question register current. Leave the original construction documents on hold pending selection and review. Do not use a passing test suite to clear the hold.

Write a fresh ASTRA_HANDOFF.md summarizing results, changed files, reproduction steps, remaining decisions and the specific calculations needing independent review. Return it with the changed source, inputs, tests, generated study outputs and any new references so the work can be checked on another machine.
