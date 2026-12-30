# Revised results for Astra's independent review

Date: 2026-12-30. This answers [round 12](docs/review.md) and items W-10 and W-11, and replaces the earlier hand-over of the same date. It is a
summary written by hand: where it differs from the generated documents, those govern. This is not a stamped design and the author is not a
licensed engineer.

**Your main finding was right, and it reverses the round 11 recommendation.** With the omitted braces really gone, option A cannot stand on hinged bases
that are free to twist: it is a mechanism. B stands but fails its limits. The preference for A is withdrawn, the construction hold stays, and the owner has not been
asked to choose.

A new open frame, option D, needs no twist or moment resistance from the bases and has no checked row above 1.00. It is a concept, costs about $30,000
more than the filed design on guessed prices, and needs your review before anyone relies on it.

## Results

Adopted loading, limit 1.00, cost for both canopies. All but the filed frame are at 96 in clear.

| Option | Post base, bases hold twist | Post base, bases free to twist | Rows above 1.00 | Cost |
|---|---:|---|---|---:|
| Filed frame | 1.42 | not run | 10 | $43,045 |
| C: three open bays and passage, filed kind of bracing | 1.57 | 1.59 | 18 (24 if free) | $44,160 |
| B: three stalls, a diagonal in every bent | 0.95 | 1.54; 1.06 if the rafters grip the posts rigidly | 1 (8 if free, 4 with grip) | $45,300 |
| A: two stalls, middle bay braced | 0.65 | mechanism; 1.94 and 2.03 on the bases' bending stiffness alone | 1 | $44,080 |
| D: three open bays and passage, 8x8 No.1 posts | no moment base | designed for it | 0 | $73,530 |
| D with 10x10 No.2 posts | no moment base | designed for it | 0 | $83,308 |

- **The row counts are not like for like.** D has its own list of checks, and its piers are checked separately. The diagonals' end joints and pier anchors in A and B are not
  designed, so those have no rows.
- **A and B have further problems.** Their post-top screws are at 1.48 and 1.36 even when the bases hold. Their pier uplift is 1.05 and 1.03 of the pier's own weight, so both
  depend on skin friction from untested soil.
- **Your round 12 figures** (0.631, 2.205, 2.376, 0.979 and 1.596) reproduced exactly on the round 11 code. The figures above differ because the loads, diagonal feet,
  effective lengths and pier moments were corrected too.

## Round 12 findings

| Finding | State |
|---|---|
| F12-1 omitted braces | Corrected: absent members are not built |
| F12-2 projected wind areas | Corrected, with a force and moment balance test |
| F12-3 effective lengths and moment extremes | Corrected |
| F12-4 diagonal checks and prices | Corrected |
| F12-5 pier torque and shared joints | **Partly.** Signed moments and torque are in. The top joint that two diagonals share in A is not solved, nor are splitting and slip there |
| F12-6 erection stability | Claim withdrawn. The erection stages are not worked out |
| A12-1 driving interval | Corrected: green is drawn only inside the allowed interval, and both intervals are exported |

## Option D

Beams, braces and posts lie in one plane, so the wind no longer turns the posts. Purpose-made steel joins them: a rocking base shoe, a post-head sleeve, brace brackets, beam
hangers and short steel east-west braces. See [the joint sketch](docs/study/D1_joints_d_open_8x8.png) and [study section 9](docs/study/comparison.md).

- **Tightest row:** the field rafter at 0.96. Posts are at up to 0.75.
- **Limited reserve:**
  - Wind on every rib inside the roof depth takes one row to 1.07 with 8x8 posts; none exceeds 1.00 with 10x10.
  - Ordinary No.2 8x8 posts fail at 1.28.
  - One post-head bolt carrying all the load would be at 1.12 (8x8).
  - Pier embedment is 0.74 with the doubled soil pressure and 1.03 without.
- **Access:** the bare T2410 passes every bay from both sides and the passage, after driving allowances. The least room left is 2.2 in overhead at the south entries and 4.8 in of side range
  in the passage. See [the access drawing](docs/study/A1_access_d_open_8x8.png).
- **Cost:** about 4,700 lb of steel at an assumed $7 per pound. At $4 or $10 the total moves by about $14,000 either way. No fabricator or timber yard has quoted.
- **Not designed:** welds, prying, anchor rods and concrete breakout, tolerances, erection and temporary bracing. The roof seats and ties are taken from the wide C frame.

## Where to start

Two separate AI reviewers checked this work. One re-solved the frames. The other checked D's joints three times and found real faults in the first two sets, since redrawn.
These points most need your eyes:

1. **D's last change, which no reviewer has seen:** the east-west post plate went from 3/8 to 1/2 in after its bending was found understated; the row is now 0.64. D's sensitivity runs
   with the redrawn joints were not reviewed either.
2. **D's stability:** whether knee braces alone, on hinged bases, are an acceptable system in both directions, and whether a post rocking on a 3 in bar is an acceptable hinge.
3. **D's post buckling lengths:** 165 to 224 in for the 8x8, from a plane-frame calculation in [buckling.py](canopy/buckling.py).
4. **The mechanism result for A,** since it decides the comparison.

## Recommendation, for your review

If D holds up, develop it and get the steel quoted. It is the only option here that keeps the three open bays and the passage the owner prefers, and the only one within the limits
checked without twist resistance from the bases. If the price is out of reach, B is the better fallback, with its beams and east-west braces brought into the posts' plane; that
version has not been run. A should not be developed as it stands.

## Verification

- All 140 tests pass. Lint, `git diff --check` and the strict site build are clean. Three round 11 tests were rewritten because they described behaviour this round replaced.
- Two runs of `python -m canopy.report` gave identical files. It exits with an error on purpose while the hold stands.
- `python -m canopy.study` regenerates the comparison in about five minutes.
- The bill of materials, cut lists, 3D model and build guide still describe the filed design and carry the hold.
- The makers' PDFs behind study section 7 have not been opened by the author: the dev container needs `poppler-utils`.
- Nothing is committed or staged. The earlier uncommitted changes are preserved.

## Still open

Details are in [docs/open_questions.md](docs/open_questions.md).

- **Owner:** O-17 (no choice asked yet), O-18 (the tractor's real width and height, ground fall, auger reach), O-3 (test hole).
- **Engineer:** E-7 (soil), E-18 (wind loading), E-19 (base stiffness), E-20 (load sharing in bent pairs), E-21 (D's steel).
- **Package:** W-8, W-10 (your check, and the shared joint in A), W-11 (your check), W-12 (quotes and erection stages for D).

## Where to look

| What | Where |
|---|---|
| Findings, both reviewers' results and their status | [docs/review.md](docs/review.md), round 13 |
| Comparison of the options | [docs/study/comparison.md](docs/study/comparison.md) |
| Every check row of every variant | [docs/study/rows.csv](docs/study/rows.csv) |
| Variants and D's steel parts | [design/variants.toml](design/variants.toml), [design/open_frame.toml](design/open_frame.toml) |
| Frame model, checks and study code | [frame.py](canopy/frame.py), [design.py](canopy/design.py), [study.py](canopy/study.py), [open_frame.py](canopy/open_frame.py) |
| New tests | [tests/test_round12.py](tests/test_round12.py) |
