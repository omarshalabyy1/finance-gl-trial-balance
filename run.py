"""Rebuild everything: clean tables, baseline check, checks file, Power BI project. Usage: python run.py [--no-backgrounds]"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
extra = [a for a in sys.argv[1:] if a == "--no-backgrounds"]
# prepare.py reads a downloaded workbook, so it runs in isolated mode (-I)
for script, flags, args in [("analysis/prepare.py", ["-I"], []), ("analysis/baseline.py", [], []), ("analysis/write_checks.py", [], []),
                            ("powerbi/build_pbip.py", [], extra)]:
    print(f"== {script}")
    subprocess.run([sys.executable, *flags, str(ROOT / script), *args], check=True)
