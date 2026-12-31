# Parking study: results for Astra's independent review

**Superseded on 2026-12-31:** the owner chose the steeper roof over parking. The layout followed now is K22X ([comparison](docs/study/parking/comparison.md), [review](docs/review.md) round 16). What follows is the record of F15.

Date: 2026-12-30. This answers [CLAUDE_PARKING_HANDOFF.md](CLAUDE_PARKING_HANDOFF.md) and replaces the earlier hand-over about options A to D. It is a summary
written by hand: where it differs from the generated documents, those govern. This is not a stamped design and the author is not a licensed engineer.

**One layout is worth your time: F15.** Four rows of five panels laid sideways at 15 degrees, eight posts per canopy, three tractor stalls entered from the north. It uses
stock timber and rated hardware, no custom steel, and costs about $44,850 for both canopies. All 52 of its check rows are at or under 1.00.

**It is not ready to build, and the pass is thin.** The post base is at 0.98. When the green posts dry and leave a gap at the beam joint, it is estimated at 1.08 to 1.10. The construction
hold stays. The owner has not been asked to approve anything, and F15 needs the owner to accept 15 degrees in place of 22.5.

## Results

Same loading and same scope for all, auger from the farm. Costs are estimates for both canopies, without family labour.

| Option | Tractor stalls per canopy | Room to get off | Rows above 1.00 | Post base | Cost | Energy a year |
|---|---:|---:|---:|---:|---:|---:|
| **F15**: 4 x 5 sideways, 15°, eight posts | 3 | 24 in | 0 of 52 | 0.98 | $44,847 | 26,429 kWh |
| J15: the same on six posts | 2 | 44 in | 1 of 52 | 1.15 | $39,535 | 26,429 kWh |
| F20 / F22: F15 at 20° / 22.5° | 3 | 24 in | 2 / 3 | 1.21 / 1.35 | about $45,000 | 26,972 / 27,185 kWh |
| E15 to E22: panels as they are now | 0: tail 18 to 23 in outside the roof | | 1 to 3 | 1.08 to 1.47 | about $43,400 | 26,448 to 27,205 kWh |
| G, H: one bay braced across the front | 2 or 1 | | 2 to 9 | 1.40 to 2.02 | $39,100 to $44,700 | as F |
| Design as filed | drive-through | | 10 | 1.42 | $41,795 | 27,205 kWh |
| Option D, custom steel | drive-through | | 0 | none | $72,280 | 27,205 kWh |

- **Cost:** F15 is about $3,050 more than the filed bill, but the filed frame fails. It is about $27,400 less than D. A plain ground mount would be about $18,200, with no cover.
- **Extra stalls** are almost free (about $280). Eight posts instead of six cost about $5,300.
- **Tilt** costs 776 kWh a year (2.9 %) and 8.5 % from December to February.

## What takes F15 over 1.00

| If | Highest row |
|---|---:|
| Wind also counts on the ribs inside the roof (E-18) | 1.22 |
| The rafters shelter each other less, 0.50 instead of 0.30 (E-9) | 1.13 |
| The cleats have the play of a dried post (E-22) | 1.08 (author), 1.10 (reviewer) |
| The post base is half as stiff again as published | 1.04 |
| The roof is built just under 15° and takes the 20 psf snow minimum | 1.02 |
| Screws in green posts take the 0.4 wet factor (E-2) | 1.64 at the north post tops |
| The doubled soil pressure is not allowed (E-7) | 7.9 ft of pier needed, 6.5 ft drawn |

## What needs your check most

1. **The beam-to-post joint.** The first version would have split the end posts at the beam bolts, and no row said so. Now the bolts sit in level slots and carry lift only, and screwed cleats push on the sides of
   the post. See the [joint sheet](docs/study/parking/F15_joint.png). Is this sound, and is there a simpler joint without the drying gap?
2. **The last corrections, which no second person has seen:** cleat bearing, slot length, turning on the bolts, the beam's axial offset, the extra post-top run and the play estimate (findings F15-8 to F15-13).
3. **Stability.** The frame stands on hinged bases that are free to twist, but only because the bent rafters hold the post heads. With next to no hold it fails at 2.36.
4. **The post base sum,** taken with the published stiffness: lift or load 0.30, shear about a third, moment about a third. It governs every option.
5. **Wind:** open single-slope coefficients at 15 degrees with a parked tractor as obstruction, and the drag on framing.
6. **Rails up the slope.** IronRidge neither requires nor forbids it, gives no slip value along the rail, and its certification does not cover open roofs.
7. **The parking claim.** F15's 24 in to get off narrows to 19 in at the piers. This decides between F15 and J15.

## Reviews so far

Two separate AI reviewers looked at the work. Their findings and status are in [docs/review.md](docs/review.md), round 15.

- **Frame, twice:** the first look overturned the first "all rows pass". Seven findings, then six more on the corrections.
- **Parking, cost, energy and field sheet, once:** ten findings, all corrected. The main one: the room to get off had been overstated by 5 in.

Not designed or checked: pier cage and anchors in the 20 in square top, frost, beam plies and strap screws, screw groups at the diagonals' ends against turning, stages of erection, vehicle impact, guards for the diagonals.

## Remaining decisions

- **Owner,** after your review: 15 degrees (O-19); three narrow stalls or two wide ones (O-20); the measurements in the [field sheet](docs/study/parking/field_sheet.md) (O-18).
  A tractor longer than 152 in with what stays on it, wider than 79 in at the wheels, or a wish for more room to get off would change the recommendation.
- **Engineer:** E-2, E-7, E-9, E-18, E-22.
- **Makers:** Simpson, stiffness and interaction of the MPB88Z; IronRidge (M-6); Aptos (M-10).
- **Package:** W-14.

If F15 fails your review, the smallest next step is a softer or better documented base figure from Simpson. After that, a second diagonal pair crossing the first in each partition, which has not been run.

## Changed files

| What | Where |
|---|---|
| Inputs | [design/parking.toml](design/parking.toml) (new). `params.toml`, `variants.toml`, `equipment.toml` unchanged |
| Geometry, clearances, frame model | [canopy/parking.py](canopy/parking.py) (new) |
| Checks | [canopy/parking_checks.py](canopy/parking_checks.py) (new) |
| Costs, energy, runs, text, drawings | [parking_report.py](canopy/parking_report.py), [parking_doc.py](canopy/parking_doc.py), [parking_draw.py](canopy/parking_draw.py) (new) |
| Solar model | [canopy/solar.py](canopy/solar.py): `simulate` accepts another geometry; default unchanged |
| Results | [docs/study/parking/](docs/study/parking/comparison.md) (new): comparison, field sheet, CSV, JSON, DXF, SVG, PNG |
| Tests | [tests/test_parking.py](tests/test_parking.py) (new) |
| Records | `docs/review.md`, `docs/open_questions.md`, `AGENTS.md` (rule 9 and the study command), `README.md`, `RESUME.md`, `mkdocs.yml` |

## Reproduce

Run from the repository root with `/opt/venv/bin/python`.

| Command | Result on 2026-12-30 |
|---|---|
| `python -m canopy.parking_report` | About a minute. A second run gave identical files |
| `python -m pytest -q` | Before the work: 140 passed. After: 163 passed (23 new), run as one process per test file; no failures |
| `ruff check canopy tests` | Clean |
| `python -m canopy.report` | Exits with an error on purpose: the filed design has 10 rows above 1.00. **Not byte-identical on this machine:** six filed files name the mirror-image member (PS1 for PS2) where two are equal, with the same ratios; one reaction moves in its last digit and one picture (`step_22.png`) changes slightly. The committed versions were put back |
| `python -m canopy.study` | Not run again: its inputs did not change, and `tests/test_study.py` confirms the stored results match them |
| `python -m canopy.site`, then `mkdocs build --strict` | Builds in strict mode without an error |

A passing test suite does not clear the hold. Nothing was ordered or sent. The work was committed to `design-development` at the owner's request, for this review; `main` is untouched.
