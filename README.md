# Okanagan Steelhead — PIT Detection Analysis

A small, reproducible analysis + website for wild *Oncorhynchus mykiss* (steelhead / rainbow trout)
tagged as juveniles in Okanagan tributaries and tracked through the Columbia–Okanagan PIT array
network. Built for Okanagan Nation Alliance (ONA) steelhead study-design scoping.

**Source data:** PTAGIS Complete Tag History, *all event types* (Mark, Observation, Recapture,
Recovery), 19 Aug 2026. Cohort = fish released **2019 onward** (3,000 fish).

## What's here

```
index.html                                    the website (open in a browser)
Okanagan_Steelhead_EventAware_Analysis.xlsx   full workbook (READ ME + fate/recoveries/return tabs)
data/                                         CSV extracts behind the site
  per_fish.csv          one row per fish, with its fate
  events_clean.csv      every event, one per row (PivotTable source)
  fate_summary.csv      outcome table with definitions
  recoveries.csv        all tag/carcass recoveries, with interpretation
  left_basin.csv        fish detected leaving the Okanagan
  confirmed_return.csv  the one confirmed adult return, full timeline
scripts/
  analyze_events_to_xlsx.py   raw export -> workbook + fate classification
  build_summary.py            data -> index.html (inline SVG charts)
```

## Headline findings (2019+ cohort, 3,000 fish)

- **1,669** never re-detected; **1,297** in-basin only (recaptured/seen only in Okanagan creeks —
  consistent with resident rainbow *or* rearing juveniles; unresolved).
- **33** were detected leaving the Okanagan toward the ocean.
- **5** were recovered dead on Columbia River bird-predation islands (East Sand / Badger / Little
  Miller) — documented avian predation of outmigrating smolts; **1** recovered in-basin.
- **1 confirmed adult return** with natal homing (tag `3DD.003D53EC37`): Vaseux Creek → Wells Dam
  adult ladder (May 2024) → Zosel Dam (spring 2025) → back to Vaseux Creek to spawn.

## The one thing to remember

Steelhead and rainbow trout are the **same species** (*O. mykiss*) — anadromous vs resident life
histories. PIT detections show **where and when**, not **which life history**. No individual fish is
labelled "steelhead" here. "Confirmed return" is a floor: a fish that outmigrated undetected and
returned without passing the Wells ladder would look "in-basin."

## Host it as a website (GitHub Pages)

```bash
cd okanagan-steelhead-pit
git init && git add . && git commit -m "Okanagan steelhead PIT analysis (event-aware, 2019+)"
gh repo create okanagan-steelhead-pit --public --source=. --push   # or create in the GitHub UI and push
```

Then in the repo: **Settings → Pages → Deploy from a branch → `main` / root**. Publishes at
`https://<your-user>.github.io/okanagan-steelhead-pit/`. The included `.nojekyll` serves the static
files as-is. You can also just open `index.html` locally — no server or build step needed.

## Reproduce the analysis

```bash
pip install pandas openpyxl
python scripts/analyze_events_to_xlsx.py   # -> workbook
python scripts/build_summary.py            # -> index.html
```

## Caveats

Detections show presence and movement only; life history (steelhead vs rainbow) and repeat spawning
need scale ageing / otolith or fin-ray microchemistry / genetics. Per-tributary samples are modest —
treat timing as indicative.
