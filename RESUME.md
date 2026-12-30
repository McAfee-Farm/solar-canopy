# Where the work stands, for resuming on another machine

Date: 2026-12-30. Written by hand for whoever continues, person or agent. Update or delete it when it no longer matches the work.

## State

- Branch `design-development` holds the design development since commit `1fcd21c` on `main` (review rounds 8 to 15, the parking study included). It is not merged: `main` publishes
  the public site on every push, and that is the owner's decision.
- **The construction hold stays.** No frame is ready to build. The bill of materials, cut lists, 3D model and build guide still describe the filed design.
- The owner gave up drive-through access on 2026-12-30 in exchange for tractor parking, simpler construction and lower cost. The parking study answers that. It proposes F15 for review.
- **The next step is Astra's review** of the parking study. The owner has not been asked to choose, and should not be until it is done.

## Read in this order

1. [AGENTS.md](AGENTS.md): the standing rules. They apply to every session.
2. [ASTRA_HANDOFF.md](ASTRA_HANDOFF.md): the results in short, and what Astra is asked to check.
3. [docs/study/parking/comparison.md](docs/study/parking/comparison.md): the parking study in full.
4. [docs/review.md](docs/review.md), round 15, and [docs/open_questions.md](docs/open_questions.md).

[CLAUDE_PARKING_HANDOFF.md](CLAUDE_PARKING_HANDOFF.md) is the request behind the study. [CLAUDE_HANDOFF.md](CLAUDE_HANDOFF.md) and [docs/study/comparison.md](docs/study/comparison.md) are the earlier access study.

## What to do next

1. Take in Astra's findings. Log each in `docs/review.md`; keep Astra's own text.
2. Most in need of a second look: the beam-to-post joint with slots and cleats, its drying gap (E-22), and corrections F15-8 to F15-13 (W-14).
3. When the reviewer has borne out a frame: put the tilt (O-19) and the stall width (O-20) to the owner with the measurements of the field sheet. Then ask the makers, get quotes and detail it.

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
