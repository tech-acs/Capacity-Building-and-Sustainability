# Data

**English** · [Français](README.fr.md)

Every notebook in this repo runs against **synthetic** data by default, so a
new clone works with no downloads, no registration, and no waiting on a data
request. There are two ways to get it, and they agree on every number
because both are generated from the same seeded source (`_rwanda_synth.py`).

**Fast path (straight to the processed dataset):** for working through
Track 2 without first doing Track 1:

```bash
python3 data/make_sample_data.py
```

**Slow path (the realistic one):** three messy raw sources reconciled
through an actual Track 1 integration pipeline (notebooks
`notebooks/track1/module-01...` through `module-09...`), which is what the Economic Commission for Africa's data actually looks like before it's usable:

```bash
python3 data/make_track1_sources.py
# then work through the Track 1 notebooks in order; Module 9 publishes
# data/processed/track2_dataset.csv itself, from those raw files
```

Either path writes:

- `data/raw/synthetic_eicv_extract.csv`: a fabricated household-survey-shaped
  extract: 10 real Rwandan districts (across all 5 provinces), 24 months,
  a wellbeing-style `value`, and `feature_1`/`feature_2`/`outcome` columns
  for the Unit D modeling exercises. (Fast path only.)
- `data/raw/partner_a_finance_export.csv`, `partner_b_survey_export.csv`,
  `partner_c_hdx_pull.csv`, `cod_ab_gazetteer.csv`: the same underlying
  values, split into three inconsistently-shaped exports plus the P-code
  gazetteer that reconciles them, for Track 1 to integrate. Two rows carry a
  deliberately misspelled district name so Track 1 Module 4 has something
  real to catch. (Slow path only.)
- `data/processed/track2_dataset.csv`: the dataset every Track 2 notebook
  reads. Produced directly by the fast path, or published by Track 1's
  Module 9 pipeline from the raw sources above; numerically identical
  either way.
- `data/processed/admin_boundaries_synthetic.geojson`: one rectangle per
  district, in roughly the right part of the country, for Module 4's join
  and mapping exercises. (Fast path only; Track 1 doesn't currently
  regenerate this file.)

**None of the numbers here are real**, and the `district_pcode` values use an
obviously-fake `SIM-` prefix specifically so they can never be mistaken for a
real HDX `ADM2_PCODE`. Province and district names are real Rwandan
geography (that's just a fact, not a statistic); everything numeric is
`numpy.random` output.

## AI-augmented exercise data

The "AI-augmented lens" panels on the course site use a second, independent set
of **synthetic** files. They have their own seeded generator, so they never
change the Track 1 -> Track 2 handoff above:

```bash
python3 data/make_ai_workshop_data.py     # (re)builds all of the files below, deterministically
python3 build_site_figures.py             # (re)builds the site's charts from them and injects them into docs/index.html
```

| File | Used in | What it is |
|---|---|---|
| `data/raw/messy_nso_workbook.xlsx` | Track 1 Module 4 | Three-sheet NSO-style Excel workbook with problems planted on purpose (period labels in four spellings, text-coded missing values, case/space variants, `"9.0%"` text numbers, four date formats, duplicates, a blank row, title rows) |
| `data/processed/messy_workbook_ground_truth.csv` | Track 1 Module 4 | The correct tidy answer (52 rows) to check a cleaning script against |
| `data/processed/messy_workbook_planted_issues.csv` | Track 1 Module 4 | What was broken and how many times (60 planted problems) |
| `data/processed/national_indicators.csv` | Track 2 Modules 5, 7, 8 | Quarterly 2012Q1-2025Q4: GDP growth, unemployment, inflation, exports growth, school enrolment, with a planted 2020 shock |
| `data/processed/regional_indicators.csv` | Track 1 Module 8 | Annual 2015-2024 x 10 districts, with 3 planted anomalies flagged in `planted_anomaly` |
| `data/processed/gdp_regression_results.csv` | Track 2 Module 8 | A regression table (written by `build_site_figures.py`) for the policy-brief exercise |

**These are fabricated, not statistics.** Do not quote them. To use real series
instead, `python3 data/fetch_world_bank.py` downloads annual Rwanda GDP-growth and
unemployment from the World Bank Indicators API into
`data/processed/national_indicators_worldbank.csv` (needs internet; it exits
without changing anything if the API is unreachable). It was not run against the
live API when this material was built, so test it once before a workshop. Real
series are annual, so change `frequency = 4` / quarterly assumptions to annual in
the forecasting notebook.

Dependencies for the new files: `openpyxl` (Python) / `readxl` (R) for the workbook.

## Swapping in real data

When you're ready to run this against the real thing, see Chapter 3 of the
course site for the full list of sources and access notes. Shortest path:

1. **Tabular data**: pull an extract from the [NISR Central Data
   Catalog](https://microdata.statistics.gov.rw/) (EICV, LFS, or census
   indicators), save it to `data/raw/`, and re-run the Module 1 notebook's
   load-and-clean cell against that file instead of
   `synthetic_eicv_extract.csv`. Rename its columns to match the schema
   above (`date`, `province`, `district`, `district_pcode`, `value`, ...),
   the exact column names in a real extract depend on the survey round's own
   codebook, so this rename step is expected, not a bug.
2. **Boundaries**: download the real Rwanda administrative boundaries
   (COD-AB) from [HDX](https://data.humdata.org/dataset/cod-ab-rwa),
   save the GeoJSON/shapefile to `data/raw/`, and join on the real
   `ADM2_PCODE` column instead of this repo's `pcode_sim`.
3. Every notebook after that point is unchanged: the join key, column
   names, and chart code are all written against the schema, not the
   specific (synthetic) source.

For other African countries, other NSOs, WorldPop, World Bank, Afrobarometer,
and a guide to responsible web scraping as a last resort, see Chapter 3 of
the course site in full.
