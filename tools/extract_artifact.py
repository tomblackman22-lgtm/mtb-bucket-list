"""One-off recovery: pull the embedded datasets out of the v6 single-file map.

The original map inlined every dataset as a JavaScript literal (`const NAME=<json>;`).
This reads the saved HTML and writes each JSON literal to its own file, so the rebuilt
pipeline can start from the exact data the live map used.

Usage: python tools/extract_artifact.py <map.html> <out_dir>
Output goes to a git-ignored folder: it still contains unscrubbed personal data
(home origin, routes from the front door), which tools/scrub.py removes.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DATASETS = ["V", "PI", "HUBS", "LAND", "LOCAL", "PLACES", "POIS", "HOME", "TIERS", "TRIPS", "TRIPSHORT", "BOUNDS"]


def extract(html: str) -> dict[str, object]:
    dec = json.JSONDecoder()
    found: dict[str, object] = {}
    for name in DATASETS:
        m = re.search(rf"const {name}\s*=\s*", html)
        if not m:
            continue
        try:
            value, _ = dec.raw_decode(html, m.end())
        except json.JSONDecodeError as e:
            print(f"  {name}: not plain JSON ({e.msg}); skipped")
            continue
        found[name] = value
    return found


def describe(v: object) -> str:
    if isinstance(v, list):
        first = v[0] if v else None
        keys = list(first.keys())[:25] if isinstance(first, dict) else type(first).__name__
        return f"list[{len(v)}] item keys={keys}"
    if isinstance(v, dict):
        return f"dict keys={list(v.keys())[:25]}"
    return repr(v)[:80]


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    data = extract(src.read_text(encoding="utf-8"))
    for name, value in data.items():
        (out / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"{name}: {describe(value)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
