# Scripted dataset generation

## Pat and Jenny Natal / Synastry / Composite

Run from any working directory after installing AGF and its live-calculation extra (for a local checkout, `python -m pip install -e ".[live]"`):

```bat
scripts\generate_pat_jenny_relationship_datasets.bat [EPHEMERIS_DATA_DIR] [OUTPUT_DIR]
```

The defaults are `C:\dev\swisseph` for ephemeris data and `outputs\pat_jenny_synastry\` in the repository. The ephemeris directory must contain Swiss `.se1` files covering 1978; the runner explicitly requests Swiss mode and stops on failure rather than silently using Moshier. Alternatively set `AGF_EPHE_PATH`. An optional output directory may be supplied as the second argument; relative paths are resolved from the directory where the runner is launched. Existing files with the same names are overwritten by AGF; unrelated files are left untouched, so reruns are safe.

The runner uses the provided local times and `America/Chicago`; a timezone-rule check confirms Pat resolves to `1978-09-19T23:30:00Z` (UTC−05:00) and Jenny to `1978-03-11T06:01:00Z` (UTC−06:00). Jenny's unconfirmed `00:01:00` is used exactly as supplied. Coordinates use the U.S. Census Bureau's 2026 TIGERweb internal points for [Gulfport city](https://tigerweb.geo.census.gov/tigerwebmain/Files/acs26/tigerweb_acs26_incplace_ms.html) (`30.4194872, -89.0690220`) and [Metairie CDP](https://tigerweb.geo.census.gov/tigerwebmain/Files/bas26/tigerweb_bas26_cdp_la.html) (`29.9962773, -90.1775021`), as place-level proxies because no street address was supplied. These are representative city/CDP coordinates, not confirmed birth-site coordinates.

Outputs:

- `pat_natal_dataset.json` and `pat_natal_dataset.analysis.json`
- `jenny_natal_dataset.json` and `jenny_natal_dataset.analysis.json`
- `pat_jenny_synastry.analysis.json` and `pat_jenny_synastry.streaming_index.json`
- `pat_jenny_composite_dataset.json`

Natal full packages are retained because Synastry and Composite consume them. Synastry is written in its compact default views. The current Composite CLI has no separate compact analysis-view option, so its native Composite package is written. Natal commands request Placidus (`P`); Composite consumes those Natal charts and derives midpoint houses from their cusps. See [Synastry and Composite Pipelines](../docs/synastry_and_composite_pipelines.md) for the pipeline contract.
