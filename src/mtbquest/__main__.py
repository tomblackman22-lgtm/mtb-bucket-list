"""Command line: ``python -m mtbquest build`` -> docs/ (map + GPX) and build/ (workbook)."""
from __future__ import annotations

import argparse
import sys

from .config import ROOT, load_config
from .export import build_site
from .workbook import build_workbook


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mtbquest")
    ap.add_argument("command", choices=["build", "site", "workbook"])
    args = ap.parse_args(argv)
    cfg = load_config()
    if args.command in ("build", "site"):
        s = build_site(cfg, ROOT / "docs")
        print(f"docs/index.html: {s['venues']} venues, {s['routes']} routes, {s['bytes'] / 1024:.0f} KB")
    if args.command in ("build", "workbook"):
        path = build_workbook(cfg, ROOT / "build" / "MTB_Quest_Map.xlsx")
        print(f"{path.relative_to(ROOT).as_posix()} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
