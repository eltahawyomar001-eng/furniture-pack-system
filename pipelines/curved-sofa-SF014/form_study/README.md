# SF14 form study: replicate the SoftZ SF-014 outer form from the photos

This stage finds the shape only. The REV-A pack (CNC, drawings, guides, handoff) is untouched, and nothing here is for production until the form is approved.

## Deliverables

- `SF14_reference_analysis.pdf` is the report: raw material, the traced feature list, method and cameras, the measurement table with held-out ranges, overlays, the held-out test, the feature checklist, the floor-tape check, and open unknowns.
- `SF14_form_approval_drawings.pdf` holds three A3 sheets at true scale (print at 100 %): plan + front view at 1:20, two sections at 1:10, and the full-size floor-tape layout with the P1 photo station.
- `SoftZ_email_DRAFT.txt` asks SoftZ for module sizes. It has **not** been sent.
- `form_study_results.json` holds every number: dimensions, held-out dimensions and scores, cameras, and form parameters.

## Raw material

- `../reference/original/` holds the three SoftZ images exactly as published (`.webp`), with PNG copies. SoftZ publishes only these three.
- `../reference/SF014_photo_1_main.png` (used by REV-A) has hand markings burnt in. It is **not** used here.
- Images of the same design sold elsewhere (Alibaba, Orniture) were used to check the layout only. They are other units, and some are AI-edited.

## Pipeline (`src/`, run with `../.venv/bin/python` from `src/`)

| step | file | what |
|---|---|---|
| masks | `masks.py`, `labels.py` | sofa silhouette per photo; houndstooth chaise by GrabCut seeded from a texture map; throw cushions masked out (loose accessories) |
| features | `observations.py`, `crop.py`, `tiles.py` | hand-traced seams, piping, creases, joints, glides from 3-4x gridded zoom crops; P1 seat bottoms traced automatically |
| model | `formmodel.py` | parametric outer form (26 numbers); width and depth are outputs, not inputs |
| render | `render.py` | slice renderer with exact plane depth (about 20 ms per photo) for outline and chaise overlap |
| fit | `fit.py`, `run_fit.py`, `stageb.py`, `pipeline.py` | stage a: robust least squares on features (multi-start); stage b: plus whole outlines; then leave-one-photo-out |
| output | `drawgeo.py`, `sheets.py`, `figures.py`, `deliver.py` | orthographic geometry scaled to W = 3400, A3 sheets, figures, report |

Rebuild: `python pipeline.py start_bridge.pkl` (about 25 min), then `python deliver.py`.

## Limits

These are three product photos, not a scan. Lens focal length and camera distance trade against each other, so **overall depth is the least certain number** (see the held-out range in the report). The joint between the middle back and the curved arm-back is hidden behind a throw cushion in all three photos. The back of the sofa is never shown.
