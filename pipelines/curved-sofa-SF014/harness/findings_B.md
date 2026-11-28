# Form checker, REV-B

6 of 19 checks pass. Model: `SF14_sofa_finished_REV-B.glb`.

| id | check | result | measured | rule |
|---|---|---|---|---|
| K1.A ring | Crease runs along the A ring outer face | PASS | `{"stations": 45, "with_crease": 45, "depth_mm": [65.4, 65.4]}` | crease 40-95 mm deep vs the upper roll at every station (except 200 mm at the arm ends and 40 mm at seams) |
| K5.A ring | Rolled section (lower band set in) on the A ring | PASS | `{"lower_inset_mm": [25.0, 25.0], "crease_z": [355.0, 355.0]}` | lower band 10-50 mm in from the upper roll; crease at 353 +/- 20 |
| K1.A straight | Crease runs along the A straight outer face | PASS | `{"stations": 31, "with_crease": 31, "depth_mm": [65.4, 65.4]}` | crease 40-95 mm deep vs the upper roll at every station (except 200 mm at the arm ends and 40 mm at seams) |
| K5.A straight | Rolled section (lower band set in) on the A straight | PASS | `{"lower_inset_mm": [25.0, 25.0], "crease_z": [355.0, 355.0]}` | lower band 10-50 mm in from the upper roll; crease at 353 +/- 20 |
| K1.B back | Crease runs along the B back outer face | **FAIL** | `{"stations": 53, "with_crease": 0, "depth_mm": [0.0, 0.0]}` | crease 40-95 mm deep vs the upper roll at every station (except 200 mm at the arm ends and 40 mm at seams) |
| K5.B back | Rolled section (lower band set in) on the B back | **FAIL** | `{"lower_inset_mm": [0.0, 0.0], "crease_z": [330.0, 375.0]}` | lower band 10-50 mm in from the upper roll; crease at 353 +/- 20 |
| K1.C back | Crease runs along the C back outer face | **FAIL** | `{"stations": 46, "with_crease": 0, "depth_mm": [-0.0, 0.0]}` | crease 40-95 mm deep vs the upper roll at every station (except 200 mm at the arm ends and 40 mm at seams) |
| K5.C back | Rolled section (lower band set in) on the C back | **FAIL** | `{"lower_inset_mm": [-0.0, 0.0], "crease_z": [330.0, 355.0]}` | lower band 10-50 mm in from the upper roll; crease at 353 +/- 20 |
| K1.C corner | Crease runs along the C corner outer face | **FAIL** | `{"stations": 8, "with_crease": 5, "depth_mm": [0.0, 87.3]}` | crease 40-95 mm deep vs the upper roll at every station (except 200 mm at the arm ends and 40 mm at seams) |
| K5.C corner | Rolled section (lower band set in) on the C corner | **FAIL** | `{"lower_inset_mm": [-0.0, 32.9], "crease_z": [330.0, 355.0]}` | lower band 10-50 mm in from the upper roll; crease at 353 +/- 20 |
| K1.C arm | Crease runs along the C arm outer face | PASS | `{"stations": 25, "with_crease": 25, "depth_mm": [65.4, 65.4]}` | crease 40-95 mm deep vs the upper roll at every station (except 200 mm at the arm ends and 40 mm at seams) |
| K5.C arm | Rolled section (lower band set in) on the C arm | PASS | `{"lower_inset_mm": [25.0, 25.0], "crease_z": [355.0, 355.0]}` | lower band 10-50 mm in from the upper roll; crease at 353 +/- 20 |
| K3.A | Arm A: crease stops behind the end face | **FAIL** | `{"tip_mm": 0.0, "depth_at_end_mm": 65.4, "full_depth_mm": 65.4}` | no crease (< 15 mm) within 70 mm of the end face; crease tip 90-130 mm behind it |
| K4.A | Arm A: end face is one full panel (no notch) | **FAIL** | `{"profile_spread_mm": 65.4}` | outer profile within 25 mm over the height at the end |
| K3.C | Arm C: crease stops behind the end face | **FAIL** | `{"tip_mm": 0.0, "depth_at_end_mm": 65.3, "full_depth_mm": 65.4}` | no crease (< 15 mm) within 70 mm of the end face; crease tip 90-130 mm behind it |
| K4.C | Arm C: end face is one full panel (no notch) | **FAIL** | `{"profile_spread_mm": 64.5}` | outer profile within 25 mm over the height at the end |
| K6.A/B | A/B seam reads as a channel on the back | **FAIL** | `{"depth_mm": 4.9, "opening_mm": 33.15178802891057}` | groove >= 25 mm deep, >= 40 mm wide at z 600 |
| K6.B/C | B/C seam reads as a channel on the back | **FAIL** | `{"depth_mm": 10.6, "opening_mm": 10.127461428055831}` | groove >= 25 mm deep, >= 40 mm wide at z 600 |
| K7 | GLB metadata states the real size | **FAIL** | `{"metadata": [3400, 1600, 750], "measured": [3400.0, 2419.0, 720.0]}` | extras.dimensions_mm = mesh extents (+/- 10 mm) |
