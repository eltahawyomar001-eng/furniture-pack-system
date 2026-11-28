---
name: feedback-progress-updates
description: "On long multi-step jobs, post short progress updates often; silence reads as having stopped"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 337b7ae2-a7db-48d7-b317-16dadf6f7af0
  modified: 2026-10-17T17:13:50.333Z
---

During a long build (research + drawings + CNC files), the user asked "why did you stop?" after a stretch of tool calls with no visible message.

**Why:** they can't see tool calls as progress; long silence looks like a stall.
**How to apply:** on long jobs, write one short line of status every few steps (what's done, what's next), especially before slow steps (nesting, renders, background builds).

Related: [[user-egypt-factory]].
