"""Detect a changed exam file. Exit 0 = identical, 2 = changed (or 3 = download failed).
   python T32026/GA7/tools/check_exam_drift.py            # report only
   python T32026/GA7/tools/check_exam_drift.py --update   # replace the snapshot, rebuild the node reference, run parity
Parity failures after --update mean the exam's generators changed: port the difference into generators.py."""
import hashlib, subprocess, sys, urllib.request
from pathlib import Path

URL = "https://exam.sanand.workers.dev/exam-tds-2026-09-ga7.js"
here = Path(__file__).resolve().parent.parent
snap = here / "exam-tds-2026-09-ga7.js"
try:
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "ga7-drift-check"}), timeout=30) as r:
        live = r.read()
except Exception as e:  # network down must not look like "unchanged"
    print("download failed:", e); sys.exit(3)
a, b = hashlib.sha256(live).hexdigest(), hashlib.sha256(snap.read_bytes()).hexdigest()
print("live    ", a, len(live)); print("snapshot", b)
if a == b:
    print("unchanged"); sys.exit(0)
print("CHANGED")
if "--update" in sys.argv:
    snap.write_bytes(live)
    subprocess.run([sys.executable, str(here / "tools" / "build_ref.py")], check=True)
    sys.exit(subprocess.run([sys.executable, str(here / "tools" / "parity_check.py")]).returncode)
sys.exit(2)
