# McAfee farm solar canopy

Engineering proposal for two timber solar canopies (40 panels, 18.4 kW) at the farm.

**Construction hold (2026-12-29).** The design as filed fails its own checks once wind on its framing is counted, and no tested
alternative is ready. Nothing here is to be ordered, dug or built yet: see the [comparison study](docs/study/comparison.md).

**Start here:** [docs/proposal.md](docs/proposal.md).

**Web site:** <https://mcafee-farm.github.io/solar-canopy/> has the same documents with navigation and search.

![Both canopies, seen from the south-west](docs/guide/overview_site.png)

![One canopy, finished, with its main dimensions](docs/guide/cover.png)

![One canopy seen from the north-east: the frame and the room underneath](docs/guide/overview_under.png)

| | |
|---|---|
| [docs/proposal.md](docs/proposal.md) | The proposal: what to build, why, what it produces and costs, what to settle first |
| [docs/study/comparison.md](docs/study/comparison.md) | Framing options compared on one loading: strength, tractor clearance, foundations, cost |
| [docs/study/parking/comparison.md](docs/study/parking/comparison.md) | Parking study: braced sheds the tractor backs out of, with a [field sheet](docs/study/parking/field_sheet.md) to measure and stake |
| [docs/calcs/](docs/calcs/) | Structural, solar and electrical calculations, plus `checks.csv` and `results.json` for tools |
| [docs/build_guide.md](docs/build_guide.md) | Illustrated build guide: one picture per step, with the parts and fasteners for that step (`docs/guide/steps.json` holds the same steps as data) |
| [docs/assembly.md](docs/assembly.md) | Build sequence with set-out dimensions, cut list and hold points |
| [docs/sourcing.md](docs/sourcing.md) | What to look for when buying each part, with a proposed product and an alternative (`bom/sourcing.csv` holds the same as data) |
| [docs/assumptions.md](docs/assumptions.md) | Assumptions and open items for the reviewing engineer |
| [docs/review.md](docs/review.md) | Independent reviews and how each finding was resolved |
| [docs/open_questions.md](docs/open_questions.md) | Everything not yet settled, by who has to answer |
| [bom/](bom/) | Bill of materials, cut list, hardware schedule (CSV) |
| [cad/](cad/) | STEP model (millimetres), OpenSCAD source, drawings as DXF, SVG and PNG |
| [references/](references/) | Data sheets, code reports and weather data |
| [design/params.toml](design/params.toml) | Every design input ([design/variants.toml](design/variants.toml): the study's overrides) |
| [AGENTS.md](AGENTS.md) | Rules and conventions for working in this repository |

Not a stamped design: it needs review by an Ohio professional engineer before construction.

## Changing the design

All inputs are in `design/params.toml` (lumber properties in `design/materials.toml`). After a change:

    python -m canopy.report            # recalculates and rewrites docs/, bom/ and cad/
    python -m canopy.report --no-cad   # the same without the 3D model and renders
    python -m canopy.report --no-guide # the same without the build-guide pictures
    python -m canopy.study             # rewrites docs/study/ (framing options; about six minutes)
    python -m canopy.parking_report    # rewrites docs/study/parking/ (about a minute)
    pytest                             # hand-calculation checks, and every design check below 1.0

The command exits with an error and lists the failing checks if any utilisation exceeds 1.0.
`docs/review.md` and `docs/open_questions.md` are written by hand and are not regenerated.

The web site is built by GitHub Actions on every push to `main` (`.github/workflows/pages.yml`). To preview it here:

    uv sync --group site               # once: installs MkDocs
    python -m canopy.site              # copies the documents to build/site_src/ and fixes their links for the web
    mkdocs serve                       # http://127.0.0.1:8000

| Module | Does |
|---|---|
| `canopy/geometry.py` | Every member, rail, panel and pier position from the parameters |
| `canopy/loads.py` | ASCE 7-16 wind, snow, dead, seismic and load combinations |
| `canopy/frame.py` | 3D frame analysis (Pynite) |
| `canopy/timber.py`, `canopy/foundation.py` | NDS 2018 member and bolt checks; pier checks |
| `canopy/design.py` | Runs every structural check |
| `canopy/solar.py`, `canopy/electrical.py` | Production model (pvlib); string and conductor checks |
| `canopy/bom.py`, `canopy/cad.py`, `canopy/drawings.py` | Bill of materials, STEP model, drawings |
| `canopy/access.py`, `canopy/study.py`, `canopy/study_doc.py` | Vehicle clearances; comparison of framing options |
| `canopy/parking.py`, `parking_checks.py`, `parking_report.py`, `parking_draw.py`, `parking_doc.py` | Parking study |
| `canopy/report.py`, `canopy/docs.py` | Writes the documents and tables |
| `canopy/guide.py`, `canopy/guide_model.py`, `canopy/render3d.py`, `canopy/guide_pic.py` | The illustrated build guide: steps and part codes, every part as a solid, the renderer, labels and dimensions |

## Dev container

    devpod up .

Then, inside the container:

    pytest                 # check the toolchain and the design
    claude                 # Claude Code; the login is kept in a volume
    uv add <package>       # add a Python package

Run `devpod up . --recreate` after changing the Dockerfile.

CAD viewer, at http://localhost:3939/viewer:

    python -m ocp_viewer &
    python my_model.py     # calls: from ocp_viewer import show; show(part)

JupyterLab (open the 127.0.0.1 URL it prints):

    jupyter lab --no-browser
