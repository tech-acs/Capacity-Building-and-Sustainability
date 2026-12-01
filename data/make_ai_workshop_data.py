"""
Synthetic exercise data for the AI-augmented statistical-productivity
material (adapted from the UN ECA "AI-Augmented Statistical Productivity"
training programme).

EVERYTHING HERE IS FABRICATED. These files are stand-ins so every exercise
runs offline with no data-sharing agreement. They are NOT official statistics
and must never be quoted as such. The README explains how to swap in real
series (e.g. the World Bank Indicators API via data/fetch_world_bank.py).

Outputs (all deterministic; own RNG, so the existing Rwanda-shaped dataset
in data/_rwanda_synth.py and the Track 1 -> Track 2 hand-off are untouched):

  data/raw/messy_nso_workbook.xlsx            Track 1 "messy dataset challenge"
  data/processed/messy_workbook_ground_truth.csv   the correct tidy answer
  data/processed/messy_workbook_planted_issues.csv issue log (what was broken)
  data/processed/national_indicators.csv      Track 2 EDA / forecasting / modelling
  data/processed/regional_indicators.csv      Track 2 outlier hunt (planted anomalies)

Run:  python3 data/make_ai_workshop_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
SEED = 2026

DISTRICTS = [  # province, district, fake pcode (same SIM- codes as the main dataset)
    ("Kigali City", "Gasabo", "SIM-GAS"), ("Kigali City", "Kicukiro", "SIM-KIC"),
    ("Kigali City", "Nyarugenge", "SIM-NYA"), ("Northern", "Musanze", "SIM-MUS"),
    ("Northern", "Gicumbi", "SIM-GIC"), ("Southern", "Huye", "SIM-HUY"),
    ("Southern", "Nyanza", "SIM-NYZ"), ("Eastern", "Rwamagana", "SIM-RWA"),
    ("Eastern", "Nyagatare", "SIM-NYG"), ("Western", "Rubavu", "SIM-RUB"),
]


# --------------------------------------------------------------------------
# 1. National quarterly indicators (2012Q1 - 2025Q4, 56 rows)
# --------------------------------------------------------------------------
def national_indicators(rng):
    q = pd.period_range("2012Q1", "2025Q4", freq="Q")
    n = len(q)
    t = np.arange(n)
    enrol = 78 + 0.28 * t + rng.normal(0, 0.6, n)                    # slow structural rise
    exports = rng.normal(6, 7, n)
    shock = np.zeros(n)
    shock[list(q).index(pd.Period("2020Q2"))] = -9.0               # one pandemic-style shock
    shock[list(q).index(pd.Period("2020Q3"))] = -3.5
    gdp = (5.2 + 0.05 * (enrol - enrol.mean()) + 0.12 * exports
           + 0.6 * np.sin(2 * np.pi * (q.quarter.values - 1) / 4)
           + shock + rng.normal(0, 0.9, n))
    unemp = (17 - 0.07 * t - 0.12 * (gdp - gdp.mean()) + rng.normal(0, 0.5, n))
    infl = np.clip(4.5 + 0.35 * (gdp - gdp.mean()) + rng.normal(0, 1.2, n), 0.2, None)
    df = pd.DataFrame({
        "date": [p.start_time.strftime("%Y-%m-%d") for p in q],
        "year": q.year.values, "quarter": q.quarter.values,
        "gdp_growth_pct": gdp.round(2),
        "unemployment_rate_pct": unemp.round(2),
        "inflation_pct": infl.round(2),
        "exports_growth_pct": exports.round(2),
        "school_enrolment_pct": enrol.round(2),
    })
    return df


# --------------------------------------------------------------------------
# 2. Regional annual indicators with planted outliers (10 districts x 2015-2024)
# --------------------------------------------------------------------------
def regional_indicators(rng):
    rows = []
    years = range(2015, 2025)
    for prov, dist, pc in DISTRICTS:
        base = rng.uniform(9, 20)
        slope = rng.uniform(-0.35, -0.05)
        for y in years:
            u = base + slope * (y - 2015) + rng.normal(0, 0.7)
            rows.append({"year": y, "province": prov, "district": dist,
                         "district_pcode": pc, "unemployment_rate_pct": round(u, 2),
                         "school_enrolment_pct": round(np.clip(70 + 0.9 * (y - 2015) + rng.normal(0, 3), 40, 100), 2),
                         "planted_anomaly": 0})
    df = pd.DataFrame(rows)
    # plant three anomalies the exercise must find (documented, so it is gradeable)
    plants = [("Huye", 2019, 38.4), ("Rubavu", 2022, 2.1), ("Gasabo", 2017, 31.7)]
    for dist, y, v in plants:
        m = (df.district == dist) & (df.year == y)
        df.loc[m, ["unemployment_rate_pct", "planted_anomaly"]] = [v, 1]
    return df


# --------------------------------------------------------------------------
# 3. The messy multi-sheet workbook + ground truth
# --------------------------------------------------------------------------
QNAMES = {1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4"}


def messy_workbook(rng, nat, reg):
    truth, issues = [], []

    def log(sheet, kind, n):
        issues.append({"sheet": sheet, "issue_type": kind, "count": int(n)})

    # ---------- Sheet 1: GDP (quarterly 2021-2024) ----------
    gdp = nat[(nat.year >= 2021) & (nat.year <= 2024)].reset_index(drop=True)
    gdp_rows, fmt_cycle = [], 0
    for _, r in gdp.iterrows():
        y, qn = int(r.year), int(r.quarter)
        label = [f"{y} Q{qn}", f"Q{qn}-{y}", f"{y}-Q{qn}", f"Q{qn} {str(y)[2:]}"][fmt_cycle % 4]
        fmt_cycle += 1
        v = float(r.gdp_growth_pct)
        gdp_rows.append([label, v])
        truth.append(("GDP", f"{y}-Q{qn}", "Rwanda (synthetic)", "gdp_growth_pct", v))
    log("GDP", "inconsistent period labels", len(gdp_rows))
    miss = rng.choice(len(gdp_rows), 2, replace=False)
    for i in miss:
        gdp_rows[i][1] = rng.choice(["n/a", "-", ""])
        truth[i] = (*truth[i][:4], np.nan)
    log("GDP", "missing value coded as text", 2)
    gdp_df = pd.DataFrame(gdp_rows, columns=["Period", "GDP growth (% y/y)"])
    blank = pd.DataFrame([["", ""]], columns=gdp_df.columns)           # stray blank row mid-table
    gdp_df = pd.concat([gdp_df.iloc[:6], blank, gdp_df.iloc[6:]], ignore_index=True)
    log("GDP", "stray blank row", 1)

    # ---------- Sheet 2: Labour (district unemployment, 2020-2024) ----------
    lab = reg[(reg.year >= 2020) & (reg.year <= 2024) & (reg.planted_anomaly == 0)].copy()
    lab = lab[lab.district.isin(["Gasabo", "Huye", "Musanze", "Nyagatare", "Rubavu"])]
    lab_rows, case_n, pct_n, space_n = [], 0, 0, 0
    for i, (_, r) in enumerate(lab.iterrows()):
        name = r.district
        if i % 5 == 1:
            name = name.upper(); case_n += 1
        elif i % 5 == 3:
            name = " " + name.lower() + "  "; space_n += 1
        val = r.unemployment_rate_pct
        sval = f"{val:.1f}%" if i % 4 == 0 else val
        pct_n += i % 4 == 0
        lab_rows.append([name, int(r.year), sval])
        truth.append(("Labour", str(int(r.year)), r.district, "unemployment_rate_pct", round(val, 1) if i % 4 == 0 else val))
    lab_df = pd.DataFrame(lab_rows, columns=["District", "Year", "Unemployment rate"])
    dup = lab_df.sample(3, random_state=1)
    lab_df = pd.concat([lab_df, dup], ignore_index=True)
    log("Labour", "exact duplicate rows", 3)
    log("Labour", "district name case/whitespace variants",
        int((lab_df["District"] != lab_df["District"].str.strip().str.title()).sum()))
    log("Labour", "numbers stored as '12.3%' text", int(lab_df["Unemployment rate"].astype(str).str.endswith("%").sum()))

    # ---------- Sheet 3: Prices (monthly CPI 2023) ----------
    months = pd.date_range("2023-01-01", periods=12, freq="MS")
    cpi = 100 + np.cumsum(rng.normal(0.45, 0.25, 12))
    pr_rows = []
    for i, (d, v) in enumerate(zip(months, cpi)):
        lab_ = [d.to_pydatetime(), d.strftime("%m/%Y"), d.strftime("%b-%y"), d.strftime("%Y-%m")][i % 4]
        sv = f"{v:,.2f}"
        pr_rows.append([lab_, sv if i % 3 == 0 else round(v, 2)])
        truth.append(("Prices", d.strftime("%Y-%m"), "Rwanda (synthetic)", "cpi_index", round(v, 2)))
    log("Prices", "four different date formats", 12)
    log("Prices", "numbers stored as text", 4)
    pr_df = pd.DataFrame(pr_rows, columns=["Month", "CPI (2022=100)"])

    out = RAW / "messy_nso_workbook.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        for name, df, title in [
            ("GDP", gdp_df, "Table 1. GDP growth, quarterly (SYNTHETIC - training data)"),
            ("Labour", lab_df, "Table 2. District unemployment (SYNTHETIC - training data)"),
            ("Prices", pr_df, "Table 3. Consumer price index (SYNTHETIC - training data)"),
        ]:
            df.to_excel(xw, sheet_name=name, index=False, startrow=3)    # title + note rows above header
            ws = xw.sheets[name]
            ws["A1"] = title
            ws["A2"] = "Source: SIMULATED. Figures fabricated for a training exercise."
        log("all sheets", "title/notes rows above the header", 3)

    t = pd.DataFrame(truth, columns=["source_sheet", "period", "geography", "indicator", "value"])
    # ground truth: de-duplicated tidy answer; NaN where the source cell is genuinely missing
    t.to_csv(PROC / "messy_workbook_ground_truth.csv", index=False)
    pd.DataFrame(issues).to_csv(PROC / "messy_workbook_planted_issues.csv", index=False)
    return t, pd.DataFrame(issues)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    nat = national_indicators(rng)
    reg = regional_indicators(rng)
    nat.to_csv(PROC / "national_indicators.csv", index=False)
    reg.to_csv(PROC / "regional_indicators.csv", index=False)
    t, iss = messy_workbook(rng, nat, reg)
    print(f"national_indicators.csv  {len(nat)} rows")
    print(f"regional_indicators.csv  {len(reg)} rows, {int(reg.planted_anomaly.sum())} planted anomalies")
    print(f"messy_nso_workbook.xlsx  ground truth {len(t)} rows, {iss['count'].sum()} planted issues")


if __name__ == "__main__":
    main()
