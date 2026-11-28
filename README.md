# furniture-pack-system

This repo holds the method, the lessons and the real code used to turn a furniture product (photos plus a link) into a manufacturing pack for an Egyptian factory. The pack contains:
- CNC cut files;
- true-scale A3 drawings;
- 3D models;
- material lists;
- Egyptian-Arabic shop guides;
- a numbered handoff zip;
- automated checks.

It was built over three real jobs on macOS with Claude Code and the [Craft Suite](https://github.com/eltahawyomar001-eng/craft-suite-skill) apps. It is published so another session, for example on Windows, can work the same way.

## Start here
1. **[MASTER_PROMPT.md](MASTER_PROMPT.md):** paste it into a new session and add the product brief.
2. **[knowledge/OWNER_REQUIREMENTS.md](knowledge/OWNER_REQUIREMENTS.md):** every message the owner wrote, verbatim. The raw requirements.
3. **[knowledge/LESSONS.md](knowledge/LESSONS.md):** each rule, where it came from (owner message, built sample, failed check) and what enforces it. Rows marked "none" are not enforced by code.
4. **[knowledge/METHOD.md](knowledge/METHOD.md):** the pipeline step by step, with the exact tools and commands.
5. **`knowledge/evidence/`:**
   - a photo of the built leather chair, with a review;
   - an outside AI-made armchair pack and its defects, which serves as the baseline to beat.
6. **`knowledge/memory/`:** the notes Claude kept between sessions. They are digested and secondary to the items above.

## The pipelines (real code, as run)
| Folder | Product | Why it's here |
|---|---|---|
| `pipelines/curved-sofa-SF014/` | SoftZ SF-014 three-module curved sofa, REV-C | **The template.** Photo form study, feature spec plus independent checker (`harness/`), CP-SAT layout cross-checked by HiGHS and DP, about 2300 checks, Arabic handoff. |
| `pipelines/swivel-chairs-BWL-PTL/` | Two swivel lounge chairs (bowl and petal) | The first pack: five shop gates with numbers to measure, a physical-fit audit, the steel order, the confirmation file. |
| `pipelines/leather-chair-BLC/` | Black leather lounge chair, rev A | Was manufactured. Its arm failed (a box with a flat cap; the shape was left to foam). Kept as the counter-example. |

Generated outputs (CNC files, PDFs, GLBs, zips) are not in the repo; the scripts regenerate them. Reference photos and makers' technical sheets are third-party material and are not published. Each pipeline expects them in `reference/`.

## Porting to Windows (paths to change)
The code was run on macOS. Before running anything on Windows, change these:
- **CADCraft driver** (`src/cad.py`): `os.path.expanduser('~/.claude/skills/craft-suite/scripts/craft_mcp.py')`, called with `python3`. On Windows, point it at the cloned `craft-suite-skill/scripts/craft_mcp.py` and call it with `py -3`.
- **WordCraft** (`src/docs.py`): `Path.home()/'.local/bin/wordcraft-cli'`. On Windows the CLI is `wordcraft-cli.exe` (see `craft-suite-skill/WINDOWS_SETUP.md`).
- **The documents runtime** (`build_all.py`): `RUNTIME = ~/.cache/codex-runtimes/.../python` is a Python with python-docx. On Windows use the same Python as everything else, with `pip install -r requirements.txt`.
- **`leather-chair-BLC/src/qa.py`:** uses a Codex plugin's `render_docx.py`. It doesn't exist elsewhere, so skip it.
- **`harness/blind_export.py`:** writes its answer key to `~/craft-suite/projects/sf14-blind-key/`. Keep any answer key outside the project.
- **`pdftoppm`** (poppler) **and `qpdf`** must be on PATH.
- **Paths with Arabic names:** use UTF-8 everywhere (`PYTHONUTF8=1` on Windows).
