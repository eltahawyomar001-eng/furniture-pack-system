"""Rebuild the complete sofa package; stops before packaging on any failure (BLC method)."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python'


def run(script, python=None):
    print('>>', script, flush=True)
    subprocess.run([str(python or sys.executable), str(ROOT / 'src' / script)], cwd=ROOT, check=True)


def main():
    run('model.py'); run('cnc.py'); run('render_cpu.py')
    # harness (independent of src/): photo measurements, form checker on the exported GLB,
    # three-solver cross-check of the back layout. Verify reads their results.
    for h in ('measure.py', 'check_form.py', 'or_crosscheck.py'):
        print('>> harness/' + h, flush=True)
        subprocess.run([sys.executable, str(ROOT / 'harness' / h)], cwd=ROOT, check=True)
    run('reference_check.py'); run('drawings.py')
    # documents need verification.json for their numbers: verify, write docs, verify again with docs present
    subprocess.run([sys.executable, str(ROOT / 'src/verify.py')], cwd=ROOT)
    run('docs.py', RUNTIME if RUNTIME.exists() else None)
    run('handoff_docs.py', RUNTIME if RUNTIME.exists() else None)
    run('verify.py')
    run('docs.py', RUNTIME if RUNTIME.exists() else None)
    run('send_pack.py')
    run('verify_handoff.py')
    # the full handoff above stays with us; each person at the factory gets only their trade's pack,
    # with leak-marked cut files (a new issue only when the pack, the recipients or this code changed)
    run('trade_packs.py')
    run('verify_trade_packs.py')


if __name__ == '__main__':
    main()
