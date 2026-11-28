#!/usr/bin/env python3
"""Rebuild the whole pack: CNC files, 12 drawings, combined drawing set, shop guide, checks.
Run from the project folder:  .venv/bin/python src/build_all.py"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable


def run(*args):
    print('>>', ' '.join(args))
    subprocess.run([PY, os.path.join(HERE, args[0])] + list(args[1:]), check=True, cwd=ROOT)


if __name__ == '__main__':
    run('model.py')
    run('cnc.py')
    run('sheets_bwl.py')
    run('sheets_sw.py')
    run('sheets_ptl.py')
    sys.path.insert(0, HERE)
    import dwg
    import model as M
    pdfs = [os.path.join(ROOT, 'drawings', 'pdf', n + '.pdf') for n in dwg.ORDER]
    out = os.path.join(ROOT, f'LC_drawing-set_rev-{M.REVISION}.pdf')
    subprocess.run(['qpdf', '--empty', '--pages'] + pdfs + ['--', out], check=True)
    for n in dwg.ORDER:
        subprocess.run(['pdftoppm', '-r', '110', '-png', '-singlefile', os.path.join(ROOT, 'drawings', 'pdf', n + '.pdf'),
                        os.path.join(ROOT, 'previews', n)], check=True)
    run('export3d.py')        # 3D preview data (renders are made in Blender, see README)
    run('docs.py')
    run('guide_owner.py')     # needs build/guide/img (Blender step renders + white CNC images)
    run('flow.py')
    run('verify.py')          # writes nothing; guide_verify reads build/verify_log.txt
    run('guide_verify.py')    # needs build/guide/img/final_*.png (Blender, from src/export_finished.py)
    run('send_pack.py')       # SEND_REV-<rev>/ + zip for the factory
