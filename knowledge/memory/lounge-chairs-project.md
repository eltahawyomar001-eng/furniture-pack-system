---
name: lounge-chairs-project
description: "Production pack for two swivel lounge chairs (BWL bowl, PTL petal) at ~/craft-suite/projects/lounge-chairs — design decisions and open items"
metadata:
  node_type: memory
  type: project
  originSessionId: 337b7ae2-a7db-48d7-b317-16dadf6f7af0
  modified: 2026-10-17T18:09:26.099Z
---

Started 2026-10-17. Folder `~/craft-suite/projects/lounge-chairs` (venv symlinked to pedestal-table's). Everything is generated from `src/model.py`; `src/build_all.py` rebuilds, `src/verify.py` runs 81 checks.

Decisions (with reasons given to the user in Egyptian Arabic):
- Frames: CNC-cut 18 mm plywood egg-crate (ribs/fins slotted into a double deck), not bent steel — no bending machine needed, upholsterers staple into wood. Heat presses not needed.
- Swivel: fabricated unit, 2 x UCF208 + Ø40 C45 shaft + welded stand on a 10 mm steel base (Ø620 BWL / Ø640 PTL). Auto-return swivel not found in Egypt, import optional.
- BWL arms: no mechanism (continuous rim roll). PTL wings: headrest ratchet hinges, 45° travel with the stop inside the hinge (a 45° rail-bevel stop was tried and rejected: the tab would collide immediately). PTL back petals fixed at 12°.
- Recommended "4th machine": industrial walking-foot leather sewing machine.

Owner-facing guide: `00_START-HERE_guide_AR.pdf` (src/guide_owner.py; needs build/guide/img: Blender step renders + white CNC images made via `cadcraft-cli convert x.dxf x.pdf` + pdftoppm). Steel goes to the laser shop as `cnc/steel/SW_steel_order_2-chairs.dxf` (12 parts for both chairs).

2026-10-17 physical-build audit (user asked for 100% certainty before spending money): fixed PTL lightening holes in fin joints, BWL rib tops lowered for the tilted ring (wedge up to 3.3 mm), PTL wing core now stands on the rail's outer half with hinges on the outer faces + 60 mm foam bevel, T-nuts from the TOP with M8x40, collar Ø50, BWL deck front-marker hole + slot letters, cut order inside-out, PTL rails mounted on the top ring before it goes on. `verify.py` has a "Build audit" section (111 checks total). `01_CONFIRMATION_AR.pdf` (src/guide_verify.py, flow.py) gives the honest answer: frame/fit/swivel verified; final look/comfort only via the cheap-fabric prototype at gate 4.

Revision B (2026-10-17): the user had already sent rev A files to the person who goes to the factory (not the user). `src/send_pack.py` builds `SEND_REV-B/` + zip (every file name ends REV-B, note 00_WHAT-CHANGED says what to do with anything made from rev A; `CNC_wood/only-if-cut-from-rev-A/PTL-101_decks-only_RECUT`). Bump `REVISION` in model.py for any future change and rebuild the pack.

The ONE package to send is now `الكرسيين_نسخة_B/` + `.zip` (3.3 MB), built by `src/final_pack.py`: numbered Arabic folders (1 ليك إنت … 6 صور), `00_اقرا_الأول.pdf`, light 300 dpi CCITT drawing set (exact A3, the vector one stays in the project), JPEG images in guides; DXF names stay ASCII on purpose (CNC software). SEND_REV-B was deleted. verify.py unzips and checks the package (124 checks). The user prefers simple, child-level Arabic explanations and one small organized zip.

Open items: all dimensions estimated from photos (prototype first), real plywood thickness, sample hinge, OWNER name in title blocks, wing tip tips the chair at ~59 kg (warning label).

Related: [[user-egypt-factory]], [[pedestal-table-project]].
