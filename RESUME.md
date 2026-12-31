# Where the work stands, for resuming on another machine

Date: 2026-12-31. Written by hand for whoever continues, person or agent. Update or delete it when it no longer matches the work.

## State

- **The plan is two canopies on steel posts** (owner, 2026-12-31: steel posts in concrete, no diagonals, 20 panels each, 6 ft 6 in clear at the low side):
  [docs/plan/plan.md](docs/plan/plan.md). Inputs in `design/steel_canopy.toml`, code in `canopy/steel.py` and `canopy/steel_doc.py`.
- **The construction hold stays** until the family's engineers have reviewed it.
- The all-timber proposal, the comparison study and the parking study (K22X, F15) are superseded and kept for the record.
- Work is on branch `design-development`. It is not merged: `main` publishes the public site on every push, and that is the owner's decision.

## Read in this order

1. [AGENTS.md](AGENTS.md): the standing rules. They apply to every session.
2. [docs/plan/plan.md](docs/plan/plan.md) and [docs/plan/build.md](docs/plan/build.md).
3. [docs/review.md](docs/review.md), the last round, and [docs/open_questions.md](docs/open_questions.md).

## What to do next

1. The owner: how deep the auger drills (O-22), and the site's wind speed from the ASCE Hazard Tool (E-23).
2. A soil test (E-7) and a quote from a local fabricator for posts, saddles and angles.
3. The package for the family's civil engineers: the plan, its checks and E-7, E-10, E-23 to E-25.
4. After their word: bracing during erection and the electrical details at the steel posts (W-16), then ordering.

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
