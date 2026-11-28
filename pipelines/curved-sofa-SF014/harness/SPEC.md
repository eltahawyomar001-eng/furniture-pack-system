# SF14 form spec and harness (REV-C)

This document was written on 2026-11-19, after the owner found two photo details missing from REV-B. It uses the same method as the Shiftfy optimiser (`~/Developer/shiftfy/shiftfy-web/tools/optimizer`):
1. A formal model is written from the primary source.
2. Hard rules carry their evidence.
3. Goals are priced in one place.
4. An independent checker judges the result.
5. A solver is cross-checked by a second solver and a third exact method.
6. A blind test goes to a human judge.

The primary source is the three SoftZ photos (`reference/original/`), never a drawing derived from them:
- P1 = `SF-014-main`
- P2 = `SF-014-gallery-01`
- P3 = `SF-014-gallery-02`

The cameras and the approved outer form come from `form_study/` (approved 2026-11-19).

## 1. Hard features (never broken)

| # | Feature | Evidence | Status | Checker |
|---|---|---|---|---|
| F1 | **Arm end, A:** the crease stops behind the end face and the end face is one full panel. | P3: groove tip at px (688,890), outer end corner at (785,878), so 108 mm. P2: tip at (335,695), outer corner at 392–410 px, so 95–122 mm. Both measured through the solved cameras (`measure.py`). | measured | K3.A, K4.A |
| F1C | **Arm end, C:** the same as F1. | The C arm's outer side is never visible. The arm design is the same as A's. | inferred | K3.C, K4.C |
| F2 | **Rolled outer section runs round the whole back.** It has an upper roll, a crease at 353 and a lower band set in. It runs A ring → A straight run → B back → C back → C rear corner → C arm. | The A ring and the straight run are seen in P2 and P3. The P3 top-left (the owner's small circle) shows the crease heading towards B. The B and C rears are never photographed: this follows the owner's instruction of 2026-11-19 and continuity with A and the C arm. | seen (A), inferred (B, C) | K1.\*, K5.\* |
| F3 | **Module seams read as channels on the back.** | P1: grooves at px 500 (A/B, 31 to 54 mm from the seam, depending on the depth assumed on the back face) and px 892 (B/C, 7 mm). P2: px 897 (B/C, 27 mm). In P1 the B/C dark band is 13 px, about 43 mm (`out/measurements.json`). | measured | K6.A/B, K6.B/C |
| F4 | **Envelope and outline equal the approved form.** The outline overlaps each photo by at least 90 % and the chaise by at least 78 %. | Form study, held-out tested. | measured | `reference_check.py` |
| F5 | **Files state the real size.** | Engineers read GLB metadata as-is. | rule | K7 |

The checker (`check_form.py`) reads only three things: the exported GLB, `build/form_rev_b.json` (the approved outline) and `spec.json`. It never reads `src/`. It casts horizontal rays at stations every 25 mm along the approved outer line and measures the outer profile e(z). From that profile it gets:
- the crease depth against the upper roll,
- the lower-band inset,
- the crease height,
- the cuff length from each end face,
- each seam groove measured across the back face.

## 2. Deviations of REV-B (found by the checker and the layout model)

| # | Deviation | Effect | Found by |
|---|---|---|---|
| D1 | The crease ran straight through both arm end faces. | The end face was notched instead of being a full panel. | owner; K3/K4 FAIL |
| D2 | The B back was a rectangular slab with no roll or crease at the rear. | The rear read as a box behind a rolled arm-back. | owner; K1/K5 B FAIL |
| D3 | The C back rear and the C rear corner were rectangular. | The crease stopped at the C arm. | K1/K5 C FAIL |
| D4 | The module seams met nearly flush (12 mm rounding). | The channels in P1 and P2 were missing. | K6 FAIL |
| D5 | The GLB metadata said 3400 × 1600 × 750, left over from REV-A. | The file stated the wrong size. | K7 FAIL |
| D6 | The B seat deck spanned about 640 mm with no bearer next to the chaise joint. Nothing checked it. | Unchecked deck span. | layout model, rule H3 infeasible |

**Checker results:**

| Revision | Passed |
|---|---|
| REV-B | 6 of 19 |
| REV-C | 19 of 19 |

Files: `out/findings_B.md`, `out/findings_C.md`, `out/results_*.jsonl`.

## 3. Back frame layout as an optimisation problem (`src/layout_or.py`)

The rolled rear doubles every back former: each becomes a lower and an upper former either side of a back crease plate. How many formers there are, where they go, and which ones carry a seat bearer is solved, not chosen by hand.

**Decisions:** x(k) places a former pair at grid position u(k) (10 mm grid along the rear skin). b(k) puts a seat bearer in front of it.

**Hard rules:**

| # | Rule | Value |
|---|---|---|
| H1 | Joint formers stand at both ends and carry the bolts. The B/C joint former carries a bearer. | |
| H2 | Rear skin span. The 2 × 4 mm ply skin at a 2 kPa lean load deflects about 0.9 mm. | ≤ 330 mm |
| H3 | Seat deck span, measured at the widest point. On B this is measured to the chaise-joint bearer. The 18 mm ply deck at 3 kPa deflects about 1.0 mm, and about 3 mm under a 1 kN knee load. | ≤ 560 mm |
| H4 | A bearer only stands where at least 180 mm of seat lies in front of it. | |
| H5 | A bearer stands in front of a former. | |

**Goals (points, all in one place):**

| # | Goal | Points |
|---|---|---|
| G1 | Each interior former pair | 10 |
| G2 | Each bearer | 6 |
| G3 | Skin sag | 10 × (span/330)⁴ per span |
| G4 | Deck sag | 6 × (span/560)⁴ per span |

**Solved:** CP-SAT with one worker, a fixed seed and the full LP relaxation. It gives the same input → the same layout, and it proves the optimum. `or_crosscheck.py` re-solves the same problem with the HiGHS MILP and with an exact dynamic programme. All three agree:

| Module | Optimum (points) | Former pairs | Bearers | REV-B had |
|---|---|---|---|---|
| B | 80.530 | 7 | 3 radial + the chaise-joint bearer | 8 formers; the deck span next to the chaise was about 640 mm (D6) |
| C | 67.509 | 5 | 3 | 4 formers with skin spans up to 363 mm (over H2), 4 bearers |

With H3 at 420 mm the problem is infeasible on B: no radial bearer can sit close enough to the chaise joint. That is how D6 was found. A 560 mm span is safe for an 18 mm ply deck under 140 mm of foam (see H3).

## 4. Blind test (`blind_export.py`)

The test has five details, each shown as the original photo crop next to two renders through the same solved camera:
1. The arm end in P3 (the owner's circle).
2. The arm end in P2.
3. The top of the arm-back in P3.
4. The backs and seams in P1.
5. The whole sofa in P1.

One render is REV-B and one is REV-C, in random order with a fixed seed. The answer key is outside the project: `~/craft-suite/projects/sf14-blind-key/key.json`.

## 5. Spec revision log

1. **v1:** the cuff tip was defined as half the crease depth, at 85–145 mm.
2. **v2**, after the first REV-C run: the cuff tip is where the groove reaches 25 % of its depth, at 90–130 mm. This is what a photo shows as the end of the dark groove (95–122 mm). The model's cuff was then set to 90 + 60 mm fade. The seam rule did not change, but the checker's opening is now measured on the face rather than in ray units, and against each side's own face, because A is proud of B at the A/B seam. The seam radius went 30 → 45 → 50 mm until both seams passed the unchanged rule.
