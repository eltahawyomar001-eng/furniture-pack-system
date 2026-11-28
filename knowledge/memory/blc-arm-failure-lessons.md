---
name: blc-arm-failure-lessons
description: "The manufactured black leather chair (BLC rev A) failed only at the arm — why, and what every future furniture pack must do differently"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2a02963a-e3d8-422a-8efe-dc6eb7e976fe
  modified: 2026-11-19T05:50:57.736Z
---

The black-leather-chair (BLC rev A) pack was manufactured and the user says it was perfect except the arm. Confirmed failures (2026-11-19): (1) the upholsterer couldn't get the rounded arm shape because the frame was a flat box + 150 mm cap and the curve was left to foam; (2) arm parts didn't fit / arm was weak; (3) arm came out the wrong size.

**Why:** the CNC frame never defined the arm's real shape, joints were butt joints with no self-location, and arm dimensions were only implied by part sizes.

**How to apply:** for any new piece (e.g. [[sf014-sofa-project]]), reuse the BLC pipeline exactly but build arms from CNC profile formers + bent/flex ply skin so the frame IS the shape; use self-locating slots/tabs checked by the verifier; bolt arms to the seat frame; dimension every arm measurement on its own sheet and ship a 1:1 printable arm-profile template; gate exports on a photo-correspondence check (as rev-C started).
