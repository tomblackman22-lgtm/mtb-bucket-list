# Data sources and licences

| File | What it is | Source | Licence |
| --- | --- | --- | --- |
| `data/processed/venues.json` | 390 venues: location, type, status, score, trail counts by colour, uplift, hire, e-MTB rules, airport and transfer, notes | Desk research Sep–Oct 2026 from operator websites, national trail bodies, Forestry England / Natural Resources Wales / Scottish forestry pages and Trailforks (trail counts marked as Trailforks are crowd-sourced segment counts) | Compilation [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Facts are facts; check the operator before travelling |
| `data/processed/premier.json` | 70 Premier Inn bases near trip hubs | Public hotel listings | CC BY 4.0 (compilation). No affiliation with Premier Inn |
| `data/processed/hubs.json` | 25 trip hubs with hand-written itineraries and scores | Own curation | CC BY 4.0 |
| `data/processed/local.json` | 7 local loops (points `[lat, lon, elevation_m]`, ridden/planned flags) | Own recorded rides, plus sections routed by [BRouter](https://brouter.de) on [OpenStreetMap](https://www.openstreetmap.org/copyright) | Planned sections © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/); the rest CC BY 4.0 |
| `data/processed/land.json` | Coastline and country shapes (offline fallback basemap) | [Natural Earth](https://www.naturalearthdata.com/) via world-atlas | Public domain |
| `data/processed/places.json`, `pois.json` | Village labels and points of interest around the local routes | OpenStreetMap / own notes | ODbL / CC BY 4.0 |

Map tiles on the live page come from the [OpenStreetMap tile servers](https://operations.osmfoundation.org/policies/tiles/) (© OpenStreetMap contributors).

## Field notes (venues.json)

- `sc` is the researched quality score out of 10. `orig` is the rating from the original hand-kept list (out of 5) where one existed. `qr` is the venue's rank by score.
- `tr` holds trail counts `[total, green, blue, red, black, other]`. `null` means not published.
- `drive_adj` and `fly_adj` are per-venue calibrations, in minutes, between the formula and the originally routed journey (ferries, estuary crossings, mountain roads). They don't depend on the origin.
- `no_drive: true` marks venues where driving isn't sensible (islands, Scandinavia, Ireland, far-west Iberia), so they are always fly-and-hire.
- Derived fields (road miles, minutes, mode, trip length, priority, rank) are **not** stored. The build computes them from `config.yaml`.

## Refreshing the data

Venue facts go stale. Edit `venues.json` (or the research notes it came from), then run `make build`. CI rebuilds and re-verifies everything.
