"""CI check: the workbook's live Excel formulas must agree with the Python model.

1. LibreOffice (headless) opens build/MTB_Quest_Map.xlsx, recalculates every formula
   and saves a copy with cached values.
2. That copy is read back and compared, venue by venue, with mtbquest.export.compute_venues.

Usage: python tools/verify_workbook.py [path/to/soffice]
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mtbquest.config import load_config  # noqa: E402
from mtbquest.export import compute_venues, load  # noqa: E402


def recalc(src: Path, soffice: str) -> Path:
    out = Path(tempfile.mkdtemp())
    subprocess.run(
        [soffice, "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(out), str(src)],
        check=True, capture_output=True, timeout=180,
    )
    return out / src.name


def main() -> int:
    soffice = sys.argv[1] if len(sys.argv) > 1 else (shutil.which("soffice") or shutil.which("libreoffice"))
    if not soffice:
        print("LibreOffice not found - skipping workbook verification")
        return 0
    book = recalc(ROOT / "build" / "MTB_Quest_Map.xlsx", soffice)
    ws = load_workbook(book, data_only=True)["Ranked Glossary"]
    head = [c.value for c in ws[1]]
    col = {h: i for i, h in enumerate(head)}
    py = {v["n"]: v for v in compute_venues(load_config(), load("venues"))}
    bad, checked = [], 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        v = py[row[col["Venue"]]]
        checks = {
            "Drive min": (row[col["Drive min"]], v["dmin"]),
            "Mode": (row[col["Mode"]], v["mode"]),
            "Minutes": (row[col["Minutes"]], v["mins"]),
            "Trip length": (row[col["Trip length"]], v["trip"]),
            "Priority": (row[col["Priority"]], v["pri"]),
            "Rank": (row[col["Rank"]], v["rk"]),
        }
        for name, (xl, pyv) in checks.items():
            if pyv is None or xl in ("", None):
                if (pyv is None) != (xl in ("", None)):
                    bad.append((v["n"], name, xl, pyv))
                continue
            if isinstance(pyv, (int, float)) and not isinstance(pyv, bool):
                tol = 0.6 if name in ("Drive min", "Minutes") else 0.005  # Python rounds minutes
                if abs(float(xl) - pyv) > tol:
                    bad.append((v["n"], name, xl, pyv))
            elif str(xl) != str(pyv):
                bad.append((v["n"], name, xl, pyv))
        checked += 1
    if bad:
        print(f"FAIL: {len(bad)} mismatches between Excel and Python")
        for b in bad[:25]:
            print("  ", b)
        return 1
    print(f"OK: Excel formulas match Python for all {checked} venues")
    return 0


if __name__ == "__main__":
    sys.exit(main())
