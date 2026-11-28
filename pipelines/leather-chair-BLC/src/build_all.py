"""Rebuild the complete chair-only package; stops before packaging on any failure."""
import os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RUNTIME=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python'
def run(script,python=None):
    print('>>',script,flush=True)
    subprocess.run([str(python or sys.executable),str(ROOT/'src'/script)],cwd=ROOT,check=True)
def main():
    run('model.py');run('cnc.py');run('drawings.py');run('render_cpu.py')
    run('docs.py',RUNTIME if RUNTIME.exists() else None)
    run('handoff_docs.py',RUNTIME if RUNTIME.exists() else None)
    run('verify.py');run('send_pack.py')
    run('verify_handoff.py')
if __name__=='__main__':main()
