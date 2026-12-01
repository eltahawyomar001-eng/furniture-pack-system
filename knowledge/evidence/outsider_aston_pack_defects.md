# Outsider's Aston armchair pack: what it contained and its defects

Someone else made this pack with an AI chat tool and the owner got it on WhatsApp (2026-11-23). The original files were deleted from WhatsApp's temp folder before they could be saved. What survives:
- the numbers and texts read from them at the time, recorded below (renders of their files are kept privately, not in this repo).

This list is the baseline: any pack made with this system has to close every defect in it.

## What it contained
- **Files.**
  - `Armchair_General_Drawings.dxf`: plan, seat frame plan, front and side elevations, leg detail.
  - `Armchair_Wood_Parts_Details.dxf` and `.pdf`: parts and cutting list. The PDF was made by Matplotlib 3.11.2 on 2026-11-23 at 11:12 CET.
  - `Armchair_CNC_Nesting.dxf` (v1) and `_v2.dxf`: three sheets.
  - G-code: `Sheet1_Plywood18_Rings.nc`, `Sheet2_Plywood18_Blocks_Arc.nc`, `Sheet3_FlexPly4_Skin.nc`.
- **DXF format.** R12 (AC1009), with a two-line header ($ACADVER, $INSUNITS = 4). This means a short Python script wrote them; they were not exported from a CAD program.
- **Design.**
  - The back shell is stacked plywood rings with flex-ply wrapped round the outside:
    - R1–R3 are U rings, 730 × 600, R365 outer and R315 inner, 50 mm wide.
    - R4 is a 200° arc, set 10 mm further back.
    - R5 is a 170° arc, set 20 mm further back.
    - Spacers between the rings: P52 × 24 and P34 × 8.
    - Skin K is 1650 × 290, two layers of 4 mm flex ply. It is 155 mm tall at the arm ends and 280 mm at the back.
  - The shell floats 50 mm above the seat ("gap ~50").
  - The seat frame is beech:
    - S1 front and S2 rear rails, 680 × 100 × 30;
    - S3 side rails, 580 × 100 × 30, × 2;
    - S4 cross rails, 620 × 60 × 30, × 2;
    - S5 corner blocks, 130 × 130 × 36 (two 18 mm layers glued), × 8.
    
    The rail joints are dowelled.
  - The legs are 200 mm long, tapering from 40 × 50 to 24 × 24, in ash with wenge stain. Each takes an M8 × 60 hanger bolt into the corner block through a wedge plate. Front legs splay 10°, rear legs 8°.
  - Stated sizes:
    - overall height 740;
    - seat top 410 (200 mm legs plus about 210 mm of seat);
    - shell 730 wide;
    - plan 760 × 790 and 755 deep.
  - The title block says: "Dimensions estimated from photo – verify vs. catalogue".
- **G-code.**
  - 6 mm compression bit at 18,000 rpm.
  - 18 mm sheets cut in two passes (−9.2 and −18.4), 4 mm sheets in one (−4.4). The cut goes about 0.4 mm into the spoilboard.
  - Tool offset 3 mm outside the part (correct).
  - Holes under 6 mm are listed to drill by hand.
  - Tabs: Z−14 on the 18 mm sheets (about 4 mm tabs), Z−2.5 on the 4 mm sheet (1.5 mm tabs).
  - Plunges are straight (G1 Z−9.2 F2000) with no ramp.

## Defects (most serious first)

| # | Defect | Evidence | What a pack must do instead |
|---|---|---|---|
| X1 | No part connects the back shell to the seat across the 50 mm gap: no bracket, post or plate, in either the drawings or the cutting list. | The only fixings are two M6 T-nut holes in R1 at the back and an 8 × 22 slot in each arm. | Design, draw and list the joint that carries lean-back and arm-push loads, with its hardware. |
| X2 | The seat has nothing to sit on. The frame is an open box with 2 cross rails: no webbing, springs or deck. | Cutting list. | Specify the seat suspension (type, spacing, attachment). |
| X3 | No upholstery spec: no foam (density, hardness, thickness), no fabric or leather patterns, no wadding, no build-up. | Absent. | Give the foam cut list, the build-up per zone and cover patterns. |
| X4 | Sizes guessed from one photo and not checked against the maker. Depth and arm height differ from the maker's published sizes (kept in the private answer key, not here; see LESSONS C15). | Title block; key. | Measure from photos through solved cameras, find published dimensions, and state each size as seen, measured or inferred. |
| X5 | Legs drawn as tapered ash sticks. The maker uses die-cast aluminium with a shaped joint at the seat, which is lost. | Minotti technical sheet; photo. | Reproduce visible details, or record the substitution as a deviation. |
| X6 | M6 T-nut called up in a 6.5 mm hole. The T-nut barrel needs about 8 mm. | R1 note; G-code circles with r 0.25 using a 6 mm tool. | Size holes from the hardware's datasheet. |
| X7 | Cutting list says 2 skins; the CNC program cuts 3 (K1, K2, K3). | Cutting list against Sheet3 G-code. | Check the cut list against CNC part counts automatically. |
| X8 | G-code header says 4 mm tabs; the skin sheet's tabs are actually 1.5 mm. | Header against Z−2.5. | Generate headers from the same values the code uses. |
| X9 | Titles overlap on the parts sheet. The title block is empty: no drawing number, revision, date or scale per view. | `outsider_wood_parts_dxf.png`. | Use a title block with number, revision, date and scale; check for text overlap. |
| X10 | No 3D model, collision check, assembly order, hardware list or verification of any kind. | Absent. | Generate everything from one model, with an automated check suite. |
| X11 | No ring jig drawn, although the skin is "cut after gluing on the ring jig". | K note. | Draw every jig or template the build needs. |

## What it got right (do not lose these)
- The ring stack adds up: 5 × 18 + 3 × 52 + 34 = 280, the skin height at the back. The arms are 3 × 18 + 2 × 52 = 158, against a 155 skin at the ends.
- The 1650 mm skin covers the ring path, about 1617–1630 mm.
- The G-code offsets, passes and manual-drill list are correct. Ready-to-run G-code is something our packs don't ship; we hand over DXFs for the shop's CAM.
