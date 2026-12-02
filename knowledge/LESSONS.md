# Lessons: every rule, where it came from, and what enforces it

Each row gives a rule, its origin, the check that enforces it, and the gate it sits at.
- **Origin** is a dated owner message (numbers refer to [OWNER_REQUIREMENTS.md](OWNER_REQUIREMENTS.md)), a physical sample, or a check that failed during a build.
- **Check** is the file and check label that enforces it in the pipelines. **none** means nothing in the code enforces it yet: treat those rules as the ones most likely to be skipped, and enforce them by hand.

Paths are relative to `pipelines/`. SOFA = `curved-sofa-SF014`, SWIVEL = `swivel-chairs-BWL-PTL`, BLC = `leather-chair-BLC`.

## A. Rules from the owner's messages

| # | Rule | Origin | Check | Gate |
|---|---|---|---|---|
| A1 | Design for the owner's CNC router with the Craft Suite (CADCraft). It must be "super super accurate" because it is cut for real. | #1, 2026-10-16 | SOFA/BLC `verify.py`: DXF units mm; closed contours only; contour read back equals the model (Hausdorff < 0.12 mm); net area matches; hole count matches; all parts exactly once | CNC |
| A2 | Every note for workers is in Egyptian colloquial Arabic, at the level a sanay'i speaks. | #2, #4 | `cad.py`: any English string without a translation fails the build (`MISSING`). `verify.py`: "Drawing has Arabic text"; "Arabic PDF document text exists" | Drawings, docs |
| A3 | Research online how to make it in this Egyptian factory with its machines (CNC, heat presses, welding). Say whether mechanisms are available in Egypt, and give reasons for each choice. | #4, 2026-10-17 | none (shop guide sections "why this method" and "available in Egypt?") | Research |
| A4 | Separate papers for the engineer and for each machine's workers. | #4 | `verify_handoff.py`: every stage folder and file exists | Handoff |
| A5 | Before money is spent: if every person follows the steps exactly, the result must be the chair in the photos. Give a simple flow that proves it. | #8, 2026-10-17 | SWIVEL `verify.py` "Build audit (physical fit)"; `guide_verify.py` and `flow.py`: 5 stop/go gates, each with a number to measure | Confirmation doc |
| A6 | Fixes go out as a corrected folder that says what changed. Someone else carries it to the factory. | #9 | `send_pack.py`: REV in every file name, WHAT-CHANGED page, recut list for parts already cut | Revision |
| A7 | Delete what is broken and keep only what is fixed. One small zip, ordered and named in Arabic, explained "as to a small child". | #10 | `verify_handoff.py`: zip contents, numbered order, sizes | Handoff |
| A8 | Make exactly the chair in the photo (no ottoman). The seat is split front/rear, not left/right. One arm, on the right, covering only the rear part. | #12, 2026-10-22 | none in BLC (it drew two arms, see C1) | Form |
| A9 | Do not copy the pack another tool made; follow the pipeline Claude built. | #12 | none | Method |
| A10 | Use published or researched dimensions as soon as they exist, before estimating. | #13 | SOFA: envelope check records SoftZ's published depth (1600 against 2419: still open) | Form |
| A11 | Reuse the method, but the arm must come out right; research all data online; make it "more perfect" than the leather chair. | #14, 2026-11-19 | See B1 | All |
| A12 | The owner summary is a PDF, not a web artifact. | #15–#17 | `verify_handoff.py`: `00_OWNER-SUMMARY_AR.pdf` exists | Handoff |
| A13 | Round chaise: the arm-back wraps it like a half-moon and runs straight on into the back. Not a circle sliced off. | #18, #19 | SOFA `verify.py`: "Chaise seat follows the arm-back round its back and left side (half-moon)"; "Back line smooth … tangent"; "Chaise right side is one straight edge" | Form |
| A14 | Hyper-analyse the reference and replicate it ("I want a replica"). Proportions such as the middle width must match at first sight. | #20 | SOFA `form_study/`: 3 photos, solved cameras, leave-one-photo-out test. `verify.py` photo gate: outline overlap ≥ 90 % on every photo, chaise ≥ 78 %; "Middle seat runs along the whole middle back" | Form approval ("i approve", #22) |
| A15 | Small details matter, because engineers notice them. The crease stops a little behind the arm end. Module B's back has the same rolled shape as A. | #24, 2026-11-19 | SOFA `harness/check_form.py` (reads only the exported GLB): K3/K4 cuff, K1/K5 section continuity per module, K6 seam channels, K7 metadata. `verify.py`: "Back rear profile = arm outer profile" | Release |
| A16 | Use the harness and operational research, as in the Shiftfy optimiser, plus the Craft Suite skill. | #24 | SOFA `layout_or.py`: CP-SAT proves OPTIMAL. `or_crosscheck.py`: HiGHS = exact DP. Rules H2, H3, H5 checked in `verify.py` | Engineering |
| A17 | Compare with outside work and say plainly where ours is weaker. | #25, #26 | `evidence/outsider_aston_pack_defects.md` X1–X11 | Review |

## B. Rules from physical samples

| # | Rule | Origin | Check | Gate |
|---|---|---|---|---|
| B1 | The frame must be the shape. Build curved parts from CNC profile formers plus bent or flex-ply skins; foam only softens. | Leather chair sample: "perfect except the arm". The upholsterer could not get the rounded arm, the arm parts didn't fit or were weak, and the size came out wrong (#14). BLC `model.py` shows why: the arm is a box (cheek + inner wall + 6 ribs + a flat 150 mm cap), and the foam list says "rough cutting blocks; sculpt to drawing and test; no sewing templates". | SOFA `verify.py`: "Arm frame stays inside the finished section"; "Foam over arm frame at least 15 mm"; "Foam over arm frame at most 75 mm (shape comes from wood, not foam)"; same for the back | Engineering |
| B2 | Joints locate themselves: tabs in CNC mortises, never butt joints on cleats. | Same sample (arm parts didn't fit). BLC `model.py`: "Butt joints bear on cleats; no invented slot fits". | SOFA `verify.py`: "Every tab sits inside its CNC mortise" (≥ 150 tabs); "Mortise clearance 0.25 mm per side"; "Every vertical part spans plate bottom to plate top"; "Skin rests on frame (glue line contact)" | CNC, dry fit |
| B3 | Bolt arms and modules to the seat frame; never only glue or screw them. | Same sample (arm weak) | SOFA `verify.py`: "Joint bolts: 3 at B/C, 2 at the A/B backrest and 2 on the chaise seat joint" | Engineering |
| B4 | Every arm and back size gets its own dimension, and the shop gets a 1:1 printable profile template. | Same sample (arm came out the wrong size) | SOFA `drawings.py`: section sheets and upholstery gauges (K-parts on the CNC sheets) | Drawings |
| B5 | Keep the pack and what was actually built the same thing. | The built-sample photo (2026-11-28) shows a front/rear-split seat and a rolled back, which matches the reference, not BLC's two-arm render. See `evidence/built_sample_review.md`. Open question. | none | Sample |
| B6 | Fit audit before cutting. On the swivel chairs this found: lightening holes in fin joints, rib tops needing to drop by up to 3.3 mm under a tilted ring, a hinge core sitting beside its rail instead of on it, T-nuts on the wrong side with a bolt too short, and a collar rubbing the bearing. | Swivel chairs audit, 2026-10-17 (#8) | SWIVEL `verify.py` "Build audit (physical fit)" | Before CNC |

## C. Rules from checks that failed or were found missing

| # | Rule | Origin | Check | Gate |
|---|---|---|---|---|
| C1 | A whole-outline match is not enough: write a feature list from the raw photos (seen / measured / inferred, with pixel evidence), check every feature with an independent checker, and make the checker fail the previous revision first. | REV-B passed the outline gate but missed A15. The new checker scores REV-B 6 of 19 and REV-C 19 of 19. | SOFA `harness/SPEC.md`, `spec.json`, `check_form.py` | Release |
| C2 | Seat deck span ≤ 560 mm between bearers (18 mm ply under 140 mm of foam deflects about 1 mm at 3 kPa). | REV-B had about 640 mm next to the chaise, never checked. CP-SAT was infeasible at 420. | SOFA `verify.py` H3 | Engineering |
| C3 | Skin span ≤ 330 mm between formers (2 × 4 mm ply at 2 kPa deflects about 0.9 mm). | REV-B C module had 363 mm | SOFA `verify.py` H2 | Engineering |
| C4 | File metadata must state the real size. Engineers read it as-is. | REV-B GLB said 3400 × 1600 × 750, left over from REV-A | SOFA "Finished GLB sofa body W × H × D"; K7 | Release |
| C5 | Module joints that read as grooves in the photos are rounded so they read the same. | REV-B seams met nearly flush; checker K6 | SOFA K6 (opening ≥ 40, depth ≥ 25) | Form |
| C6 | Collision is checked between every part and every skin, not only between plywood parts. | Crease plate C07 hit skin C24 by 7.33 mm | SOFA "No positive-volume collision … sliced every 9.5 mm and at every plate face" | Engineering |
| C7 | Cut-list quantities equal the CNC part counts. | REV-B build: FAIL (122 against 124). Outside pack: 2 skins listed, 3 cut (X7). | SOFA/BLC "Cut list quantities match CNC" | CNC |
| C8 | Arabic number ranges are written "من 8 لـ 10", never "8-10" (CADCraft flips them inside Arabic). | Build error in `drawings.py` | `cad.py` raises on number-hyphen-number in an Arabic line | Drawings |
| C9 | Labels never overlap parts on CNC sheets or drawings. | Overlaps on sheets 140 and 160 (SOFA); titles overlapping in the outside pack (X9) | none (fixed in `layout()`; look at every PNG) | Drawings |
| C10 | Design the joint that carries the load (back to seat, arm to seat), and the seat suspension, and list their hardware. | Outside pack X1, X2 | none | Engineering |
| C11 | Size hardware holes from the part's datasheet (an M6 T-nut barrel needs about 8 mm). | Outside pack X6 | none | CNC |
| C12 | Strength against a seating standard (EN 1728 / EN 12520 load cases; BIFMA X5.4 for lounge seating). | Never done. The swivel chairs had a manual tip test at gate 4 (60 kg on the seat edge, 25 kg on the wing tip). | none | Sample |
| C13 | Send each trade only its own stages, directly, never the full pack. No GLB, editable DOCX, data files or code leave us. | Edge plan 2026-12-01: the factory held every pack, including GLBs and editable guides. A red-team copier with the public repo rebuilt the method in about 2 h 20 min. | `verify_trade_packs.py` (need-to-know, nothing lost) | Handoff |
| C14 | Mark each recipient's CNC files with their own nesting pattern and log it privately. Trace leaks with `find_leak.py`. | Edge plan 2026-12-01 (Law 82/2002 Art 57 needs access limited and recorded) | `verify_trade_packs.py` (the mark reads back to its own recipient only; 15 mm gap and edge kept) | Handoff |
| C15 | Never write answer-key or reference numbers (a maker's published sizes used to judge a pack) into a shared file. | Red-team run 2026-12-01: `outsider_aston_pack_defects.md` quoted 2 of the 6 hidden Aston numbers, and the copier used them. | none | Research |
| C16 | Under the leak mark, every pocket, groove and label must move with its part. Tie an entity to the part that contains an interior point of it, never its first vertex; the sheet's own outline belongs to no part. | Console pack 2026-12-02: grooves that run out to a part's edge have every vertex on the boundary and stayed behind when the part moved (a mis-cut sheet); with interior anchors the sheet outline was then claimed by whichever part covered its centre. | `leak_mark.py` `_anchor` / `parts`; `verify_trade_packs.py` "every part the same shape, holes and labels" | Handoff |
| C17 | A leak is compared with every master sheet whose parts match, across all issues; re-issues keep the same part shapes. Prove the trace on a whole pack and on a decoy pack marked with a seed nobody got; one small sheet is weak evidence. | Console pack: `find_leak.py` stopped at an older issue's master and missed the real recipient; a 4-part sheet let a decoy match by chance (3 %), the whole pack traced at 3e-8 and the decoy pack matched no one. | `find_leak.py`; console `leak_test.py` | Handoff |
| C18 | Windows port: compare relative paths in POSIX form, and de-duplicate globbed files (`*.dxf` and `*.DXF` are the same files on Windows). | Console pack: a stage-coverage check failed on backslashes; a leak trace counted every sheet twice. | `verify_trade_packs.py`, `find_leak.py` | Handoff |
| C19 | A closed groove end runs on at least the bit radius + 0.5 mm past the tongue it receives: the bit leaves R3 inside corners that a square tongue end would bind on. | Console pack (owner's 5 mm locating grooves): found while porting the scorer's "slot corners the bit can reach". | console `verify.py` | CNC |
| C20 | Narrow, tall pieces (consoles, shelves): check the EN 1730 horizontal test as a tipping force (with 50 kg on the top, >= 200 N) in every position; a wall anchor is standard when the margin is under 1.5. | Console pack: closed, it tipped at 175 N until the glides moved out (227 N); the anchor kit ships with it. | console `checks.py` S5, S6 | Engineering |
| C21 | Hold back one photo and the maker's mass and shipping volume before any fitting; score them once at the end against the as-built model. | Console pack: the held-back photo scored IoU 0.944 with the form frozen; the mass came out 18 % over the maker's, a real signal that the build is heavier than theirs. | console `holdout_score.py` (reads only the key folder) | Release |
| C22 | Joint least squares over cameras and form on unioned silhouettes stalls on the kinks; alternate rounds of each camera alone and the form alone until the form moves < 0.2 mm. | Console form study: the joint solve stopped after about 20 steps with the form unmoved. | console `form_study/src/fit.py --alt` | Form |

## D. Open items (not settled)
- **Which pack the leather chair was built from.** The owner says BLC; the photo of the built chair matches the reference instead. See B5.
- **SF-014 depth.** The form study gives 2419 mm; SoftZ publishes 1600.
- **SF-014 rear and arm ends.** The B/C rears and the C arm end are inferred, never photographed.
- **Gaps with no check:** C9–C12, A3, A8, A9 and B5. These are where a new pack is most likely to go wrong.
