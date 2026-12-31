# McAfee farm solar canopy

Two solar canopies for the farm: 40 panels, 18.4 kW, on galvanized steel posts with a timber top, open underneath for storage.

**Start here: [the plan](docs/plan/plan.md)**, then the [build guide](docs/plan/build.md).

**Not for construction yet.** Nothing here is to be ordered, dug or built before the family's engineers have reviewed it.

![One canopy from two sides](docs/plan/overview.png)

**Web site:** <https://mcafee-farm.github.io/solar-canopy/> has the documents with navigation and search. It is built from the `main` branch.

| | |
|---|---|
| [docs/plan/plan.md](docs/plan/plan.md) | The plan: what it is, strength, cost, what is not settled |
| [docs/plan/build.md](docs/plan/build.md) | Build guide: every step with its picture, parts, tools and checks; the same as data in `docs/plan/guide/steps.json` |
| [docs/plan/](docs/plan/) | Materials, cutting list, checks and forces (CSV), drawings (DXF, SVG, PNG), 3D model (STEP) |
| [docs/calcs/solar.md](docs/calcs/solar.md), [docs/calcs/electrical.md](docs/calcs/electrical.md) | Production; strings and wire sizes (still valid) |
| [docs/open_questions.md](docs/open_questions.md) | Everything not yet settled, by who has to answer |
| [docs/review.md](docs/review.md) | Independent reviews and how each finding was resolved |
| [design/steel_canopy.toml](design/steel_canopy.toml), [design/params.toml](design/params.toml) | Every design input: the canopy; loads, soil, panels, wiring |
| [references/](references/) | Data sheets, code reports and weather data |
| [AGENTS.md](AGENTS.md) | Rules and conventions for working in this repository |

Earlier designs, superseded on 2026-12-31 and kept for the record: the [first, all-timber proposal](docs/proposal.md) with its [build guide](docs/build_guide.md), [bom/](bom/) and [cad/](cad/);
the [comparison study](docs/study/comparison.md); the [parking study](docs/study/parking/comparison.md).

Not a stamped design: it needs review by an Ohio professional engineer before construction.

## Changing the design

The canopy is in `design/steel_canopy.toml`; loads, soil, panels and wiring are in `design/params.toml`, lumber properties in `design/materials.toml`. After a change:

    python -m canopy.steel             # the plan: rewrites docs/plan/ (about a minute)

The earlier designs share the loads and lumber values and have their own commands:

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
| `canopy/steel.py`, `canopy/steel_doc.py`, `canopy/steel_guide.py` | **The plan:** geometry, frame model, checks, quantities; drawings and documents; the build guide |
| `canopy/geometry.py` | First design: every member, rail, panel and pier position from the parameters |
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
