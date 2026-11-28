---
name: sf014-sofa-project
description: "SF-014 rolled-end curved sofa pack — scope, where it lives, the 2026-11-19 photo form study, REV-B, and REV-C (rolled back all round, arm-end cuff, harness + CP-SAT layout)"
metadata:
  node_type: memory
  type: project
  originSessionId: 2a02963a-e3d8-422a-8efe-dc6eb7e976fe
  modified: 2026-11-19T19:37:28.325Z
---

On 2026-11-19 the user asked for a manufacturing pack for the SoftZ "Rolled End Curved Sofa SF-014" (https://softzfurniture.com/products/sf-014/). SoftZ publishes only the overall size, 340 x 160 x 75 cm, and 3 photos. The pack reuses the black-leather-chair (BLC) pipeline exactly, except for the arm. See [[blc-arm-failure-lessons]].

History:
- REV-A was fitted to one annotated photo; the user said the middle module was too narrow.
- The form study (`red-curved-sofa/form_study/`) fitted 3 cameras plus the outer form to all 3 photos. The user approved it.
- REV-B was built from that form (`build/form_rev_b.json`).
- **REV-C (current).** The owner circled details REV-B missed:
  - The crease must stop a little behind the arm end face.
  - Module B's back must have A's rolled shape, not be rectangular.
- REV-C changes:
  - The rolled section with its crease now runs round the whole back: A, B, C, the C rear corner (a diagonal corner former, C08/C09) and the C arm.
  - The crease stops 90 mm behind both end faces and fades out over 60 mm (photo measurement: 95-122 mm).
  - The module joints are rounded (radius 50) so they read as grooves.
  - The GLB metadata now states the real size.
  - Pack: `كنبة_حمرا_مقوسة_امشي_بالترتيب_نسخة_ج.zip`.

Method the user asked for: "the harness and operational research, the same as Shiftify Web". It means `~/Developer/shiftfy/shiftfy-web/tools/optimizer`: a formal model from the primary source, hard rules plus priced goals, an independent checker as oracle, CP-SAT cross-checked by HiGHS and DP, and a blind test. For the sofa this lives in `red-curved-sofa/harness/`:
- `SPEC.md` and `spec.json`
- `measure.py`
- `check_form.py`, which reads only the GLB, the approved form and the spec. REV-B passes 6 of 19, REV-C 19 of 19.
- `or_crosscheck.py`
- `blind_export.py`; its answer key is at `~/craft-suite/projects/sf14-blind-key/key.json`.

The back layout comes from `src/layout_or.py` (CP-SAT):
- B uses 7 former pairs, C uses 5.
- Rules: skin span 330 mm, deck span 560 mm.
- It found an unchecked REV-B deck span of about 640 mm next to the chaise.
- OR-Tools 9.15 was added to `../.venv`.

Results: verify 2312/0, handoff 563/0. Photo gate (outline/chaise): P1 91/83, P2 91/83, P3 92/85.

**Why:** the user wants a recognisable replica, and engineers notice small details. Missing details after a build frustrated them. Audit every photo detail against the spec before calling a revision done.

**How to apply:**
- Change sizes only in `src/model.py`, then run `src/build_all.py`. That runs the harness, and verify fails the build if any feature fails.
- Still unconfirmed: depth (2.4 m vs the published 1.6 m); the C arm end and the B/C rears, which no photo shows (inferred); and the A end face, which sits about 0-48 mm short of the photo.
- Engineering choices still not signed off: back 260, arm end face shape, the 560 deck rule, and the chaise skin split.
