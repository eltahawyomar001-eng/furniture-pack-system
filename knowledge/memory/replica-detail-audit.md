---
name: replica-detail-audit
description: "For furniture replicas from photos, audit every visible detail with a written spec and an independent checker before calling a revision done"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2a02963a-e3d8-422a-8efe-dc6eb7e976fe
  modified: 2026-11-19T19:37:38.239Z
---

When a model replicates a product from photos, the user expects every visible detail to match. Examples:
- where a crease starts and stops,
- how the joints between modules read,
- whether a back carries the same roll as the arm next to it.

Missing ones look awful once built, and engineers notice them. On 2026-11-19 they were angry that SF-014 REV-B missed two such details after an approved form study.

**Why:** overall shape and dimension fits (silhouette IoU) pass even when local details are wrong. The user builds from the pack and only finds out at the sample stage.

**How to apply:**
- Before calling a revision done, write a feature list from the raw photos, with evidence for each feature (photo, pixel, measurement through the cameras).
- Mark what is seen and what is inferred.
- Check the exported model against that list with a checker that does not import the build code, and make it fail on the old revision first.
- Treat continuity as a feature too: if a section runs along one module, check that it continues across neighbours.
- See [[sf014-sofa-project]] (`harness/`).
