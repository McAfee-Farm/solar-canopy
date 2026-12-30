# Where the work stands, for resuming on another machine

Date: 2026-12-30. Written by hand for whoever continues, person or agent. Update or delete it when it no longer matches the work.

## State

- Branch `design-development` holds all the design development since commit `1fcd21c` on `main` (review rounds 8 to 13). It is not merged: `main` publishes the
  public site on every push, and that is the owner's decision.
- **The construction hold stays.** No frame is ready to build. The bill of materials, cut lists, 3D model and build guide still describe the filed design.
- Astra, the independent reviewer, has been asked to check round 13. **The next step is Astra's review**, not more design work.
- The owner has not been asked to choose between options A and B, and should not be until that review is done.

## Read in this order

1. [AGENTS.md](AGENTS.md): the standing rules. They apply to every session.
2. [ASTRA_HANDOFF.md](ASTRA_HANDOFF.md): the results in short, and what Astra was asked to check.
3. [docs/review.md](docs/review.md), rounds 12 and 13: the findings and their status.
4. [docs/open_questions.md](docs/open_questions.md): what is open, and who has to answer.
5. [docs/study/comparison.md](docs/study/comparison.md): the full comparison.

[CLAUDE_HANDOFF.md](CLAUDE_HANDOFF.md) is the earlier request that began this work, kept for the record.

## What to do next

1. Take in Astra's findings on round 13 when they come. Log each in `docs/review.md`; keep Astra's own text.
2. Points Astra was asked to look at first: option D's last change (east-west post plate to 1/2 in, seen by no reviewer), D's stability on knee braces and hinged bases, its
   post buckling lengths, and option A's mechanism.
3. Known gaps: the shared top joint of two diagonals in A (W-10); D's welds, prying, anchors, tolerances and erection stages (E-21, W-12); B with its beams in the
   posts' plane was suggested as a fallback but never run.
4. Only when the reviewer has borne out a frame: put the choice to the owner, get quotes, then detail it.

## Setting up

- Open the repository in its dev container. Python is `/opt/venv/bin/python`; run from the repository root.
- `scratch/` is not in git because it holds the family's private files (order e-mail, map, first draft). Copy it over privately if it is needed. **Never commit it:** this repository is public.
- The container still lacks `poppler-utils`, needed to read the makers' PDFs (AGENTS.md rule 8).

| Command | Expected |
|---|---|
| `python -m pytest -q` | 140 passed. About 5 minutes in one process, a little over 2 with one process per test file |
| `ruff check canopy tests` | Clean |
| `python -m canopy.report` | Exits with an error on purpose while the hold stands: 10 rows above 1.00. Leaves `git status` unchanged |
| `python -m canopy.study` | About 5 minutes on 16 cores. Needed after any change to an input, the loads, the frame or the checks |
| `python -m canopy.site`, then `mkdocs build --strict` | Builds without a warning |
