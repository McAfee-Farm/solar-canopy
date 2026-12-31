# Where the work stands, for resuming on another machine

Date: 2026-12-31. Written by hand for whoever continues, person or agent. Update or delete it when it no longer matches the work.

## State

- **The plan is two canopies on steel posts** (owner, 2026-12-31: steel posts in concrete, no diagonals, 20 panels each, 6 ft 6 in clear at the low side):
  [docs/plan/plan.md](docs/plan/plan.md). Inputs in `design/steel_canopy.toml`, code in `canopy/steel.py` and `canopy/steel_doc.py`.
- **The construction hold stays** until the family's engineers have reviewed it.
- The all-timber proposal, the comparison study and the parking study (K22X, F15) are superseded and kept for the record.
- Work is on branch `design-development`. On 2026-12-31 the owner asked for it to be put on `main` as well, so that the public site shows the plan. Every push to `main` publishes
  <https://mcafee-farm.github.io/solar-canopy/>; ask the owner before each one.
- The [build guide](docs/plan/build.md) has 15 steps with pictures. The owner (2026-12-31): work with safe assumptions for now, the open questions stay to be confirmed. The assumptions are listed at the top of the guide.
- Review round 18 checked round 17 and the guide; the holes went from 7 ft to 8 ft 6 in as the safe assumption. **Nobody has looked at its corrections since (W-18).**
- The owner works with the agent directly. The outside reviewer named in older files, Astra, is not available.

## Read in this order

1. [AGENTS.md](AGENTS.md): the standing rules. They apply to every session. Where rule 4 and rule 9 differ, the last decision in rule 9 holds.
2. [docs/plan/plan.md](docs/plan/plan.md) and [docs/plan/build.md](docs/plan/build.md).
3. [docs/open_questions.md](docs/open_questions.md), sections 1 to 6. Section 7 is about the earlier designs.
4. [docs/review.md](docs/review.md), rounds 17 and 18 only. The earlier rounds are about the timber designs.

The three `*_HANDOFF.md` files are old briefs, kept for the record. Do not work from them.

## What to do next

Waiting for the owner or others, most important first: the list at the top of [open_questions.md](docs/open_questions.md).

| When this arrives | Do this |
|---|---|
| Auger depth (O-22) | At 8 ft 6 in or more: record it. Less: a soil test and the engineers have to allow it; then `[pier]` in `design/steel_canopy.toml`; look at a wider or cased hole, or more posts, and have the result reviewed |
| Soil test (O-3, E-7) | Soil values under `[foundation]` in `design/params.toml`; both the plan and the earlier studies read them |
| Site wind speed (E-23) | Record it. The 107 mph case is already in the plan's what-if table |
| Fabricator's quote (O-23) | `[cost]` in `design/steel_canopy.toml` |

Work an agent can do without waiting:

1. A second review of the round 18 corrections (W-18).
2. A vehicle hitting a post, earthing and conduit at the steel posts (W-16).
3. A short package for the family's engineers: the plan, its checks and section 2 of the open questions.

After any change to an input: `python -m canopy.steel`, the tests, look at the pictures, then log a review.

## Already tried or decided: do not start over

| Idea | Outcome |
|---|---|
| Timber posts on bolted bases | Bases are weak in bending, so diagonals are needed in every direction; the wind on the framing then puts the bases at or over their limit (rounds 11 to 16) |
| Two long beams with rafters on the steel posts | Failed: wind from north or south bends the long plank beams sideways. The framing was turned by 90 degrees |
| Simpson CCOQ column cap instead of the welded saddle | Sits level, and has no published rating for a push sideways or along a sloping beam. Only if the engineers agree |
| One canopy of 40 panels | Owner keeps two of 20 |
| Panels on a ground mount and a separate garage | Declined by the owner: the space under the panels must be usable |
| Flatter roof, 15 degrees | Owner prefers 22.5 degrees, for energy |
| Tractor parking, drive-through, 8 ft clearance | Dropped by the owner; a barn will come later. 6 ft 6 in clear at the low side is decided |

## Setting up

- Open the repository in its dev container. Python is `/opt/venv/bin/python`; run from the repository root.
- `scratch/` is not in git because it holds the family's private files (order e-mail, map, first draft). Copy it over privately if it is needed. **Never commit it:** this repository is public.
- The container still lacks `poppler-utils`, needed to read the makers' PDFs (AGENTS.md rule 8).

| Command | Expected |
|---|---|
| `python -m pytest -q` | All pass. Run one process per test file at the same time: the study file alone takes several minutes |
| `python -m canopy.steel` | The plan. About a minute; leaves its files unchanged |
| `python -m canopy.parking_report` | About a minute on 16 cores or more. Leaves its files unchanged |
| `ruff check canopy tests` | Clean |
| `python -m canopy.report` | Exits with an error on purpose while the hold stands: 10 rows above 1.00. Should leave `git status` unchanged; on 2026-12-30 six files differed only in which of two equal members is named, and were put back |
| `python -m canopy.study` | About 5 minutes on 16 cores. Needed after any change to an input, the loads, the frame or the checks |
| `python -m canopy.site`, then `mkdocs build --strict` | Builds without a warning |

**Pushing.** The remote uses SSH, with the key supplied by the agent forwarded from the owner's machine; there is no key in the container and no `gh`. Two failures seen on 2026-12-31:
"Host key verification failed" after a container restart (`~/.ssh/known_hosts` is gone: restore it from GitHub's published host keys, do not switch checking off), and
"Permission denied (publickey)" when `ssh-add -l` cannot reach the agent (the owner has to reconnect the container). Git has no identity configured: take name and address from the last commit.
