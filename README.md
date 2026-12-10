# MTB Quest Map

**A ranked trip planner for 390 UK and European mountain bike venues.** Each venue is scored on riding quality, modelled travel time and e-bike fit. The planner also suggests trip hubs, Premier Inn bases and seven local GPX loops. It ships as one static web page and one Excel workbook whose formulas recalculate live.

**[Open the live map](https://tomblackman22-lgtm.github.io/mtb-bucket-list/)** · [Download the workbook](../../actions/workflows/build.yml) (build artifact) · [Data sources](DATA.md)

![All 390 venues, graded like trail colours, with Premier Inn bases](docs/img/overview.jpg)

## The problem

It started as a hand-kept spreadsheet of 142 UK bike parks with rough ratings. That list couldn't answer the questions that actually decide a trip:

- *Is a 9/10 venue eight hours away worth more than a 7/10 one in an hour?*
- *Drive or fly?*
- *Is it a day trip or a long weekend?*
- *Where should we stay, and what else is nearby?*
- *Will it suit a mixed group on e-bikes?*

MTB Quest Map turns the list into a dataset of 390 venues across 23 countries. Every venue gets researched attributes (trail counts by colour, uplift, bike and e-bike hire, e-MTB rules) and a transparent model on top.

## How it works

```
data/processed/*.json ──► src/mtbquest ──► docs/index.html   (the map, one self-contained page)
   venue research          travel.py      docs/gpx/*.gpx    (7 local routes)
   Premier Inns            scoring.py     build/*.xlsx      (workbook, live formulas)
   trip hubs               export.py
   local routes            workbook.py
config.yaml  (origin, speeds, thresholds, weights: one place for every number)
```

### 1. Travel model: no routing API at build time

| Mode | Formula |
| --- | --- |
| UK drive | straight-line km → road miles → minutes, a two-step regression fitted to 185 routed UK venues, plus a per-venue calibration for ferries and road quirks |
| Europe drive | 1 h to Folkestone + 1 h tunnel + (1.18 × straight-line km from Calais at 115 km/h), all + 15% |
| Fly and hire | 1.25 h to Gatwick + 2 h airport + (km ÷ 780 + 0.35 h) flight + 0.75 h arrival + the venue's transfer |

**Flying is chosen only when the drive is over 7 hours *and* flying is quicker.** That rule came from a real bug: Belgium and western Germany were being sent through airports with no London flights, because on paper the flight was a few minutes faster.

### 2. Visit priority

```
priority = score/10 + e-bike fit (Great +0.3 … Poor −0.5) − travel penalty
```

| One-way travel | Trip length | Penalty |
| --- | --- | --- |
| under 2.5 h | Day trip | 0 |
| 2.5–5 h | Weekend (1–2 nights) | 0.75 |
| 5–8 h | Long weekend (3 nights) | 1.5 |
| 8 h + | Trip (4+ nights) | 2.25 |

Ferry and island venues never count as a day trip. Ranks use Excel's `RANK()` convention (ties share a rank) so the map and the workbook agree.

### 3. The workbook recalculates live

Every travel time, mode, trip length, priority and rank in the *Ranked Glossary* sheet is an Excel formula that reads the *Settings* sheet. You can move the origin, switch flying off or change a weight, and the whole sheet re-ranks in Excel or Google Sheets. CI recalculates the workbook in LibreOffice and checks that **the Excel formulas match the Python model for every venue** (`tools/verify_workbook.py`).

### 4. Local routes: real rides, re-anchored for privacy

![Darnley Trail Raid: ridden sections solid, planned sections dotted, with an elevation profile](docs/img/route.jpg)

The seven local loops were built from real recorded rides. The polylines were decoded, the ridden sections were spliced at their nearest points, and the gaps were filled with routes from [BRouter](https://brouter.de) (OpenStreetMap, `mtb` profile). Each segment is tagged *ridden* (solid) or *planned* (dotted). Climbing is counted with a 5 m hysteresis, so GPS jitter doesn't double it.

## Privacy by design

The original rides started at a private address. Publishing them as they were would have published the house. The usual fix is a Strava-style privacy zone, which trims the first and last ~800 m. It has a known weakness: seven routes trimmed around one point leave their cut ends on a circle, and the centre of that circle is the house.

This repo does it differently (`tools/reanchor_routes.py`):

1. Every route now starts and ends at a **public car park** (Lower Upnor), joined where the original track passes within 74 m of it.
2. On the way back, the track is cut before it nears the private zone. Each cut is then stepped back by a **different, secret-seeded random distance**, so no circle can be fitted through the cut points.
3. The gap back to the car park is **re-routed by BRouter**, with a no-go zone around a *public* village centre. The private location is never sent to any service.
4. The build **refuses** to export a route that comes within 800 m of the private point.

Guardrails stop mistakes reaching GitHub. `tools/privacy_scan.py` runs as a pre-commit hook and in CI. It blocks:

- email addresses, API keys and tokens;
- personal file paths and Strava identifiers;
- locally, a git-ignored denylist of personal terms;
- locally, any coordinate inside the privacy zone.

The scanner's personal list is itself git-ignored, so the guard never leaks what it protects.

## Decisions and bugs worth telling

- **Fly-or-drive threshold.** It fixed Belgium and western Germany being sent through airports with no London flights.
- **Map region filter.** European pins seemed to vanish because the map opened on the UK region, while the Premier Inn pins ignored the filter. The map now opens on *All*, and the Premier Inn pins follow the region and country filters.
- **Mobile overflow.** The CSS grid needed `minmax(0, 1fr)` columns to stop sideways scrolling on phones.
- **Transfer-time parsing (found during the rebuild).** Airport notes written as `~45m` instead of `~1h15` were missed, which silently removed the fly option for 67 venues. The exact-match check against the original map caught it, and a regression test now covers it.
- **Recovering the build.** The original build scripts were lost, so this repo was rebuilt from the data inlined in the last published map. The rebuilt models were then checked against that map's numbers: **390/390 travel modes, 381/381 trip lengths and 381/381 priorities identical**. That check is owner-only, because it needs the original private origin.
- **Excel compatibility.** Conditional formats use literal strings rather than cross-sheet references, so they survive a Google Sheets import.

## Run it yourself

```bash
pip install -r requirements.txt
make build        # or: PYTHONPATH=src python -m mtbquest build
make test         # 38 tests: travel, scoring, routes, data invariants
make serve        # http://localhost:8000
```

Change `config.yaml` (for example, the origin) and rebuild: every travel time, rank and trip length follows.

## Known limitations

- Venue facts (trail counts, hire, opening) were researched in Sep–Oct 2026 and will go stale. Check before you travel.
- Travel times are modelled, not routed live. Europe is rougher than the UK.
- Planned (dotted) route sections were drawn by a router on OpenStreetMap and haven't been ridden. They may include lanes, gates or footpaths where bikes aren't allowed.
- Climbing is accurate to about ±15%, and riding times assume an 11 mph e-MTB pace.
- Hub itineraries and hub scores are hand-curated rather than computed.

## Built with AI

This project was built with Claude (Anthropic) as a pair-builder. I specified what I wanted at every step: the ranking questions, the travel rules, the e-bike focus and the route preferences. I reviewed each version on the map, reported the bugs above from real use, and made the calls. Those calls included the 7-hour fly rule, re-anchoring the routes to a public car park instead of trimming them, and what stays private. Claude did the research legwork, wrote the code and ran the checks.

## Licence

Code: [MIT](LICENSE). Data: see [DATA.md](DATA.md). It includes OpenStreetMap-derived route sections (ODbL) and Natural Earth coastlines (public domain).
