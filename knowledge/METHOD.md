# The method, as executed: from product photos to a factory pack

This describes exactly what was done for three products, with the real code in `pipelines/`:
- the swivel chairs, built first;
- the leather chair, which was manufactured;
- the SF-014 curved sofa, the most complete and the one to copy.

Each step names its script. When this document and the code disagree, the code wins.

## 0. The setting
- **The factory, in Egypt:**
  - a CNC router cutting 2440 × 1220 sheets with a 6 mm bit;
  - a metal and welding shop with access to laser cutting;
  - heat presses;
  - carpenters and upholsterers.
- **The people who use the pack:**
  - the owner;
  - a courier, who is not the owner and carries the pack to the factory;
  - the engineer;
  - the CNC operator;
  - the carpenter;
  - the smith;
  - the upholsterer;
  - purchasing.
- **Language:** everything a worker reads is in Egyptian colloquial Arabic. File names inside the handoff are Arabic, except CNC DXF names, which stay ASCII because some CNC software can't read Arabic names.
- **Materials:**
  - 18 mm plywood (كونتر 18) for frames;
  - 4 mm ply, two layers, or 8 mm flex ply (أبلكاش مرن) for bent skins;
  - beech for cleats and blocks;
  - HR foam in named densities;
  - glides and bolts that can be bought in Egypt.

## 1. Research (before any geometry)
1. Collect every published fact about the product: the maker's page, the published dimensions, and the technical sheet if one exists. Use published dimensions as soon as they exist (owner #13).
2. Download every photo of the product. Search other sellers too: Alibaba listings and reverse image search turned up four more real showroom photos of SF-014. Mark AI-edited images; some resellers flip and recolour photos.
3. Find the closest designer originals with published dimensions as a sanity range. For SF-014 that was Tacchini Julep, Baxter Piaf and others.
4. Construction data with sources:
   - flex-ply minimum bend radii (Panguaneta datasheet: 4 mm → R50, 8 mm → R90);
   - grain and bend direction;
   - rib spacing;
   - webbing and sinuous spring specs;
   - foam densities and ILD per zone;
   - fabric widths and metres per zone.
5. What is available in Egypt, and the trade names to ask for:
   - plywood sheet size and price;
   - flex ply (often not stocked: plan a fallback);
   - foam makers;
   - module connectors and glides (Amazon.eg links).
6. Write it as a report tagging every number **[S]** stated by a source, **[E]** estimated, or **[P]** read from the photos. Gaps are listed, not hidden.

## 2. Feature spec from the raw photos (`harness/SPEC.md`, `spec.json`)
Before any modelling, list every visible feature with its evidence:
- the photo and pixel coordinates;
- a measurement through the solved cameras where possible (`harness/measure.py`);
- a status: **seen**, **measured** or **inferred**.

Examples from SF-014:
- the crease stops 95–122 mm behind the arm end (two photos);
- the arm-back wraps the chaise as a half-moon;
- the module seams read as 43 mm grooves;
- the rolled section continues round every module.

Inferred features (parts never photographed) are marked as such, and follow the owner's instruction plus continuity with what is visible.

## 3. Form study and approval gate (`form_study/`)
- **Masks:**
  - the silhouette per photo;
  - patterned fabric zones by GrabCut seeded from a texture map;
  - throw cushions masked out.
- **Features:** seams, piping, creases, joints and glides, hand-traced on 3–4× gridded zoom crops.
- **Parametric outer form:** 26 numbers. Width and depth are *outputs*.
- **Renderer:** a slice renderer with exact plane depth, about 20 ms per photo.
- **Fit:**
  - stage a: robust least squares on the features, multi-start;
  - stage b: adds whole-outline overlap;
  - then leave-one-photo-out, to see which numbers each photo really pins down.
- **Outputs:**
  - a reference analysis PDF;
  - A3 approval drawings at true scale;
  - a full-size floor-tape layout the owner can tape out and photograph from the same camera station;
  - a draft email to the maker asking for module sizes.
- **Gate:** the owner approves the form ("i approve") before any engineering. Depth was the least certain number; keep a number like that open.

## 4. One parametric model (`src/model.py`)
- **Single source of truth.** Coordinates are in mm: x across, y front to rear, z up. `P = dict(...)` holds every size, and anything derived is computed from it.
- **Parts** are shapely polygons with holes, each with an id (`SF14-B04`), Arabic and English names, a quantity and a thickness. **Placements** give every instance a 3D origin and axes.
- **Engineering rules live in the model as named constants, each with its reason in a comment.** Examples:
  - `CUFF`;
  - `SEAM_R`;
  - `CORNER_R`;
  - spans H2 ≤ 330 and H3 ≤ 560;
  - foam 15–75 mm over the frame;
  - mortise clearance 0.25 mm per side;
  - 15 mm part gap and stock edge.
- **REVISION, STATUS and ISSUE_DATE** are printed on every sheet and document. Bump REVISION for any change.
- **The frame is the shape** (lesson B1). A rolled arm is built as base plate → lower formers → crease plate → upper formers → top plate. Every joint is a CNC tab in a CNC mortise, and skins of 2 × 4 mm ply are glued over the formers. Foam only softens: at least 15 and at most 75 mm, checked.
- **Layout by optimisation** (`src/layout_or.py`). Former and bearer positions are an arc-flow problem on a 10 mm grid:
  - hard rules: skin span (H2), deck span (H3), minimum bearer run (H4), bearers only on formers (H5);
  - goals priced in one place: former 10, bearer 6, sag 10·(g/330)⁴ and 6·(g/560)⁴;
  - solved by CP-SAT with one worker, seed 7 and linearization 2, so the same input gives the same answer and the optimum is proven;
  - the result is cached by a hash of the problem.
  
  This is the Shiftfy optimiser method: a formal model, hard rules with evidence, priced goals, an independent oracle, a solver cross-check and a blind test.

## 5. Generated outputs
| Output | Script | How |
|---|---|---|
| CNC nests | `cnc.py` | Deterministic shelf nesting on 2440 × 1220 sheets with a 15 mm gap and edge. Skins keep their developed length along the 2440 side, so the bend runs the right way. Contours are fitted with arcs and read back; the fit tightens or falls back to segments if it leaves the outline by more than 0.05 mm. Layers: `CUT_OUTSIDE_THROUGH`, `CUT_INSIDE_THROUGH`, labels and marks on no-cut layers. Holes and mortises are cut first. A preview PNG is made per sheet (`pdftoppm`). |
| Drawings | `drawings.py`, `cad.py` | CADCraft, driven by writing a calls JSON and running `python3 ~/.claude/skills/craft-suite/scripts/craft_mcp.py run cadcraft build/<sheet>.json --root <project>`. Each sheet is drawn at true size, with the ISO A3 frame drawn k times larger, and exported with `exportpdf` at scale 1:k, fit off, over that window, so it prints at true scale. First-angle symbol, ISO 2768 tolerances, a title block with revision, status and date. Arabic text goes through `tr()`, and a missing translation fails the build. Arabic ranges are written "من 8 لـ 10". The sheets are joined with `qpdf --empty --pages … -- set.pdf`. |
| 3D | `meshes.py`, `render_cpu.py` | Swept sections make the finished body. Exported as GLB (metres, y-up) with `extras.dimensions_mm` computed from the meshes, and rendered to previews: finished, rear and frame views. |
| Lists | `model.py` export, `docs.py` | CSV files with a UTF-8 BOM so they open in Arabic Excel: cut list, timber, foam (per zone with density), purchasing, QC plan, dimensions, setting-out. |
| Documents | `docs.py`, `handoff_docs.py` | HTML is converted with `wordcraft-cli convert x.html x_raw.docx`, then python-docx fixes RTL, page breaks and tables, then `wordcraft-cli convert x.docx x.pdf`. Documents: shop guide, owner summary, release notes ("what changed"), start-here guide, confirmation file. |
| Handoff (stays with us) | `handoff.py`, `send_pack.py` | Numbered Arabic folders in the order of the job: `00_ابدأ_هنا…`, `01_اتفق_على_الشكل_مع_صاحب_الشغل`, `02_راجع_المقاسات_مع_المهندس`, `03_هات_الخامات`, `04_ودي_الخشب_للقص`, `05_النجار_يركب_الشاسيه`, `06_المهندس_يفحص`, `07_المنجد_عينة_بالقماش_الرخيص`, `08_بعد_الموافقة_كمل`, `09_راجع_واستلم`, `10_تفاصيل_للمهندس`. Each folder opens with "00_افتحني_الأول_هتقول_إيه_لمين.pdf" (what to say to whom) and a .txt copy in case the PDF won't open. A file finder CSV and one zip complete it. |

**Per-trade packs (`trade_packs.py`, `leak_mark.py`, `verify_trade_packs.py`, `find_leak.py`).** The full handoff stays with us. Each person at the factory gets one zip with only their trade's stages, sent to them directly:

| Trade | Stages |
|---|---|
| factory owner | 01 |
| engineer | 02, 06 and 09, plus the shop guide as PDF |
| purchasing | 03 |
| CNC operator | 04 |
| carpenter | 05; told the shop guide is with the engineer |
| upholsterer | 07 and 08, plus finished-look pictures |

- **Nobody gets:** stage 00 or 10, GLBs, editable DOCX, data files, code or the full index.
- **The confidentiality notice:** each pack opens with one naming the person, the date and the issue.
- **The leak mark on the CNC files.**
  - Each part moves a few mm (one of 9 symbols, 4 mm steps), drawn at random per recipient, where the 15 mm gap and edge allow. Labels and bend arrows move with the part.
  - The sheet pictures are redrawn in CADCraft from the marked files.
  - On SF-014, 121 of 143 parts can carry it.
  - **Tests:**
    - one leaked sheet with labels stripped and every layer renamed was traced to the right one of two shops: 22 of 22 parts against 19 %;
    - a whole pack matched 120 of 120 parts.
- **The private log.** `trade_packs/registry.json` holds the recipients, file hashes, seeds and symbols, plus snapshots of the master DXFs. Never commit it.
- **New issues.** A new issue is made only when the pack, the recipients or the code change.
- **Verify** has about 560 checks. Planted faults were each caught: a file changed after packing, a log that disagrees with the mark, engineering files leaking to the carpenter, and a trade left out.
- **Limits:**
  - re-nesting the sheet removes the mark;
  - two recipients pooling their files are both named;
  - a copy redrawn from a finished piece carries no mark.

## 6. Verification: the build stops on any failure
- **`build_all.py` order:**
  1. model
  2. CNC
  3. render
  4. harness: measure, check_form, or_crosscheck
  5. reference_check (photo gate)
  6. drawings
  7. verify
  8. docs and handoff_docs
  9. verify again
  10. docs again
  11. send_pack
  12. verify_handoff
  13. trade_packs
  14. verify_trade_packs
- **`verify.py`, about 2300 checks on SF-014:**
  - **DXF:** units are mm; database audit; only closed LWPOLYLINE or CIRCLE; text off the machining layers; read-back equals the model; hole counts; net area; 15 mm gap and edge; every part exactly once at its true quantity.
  - **Fit:** no positive-volume collision between any parts and skins (sliced every 9.5 mm and at every plate face); every tab in its mortise; 0.25 mm clearance; vertical parts span plate to plate; skins in contact with the frame.
  - **Shape:** frame inside the finished section; foam 15–75 mm; crease groove 10–20 mm; back profile equals arm profile; the plan relations the owner asked for (half-moon wrap, straight joint, middle seat length).
  - **Engineering:** bolts at the module joints; glides with pads; layout OPTIMAL; H2, H3 and H5 hold; three solvers agree.
  - **Photo:** the independent checker passes every feature; the photo gate overlap is ≥ 90 % (chaise ≥ 78 %) on all three photos.
  - **Paper:** A3 size; true-scale frame corners; Arabic text present; sample status on every sheet; 17 sheets.
  - **Documents:** no placeholders; Arabic text present.
  - **GLB:** valid glTF 2; scope; real size.
  - **CSV:** BOM; rectangular rows; cut list equals CNC count.
- **Independent harness (`harness/`):** `check_form.py` reads only the exported GLB, the approved form and `spec.json`; it never imports `src/`. It ray-casts the outer profile every 25 mm along the outline and measures each feature. It must fail the previous revision (REV-B: 6 of 19) before it is trusted (REV-C: 19 of 19). `or_crosscheck.py` re-solves the layout with HiGHS and an exact DP. `blind_export.py` renders the old and new revisions through the solved photo cameras for a blind human comparison; its answer key is kept outside the project.
- **`verify_handoff.py`:** checks the zip and the folder order, that every file exists, and sizes. About 560 checks.
- **Look at every PNG** (previews, CNC sheets, drawings) before calling anything done. Label overlaps are not caught by code.

## 7. Gates for the shop (the confirmation file)
Five stop/go gates, each with a number to measure from the same model:
1. **After the first CNC sheet.** A rib goes into its slot by hand; key heights ±1 mm; part count. Most failures here mean the plywood isn't really 18 mm: measure it and rebuild.
2. **After a dry assembly of the frame.** Heights ±2–3 mm; every rib touches the ring.
3. **After the mechanism, if any.** Smooth, with no play; height ±5 mm.
4. **After a sample upholstered in cheap fabric.** Overall sizes ±20 mm; three people sit on it; photograph it from the same angle as the reference and compare; tip tests (the swivel chairs used 60 kg on the seat edge).
5. **After the leather.** No wrinkles; the mechanism works; labels fitted.

Money follows the gates: one sheet first, then all the wood, steel and bearings, then foam and cheap fabric. The expensive cover (leather) is bought only after gate 4.

## 8. Revisions and reporting
- **To change anything:** edit `model.py`, bump REVISION, rebuild with `build_all.py`, then run `send_pack.py`. It produces `SEND_REV-x` with a "what changed" page and a recut list for parts already cut from the old revision. Never delete old revisions.
- **Every document states the honest status:** "for the sample" (للعينة); what is estimated; what is still open (for SF-014: the depth, and the rear that was never photographed).
- **Report results as measured:** check counts, failures, what was not verified. A rule with no check is reported as unchecked.
