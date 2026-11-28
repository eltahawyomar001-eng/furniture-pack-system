# harness/: photo spec, independent checker, layout cross-check and blind test

This uses the same method as the Shiftfy optimiser. `SPEC.md` holds the formal model, with evidence for every feature, the REV-B deviations and the layout problem.

| File | What it does | Reads |
|---|---|---|
| `spec.json` | Hard features as numbers, with their photo evidence and the spec revision log | – |
| `measure.py` | Photo measurements through the solved cameras (arm-end cuff from P2 and P3) → `out/measurements.json` | form_study cameras, approved form |
| `check_form.py` | The oracle. It ray-casts the exported finished GLB and checks every feature → `out/results_<REV>.jsonl`, `out/findings_<REV>.md` | GLB, `build/form_rev_b.json`, `spec.json` (never `src/`) |
| `or_crosscheck.py` | The back layout problem solved by CP-SAT, the HiGHS MILP and an exact DP; all three must agree → `out/or_crosscheck.json` | `build/layout_or_cache.json` |
| `blind_export.py` | Unlabelled REV-B vs REV-C renders through the photo cameras, next to the photo crops → `blind/blind-test.html` | both GLBs, the photos |
| `baseline/` | The REV-B GLBs and previews, so REV-B can be re-checked at any time | – |

`src/build_all.py` runs `measure`, `check_form` and `or_crosscheck` after the render. `verify.py` fails the build if any checker feature fails, or if the three solvers disagree.

Re-check REV-B:

```
python harness/check_form.py harness/baseline/SF14_sofa_finished_REV-B.glb
```

REV-B passes 6 of 19 checks; REV-C passes 19 of 19.

The blind-test answer key is kept outside the project, in `~/craft-suite/projects/sf14-blind-key/key.json`.
