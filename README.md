# Advancing data integration, innovation and capacity in Africa

**UN Economic Commission for Africa E-Learning Program: Track 1 & Track 2**

**English** · [Français](README.fr.md)

One repository, two tracks, one way to use it: a readable course site
(served by GitHub Pages from `docs/`, with a Track 1 / Track 2 switcher in
the topbar) and the runnable companion notebooks for both tracks (a
Python + R pair per module, twenty pairs total) that a participant gets with
a single `git clone`. Point people at the site; the site's "Run it" links
and its Chapter 2 setup steps bring them straight back into this same repo.

- **Track 1: Data integration, standards, metadata & quality.** Builds the
  discipline and the pipeline: ingest three inconsistent partner-style
  sources, harmonize them on P-codes and HXL tags, document, validate, and
  publish. Its Module 9 notebook writes `data/processed/track2_dataset.csv`
  directly, the literal input Track 2 assumes, not a narrated one.
- **Track 2: Visualization, analytic hubs & responsible AI.** Takes that
  published dataset from chart to interactive map to dashboard to forecast
  to a responsible AI-governed analytic hub.

## Languages: English and French

All content exists in English and French.

- **Site**: the **EN | FR** switch in the top bar changes the whole page without a reload. `?lang=fr`
  opens the site in French, and the choice is remembered in the browser.
- **Notebooks**: `notebooks/` (English) and `notebooks-fr/` (French). Only the markdown text is
  translated; code, outputs and code comments are identical. When the site is in French, its "Run it"
  and "Open in Colab" links point to `notebooks-fr/`.
- **PDFs**: `docs/pdf/` holds the three English PDFs and their three `-fr.pdf` counterparts.
- **READMEs**: this file and `data/README.md` also exist as `README.fr.md` and `data/README.fr.md`.

The French is a first draft that needs review by a native French speaker. Each kind of content is
corrected in one place:

| Content | File to edit | Command to apply |
|---|---|---|
| Site | `i18n/fr_site.json` (key = English block, value = French) | `python3 build_i18n.py` |
| Notebooks | `i18n/notebooks_fr.json` (key = English paragraph, value = French) | `python3 build_fr_notebooks.py` |
| PDFs | (none: generated from the site) | `python3 build_pdfs.py` |

`python3 build_i18n.py --check` and `python3 build_fr_notebooks.py --check` list English blocks that
have no French yet. The glossary used for the translation is in `i18n/glossary.md`.

## Download as PDF

The site has a **PDF** menu in the top bar with three downloads: the full course, Track 1 only,
and Track 2 only. The files live in `docs/pdf/` and are served with the site. They show Python
and R code side by side and leave out the navigation. Browser printing (Ctrl/Cmd+P) uses the same
print layout. After you change the site, rebuild the PDFs and commit them:

```bash
pip install playwright && playwright install chromium
python3 build_pdfs.py
```

## AI-augmented statistical productivity

Both tracks include an AI-augmented layer: workflow diagrams, prompt templates, hands-on challenges
(the messy dataset challenge, Prompt-to-Dashboard, the forecasting challenge, the 60-minute policy
brief), an ethical framework and an implementation and evaluation framework. On the site, look for
the violet **AI-augmented lens** panels, plus Appendix A (prompt handbook) and Appendix B (ethics,
implementation, evaluation) in each track. All exercise data is synthetic and documented in
`data/README.md`. The time-saving figures in the diagrams are illustrations, not measurements.

## Quickstart

```bash
git clone https://github.com/tech-acs/Capacity-Building-and-Sustainability.git
cd Capacity-Building-and-Sustainability

# 1. Python environment (one venv, both tracks)
python3 -m venv track2-env && source track2-env/bin/activate
pip install -r environment/requirements.txt
python3 -m ipykernel install --user --name track2 --display-name "Python (track2)"

# 2. R environment (optional, only needed for the r.ipynb notebooks and the dashboard apps)
Rscript environment/install.R

# 3a. Fast path: Track 2 only, straight to the processed dataset
python3 data/make_sample_data.py

# 3b. Slow path: do Track 1 first, the way a real cohort would
python3 data/make_track1_sources.py
# then work notebooks/track1/module-01... through module-09... in order;
# Module 9 publishes data/processed/track2_dataset.csv itself

# 4. Launch
jupyter lab notebooks/
```

Open any `python.ipynb` or `r.ipynb` and run top to bottom, every Track 2
module notebook loads `data/processed/track2_dataset.csv`, however you got
there in step 3. The course site's Chapter 2 (in either track) shows this
same sequence alongside required-package tables and a project-structure
reference.

## Publishing the site

1. Push this repo to `github.com/tech-acs/Capacity-Building-and-Sustainability`
   (already the repo this checkout points at, no URL edits needed).
2. In **Settings → Pages**, set *Source* to **Deploy from a branch**, branch
   **master**, folder **`/docs`**. Save.
3. GitHub builds the site at
   `https://tech-acs.github.io/Capacity-Building-and-Sustainability/` within
   a minute or two.

Every "Open on GitHub" / "Open in Colab" link in both tracks, the
`git clone` commands in both Chapter 2s, the topbar GitHub icon, and the
footer link are all templated from the single `REPO` config object near the
top of `docs/index.html`'s `<script>` block (`REPO.owner`, `REPO.name`,
`REPO.branch`), already set to this repo. If you fork or rename the repo,
that's the one place to edit; every generated link updates from it.

## What's already run, and what isn't

The **Python notebooks are pre-executed**, in both tracks. Clone the repo
and open one, and the output (tables, charts, maps, model results, or for
Track 1's Module 9, the actual published dataset) is already there. Re-run
them yourself to confirm, or after you've swapped in real data. They also
render with their output intact directly in GitHub's file browser and in
Colab (via the "Open in Colab" link on the course site), with no local setup
at all.

The **R notebooks are not pre-executed** (this repo was built in an
environment without a full R + tidyverse + sf + shiny + pointblank stack
installed). Every R cell has been syntax-checked with `Rscript` and mirrors
the equivalent, already-working Python cell line for line, but you'll want
to run them yourself the first time. If a folium/leaflet map doesn't render
in your notebook viewer, use `File → Trust Notebook`, a standard Jupyter
prompt for notebooks executed elsewhere.

## The dataset, and the handoff between tracks

Every Track 2 notebook runs out of the box against **synthetic** data,
real Rwandan province and district names, in a schema shaped like the real
NISR/HDX handoff, but every number is `numpy.random` output and every
P-code uses an obviously-fake `SIM-` prefix. There are two ways to produce
it, and they agree on every number because both are generated from the same
seeded source (`data/_rwanda_synth.py`):

- **Fast path**: `python3 data/make_sample_data.py` writes
  `data/processed/track2_dataset.csv` directly.
- **Slow path**: `python3 data/make_track1_sources.py` writes three
  inconsistent raw exports plus a P-code gazetteer; working through Track 1's
  ten notebooks culminates in Module 9's pipeline, which publishes that
  exact same file itself. Module 9's notebook even diffs its own output
  against the fast path's to prove it.

See `data/README.md` for exactly what's fabricated in both paths, and how
to point either one at a real NISR extract and the real HDX boundary file
instead. The join keys and column names are written against the schema,
not the specific source, so that swap doesn't touch the notebook code. For
the full list of African data sources this dataset generalizes to (other
national statistics offices, WorldPop, World Bank, Afrobarometer, and a
guide to responsible web scraping), see Track 2's Chapter 3 on the course
site.

## Module map

**Track 1: Data integration, standards, metadata & quality**

| # | Module | Unit | Week |
|---|---|---|---|
| 1 | Principles of data integration & the regional data landscape | A | 1 |
| 2 | Connecting to and extracting data from multiple sources (+ Extension) | A | 2 |
| 3 | Core data standards used across the UN system | B | 3 |
| 4 | Applying standards in practice: harmonizing multi-source regional data | B | 4 |
| 5 | Metadata fundamentals: why document data | C | 5 |
| 6 | Building metadata catalogs & data dictionaries | C | 6 |
| 7 | Data quality frameworks & dimensions | D | 7 |
| 8 | Automated data validation & profiling in Python and R | D | 8 |
| 9 | Designing a reproducible data integration pipeline | E | 9 (part 1) |
| 10 | Data governance, responsibility & sustainability of integration pipelines | E | 9 (part 2) |

**Track 2: Visualization, analytic hubs & responsible AI**

| # | Module | Unit | Week |
|---|---|---|---|
| 1 | Visual grammar & chart selection | A | 1 |
| 2 | Static charts in Python & R | A | 2 |
| 3 | Interactive visualization | B | 3 |
| 4 | Geospatial analysis & mapping on P-codes | B | 4 |
| 5 | Dashboard foundations | C | 5 |
| 6 | AI-assisted analytics pattern | C | 6 |
| 7 | Forecasting regional time series | D | 7 |
| 8 | Interpretable first models | D | 7 |
| 9 | UN/UNESCO responsible AI frameworks & ethical impact assessment | E | 8 |
| 10 | Bias, fairness & sustainability audit | E | 8 |

Each notebook carries its own learning objectives, a "Your turn" exercise
matching the course site, and, where the module calls for it, a Responsible
AI or governance callback. In each track, two modules are template/
discussion-led rather than code-led (Track 1: Modules 3, 5, 7, 10; Track 2:
Modules 1, 9), in line with the course site. The site's Chapter 4 in each
track lists every module with a "Run it" link straight to its notebook pair.

## Word documents

Each track also has a standalone Word curriculum document (the original
competency-framework-style deliverable), generated separately and not part
of this git history, see the two `.docx` files delivered alongside this
repo, or regenerate them from `build.js` (Track 2) / `build1.js` (Track 1)
if you have the `docx` npm package installed.

## Regenerating everything

The whole `notebooks/` tree for each track is generated from source, so a
wording fix or a new module doesn't mean hand-editing JSON files directly:

```bash
python3 generate_repo.py                 # rewrites Track 2's 20 notebooks from the MODULES list
python3 generate_track1_notebooks.py     # rewrites Track 1's 20 notebooks from the MODULES list
python3 build_fr_notebooks.py            # rebuilds notebooks-fr/ from notebooks/ and i18n/notebooks_fr.json
python3 build_i18n.py                    # re-injects i18n/fr_site.json into docs/index.html
python3 data/make_sample_data.py         # rebuild the fast-path sample data if you changed its shape
python3 data/make_track1_sources.py      # rebuild Track 1's raw sources if you changed their shape
```

Re-execute the Python notebooks after regenerating:

```bash
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=track2 \
  notebooks/module-*/python.ipynb notebooks/track1/module-*/python.ipynb
```

If you edit `docs/index.html`'s module content, keep the module `num`
fields in its `UNITS` (Track 2) / `UNITS_T1` (Track 1) arrays in sync with
the matching `generate_*.py` script's `MODULES` list, the site's
`SLUG_BY_NUM` / `SLUG_BY_NUM_T1` maps rely on the same numbering to link to
the right notebook folder.

## License

MIT, see `LICENSE`.
