# AGENTS.md

Rules and guidelines for anyone (person or agent) working in this repository. Add new standing rules here when they are agreed.

## What this project is

An engineering proposal for two solar canopies at the family farm, on steel posts with a timber top: 40 panels already bought, feeding the two inverters and
batteries already installed in the main building. Start with [docs/plan/plan.md](docs/plan/plan.md); the README explains the layout.
Resuming work in progress: read [RESUME.md](RESUME.md) for the state and the next step.

## Rules from the owner

1. **Use the equipment already bought.** The list is in [bom/owned_equipment.csv](bom/owned_equipment.csv). The GridBOSS, both
   FlexBOSS18 inverters and both batteries are installed and working; the design connects to them and does not change them.
2. **The first draft informs requirements only.** The father's earlier canopy drawing shows what the family wants the canopy to
   do. Do not rely on its member sizes, connections, tilt or any other engineering conclusion; derive those independently.
3. **Priorities,** all four to be weighed in every design decision: maximum solar production; durability and robustness; low
   complexity and ease of building; room to store farm equipment and supplies underneath.
4. **Decisions already made by the owner** (do not reopen without asking; steel posts and 6 ft 6 in clearance have replaced the first two, see the end of rule 9): timber post-frame construction; about 8 ft clearance for
   small equipment; electrical scope is string design plus the DC run to the existing inverters; two 20-panel canopies rather than
   one 40-panel canopy, if the analysis supports it (it does: proposal section 3). No wood in the ground: posts stay above
   the concrete (rot at the ground line cannot be inspected). The post-base check is the standard straight-line three-term sum
   (axial, shear and moment as shares of their ratings); stricter combinations of our own making are reported for the
   engineer, not used as limits (2026-12-27). The sum is the maker's own: Simpson
   catalog C-C-2021 p. 81, footnote 9, in `references/` (S5-4, 2026-12-31). The owner wants
   more than a bare pass on the standard checks, by changes that add no risk or undue complexity elsewhere. (A target of
   about 0.85 for strength rows is the author's proposal; the owner has not set a number.)
5. **Deliverables:** bill of materials, assembly steps, load and wind calculations, production calculations, and independent
   reviews of the design. The owner also asked (2026-12-27) for an illustrated step-by-step build guide, closer to
   flat-pack furniture instructions than to an engineer's reference: one picture per step from the 3D model, the parts and
   fasteners for that step, measurements on the picture. That is [docs/build_guide.md](docs/build_guide.md), generated with
   the rest (see "Build guide" below). Everything must be easy for people and agents to read and ingestible by standard tools: Markdown for
   documents, CSV and JSON for tables and results, TOML for inputs, STEP and DXF for geometry, Python for calculations.
6. **Keep downloaded collateral.** Any data sheet, manual, code report, utility form or weather file fetched during research is
   saved under [references/](references/) and listed with its source URL in [references/README.md](references/README.md). Check
   that a downloaded PDF really is a PDF (`file <name>`): some sites serve them compressed. Do not save copyrighted standards
   (ASCE 7, NDS, NEC, building codes); cite the sections used instead.
7. **Persist rules here.** Standing rules and guidelines go in this file, not only in a chat or a private note.
8. **Tooling.** If a task needs software the dev container lacks, say so; the owner will rebuild the container. Do not work around
   a missing tool with an unreviewed substitute.
9. **Farm access and construction (2026-12-29, changed 2026-12-30).** Drive-through access is given up in exchange for
   practical tractor parking, simpler construction and lower cost: at least one usable stall for the New Holland, in and reverse
   out by the same opening; braces may cross the former routes; the outdoor lane for the Cat 420F stays. Compare alternatives using actual wheel and overhead clearances. Develop the design
   for review by the family's civil engineers before the family builds it with a backhoe and skid steer with a 36 in auger.
   The New Holland tractor is the minimum for access. Housing the Cat 420F is optional (O-18). Confirm equipment reach
   and any required approvals separately.
   **Changed again 2026-12-31:** a barn will take the heavy equipment later. Large-equipment parking and drive-through no longer drive the design;
   narrower stalls and more cross-bracing are accepted. The steeper roof (22.5 degrees) is preferred, for energy. It is a farm structure: it need not be as
   strong as a dwelling, but must stand 20 years of Ohio weather with confidence. Later the same day: leave the tractor out entirely; what counts is a simple, durable design, easy for a
   small crew with the farm's equipment, modest storage for supplies and small vehicles, and close to ideal production, with the space under the panels usable: do not separate
   panels and storage. **Decided 2026-12-31 (O-21): steel posts in concrete, no diagonals, two canopies of 20 panels, 6 ft 6 in clear at the low side.**
   This replaces "timber post-frame" and "about 8 ft clearance" in rule 4. The plan is `docs/plan/`; the timber designs and studies are kept for the record.

## Working conventions

These were adopted while building the proposal. They are how the repository stays consistent; change them deliberately.

### One source of truth

- Every design input lives in [design/params.toml](design/params.toml) (lumber properties in `design/materials.toml`). No
  dimension, load or rating is typed into a document, drawing or table by hand.
- `python -m canopy.report` regenerates `docs/` (except `docs/review.md` and `docs/open_questions.md`), `bom/` and
  `cad/`. Files that begin with a "Generated by" comment are outputs: change the parameters or the code in `canopy/`,
  then regenerate.
- Prose for the generated documents lives in `canopy/docs.py`.
- `docs/review.md` is written by hand. It records each independent review finding and what was done about it; keep it current
  when a finding is resolved or a new review is run.
- `docs/open_questions.md` is written by hand; sections 1 to 6 are about the plan, section 7 about the earlier timber designs. It is the one list of what is not yet settled, by who has to answer (owner,
  engineer, manufacturers, authorities) and of open work on the package. Add a line when a question comes up; when one is
  answered, record the answer, who gave it and the date on its line and keep the line. Do not keep a second list elsewhere:
  the generated documents and `docs/review.md` point to it.
- What each part must be when it is bought lives in `design/sourcing.toml`, one entry per `sourcing_key` of the bill of
  materials (`bom.SOURCING_KEYS`); `docs/sourcing.md` and `bom/sourcing.csv` are generated from it. A product is named as
  checked only if its maker's or a seller's page was read, with the URL and the date; otherwise it is marked not verified.
  A part whose rating or listing a check relies on is `substitution = "none"` or `"equal_only"` with the reason named. No
  prices in that file: the estimate is in the bill of materials. When research shows a product differs from what a check
  assumes, change the parameter and re-run the checks; do not adjust the text.
- Regeneration is reproducible: running the report twice must leave `git status` unchanged, and the checksums of every file
  under `docs/` (except the two hand-written files), `bom/` and `cad/` identical (check the checksums while those folders are untracked). The
  STEP files are rewritten only when the geometry fingerprint in `cad/model_manifest.json` changes.

- **Framing options are compared by `python -m canopy.study`** (about six minutes; `canopy/study.py`, `canopy/study_doc.py`), which
  writes `docs/study/`. The variants are overrides of `params.toml` kept in `design/variants.toml`: one entry each, failed ones included,
  none of them an approved dimension. Run it again after any change to an input, the loads, the frame or the checks:
  `tests/test_study.py` fails while the stored results do not match the inputs. `python -m canopy.report` does not write `docs/study/`.
- `[model]` in `params.toml` holds the frame-model options. Its values are those of the design as filed and stay so until a new frame
  is selected; a study changes them through its variants only.
- Vehicle profiles and driving allowances live in `design/equipment.toml`. Clearances come from `canopy/access.py`, always with the
  roll bar upright. A drawing or table says "passes" only when the driving allowances are left too.

- **The plan** is generated by `python -m canopy.steel` (about two minutes; `canopy/steel.py`, `canopy/steel_doc.py`, `canopy/steel_guide.py` for the build guide, inputs in `design/steel_canopy.toml`), which writes `docs/plan/`.
  `tests/test_steel.py` fails while the stored checks do not match the inputs. Rules below about bases, braces and notches belong to the first design; the general ones apply to both.

### Engineering

- Code basis: 2024 Ohio Building Code (IBC 2021), ASCE 7-16, NDS 2018 (allowable stress design), NEC 2023.
- Design for Risk Category II wind and snow and wet-service timber values, even where a lower category could be argued.
- Every check is a row with demand, capacity, ratio, governing load combination and a code reference (`docs/calcs/checks.csv`).
  A ratio above 1.00 is a failure: the report command exits with an error and `pytest` fails. Do not relax a limit to make a
  check pass without recording why in `docs/assumptions.md`.
- **Wind on the framing counts (review round 11).** The loading adopted for design development is `[adopted_loads]` in
  `design/variants.toml`: roof load at the rails, north-south wind on posts, both beam lines and knee braces (no shelter) as well as on the roof, the posts'
  east-west share along the posts. A new frame is judged on it, not on the filed loading. The report runs the filed design on both, and
  while a row is above 1.00 on the adopted loading the documents carry the construction hold (`docs.hold_notice`). The report writes everything, prints
  the rows and exits with an error while the hold stands; drawings, `bom/HOLD.txt` and `docs/guide/steps.json` carry it too. The loading is the author's reading of ASCE 7-16 29.4 and is open for the engineer (E-18).
- **Parts a variant leaves out are not in the model at all (review round 12).** Never stand in for an absent member with a small area: it still
  resists twist. An installed brace that is idle until its play is taken up is another case, with its own option (`ew_braces=False`).
- **A new frame has to stand with its bases as hinges, free to twist** (review rounds 12 and 13), or say plainly that it depends on an unpublished
  property of the base. Report a mechanism as one, not as a large ratio. Wind on a member uses its length projected square to the wind, both ways, and a test balances all loads and reactions in force and moment.
- **A bolt's rated value counts only if the parts touch and the distances are there (review round 13).** The first joints of option D were
  calculated with plates tight on a brace they did not reach, and without end distances. `open_frame.placements` lists every gap, end,
  edge and spacing distance of those joints; a test fails if one is short. Add to it with every new steel part, and look at the drawing.
- Pier rows of the study use shear and moment that act together, with their signs; a diagonal's foot is modelled where it can really land.
  The second-order share of sway (limit 0.10) is a row for every variant.
- **The parking study** (`python -m canopy.parking_report`, about a minute; `canopy/parking*.py`, inputs in `design/parking.toml`) writes `docs/study/parking/`.
  Run it after any change to its inputs, the loads or the timber values: `tests/test_parking.py` fails while the stored results do not match.
- The open frame of the study (option D) is checked by `canopy/open_frame.py` with the steel parts in `design/open_frame.toml`: a concept, not approved for fabrication.
- Where a load path is replaced, rows for parts that are no longer there are marked not applicable (`study.applies`), and the
  checks the new parts still need are named beside the count of failing rows.
- A diagonal anchored on a pier loads the pier, not the post base: base rows use `base_reactions`, pier rows `pier_reactions`.
- A result that depends on an arbitrary stiffness (the 1 % sideways stiffness of the rafters, with the bases free to twist) is given
  as a range, not as a figure.
- Mark anything assumed rather than known with `ASSUMED` in `params.toml` and list it in `docs/assumptions.md` with the effect
  of being wrong. Soil properties, tree height, wire diameter, the east-west wind shelter factor, the sway limit with
  bolt-hole slip and the posts' torsional stiffness for sway are the current examples.
- Manufacturer ratings come from the documents in `references/`, with the page or table noted. Where a rating depends on an
  installation condition (for example the post base's reinforced pedestal), design the condition in or state that it is open.
- Independent review is part of the work, not an extra: a reviewer gets the inputs and outputs, not the author's conclusions.
  Log every finding and its status in `docs/review.md`. After a change that alters members, joints or load paths, have the
  changed work reviewed again before calling it done. That includes a change the author makes on their own between reviews:
  an unreviewed seventh screw at the post tops broke a spacing rule and had to be withdrawn.
- Connection rules that came out of review (change them only with a new check and a review):
  - Through-fasteners are full-shank hex bolts bought by length, threads outside the shear planes. No threaded rod.
  - Do not notch the posts. Beams bear on bolted seat blocks.
  - Bolt capacities use the 0.7 wet-service factor, which holds only if the 2x and 4x lumber is kiln-dried after treatment
    (19 % moisture or less when drilled) and every bolt group in a green 8x8 post is a single row along the grain.
  - Where one row of bolts in a green post cannot carry the load, do not stagger the bolts (two rows take the 0.4 factor).
    Use rated structural screws with a shank under 1/4 in, laid out to the spacing table of their code report. The 0.7
    factor for those screws is a reading of NDS Table 11.3.3: say what the ratio would be at 0.4 (the post-top joint does
    not pass at 0.4) and keep it listed as open for the engineer. Do not claim a joint passes "either way" unless a row
    shows it.
  - Fastener spacing, edge and end distances are checked in the grain direction of each member joined, not only the one
    the pattern was set out in. Where the two grains differ (post and sloping rafter), keep every pair of fasteners a full
    spacing apart in any direction.
  - A tight screw group beside bolted braces is not a pin: keep the row that adds the moment it attracts to the worst
    screw, and keep the brace-slip case stated in `docs/assumptions.md`.
  - A strap or connector fastened to one ply of a built-up member needs rated fasteners, at stated positions, that carry
    its force to the ply where the bolts work. Ordinary laminating screws do not count.
  - The frame is analysed with the posts' full (Saint-Venant) torsional stiffness and again with
    `post_torsion_sway_factor` (ASSUMED). Every row is the worse of the two: neither is the safe side for all rows.
  - A stiffness reduction is safe for sway and unsafe for the moment a part attracts. The post-base and pier rows use the
    base's full published stiffness; sway uses the reduced one.
  - Loads that act together on a rated connector are added in a straight line. For the post base the pass/fail row is
    the three-term check (axial + resultant shear + resultant moment; axial is uplift or download, whichever uses more
    of its rating). The stricter readings (each direction as
    its own term; twist share added) are computed, tested for and printed in `docs/assumptions.md` for the engineer, but
    are not limits: owner's decision, see below.
  - The frame model has no play at its joints. Where play in bolt holes would move load onto another part before a
    brace bears (the post bases), keep the estimates (`design._base_with_play`: east-west braces, north-south braces
    and both) printed beside the row in the proposal and `docs/assumptions.md`, and do not describe that row as margin
    (reviews S5-1, S6-1). While any of those estimates is above 1.00 the documents carry an "open before building"
    notice (`docs.open_notice`). It comes off only when `base_play_ruling` in `design/params.toml` holds the engineer's
    or the owner's dated ruling; the author does not set it.
  - Figures quoted in prose are the worse of the two torsion runs, like the rows. Ratios of an earlier design belong in
    `docs/review.md`, not as literals in generated text.
  - Members in compression alone report fc / Fc', not its square.
  - While any row is above 1.00 the generated documents carry a "not ready to build" notice (`docs.failing_banner`). A
    row is moved out of pass/fail only by the owner's or the engineer's decision, recorded with its date in
    `docs/assumptions.md` and `docs/review.md`, and its figure stays in the documents.
  - Where a check depends on how a load is shared between fasteners, the row states the sharing assumed and the note or
    `docs/assumptions.md` gives the ratio for the unfavourable case.
  - Every joint that loads a member across its grain gets a splitting row (NDS 3.4.3.3: effective depth from the loaded edge
    to the farthest fastener, with the extra reduction within five member depths of the member's end).
  - Joint demands are the vector resultant from the frame model for each load combination, not one component of it.
  - Each member end at a joint is checked for its own force. Two beam ends that butt on a post are two joints: do not check
    the net force on the post. A fastener row counts only in the direction in which it has the end and edge distance.
  - A brace force acts at the face where its bolts hand it over, not on the centreline of the member it is bolted to. Model
    the offset; it twists the post, the beam and the post base, and each of those has a row.
  - The east-west stiffness relies on the post bases resisting twist, for which the maker publishes no rating. Keep that
    listed as open (proposal section 6, `docs/assumptions.md`, `docs/open_questions.md`) until the engineer or the maker confirms it.
  - Blocking between rafters stops them rolling over; it is not a thrust path. Thrust goes through the toe-nails and the
    birdsmouth heel.
  - Bolt lengths, the nut end and the washers under each nut come from `bom.bolt_fit`: thread bears on no more than a quarter
    of the piece under the nut (NDS 12.3.7), and the nut must still tighten after a green post shrinks 4 %.
  - Where a code report requires utilisations to be added (hurricane ties: uplift plus lateral), add them or give each
    load its own path.
- Geometry must be buildable, and tests prove it: `tests/test_fit.py` checks every pair of members for overlap, crossing
  bolts, edge distances, screw spacing against the code report, and the clearance of screws and lags from bolts. A new member
  or fastener type gets a fit test before it is called done: the screw fit test found a clash the drawings did not show.
- This is not a stamped design and the author is not a licensed engineer. Keep that statement in the proposal and the
  calculation documents. Do not present permit, zoning or utility questions as settled; list who has to answer them.

### Build guide

- `docs/build_guide.md`, `docs/guide/steps.json` and the pictures in `docs/guide/` are generated by `canopy/guide.py`
  (steps, text, part codes), `canopy/guide_model.py` (every part as a solid, from the geometry), `canopy/render3d.py`
  (the renderer) and `canopy/guide_pic.py` (labels and dimensions). `python -m canopy.report --no-guide` skips the pictures.
- The pictures come from our own small renderer, not from a CAD screenshot, so that they are reproducible byte for byte.
  Do not add a drawing step that depends on fonts, time or dictionary order.
- A figure cut off at the edge of a picture reads as a different figure. Writing a picture fails if any lettering runs
  off it or lies across a parts box (`guide_pic.Pic.save`); do not switch that off to get a picture out. Every number on
  a picture that the builder must work to is also in the step's text.
- After changing a step, have the guide reviewed as its reader would see it (pictures looked at, counts and dimensions
  recomputed). The first such review found a wrong instruction and missing measurements that the tests could not.
- Counts in the guide come from `bom.quantities` (exact, before spares). `tests/test_guide.py` requires the parts boxes of
  all the steps to add up to those counts, every timber to be fitted once, and every model part to belong to a step.
- A step's text takes its numbers from the parameters and the geometry, like the other documents. When a member, a
  fastener or the build order changes, change the step and its picture in the same edit, and look at the picture.
- The guide is for the people building. Engineering reasons stay in the proposal and the calculations; the guide says
  what to do, what to check before going on, and what must not be done.

### Web site

- The public site (GitHub Pages) is built with MkDocs from a staged copy: `python -m canopy.site` writes `build/site_src/`,
  `mkdocs build --strict` turns it into `build/site/`, and `.github/workflows/pages.yml` does both on every push to `main`.
  The workflow publishes the committed documents; it does not run `canopy.report`.
- Do not add front matter or web-only markup to the documents, and do not build the site from the working files. Anything
  the web needs done differently (links out of the copied folders, list indentation) is done to the copy in `canopy/site.py`.
- A new document is added to `nav` in `mkdocs.yml`; `tests/test_site.py` fails if a staged document is missing from it or
  a link in the copy does not resolve.
- `references/` is not copied to the site: links to it go to the repository.
- The privacy rule below covers the site: it publishes `docs/`, `cad/`, `bom/` and `design/*.toml` whole.

### Units and coordinates

- Inches, pounds, psf and degrees in the calculations; feet where a document says so; STEP files in millimetres.
- Canopy coordinates: x east, y north, z up. x = 0 is the east-west centre of a canopy, y = 0 is the low (south) end of the
  rafters, z = 0 is finished grade. The frame model uses Pynite's axes: X east, Y up, Z south.
- Wind direction "0" blows onto the high (north) edge and lifts the roof; "180" blows onto the low (south) edge and presses down.
  Pressures are positive toward the top surface.

### Code

- Python 3.13, dependencies in `pyproject.toml` (managed with `uv`); `ruff check canopy tests` must be clean.
- `pytest` must pass. Tests compare the code with hand calculations and published table values, check statics of the frame
  model, require every design ratio to be at most 1.00, and check that the BOM, the model and the drawings agree.
- Write documents for the reader who will use them: the family building it, a reviewing engineer, an electrician, an inspector.
  Plain words, numbers with units, tables where there are many numbers.

### Privacy

- `scratch/` holds the family's own files (order e-mail, map, first draft). It is ignored by git: read it, never copy it into
  tracked files, never commit it.
- The repository is meant to be public. The location is recorded only as Greene County, OH: no street address, road or
  township name, parcel number, or coordinates finer than 0.1 degree in any tracked file, generated output, file name or
  commit message. Saved weather and API responses have their coordinates and grid-cell numbers removed before they are added.
- Do not send names, e-mail addresses or the street address to outside services. Site coordinates were sent once to NREL's
  public PVWatts service to obtain weather data; that is recorded in `docs/assumptions.md`.

### Delegating work (agents)

- Owner's rule (2026-12-29): hand tasks to sub-agents running a model that matches the task's difficulty (Sonnet for
  look-ups, searches and mechanical edits; Opus for research that needs judgement and for reviews), and keep the final
  review with the lead agent. A sub-agent's result is checked before it goes into the repository: it does not edit
  tracked files unless the task says so, and its part numbers, ratings and figures are verified against the source.

### Git

- Commit or push only when the owner asks. Standing permission (2026-12-31): keep the remote branch `design-development` up to date.
- `main` publishes the public site. Push to it only when the owner asks for that push, by fast-forward, after the tests, the strict site build and a privacy check. Never force-push.
