---
name: furniture-pack-pipeline
description: "How the user wants CNC furniture jobs done: follow Claude's lounge-chairs pipeline, not the Codex one; Arabic numbered hand-off pack + zip"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 51c31346-91f3-4772-a342-a633bd47d75f
  modified: 2026-10-22T12:56:49.884Z
---

For furniture made in the user's factory (CNC router, smith, carpenter, upholsterer), follow the pipeline in
~/craft-suite/projects/lounge-chairs (BWL/PTL, made by Claude): one parametric src/model.py -> CADCraft CNC DXF
nests + true-scale A3 Arabic drawings -> Blender renders (headless CLI works when the MCP add-on is off) ->
WordCraft Egyptian-Arabic guides -> verify.py -> numbered Arabic hand-off folder + zip ordered by who gets what.
Do NOT copy ~/craft-suite/projects/lounge-chairs copy/{black-leather-chair, chair-one-arm-rev-B, chair-horizontal-rev-C}:
those are Codex attempts the user called bad (guessed dims, two arms, arm over the front roll, flat MDF back).

**Why:** the user uses real factory resources; wrong geometry wastes material. They were angry when a
delegated teammate's research (official dimensions) wasn't used immediately.

**How to apply:** take official dimensions/drawings from research (and from any teammate session) before
estimating; check the user's photo against them; explain-for-each-person pages (owner, engineer, CNC, smith,
carpenter, upholsterer, purchasing) with a gate-based plan. See [[black-chair-ernest]].
