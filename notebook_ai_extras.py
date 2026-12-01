"""
Extra notebook cells that weave the UN ECA "AI-Augmented Statistical Productivity"
program into the existing Track 1 / Track 2 notebooks. Imported by
generate_track1_notebooks.py and generate_repo.py, which append these cells
after each module's own content. Cells are (kind, text) pairs, kind in {"md","code"}.

All data referenced is SYNTHETIC (see data/README.md). No LLM is called here:
the notebooks build the schema-only prompts and do the local analysis, so they
run offline and never send rows anywhere.
"""

AI_BADGE = "### AI-augmented lens · from the UN ECA training program\n\n"

# =====================================================================
# TRACK 1  (paths relative to notebooks/track1/module-xx/)
# =====================================================================
T1 = {}

T1[1] = {
"python": [
("md", AI_BADGE + """**AI as a statistical pair programr.** The fastest way to get a first harmonization mapping is to
describe the *schemas* to an AI assistant and ask for mapping rules, then check the result yourself.
Rule of this course: **share column names and types, never rows.**

Below we build that prompt from the three real partner files (headers only), and then verify a mapping
against them. The mapping is written by hand here; in a workshop, compare it with what your assistant proposes."""),
("code", """import pandas as pd

RAW = "../../../data/raw/"
files = {
    "A": "partner_a_finance_export.csv",
    "B": "partner_b_survey_export.csv",
    "C": "partner_c_hdx_pull.csv",
}
schemas = {k: {c: str(t) for c, t in pd.read_csv(RAW + f, nrows=0).dtypes.items()} for k, f in files.items()}

prompt = f\"\"\"I need to merge three datasets with inconsistent column names. Schemas only, no data:
Dataset A: {schemas['A']}
Dataset B: {schemas['B']}
Dataset C: {schemas['C']}
Suggest a unified schema and mapping rules for each dataset, then Python (pandas) code to merge them.
Flag any column whose meaning you are unsure of instead of guessing.\"\"\"
print(prompt)"""),
("code", """# Our human-written mapping, checked against the real headers: every source column is either mapped or consciously dropped.
mapping = {
    "A": {"reg": "district", "rev": "value", "date": "date"},
    "B": {"region_name": "district", "collection_date": "date", "feature_1": "feature_1", "feature_2": "feature_2"},
    "C": {"district_pcode": "district_pcode", "date": "date", "indicator": "indicator", "outcome": "outcome"},
}
for k, f in files.items():
    cols = set(pd.read_csv(RAW + f, nrows=0).columns)
    unmapped = cols - set(mapping[k])
    print(f"Dataset {k}: unmapped source columns -> {sorted(unmapped) or 'none'}")"""),
],
"r": [
("md", AI_BADGE + """**AI as a statistical pair programr.** Describe the *schemas* (never the rows) to an assistant, ask for mapping rules,
then verify them yourself. The R version builds the same schema-only prompt and checks a hand-written mapping."""),
("code", """library(readr)

RAW <- "../../../data/raw/"
files <- c(A = "partner_a_finance_export.csv", B = "partner_b_survey_export.csv", C = "partner_c_hdx_pull.csv")
schemas <- lapply(files, function(f) {
  d <- read_csv(paste0(RAW, f), n_max = 0, show_col_types = FALSE)
  paste0(names(d), " (", vapply(d, function(x) class(x)[1], ""), ")", collapse = ", ")
})
prompt <- paste0(
  "I need to merge three datasets with inconsistent column names. Schemas only, no data:\\n",
  "Dataset A: ", schemas$A, "\\nDataset B: ", schemas$B, "\\nDataset C: ", schemas$C, "\\n",
  "Suggest a unified schema and mapping rules, then R (tidyverse) code to merge them. ",
  "Flag any column whose meaning you are unsure of instead of guessing.")
cat(prompt)"""),
("code", """mapping <- list(
  A = c(reg = "district", rev = "value", date = "date"),
  B = c(region_name = "district", collection_date = "date", feature_1 = "feature_1", feature_2 = "feature_2"),
  C = c(district_pcode = "district_pcode", date = "date", indicator = "indicator", outcome = "outcome"))
for (k in names(files)) {
  cols <- names(read_csv(paste0(RAW, files[[k]]), n_max = 0, show_col_types = FALSE))
  cat("Dataset", k, ": unmapped source columns ->", setdiff(cols, names(mapping[[k]])), "\\n")
}"""),
],
}

# ---------------------------------------------------------------- T1 M4: messy dataset challenge
T1[4] = {
"python": [
("md", AI_BADGE + """## The messy dataset challenge (60 minutes)

`data/raw/messy_nso_workbook.xlsx` is a **synthetic** three-sheet NSO-style workbook with problems planted on purpose:
inconsistent period labels, text-coded missing values, upper/lower-case and padded district names, numbers stored as text
(`"9.0%"`), four date formats, duplicate rows, stray blank rows and title rows above the header. The planted-problem list is in
`data/processed/messy_workbook_planted_issues.csv` and the correct answer in `data/processed/messy_workbook_ground_truth.csv`.

**Task:** (1) write a cleaning script (an AI assistant may draft it; you review it), (2) produce a quality report, (3) document the
transformation logic. **Success:** your tidy table matches the ground truth. The cells below are a worked solution; try the
challenge first, with the schema-only rule (describe the sheets, never paste the rows)."""),
("code", """import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

XL = "../../../data/raw/messy_nso_workbook.xlsx"
read = lambda sheet: pd.read_excel(XL, sheet_name=sheet, skiprows=3)   # 3 title/note rows above the header
log = []                                                              # the quality report, built as we clean

# ---- GDP: period labels -> ISO quarters; text-coded missing -> NaN; blank rows dropped
gdp = read("GDP")
n0 = len(gdp); gdp = gdp.dropna(how="all"); log.append(("GDP", "blank rows dropped", n0 - len(gdp)))
def to_quarter(label):
    q = re.search(r"Q([1-4])", str(label)).group(1)
    y = re.sub(r"Q[1-4]|[^0-9]", "", str(label))
    return f"{y if len(y) == 4 else '20' + y}-Q{q}"
gdp["period"] = gdp["Period"].map(to_quarter)
gdp["value"] = pd.to_numeric(gdp["GDP growth (% y/y)"], errors="coerce")
log.append(("GDP", "text missing values -> NaN", int(gdp["value"].isna().sum())))
gdp_t = gdp.assign(source_sheet="GDP", geography="Rwanda (synthetic)", indicator="gdp_growth_pct")

# ---- Labour: tidy names, strip '%', drop exact duplicates
lab = read("Labour")
lab["geography"] = lab["District"].str.strip().str.title()
log.append(("Labour", "names needing case/space fix", int((lab["District"] != lab["geography"]).sum())))
raw_rate = lab["Unemployment rate"].astype(str)
log.append(("Labour", "numbers stored as % text", int(raw_rate.str.endswith("%").sum())))
lab["value"] = pd.to_numeric(raw_rate.str.replace("%", "", regex=False), errors="coerce")
n0 = len(lab); lab = lab.drop_duplicates(subset=["geography", "Year", "value"]); log.append(("Labour", "duplicate rows removed", n0 - len(lab)))
lab_t = lab.assign(source_sheet="Labour", period=lab["Year"].astype(str), indicator="unemployment_rate_pct")

# ---- Prices: four date formats -> YYYY-MM; text numbers -> float
pr = read("Prices")
def to_month(x):
    if hasattr(x, "year"):
        return pd.Timestamp(x).strftime("%Y-%m")
    for fmt in ("%m/%Y", "%b-%y", "%Y-%m"):
        try:
            return pd.to_datetime(str(x), format=fmt).strftime("%Y-%m")
        except ValueError:
            pass
    return None
pr["period"] = pr["Month"].map(to_month)
log.append(("Prices", "unparseable dates", int(pr["period"].isna().sum())))
pr["value"] = pd.to_numeric(pr["CPI (2022=100)"].astype(str).str.replace(",", ""), errors="coerce")
pr_t = pr.assign(source_sheet="Prices", geography="Rwanda (synthetic)", indicator="cpi_index")

cols = ["source_sheet", "period", "geography", "indicator", "value"]
tidy = pd.concat([gdp_t[cols], lab_t[cols], pr_t[cols]], ignore_index=True)
print(tidy.shape); tidy.head()"""),
("code", """# ---- Check against the answer key
truth = pd.read_csv("../../../data/processed/messy_workbook_ground_truth.csv", dtype={"period": str})
key = ["source_sheet", "period", "geography", "indicator"]
chk = truth.merge(tidy, on=key, how="outer", suffixes=("_true", "_clean"), indicator=True)
both = chk[chk["_merge"] == "both"]
ok = ((both["value_true"] - both["value_clean"]).abs() < 0.06) | (both["value_true"].isna() & both["value_clean"].isna())
print(f"rows in answer key: {len(truth)}   rows in your tidy table: {len(tidy)}")
print(f"matched keys: {len(both)}   values correct: {int(ok.sum())}   wrong: {int((~ok).sum())}")
print("only in answer key:", int((chk['_merge'] == 'left_only').sum()), "  only in yours:", int((chk['_merge'] == 'right_only').sum()))"""),
("code", """# ---- The quality report: what we found, versus what was planted
rep = pd.DataFrame(log, columns=["sheet", "issue", "found"])
planted = pd.read_csv("../../../data/processed/messy_workbook_planted_issues.csv")
display(rep)
fig, ax = plt.subplots(figsize=(7, 3.4))
d = planted.sort_values("count")
ax.barh(d["issue_type"], d["count"], color="#1D6E73")
ax.set_title("Planted problems in the messy workbook"); ax.set_xlabel("count")
for s in ("top", "right"): ax.spines[s].set_visible(False)
plt.tight_layout(); plt.show()"""),
("md", """**Document the transformation logic** (this is the third deliverable): write 5-8 lines saying, for each sheet, what the raw
problem was, what rule you applied, and how many rows it touched. Save the prompt you used, the model name and date next to the
script: an AI-assisted pipeline is only reproducible if the prompt is versioned with the code (see Module 9)."""),
],
"r": [
("md", AI_BADGE + """## The messy dataset challenge (60 minutes)

Same task as the Python notebook: clean `data/raw/messy_nso_workbook.xlsx` (synthetic, problems planted on purpose), report what
you found, and compare with `data/processed/messy_workbook_ground_truth.csv`. The cells below are a worked solution in R."""),
("code", """library(tidyverse)
library(readxl)

XL <- "../../../data/raw/messy_nso_workbook.xlsx"
read_s <- function(s) read_excel(XL, sheet = s, skip = 3, col_types = "text")

gdp <- read_s("GDP") |> filter(!is.na(Period)) |>
  mutate(q = str_match(Period, "Q([1-4])")[, 2],
         y = str_remove_all(str_remove(Period, "Q[1-4]"), "[^0-9]"),
         period = paste0(if_else(nchar(y) == 4, y, paste0("20", y)), "-Q", q),
         value = suppressWarnings(as.numeric(`GDP growth (% y/y)`)),
         source_sheet = "GDP", geography = "Rwanda (synthetic)", indicator = "gdp_growth_pct")

lab <- read_s("Labour") |>
  mutate(geography = str_to_title(str_trim(District)),
         value = suppressWarnings(as.numeric(str_remove(`Unemployment rate`, "%"))),
         period = as.character(Year), source_sheet = "Labour", indicator = "unemployment_rate_pct") |>
  distinct(geography, Year, value, .keep_all = TRUE)

parse_month <- function(x) {
  n <- suppressWarnings(as.numeric(x))
  if (!is.na(n)) return(format(as.Date(n, origin = "1899-12-30"), "%Y-%m"))     # Excel serial date
  if (str_detect(x, "^[0-9]{2}/[0-9]{4}$")) return(paste0(str_sub(x, 4, 7), "-", str_sub(x, 1, 2)))
  if (str_detect(x, "^[0-9]{4}-[0-9]{2}$")) return(x)
  d <- as.Date(paste0("01-", x), format = "%d-%b-%y")                           # e.g. "Mar-23"
  if (is.na(d)) NA_character_ else format(d, "%Y-%m")
}
pr <- read_s("Prices") |>
  mutate(period = map_chr(Month, parse_month),
         value = as.numeric(str_remove_all(`CPI (2022=100)`, ",")),
         source_sheet = "Prices", geography = "Rwanda (synthetic)", indicator = "cpi_index")

cols <- c("source_sheet", "period", "geography", "indicator", "value")
tidy <- bind_rows(select(gdp, all_of(cols)), select(lab, all_of(cols)), select(pr, all_of(cols)))
dim(tidy)"""),
("code", """truth <- read_csv("../../../data/processed/messy_workbook_ground_truth.csv", show_col_types = FALSE) |>
  mutate(period = as.character(period))
chk <- full_join(truth, tidy, by = c("source_sheet", "period", "geography", "indicator"), suffix = c("_true", "_clean"))
cat("answer key rows:", nrow(truth), " your rows:", nrow(tidy), "\\n")
cat("values within tolerance:", sum(abs(chk$value_true - chk$value_clean) < 0.06, na.rm = TRUE), "\\n")
planted <- read_csv("../../../data/processed/messy_workbook_planted_issues.csv", show_col_types = FALSE)
ggplot(planted, aes(reorder(issue_type, count), count)) + geom_col(fill = "#1D6E73") + coord_flip() +
  labs(title = "Planted problems in the messy workbook", x = NULL) + theme_minimal()"""),
],
}

# ---------------------------------------------------------------- T1 M6
T1[6] = {
"python": [
("md", AI_BADGE + """**Documentation & reproducibility.** An AI assistant can draft data-dictionary descriptions quickly, but a wrong description is worse
than none. Pattern: share the *dictionary table* (names, types, % missing, a few aggregate statistics), receive drafts, then add reviewer
columns so nothing is published unverified. Below: build the prompt and the review table, with **no raw rows** involved."""),
("code", """import pandas as pd
df = pd.read_csv("../../../data/processed/harmonized_regional_data.csv", skiprows=[1])   # row 2 is the HXL tag row
dd = pd.DataFrame({
    "column": df.columns,
    "dtype": [str(t) for t in df.dtypes],
    "pct_missing": [round(df[c].isna().mean() * 100, 1) for c in df.columns],
    "n_unique": [df[c].nunique() for c in df.columns],
})
prompt = ("Draft one-sentence descriptions for each column of this dataset. Only the dictionary is shown; "
          "say 'unclear' where the name does not tell you enough.\\n" + dd.to_string(index=False))
print(prompt)
dd["description_ai_draft"] = ""        # paste the assistant's draft here
dd["verified_by"] = ""                 # a named human, per the ethical framework (human oversight)
dd["verified_on"] = ""
dd"""),
],
"r": [
("md", AI_BADGE + """Draft descriptions with an assistant from the **dictionary table only**, then add reviewer columns so nothing is published unverified."""),
("code", """library(tidyverse)
df <- read_csv("../../../data/processed/harmonized_regional_data.csv", skip = 2, col_names = FALSE, show_col_types = FALSE) |>
  set_names(c("district", "district_pcode", "date", "value"))
dd <- tibble(column = names(df), dtype = map_chr(df, ~ class(.x)[1]),
             pct_missing = map_dbl(df, ~ round(mean(is.na(.x)) * 100, 1)), n_unique = map_int(df, n_distinct),
             description_ai_draft = "", verified_by = "", verified_on = "")
dd"""),
],
}

# ---------------------------------------------------------------- T1 M8: outliers
T1[8] = {
"python": [
("md", AI_BADGE + """**Automated quality assurance: outliers and imputation.** `data/processed/regional_indicators.csv` (synthetic) holds annual
district unemployment rates with **three anomalies planted** (flagged in the `planted_anomaly` column, which you pretend not to have).
Compare two detectors: a global IQR fence and a per-district robust z-score (median/MAD). Detection is for *review*, never silent deletion."""),
("code", """import numpy as np, pandas as pd
import matplotlib.pyplot as plt

reg = pd.read_csv("../../../data/processed/regional_indicators.csv")
v = reg["unemployment_rate_pct"]
q1, q3 = v.quantile([.25, .75]); iqr = q3 - q1
lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
reg["iqr_flag"] = (v < lo) | (v > hi)

def robust_z(s):
    med = s.median(); mad = (s - med).abs().median()
    return 0.6745 * (s - med) / (mad if mad else np.nan)
reg["z"] = reg.groupby("district")["unemployment_rate_pct"].transform(robust_z)
reg["robust_flag"] = reg["z"].abs() > 3.5

print(f"IQR fences: {lo:.1f} .. {hi:.1f}")
for name in ("iqr_flag", "robust_flag"):
    hit = reg[reg[name]]
    found = int(hit["planted_anomaly"].sum())
    print(f"{name:12s} flagged {len(hit)} rows; planted anomalies caught: {found}/3; false alarms: {len(hit) - found}")
reg[reg.iqr_flag | reg.robust_flag][["district", "year", "unemployment_rate_pct", "iqr_flag", "robust_flag", "planted_anomaly"]]"""),
("code", """fig, ax = plt.subplots(figsize=(8, 4))
ax.scatter(reg["year"], v, s=14, color="#7C8A80", label="normal")
f = reg[reg.robust_flag]
ax.scatter(f["year"], f["unemployment_rate_pct"], s=60, color="#AF4A2E", label="flagged by robust z")
for y in (lo, hi):
    if 0 <= y <= 45: ax.axhline(y, ls="--", color="#AF4A2E", lw=1)
ax.set_title("District unemployment (%): who is flagged depends on the detector"); ax.legend(frameon=False)
for s in ("top", "right"): ax.spines[s].set_visible(False)
plt.show()"""),
("code", """# Intelligent imputation: choose by the data, document the choice. Here: district median for flagged cells, plus a visible flag column.
clean = reg.copy()
clean["value_was_imputed"] = clean["robust_flag"]
med = clean.groupby("district")["unemployment_rate_pct"].transform("median")
clean.loc[clean["robust_flag"], "unemployment_rate_pct"] = med[clean["robust_flag"]]
# Cross-field consistency: rates must lie in [0, 100]; enrolment must too.
bad = clean[(clean[["unemployment_rate_pct", "school_enrolment_pct"]] < 0).any(axis=1) | (clean[["unemployment_rate_pct", "school_enrolment_pct"]] > 100).any(axis=1)]
print("rows violating range rules:", len(bad), "| rows imputed (kept visible):", int(clean["value_was_imputed"].sum()))"""),
("md", """**Lesson.** The global IQR fence misses the unusually *low* value because the lower fence sits below zero; the per-district test catches it
but also flags a natural swing in another district. Neither is "right": both go to a human reviewer, and every imputation stays flagged."""),
],
"r": [
("md", AI_BADGE + """**Outliers and imputation.** Compare a global IQR fence with a per-district robust z-score on the synthetic `regional_indicators.csv`
(three anomalies planted). Flag for review; never silently delete."""),
("code", """library(tidyverse)
reg <- read_csv("../../../data/processed/regional_indicators.csv", show_col_types = FALSE)
q <- quantile(reg$unemployment_rate_pct, c(.25, .75)); iqr <- diff(q)
lo <- q[1] - 1.5 * iqr; hi <- q[2] + 1.5 * iqr
reg <- reg |>
  group_by(district) |>
  mutate(z = 0.6745 * (unemployment_rate_pct - median(unemployment_rate_pct)) / mad(unemployment_rate_pct, constant = 1)) |>
  ungroup() |>
  mutate(iqr_flag = unemployment_rate_pct < lo | unemployment_rate_pct > hi, robust_flag = abs(z) > 3.5)
cat("IQR fences:", round(lo, 1), "..", round(hi, 1), "\\n")
reg |> summarise(iqr_flagged = sum(iqr_flag), iqr_planted_caught = sum(iqr_flag & planted_anomaly == 1),
                 robust_flagged = sum(robust_flag), robust_planted_caught = sum(robust_flag & planted_anomaly == 1))"""),
("code", """ggplot(reg, aes(year, unemployment_rate_pct)) +
  geom_point(colour = "grey55", size = 1.6) +
  geom_point(data = filter(reg, robust_flag), colour = "#AF4A2E", size = 3.5) +
  labs(title = "District unemployment (%): who is flagged depends on the detector", y = NULL) + theme_minimal()"""),
],
}

# ---------------------------------------------------------------- T1 M9
T1[9] = {
"python": [
("md", AI_BADGE + """**Audit trails and version control for prompts.** The ethical framework asks you to *document all AI assistance* and *version-control every
prompt and generated script, with seed values*. A pipeline run therefore leaves two logs: the step log (above) and a prompt log. Below is the minimal record."""),
("code", """import sys, platform, datetime
import pandas as pd, numpy as np
prompt_log = pd.DataFrame([{
    "date": datetime.date.today().isoformat(),
    "step": "standardize",
    "assistant": "<model name and version>",       # fill in: which AI helped
    "prompt_file": "prompts/standardize_v1.txt",    # the exact prompt, kept in git
    "generated_code_file": "pipeline/standardize.py",
    "reviewed_by": "<named statistician>",          # human oversight
    "seed": 7,                                      # stochastic steps are seeded
    "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
}])
prompt_log.T"""),
],
"r": [
("md", AI_BADGE + """Keep a **prompt log** next to the run log: assistant, prompt file, generated code, human reviewer, seed and package versions."""),
("code", """prompt_log <- data.frame(
  date = as.character(Sys.Date()), step = "standardize", assistant = "<model name and version>",
  prompt_file = "prompts/standardize_v1.txt", generated_code_file = "pipeline/standardize.R",
  reviewed_by = "<named statistician>", seed = 7, R = R.version.string)
t(prompt_log)"""),
],
}

# ---------------------------------------------------------------- T1 M10
_ETHICS_MD = """### AI-augmented lens · ethical framework at the integration stage

The UN ECA program's six principles map onto controls you can already build into a pipeline:

| Principle | Control in an integration pipeline |
|---|---|
| Human oversight | A named reviewer signs off every AI-generated script and dictionary description (`verified_by`) |
| Transparency | Prompt log records when and how AI was used; methodological note states it |
| Bias mitigation | Coverage checks per region/group before publishing (Module 4/8); document who is missing |
| Data privacy | Schema-only prompts; never paste rows or personal data into public AI systems |
| Reproducibility | Prompts, code and seeds in version control; the run log shows every stage |
| Quality standards | The same NQAF-based validation (Module 8) applies to AI-assisted output as to hand-written code |

Add one line per principle to your governance note."""
T1[10] = {"python": [("md", _ETHICS_MD)], "r": [("md", _ETHICS_MD)]}


# =====================================================================
# TRACK 2  (paths relative to notebooks/module-xx/)
# =====================================================================
T2 = {}

T2[1] = {
"python": [("md", AI_BADGE + """**AI-recommended chart types, with reasons.** Ask the assistant to *justify* a chart recommendation and then critique it against this module's
principles. Template (schema + summary statistics only):

> Analyze the following summary statistics for *[variable]*: *[paste summary statistics]*. (1) Identify the three most significant insights about the distribution. (2) Suggest chart types for different audiences. (3) Offer hypotheses for anomalies. (4) Generate matplotlib/seaborn code.

**Accessibility check** (a recommendation is not finished until it passes): colour-blind-safe palette, sufficient contrast, direct labels, no meaning carried by colour alone."""),],
"r": [("md", AI_BADGE + """Ask the assistant to *justify* each chart recommendation (summary statistics only), then critique it. Accessibility check: colour-blind-safe palette (e.g. `viridis`), contrast, direct labels, no meaning carried by colour alone.""")],
}

T2[2] = {
"python": [
("md", AI_BADGE + """**Existing data, new view: mean by district, coloured by province** (same chart as the site's figure)."""),
("code", """import pandas as pd, matplotlib.pyplot as plt
m = df.groupby(["province", "district"], as_index=False)["value"].mean().sort_values("value")
pal = dict(zip(["Kigali City", "Northern", "Southern", "Eastern", "Western"], ["#1D6E73", "#2B6CA3", "#9C7124", "#AF4A2E", "#5B4B8A"]))
fig, ax = plt.subplots(figsize=(7, 4))
ax.barh(m["district"], m["value"], color=m["province"].map(pal))
for y, v in enumerate(m["value"]): ax.text(v + 0.5, y, f"{v:.1f}", va="center", fontsize=9)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in pal.values()]
ax.legend(handles, pal.keys(), frameon=False, loc="lower right")
ax.set_title("Mean value by district (synthetic index)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
plt.tight_layout(); plt.show()"""),
],
"r": [
("md", AI_BADGE + """Mean by district, coloured by province."""),
("code", """library(tidyverse)
m <- df |> group_by(province, district) |> summarise(value = mean(value), .groups = "drop")
ggplot(m, aes(reorder(district, value), value, fill = province)) + geom_col() + coord_flip() +
  scale_fill_manual(values = c("Kigali City" = "#1D6E73", Northern = "#2B6CA3", Southern = "#9C7124", Eastern = "#AF4A2E", Western = "#5B4B8A")) +
  labs(title = "Mean value by district (synthetic index)", x = NULL, y = NULL, fill = NULL) + theme_minimal()"""),
],
}

T2[3] = {
"python": [
("md", AI_BADGE + """**Existing data, new view: provincial trend** with direct labels instead of a legend."""),
("code", """import matplotlib.pyplot as plt
g = df.groupby(["province", "date"], as_index=False)["value"].mean()
cols = dict(zip(["Kigali City", "Northern", "Southern", "Eastern", "Western"], ["#1D6E73", "#2B6CA3", "#9C7124", "#AF4A2E", "#5B4B8A"]))
fig, ax = plt.subplots(figsize=(8, 4))
for p, s in g.groupby("province"):
    ax.plot(s["date"], s["value"], color=cols[p], lw=2)
    ax.text(s["date"].iloc[-1], s["value"].iloc[-1], " " + p, color=cols[p], va="center", fontsize=9)
ax.set_title("Provincial trend, monthly mean (synthetic)")
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
plt.tight_layout(); plt.show()"""),
],
"r": [
("md", AI_BADGE + """Provincial trend with direct labels."""),
("code", """g <- df |> group_by(province, date) |> summarise(value = mean(value), .groups = "drop")
ggplot(g, aes(date, value, colour = province)) + geom_line(linewidth = 1) +
  geom_text(data = ~ slice_max(.x, date, n = 1, by = province), aes(label = province), hjust = -0.1, size = 3) +
  scale_x_date(expand = expansion(mult = c(0.02, 0.2))) + guides(colour = "none") +
  labs(title = "Provincial trend, monthly mean (synthetic)", x = NULL, y = NULL) + theme_minimal()"""),
],
}

T2[5] = {
"python": [
("md", AI_BADGE + """## Prompt-to-Dashboard (75 minutes)

Dataset: `data/processed/national_indicators.csv`, a **synthetic** quarterly series 2012-2025 (GDP growth, unemployment, inflation, exports growth,
school enrolment). Task, using natural-language prompts to an assistant that sees **only the schema and summary statistics**: five insights,
three interactive visualizations, a dashboard layout, an executive summary. The cells compute the same things locally, so you can check what the assistant tells you."""),
("code", """import numpy as np, pandas as pd, matplotlib.pyplot as plt
nat = pd.read_csv("../../data/processed/national_indicators.csv", parse_dates=["date"])
schema = {c: str(t) for c, t in nat.dtypes.items()}
print("Schema to share with the assistant:", schema)
print(nat.describe().round(2).T[["mean", "std", "min", "max"]])"""),
("code", """# Five insights, computed (verify any claim an assistant makes against numbers like these)
num = nat.drop(columns=["date", "year", "quarter"])
corr = num.corr()["gdp_growth_pct"].drop("gdp_growth_pct").sort_values(key=abs, ascending=False)
worst = nat.loc[nat["gdp_growth_pct"].idxmin()]
early, late = nat[nat.year <= 2015]["unemployment_rate_pct"].mean(), nat[nat.year >= 2022]["unemployment_rate_pct"].mean()
insights = [
    f"1. GDP growth correlates most with {corr.index[0]} (r = {corr.iloc[0]:.2f}); enrolment is only r = {corr['school_enrolment_pct']:.2f}.",
    f"2. The sharpest drop is {worst['date']:%Y-%m}: GDP growth {worst['gdp_growth_pct']:.1f}%.",
    f"3. Unemployment fell from {early:.1f}% (2012-15) to {late:.1f}% (2022-25).",
    f"4. Inflation tracks growth (r = {corr['inflation_pct']:.2f}) - but correlation is not a mechanism.",
    f"5. Enrolment rose {nat['school_enrolment_pct'].iloc[-1] - nat['school_enrolment_pct'].iloc[0]:.1f} points; its link to growth here is weak (r = {corr['school_enrolment_pct']:.2f}), so do not claim it drives growth.",
]
print("\\n".join(insights))"""),
("code", """fig, axs = plt.subplots(2, 2, figsize=(11, 7))
x = nat["year"] + (nat["quarter"] - 1) / 4
axs[0, 0].plot(x, nat["gdp_growth_pct"], color="#1D6E73", label="GDP growth"); axs[0, 0].plot(x, nat["unemployment_rate_pct"], color="#AF4A2E", label="Unemployment")
axs[0, 0].set_title("Trend"); axs[0, 0].legend(frameon=False)
im = axs[0, 1].imshow(num.corr(), cmap="RdBu_r", vmin=-1, vmax=1); axs[0, 1].set_title("Correlation")
axs[0, 1].set_xticks(range(len(num.columns)), [c[:6] for c in num.columns], rotation=45); axs[0, 1].set_yticks(range(len(num.columns)), [c[:6] for c in num.columns])
axs[1, 0].scatter(nat["exports_growth_pct"], nat["gdp_growth_pct"], s=14, color="#2B6CA3"); axs[1, 0].set_title("Exports vs GDP growth")
axs[1, 1].axis("off"); axs[1, 1].text(0, 1, "Executive summary\\n\\n" + "\\n".join(insights[:3]), va="top", fontsize=9, wrap=True)
for a in axs.flat[:3]:
    for s in ("top", "right"): a.spines[s].set_visible(False)
plt.tight_layout(); plt.show()"""),
("md", """**Interactive version.** Swap `matplotlib` for `plotly.express` (Module 3) to get hover and filtering; export with `fig.write_html(...)`.
**Success criterion:** the whole workflow, from exploration to dashboard, in under an hour."""),
],
"r": [
("md", AI_BADGE + """## Prompt-to-Dashboard (75 minutes)

Same task on the synthetic `national_indicators.csv`: five insights, three visualizations, a layout, an executive summary, sharing only schema and summaries with any assistant."""),
("code", """library(tidyverse)
nat <- read_csv("../../data/processed/national_indicators.csv", show_col_types = FALSE)
glimpse(nat)
num <- nat |> select(-date, -year, -quarter)
cors <- cor(num)[, "gdp_growth_pct"]
sort(abs(cors), decreasing = TRUE)
nat |> mutate(x = year + (quarter - 1) / 4) |>
  pivot_longer(c(gdp_growth_pct, unemployment_rate_pct, inflation_pct)) |>
  ggplot(aes(x, value, colour = name)) + geom_line() +
  labs(title = "National indicators (synthetic)", x = NULL, y = "%", colour = NULL) + theme_minimal()"""),
],
}

T2[6] = {
"python": [("md", AI_BADGE + """**Natural-language querying, safely.** This module's schema-only / local-execution / summary-only pattern *is* the program's data-privacy
principle in code: never input sensitive personal data into public AI systems. Two additions from the ECA framework:

- **Version-control prompts.** Keep each prompt in a file under git, with the model name, date and your reviewer's name, and set seeds for any stochastic step.
- **Multi-step conversations.** Re-send the *schema and the previous aggregate result*, never the rows, when you ask follow-up questions.""")],
"r": [("md", AI_BADGE + """Schema-only / local-execution / summary-only is the program's data-privacy principle in code. Version-control prompts (file + model + date + reviewer) and seed stochastic steps.""")],
}

T2[7] = {
"python": [
("md", AI_BADGE + """## The forecasting challenge (90 minutes)

Predict next quarters' **unemployment rate** from `national_indicators.csv` (synthetic). Build a baseline, compare algorithms on a hold-out, produce a
90% interval, and write the limitations. The last 8 quarters (2024-2025) are held out and never used for fitting."""),
("code", """import numpy as np, pandas as pd, matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.tsa.arima.model import ARIMA

nat = pd.read_csv("../../data/processed/national_indicators.csv", parse_dates=["date"]).set_index("date")
y = nat["unemployment_rate_pct"]; H = 8
train, test = y.iloc[:-H], y.iloc[-H:]

preds = {"Naive (last value)": np.repeat(train.iloc[-1], H),
         "Seasonal naive": train.iloc[-4:].values[np.arange(H) % 4]}
t = np.arange(len(train)); tf = np.arange(len(train), len(train) + H)
ols = sm.OLS(train.values, sm.add_constant(t)).fit()
preds["Linear trend"] = ols.get_prediction(sm.add_constant(tf)).predicted_mean
arima = ARIMA(train.values, order=(1, 1, 0), trend="t").fit()
fc = arima.get_forecast(H)
preds["ARIMA(1,1,0)+drift"] = fc.predicted_mean
rmse = pd.Series({k: np.sqrt(np.mean((v - test.values) ** 2)) for k, v in preds.items()}).sort_values()
print(rmse.round(3))"""),
("code", """ci = fc.conf_int(alpha=0.10)
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(train.index[-24:], train.iloc[-24:], color="black", label="history")
ax.plot(test.index, fc.predicted_mean, "--", color="#1D6E73", label="ARIMA forecast")
ax.fill_between(test.index, ci[:, 0], ci[:, 1], color="#1D6E73", alpha=0.18, label="90% interval")
ax.plot(test.index, test, color="#AF4A2E", label="actual (held out)")
ax.legend(frameon=False); ax.set_title("Unemployment forecast with 90% interval (synthetic)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
plt.show()
cover = np.mean((test.values >= ci[:, 0]) & (test.values <= ci[:, 1]))
print(f"hold-out coverage of the 90% interval: {cover:.0%}  (only {H} points: do not over-read this)")"""),
("md", """**Brief on limitations** (deliverable): state the training window, that the series is synthetic, that 8 hold-out points cannot validate an interval,
that a structural break (the 2020 shock in the data) would defeat all of these models, and what you would monitor after deployment."""),
],
"r": [
("md", AI_BADGE + """## The forecasting challenge (90 minutes)

Same task in R: baselines, an ARIMA model, an 8-quarter hold-out and a 90% interval, on the synthetic `national_indicators.csv`."""),
("code", """library(tidyverse); library(forecast)
nat <- read_csv("../../data/processed/national_indicators.csv", show_col_types = FALSE)
y <- ts(nat$unemployment_rate_pct, start = c(2012, 1), frequency = 4)
H <- 8
train <- head(y, length(y) - H); test <- tail(y, H)
fits <- list(naive = naive(train, h = H), snaive = snaive(train, h = H), arima = Arima(train, order = c(1, 1, 0), include.drift = TRUE) |> forecast(h = H, level = 90))
sapply(fits, function(f) sqrt(mean((f$mean - test)^2)))
autoplot(fits$arima) + autolayer(test, series = "actual") + labs(title = "Unemployment forecast, 90% interval (synthetic)")"""),
],
}

T2[8] = {
"python": [
("md", AI_BADGE + """## Model comparison, explanation and the 60-minute policy brief

**Predict GDP growth** from exports growth, school enrolment, last quarter's growth, seasonality and a 2020-shock indicator, on the synthetic
`national_indicators.csv`. Train on 2012-2021, test on 2022-2025. Then explain the model (permutation importance) and turn the numbers into a brief."""),
("code", """import numpy as np, pandas as pd
import statsmodels.api as sm
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error

d = pd.read_csv("../../data/processed/national_indicators.csv")
d["lag_gdp"] = d["gdp_growth_pct"].shift(1)
d["q_sin"] = np.sin(2 * np.pi * d["quarter"] / 4)
d["covid"] = ((d["year"] == 2020) & d["quarter"].isin([2, 3])).astype(int)
feats = ["exports_growth_pct", "school_enrolment_pct", "lag_gdp", "q_sin", "covid"]
d = d.dropna()
tr, te = d[d.year <= 2021], d[d.year >= 2022]
models = {"Mean baseline": None, "Linear regression": LinearRegression(),
          "Random forest": RandomForestRegressor(300, random_state=0, min_samples_leaf=2),
          "Gradient boosting": GradientBoostingRegressor(random_state=0, max_depth=2, n_estimators=150)}
rows, fitted = [], {}
for k, m in models.items():
    p = np.repeat(tr["gdp_growth_pct"].mean(), len(te)) if m is None else m.fit(tr[feats], tr["gdp_growth_pct"]).predict(te[feats])
    fitted[k] = m
    rows.append((k, np.sqrt(mean_squared_error(te["gdp_growth_pct"], p))))
res = pd.DataFrame(rows, columns=["model", "RMSE"]).sort_values("RMSE"); res"""),
("code", """pi = permutation_importance(fitted["Random forest"], te[feats], te["gdp_growth_pct"], n_repeats=30, random_state=0)
pd.Series(pi.importances_mean, index=feats).sort_values(ascending=False).round(3)"""),
("md", """**Read the table honestly.** On a small, noisy series the fancy models barely beat the mean baseline: that is a finding, not a failure, and it belongs in the brief.
Exports growth is the only input that clearly matters here (the data was generated that way)."""),
("code", """# The "complex regression output" for the policy brief: GDP growth ~ exports + enrolment + 2020 shock (full sample)
X = sm.add_constant(d[["exports_growth_pct", "school_enrolment_pct", "covid"]])
ols = sm.OLS(d["gdp_growth_pct"], X).fit()
print(ols.summary().tables[1]); print("R-squared:", round(ols.rsquared, 3), " n =", int(ols.nobs))
pd.read_csv("../../data/processed/gdp_regression_results.csv")"""),
("md", """### Exercise: the 60-minute policy brief

Using the regression table above (and an assistant that sees *only these summary numbers*):

1. Draft a **two-page policy brief** for a minister: key findings, implications, three recommendations, one limitation.
2. Generate **three versions** of the core finding: technical researchers, senior policymakers, general public.
3. Write **talking points** for a press briefing (what *not* to claim: the model does not show enrolment drives growth).
4. Prepare one **visual aid**.

*Executive summary template:* "Translate these technical findings into a 300-word executive summary for the Minister of [Ministry]: [paste results]. Avoid jargon; focus on practical implications and budget impacts; structure as key findings, implications, recommendations; use action-oriented language; include three data-supported recommendations."

*Check every number the assistant returns against the table.* Attach an AI-use note to the brief (which tool, which prompt version, who reviewed it)."""),
],
"r": [
("md", AI_BADGE + """## Model comparison and the 60-minute policy brief

Predict GDP growth on the synthetic `national_indicators.csv`; train 2012-2021, test 2022-2025."""),
("code", """library(tidyverse)
d <- read_csv("../../data/processed/national_indicators.csv", show_col_types = FALSE) |>
  mutate(lag_gdp = lag(gdp_growth_pct), q_sin = sin(2 * pi * quarter / 4),
         covid = as.integer(year == 2020 & quarter %in% c(2, 3))) |> drop_na()
tr <- filter(d, year <= 2021); te <- filter(d, year >= 2022)
f <- gdp_growth_pct ~ exports_growth_pct + school_enrolment_pct + lag_gdp + q_sin + covid
lm_fit <- lm(f, tr)
rmse <- function(p) sqrt(mean((te$gdp_growth_pct - p)^2))
tibble(model = c("Mean baseline", "Linear regression"), RMSE = c(rmse(mean(tr$gdp_growth_pct)), rmse(predict(lm_fit, te))))
summary(lm(gdp_growth_pct ~ exports_growth_pct + school_enrolment_pct + covid, d))"""),
("md", """Exercise: turn the regression table into a two-page brief, three audience versions and press talking points, with an assistant that sees only the summary numbers (see the Python notebook for the full brief exercise)."""),
],
}

T2[10] = {
"python": [
("md", AI_BADGE + """**Bias detection with sample sizes in view.** The fairness audit below repeats the Module 8 classifier's hold-out results by province.
Note the group sizes: with ~60 hold-out rows, each province has only a handful, so differences of 10-20 points are often noise. Say so in your audit.

*Bias Detection template:* "Analyze this predictive model for potential demographic bias. It predicts [outcome] from [features]. (1) Identify proxy variables correlated with protected attributes. (2) Suggest fairness metrics for this use case. (3) Provide code to compute them. (4) Recommend mitigation. Consider the policy implications.\""""),
("code", """import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
X, y = df[["feature_1", "feature_2"]], df["outcome"]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
pred = LogisticRegression().fit(Xtr, ytr).predict(Xte)
a = pd.DataFrame({"province": df.loc[Xte.index, "province"], "y": yte, "p": pred})
a["correct"] = a["y"] == a["p"]
aud = a.groupby("province").agg(n=("p", "size"), accuracy=("correct", "mean"), positive_rate=("p", "mean")).round(2)
aud["gap_vs_overall_positive_rate"] = (aud["positive_rate"] - a["p"].mean()).round(2)
aud"""),
("md", """**Proxy check:** the features here are synthetic and unrelated to province by construction, so any gap is sampling noise. In real data, ask which feature could stand in for a protected attribute (location, language, income) and test for it."""),
],
"r": [
("md", AI_BADGE + """Fairness audit with group sizes in view (about 60 hold-out rows: differences of 10-20 points are often noise)."""),
("code", """library(tidyverse)
set.seed(42)
idx <- sample(nrow(df), round(0.25 * nrow(df)))
fit <- glm(outcome ~ feature_1 + feature_2, data = df[-idx, ], family = binomial)
te <- df[idx, ] |> mutate(p = as.integer(predict(fit, df[idx, ], type = "response") > 0.5))
te |> group_by(province) |> summarise(n = n(), accuracy = mean(p == outcome), positive_rate = mean(p))"""),
],
}
