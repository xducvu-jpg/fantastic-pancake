#!/usr/bin/env python3
"""python scripts/run_pipeline.py data | analysis"""
import subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if sys.argv[1] == "data":
    for s in sorted((root / "data/scripts").glob("*.py")):
        print("chạy", s.name)
        subprocess.run([sys.executable, str(s)], cwd=root, check=True)
else:
    import nbformat
    from nbclient import NotebookClient
    for p in sorted((root / "notebooks").glob("*.ipynb")):
        print("chạy", p.name)
        nb = nbformat.read(p, as_version=4)
        NotebookClient(nb, timeout=600, resources={"metadata": {"path": str(p.parent)}}).execute()
        nbformat.write(nb, p)
