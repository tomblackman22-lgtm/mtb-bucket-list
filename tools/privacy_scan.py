"""Privacy and secret scan for every file that would be committed.

Runs in two modes from the same code:
  * CI (no .private/ folder): generic checks only - emails, secrets, personal paths,
    Strava activity identifiers.
  * Local (pre-commit hook): the generic checks PLUS a git-ignored denylist of personal
    terms and a geofence - any coordinate within PRIVACY_RADIUS_M of the private origin fails.

The personal terms and the home coordinate live only in .private/, which is git-ignored,
so the scanner itself never leaks what it is guarding.

Exit code 0 = clean, 1 = findings.
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE = ROOT / ".private"
PRIVACY_RADIUS_M = 800  # nothing committed may sit within 800 m of the private origin

ALLOWED_EMAIL = re.compile(r"(noreply|no-reply)@|@users\.noreply\.github\.com|@example\.(com|org)$", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SECRETS = {
    "Anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "AWS key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Generic secret assignment": re.compile(
        r"(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]", re.I
    ),
}
PERSONAL_PATHS = re.compile(r"/root/\.claude|[A-Za-z]:\\\\?Users\\\\?[A-Za-z]|/home/[a-z]+/|/Users/[a-z]+/", re.I)
STRAVA = re.compile(r"strava\.com/(activities|athletes)/\d+|\"?(activity_id|athlete_id)\"?\s*[:=]\s*\d{6,}", re.I)
# lat/lon pairs in either order: "51.42, 0.56" / [0.56,51.42] / lat="51.42" lon="0.56"
NUM = r"-?\d{1,3}\.\d{3,}"
PAIR = re.compile(rf"({NUM})\s*(?:,|\"?\s+lon=\"?|\"?\s+lat=\"?)\s*\"?({NUM})")

BINARY_SUFFIXES = {".png", ".gif", ".jpg", ".jpeg", ".xlsx", ".ico", ".woff", ".woff2"}
SKIP_FILES = {"tools/privacy_scan.py"}  # contains the patterns themselves


def candidate_files() -> list[Path]:
    """Tracked files plus untracked-but-not-ignored files, i.e. what a commit could include."""
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    return [ROOT / p for p in out.splitlines() if p and p not in SKIP_FILES]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def load_private() -> tuple[list[str], tuple[float, float] | None]:
    terms: list[str] = []
    home = None
    deny = PRIVATE / "denylist.txt"
    if deny.exists():
        terms = [t.strip() for t in deny.read_text(encoding="utf-8").splitlines() if t.strip()]
    home_file = PRIVATE / "home.txt"
    if home_file.exists():
        lat, lon = (float(x) for x in home_file.read_text(encoding="utf-8").strip().split(","))
        home = (lat, lon)
    return terms, home


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s).lower()


def scan_text(rel: str, text: str, terms: list[str], home) -> list[str]:
    findings: list[str] = []
    flat = norm(text)
    for t in terms:
        if norm(t) in flat:
            findings.append(f"{rel}: denylisted personal term (#{terms.index(t) + 1} in .private/denylist.txt)")
    for m in EMAIL.finditer(text):
        if not ALLOWED_EMAIL.search(m.group(0)):
            findings.append(f"{rel}: email address {m.group(0)!r}")
    for name, rx in SECRETS.items():
        if rx.search(text):
            findings.append(f"{rel}: possible {name}")
    if m := PERSONAL_PATHS.search(text):
        findings.append(f"{rel}: personal absolute path {m.group(0)!r}")
    if m := STRAVA.search(text):
        findings.append(f"{rel}: Strava identifier {m.group(0)[:40]!r}")
    if home:
        hits = 0
        for m in PAIR.finditer(text):
            a, b = float(m.group(1)), float(m.group(2))
            for lat, lon in ((a, b), (b, a)):
                if -90 <= lat <= 90 and haversine_m(lat, lon, *home) < PRIVACY_RADIUS_M:
                    hits += 1
                    break
        if hits:
            findings.append(f"{rel}: {hits} coordinate(s) inside the {PRIVACY_RADIUS_M} m privacy zone")
    return findings


def main() -> int:
    terms, home = load_private()
    mode = "local (denylist + geofence)" if (terms or home) else "CI (generic checks only)"
    findings: list[str] = []
    for path in candidate_files():
        if path.suffix.lower() in BINARY_SUFFIXES or not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        findings += scan_text(rel, text, terms, home)
    print(f"privacy_scan: mode = {mode}")
    if findings:
        print("FAIL - fix before committing:")
        for f in findings:
            print("  -", f)
        return 1
    print("OK - no personal data or secrets found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
