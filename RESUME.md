# Where the work stands, for resuming on another machine

Date: 2026-12-30. Written by hand for whoever continues, person or agent. Update or delete it when it no longer matches the work.

## State

- Branch `design-development` holds the design development since commit `1fcd21c` on `main` (review rounds 8 to 15, the parking study included). It is not merged: `main` publishes
  the public site on every push, and that is the owner's decision.
- **The construction hold stays.** No frame is ready to build. The bill of materials, cut lists, 3D model and build guide still describe the filed design.
- **The layout followed now is K22X** (owner, 2026-12-31): panels and 22.5 degrees as filed, ten posts per canopy, crossed diagonals in the partitions, rear line braced. It opens
  [docs/study/parking/comparison.md](docs/study/parking/comparison.md). F15 and the parking claims are history. Astra is not available for now: work goes on with the owner and separate AI reviewers.

## Read in this order

1. [AGENTS.md](AGENTS.md): the standing rules. They apply to every session.
2. [ASTRA_HANDOFF.md](ASTRA_HANDOFF.md): the results in short, and what Astra is asked to check.
3. [docs/study/parking/comparison.md](docs/study/parking/comparison.md): the parking study in full.
4. [docs/review.md](docs/review.md), round 15, and [docs/open_questions.md](docs/open_questions.md).

[CLAUDE_PARKING_HANDOFF.md](CLAUDE_PARKING_HANDOFF.md) is the request behind the study. [CLAUDE_HANDOFF.md](CLAUDE_HANDOFF.md) and [docs/study/comparison.md](docs/study/comparison.md) are the earlier access study.

## What to do next

0. **First:** the owner's answer to O-21, steel posts without diagonals (S6) or K22X ([docs/study/simplest.md](docs/study/simplest.md)). Do not detail K22X before it.
1. Have the owner read the site's wind speed from the ASCE Hazard Tool (E-23).
2. Detail K22X (W-15, W-14), then have it reviewed again.
3. Write the package for the family's civil engineers (E-2, E-7, E-9, E-18, E-22, E-23) and the questions to the makers.
4. After their word: move K22X into `design/params.toml` and regenerate the bill, drawings and build guide.

## Setting up

- Open the repository in its dev container. Python is `/opt/venv/bin/python`; run from the repository root.
- `scratch/` is not in git because it holds the family's private files (order e-mail, map, first draft). Copy it over privately if it is needed. **Never commit it:** this repository is public.
- The container still lacks `poppler-utils`, needed to read the makers' PDFs (AGENTS.md rule 8).

| Command | Expected |
|---|---|
| `python -m pytest -q` | 163 passed. Run one process per test file at the same time: the study file alone takes several minutes |
| `python -m canopy.parking_report` | About a minute on 16 cores or more. Leaves its files unchanged |
| `ruff check canopy tests` | Clean |
| `python -m canopy.report` | Exits with an error on purpose while the hold stands: 10 rows above 1.00. Should leave `git status` unchanged; on 2026-12-30 six files differed only in which of two equal members is named, and were put back |
| `python -m canopy.study` | About 5 minutes on 16 cores. Needed after any change to an input, the loads, the frame or the checks |
| `python -m canopy.site`, then `mkdocs build --strict` | Builds without a warning |
