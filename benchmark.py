"""Measure the UTF-8 size of a verbose run and its optional short excerpt."""
import subprocess
import sys
from pathlib import Path
from pocket import compact

root = Path(__file__).parent
run = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v"], cwd=root,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
result = compact(run.stdout, 800)
print(result)
if "--save" in sys.argv:
    (root/"run.txt").write_bytes(run.stdout)
    (root/"excerpt.txt").write_bytes(result["body"].encode())
