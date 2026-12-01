#!/usr/bin/env python3
"""
Builds every figure used by docs/index.html as THEMED INLINE SVG (colours come
from the site's CSS variables, so charts follow light/dark mode) and injects
them into the page between the FIGS_BEGIN / FIGS_END markers.

 * Workflow diagrams (PDF Figs 1-6) are drawn from a tiny box/arrow DSL.
 * Data charts are computed here from the bundled SYNTHETIC datasets, so the
   numbers on the site are exactly what the notebooks reproduce.
 * Also writes data/processed/gdp_regression_results.csv (the "complex
   regression output" used by the 60-minute policy-brief exercise).

Run after data/make_ai_workshop_data.py:   python3 build_site_figures.py
"""
import html
import json
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
SITE = ROOT / "docs" / "index.html"

esc = html.escape
FIGS, META = {}, {}

# ---------------------------------------------------------------- svg helpers
def svg_open(w, h, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label, quote=True)}" '
            f'class="fig-chart">')


def T(x, y, s, cls="", anchor="start", extra=""):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x:.1f}" y="{y:.1f}"{c} text-anchor="{anchor}"{extra}>{esc(str(s))}</text>'


def nice_ticks(lo, hi, n=5):
    span = hi - lo
    raw = span / n
    mag = 10 ** np.floor(np.log10(raw))
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=raw)
    start = np.floor(lo / step) * step
    ticks = np.arange(start, hi + step * 0.999, step)
    return [round(float(t), 6) for t in ticks if lo - 1e-9 <= t <= hi + step * 0.5]


class Plot:
    """Cartesian frame: margins, scales, axes, gridlines."""
    def __init__(self, w=720, h=340, ml=52, mr=18, mt=56, mb=44, xlim=(0, 1), ylim=(0, 1)):
        self.w, self.h, self.ml, self.mr, self.mt, self.mb = w, h, ml, mr, mt, mb
        self.xlim, self.ylim = xlim, ylim
        self.parts = []

    def X(self, v):
        return self.ml + (v - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * (self.w - self.ml - self.mr)

    def Y(self, v):
        return self.h - self.mb - (v - self.ylim[0]) / (self.ylim[1] - self.ylim[0]) * (self.h - self.mt - self.mb)

    def frame(self, title, ylabel="", yfmt="{:g}", yticks=None, grid=True):
        p = self.parts
        p.append(T(self.ml, 22, title, "t"))
        for t in (yticks or nice_ticks(*self.ylim)):
            y = self.Y(t)
            if grid:
                p.append(f'<line class="grid" x1="{self.ml}" x2="{self.w-self.mr}" y1="{y:.1f}" y2="{y:.1f}"/>')
            p.append(T(self.ml - 7, y + 4, yfmt.format(t), "tick", "end"))
        p.append(f'<line class="ax" x1="{self.ml}" x2="{self.w-self.mr}" y1="{self.h-self.mb}" y2="{self.h-self.mb}"/>')
        if ylabel:
            p.append(T(self.ml, 36, ylabel, "tick"))
        return self

    def xticks(self, ticks, fmt="{:g}"):
        for t in ticks:
            x = self.X(t)
            self.parts.append(T(x, self.h - self.mb + 17, fmt.format(t), "tick", "middle"))
        return self

    def line(self, xs, ys, cls="s-a", dash=None, width=2.2):
        pts = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in zip(xs, ys))
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<polyline class="ln {cls}" points="{pts}" stroke-width="{width}"{d}/>')
        return self

    def band(self, xs, lo, hi, cls="s-a"):
        up = [f"{self.X(x):.1f},{self.Y(h):.1f}" for x, h in zip(xs, hi)]
        dn = [f"{self.X(x):.1f},{self.Y(l):.1f}" for x, l in zip(reversed(list(xs)), reversed(list(lo)))]
        self.parts.append(f'<polygon class="band {cls}" points="{" ".join(up + dn)}"/>')
        return self

    def add(self, s):
        self.parts.append(s)
        return self

    def svg(self, label):
        return svg_open(self.w, self.h, label) + "".join(self.parts) + "</svg>"


def legend(items, x, y):
    out, cx = [], x
    for name, cls, kind in items:
        if kind == "line":
            out.append(f'<line class="ln {cls}" x1="{cx}" x2="{cx+18}" y1="{y-4}" y2="{y-4}" stroke-width="2.4"/>')
        elif kind == "dash":
            out.append(f'<line class="ln {cls}" x1="{cx}" x2="{cx+18}" y1="{y-4}" y2="{y-4}" stroke-width="2.4" stroke-dasharray="5 3"/>')
        elif kind == "dot":
            out.append(f'<circle class="{cls}" cx="{cx+8}" cy="{y-4}" r="4.5"/>')
        else:
            out.append(f'<rect class="{cls}" x="{cx}" y="{y-10}" width="12" height="12" rx="2"/>')
        out.append(T(cx + 22, y, name, "tick"))
        cx += 30 + len(name) * 6.3
    return "".join(out)


# ------------------------------------------------------------- diagram DSL
def box(x, y, w, h, eyebrow, lines, cls="u-a", sz=12):
    cx = x + w / 2
    n = len(lines)
    top = y + (h - (14 * n + (13 if eyebrow else 0))) / 2 + (11 if eyebrow else 0)
    s = [f'<g class="dbox {cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>']
    yy = top
    if eyebrow:
        s.append(T(cx, yy, eyebrow, "eyebrow", "middle"))
        yy += 15
    for ln in lines:
        s.append(T(cx, yy + 3, ln, "label", "middle", f' style="font-size:{sz}px"'))
        yy += 14.5
    s.append("</g>")
    return "".join(s)


def arrow(x1, y1, x2, y2, dash=False):
    d = ' stroke-dasharray="4 3"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#fxarrow)"{d}/>'


DEFS = ('<defs><marker id="fxarrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="currentColor" style="color:var(--ink-faint)"/></marker></defs>')


_DIAG_N = [0]


def diagram(w, h, label, body):
    _DIAG_N[0] += 1
    mid = f"fxarrow{_DIAG_N[0]}"      # unique per SVG: duplicate ids break markers inside hidden panels
    return (svg_open(w, h, label).replace('class="fig-chart"', 'class="fig-diagram"') + DEFS +
            '<g class="dflow">' + "".join(a for a in body if a.startswith("<line")) + "</g>" +
            "".join(a for a in body if not a.startswith("<line")) + "</svg>").replace("fxarrow", mid)


# ============================================================ FIG 1 workflows
def fig1():
    b = []
    b.append(T(20, 24, "TRADITIONAL WORKFLOW", "eyebrow2"))
    b.append(T(20, 160, "AI-AUGMENTED WORKFLOW", "eyebrow2"))
    row1 = [("Raw datasets", ["Excel, CSV,", "database"], "src"),
            ("Manual cleaning", ["2 to 5 days"], "u-d"),
            ("Analysis", ["1 to 2 days"], "u-d"),
            ("Report", ["1 day"], "u-d")]
    row2 = [("Raw datasets", ["Excel, CSV,", "database"], "src"),
            ("AI auto-cleaning", ["hours"], "u-a"),
            ("AI-assisted analysis", ["hours"], "u-a"),
            ("Automated reports", ["hours"], "u-a")]
    for r, rows in ((36, row1), (172, row2)):
        for i, (e, ls, c) in enumerate(rows):
            x = 20 + i * 190
            b.append(box(x, r, 150, 70, e, ls, c))
            if i < 3:
                b.append(arrow(x + 150, r + 35, x + 188, r + 35))
    b.append(T(20, 130, "Total: 4 to 8 days (as stated in the source program)  ·  statistician spends ~80% of time on manual work", "note"))
    b.append(T(20, 266, "Total: 4 to 8 hours (as stated)  ·  statistician spends ~80% of time on strategic work", "note"))
    return diagram(800, 286, "Two rows of boxes. Traditional: raw datasets, manual cleaning of two to five days, analysis of one to two days, report of one day. AI-augmented: raw datasets, AI auto-cleaning in hours, AI-assisted analysis, automated reports.", b)


# ============================================================ FIG 2 ETL
def fig2():
    b = []
    ins = [("Excel files", "src"), ("CSV files", "src"), ("Database sources", "src"), ("Web APIs", "src")]
    for i, (t, c) in enumerate(ins):
        y = 20 + i * 62
        b.append(box(10, y, 150, 48, "", [t], c))
        b.append(arrow(160, y + 24, 262, 100 + (i - 1.5) * 18))
    b.append(box(264, 30, 250, 160, "AI data-engineering engine",
                 ["1 · Schema detection", "2 · Quality checks", "3 · Transformation logic"], "u-a", 12))
    b.append(box(264, 212, 250, 44, "Statistician", ["writes natural-language prompts"], "u-b", 11))
    b.append(arrow(389, 212, 389, 192))
    outs = [("Cleaned data", "u-a"), ("Standardized format", "u-a"), ("Documented pipeline", "u-a"), ("Quality report", "u-a")]
    for i, (t, c) in enumerate(outs):
        y = 20 + i * 62
        b.append(box(640, y, 170, 48, "", [t], c))
        b.append(arrow(514, 100 + (i - 1.5) * 18, 640, y + 24))
    b.append(T(10, 284, "Before: days of manual work   →   After: hours with AI assistance", "note"))
    return diagram(820, 296, "Inputs (Excel files, CSV files, database sources, web APIs) feed an AI data-engineering engine doing schema detection, quality checks and transformation logic, steered by the statistician's natural-language prompts, and producing cleaned data, a standardized format, a documented pipeline and a quality report.", b)


# ============================================================ FIG 3 EDA
def fig3():
    b = []
    b.append(box(10, 20, 190, 70, "Statistician asks", ["“Show correlations between", "education and GDP growth”"], "u-b", 11))
    b.append(box(10, 150, 190, 48, "Input", ["Clean data sources"], "src"))
    b.append(arrow(200, 55, 282, 100))
    b.append(arrow(200, 174, 282, 130))
    b.append(box(284, 40, 240, 170, "AI analysis engine",
                 ["Pattern detection", "Statistical testing", "Correlation analysis"], "u-a"))
    outs = ["Automated insights", "Interactive visualizations", "Dynamic dashboards", "Executive summary"]
    for i, t in enumerate(outs):
        y = 12 + i * 60
        b.append(box(610, y, 200, 46, "", [t], "u-a"))
        b.append(arrow(524, 125, 610, y + 23))
    return diagram(820, 262, "A statistician's plain-language questions and clean data sources feed an AI analysis engine (pattern detection, statistical testing, correlation analysis) that returns automated insights, interactive visualizations, dynamic dashboards and an executive summary.", b)


# ============================================================ FIG 4 modelling
def fig4():
    b = []
    st = [("Problem framing", "AI suggests framing"), ("Feature engineering", "auto-generates features"),
          ("Model selection", "compares 10+ algorithms"), ("Model training", "auto hyper-parameter tuning"),
          ("Validation & testing", "cross-validation"), ("Interpretation & XAI", "generates explanations"),
          ("Deployment & monitoring", "drift checks")]
    cols = ["u-a", "u-a", "u-b", "u-b", "u-c", "u-c", "u-d"]
    for i, ((t, s), c) in enumerate(zip(st, cols)):
        x = 8 + i * 118
        b.append(box(x, 40, 106, 92, f"Step {i+1}", [t.split(" ")[0], " ".join(t.split(" ")[1:])] if " " in t else [t], c, 11))
        b.append(T(x + 53, 150, s, "note", "middle", ' style="font-size:9.5px"'))
        if i < 6:
            b.append(arrow(x + 106, 86, x + 118, 86))
    b.append(box(8, 184, 400, 44, "Statistician guidance", ["frames the question · sets success metrics · reviews every output"], "u-b", 11))
    b.append(box(430, 184, 388, 44, "Loop", ["new data → prediction → monitor → retrain"], "src", 11))
    b.append(T(8, 22, "Traditional: weeks to months      AI-assisted: hours to days", "note"))
    return diagram(826, 244, "Seven-step predictive modelling workflow: problem framing, feature engineering, model selection, training, validation and testing, interpretation and explainable AI, deployment and monitoring, with the statistician guiding every step.", b)


# ============================================================ FIG 5 communication
def fig5():
    b = []
    b.append(box(10, 60, 170, 90, "Input", ["Analysis results", "tables · charts", "statistical outputs"], "src"))
    b.append(arrow(180, 105, 262, 105))
    b.append(box(264, 30, 230, 150, "AI narrative engine",
                 ["Audience analysis", "Language adaptation", "Structure the story"], "u-a"))
    b.append(box(264, 200, 230, 44, "Statistician", ["sets tone & focus"], "u-b", 11))
    b.append(arrow(379, 200, 379, 182))
    outs = [("Policy brief", "ministers · 1 to 2 pages"), ("Technical report", "researchers"),
            ("Public summary", "citizens · plain language"), ("Media release", "journalists")]
    for i, (t, s) in enumerate(outs):
        y = 8 + i * 62
        b.append(box(600, y, 210, 50, t, [s], "u-a" if i != 1 else "u-e", 11))
        b.append(arrow(494, 105, 600, y + 25))
    return diagram(820, 262, "Analysis results enter an AI narrative engine (audience analysis, language adaptation, story structure) guided by the statistician, which produces a policy brief for ministers, a technical report for researchers, a public summary for citizens and a media release for journalists.", b)


# ============================================================ FIG 6 complete flow
def fig6():
    b = []
    b.append(f'<rect class="layer" x="8" y="8" width="884" height="34" rx="8"/>')
    b.append(T(450, 30, "AI augmentation layer · natural-language interface · automation · 80 to 90% time reduction (as stated in the source)", "layer-t", "middle"))
    mods = [("Module 1", "AI-augmented ETL", "Track 1 · M1, M2, M4, M6, M8, M9", "u-a", "Statistician prompts & reviews"),
            ("Module 2", "AI-augmented EDA", "Track 2 · M1 to M3, M6", "u-b", "Statistician questions & validates"),
            ("Module 3", "AI-assisted modelling", "Track 2 · M7, M8, M10", "u-d", "Statistician guides & interprets"),
            ("Module 4", "AI narrative synthesis", "Track 2 · M8, capstone", "u-e", "Statistician refines & approves")]
    b.append(box(8, 90, 90, 64, "Input", ["Multiple", "data sources"], "src", 11))
    xs = [128, 328, 528, 728]
    for i, (m, t, trk, c, role) in enumerate(mods):
        x = xs[i]
        b.append(box(x, 70, 164, 104, m, [t], c, 12))
        b.append(T(x + 82, 150, trk, "note", "middle", ' style="font-size:9.5px"'))
        b.append(box(x, 200, 164, 40, "", [role], "src", 10))
        b.append(arrow(x + 82, 200, x + 82, 176, True))
    b.append(arrow(98, 122, 126, 122))
    for i, lab in enumerate(["clean, standardized data", "insights & patterns", "predictions & forecasts"]):
        b.append(arrow(xs[i] + 164, 122, xs[i + 1] - 2, 122))
        b.append(T((xs[i] + 164 + xs[i + 1]) / 2, 108, "", "note", "middle"))
    b.append(T(8, 270, "Quality improvement throughout: consistency · accuracy · accessibility.   Traditional: manual, slow, error-prone.   AI-augmented: automated, fast, high-quality.", "note"))
    b.append(T(892, 66, "→ policy-ready communications", "note", "end"))
    return diagram(900, 286, "Four modules in sequence from multiple data sources through AI-augmented ETL, EDA, modelling and narrative synthesis to policy-ready communications, each with a statistician role beneath it and an AI augmentation layer above, annotated with the course modules that cover each stage.", b)


# ================================================================ data charts
nat = pd.read_csv(PROC / "national_indicators.csv", parse_dates=["date"])
reg = pd.read_csv(PROC / "regional_indicators.csv")
t2 = pd.read_csv(PROC / "track2_dataset.csv", parse_dates=["date"])
issues = pd.read_csv(PROC / "messy_workbook_planted_issues.csv")


def fig_time_savings():
    cats = ["Data prep", "EDA", "Modelling", "Reporting", "Total"]
    trad = [5, 3, 8, 2, 18]
    ai = [0.5, 0.5, 2, 0.5, 3.5]
    assert sum(trad[:4]) == trad[4] and abs(sum(ai[:4]) - ai[4]) < 1e-9
    p = Plot(720, 340, ylim=(0, 20)).frame("Illustrative time per statistical project (days)", "days", yticks=[0, 5, 10, 15, 20])
    bw, gap = 34, 14
    gw = 2 * bw + 6
    step = (p.w - p.ml - p.mr) / len(cats)
    for i, c in enumerate(cats):
        x0 = p.ml + i * step + (step - gw) / 2
        for j, (v, cls) in enumerate(((trad[i], "f-mut"), (ai[i], "f-a"))):
            x = x0 + j * (bw + 6)
            p.add(f'<rect class="{cls}" x="{x:.1f}" y="{p.Y(v):.1f}" width="{bw}" height="{p.Y(0)-p.Y(v):.1f}" rx="3"/>')
            p.add(T(x + bw / 2, p.Y(v) - 5, f"{v:g}", "val", "middle"))
        p.add(T(x0 + gw / 2, p.h - p.mb + 17, c, "tick", "middle"))
    p.add(legend([("Traditional", "f-mut", "box"), ("AI-augmented", "f-a", "box")], 112, 42))
    META["time_savings"] = {"trad_total": 18, "ai_total": 3.5, "ratio": round(18 / 3.5, 1)}
    return p.svg("Grouped bar chart of illustrative days per project. Traditional: data prep 5, EDA 3, modelling 8, reporting 2, total 18. AI-augmented: 0.5, 0.5, 2, 0.5, total 3.5.")


def fig_quality_issues():
    d = issues.sort_values("count")
    h = 100 + 30 * len(d)
    p = Plot(720, h, ml=250, mt=70, mb=26, xlim=(0, 18))
    p.add(T(p.ml - 230, 22, "Planted problems in the messy workbook (what a good cleaning script must find)", "t"))
    for t in (0, 4, 8, 12, 16):
        p.add(f'<line class="grid" x1="{p.X(t):.1f}" x2="{p.X(t):.1f}" y1="{p.mt}" y2="{h-p.mb}"/>')
        p.add(T(p.X(t), h - 8, t, "tick", "middle"))
    sheet_cls = {"GDP": "f-a", "Labour": "f-b", "Prices": "f-c", "all sheets": "f-mut"}
    for i, r in enumerate(d.itertuples()):
        y = p.mt + 6 + i * 30
        p.add(T(p.ml - 8, y + 14, r.issue_type, "tick", "end"))
        p.add(f'<rect class="{sheet_cls[r.sheet]}" x="{p.ml}" y="{y}" width="{p.X(r.count)-p.ml:.1f}" height="20" rx="3"/>')
        p.add(T(p.X(r.count) + 6, y + 14, r.count, "val"))
    p.add(legend([("GDP sheet", "f-a", "box"), ("Labour sheet", "f-b", "box"), ("Prices sheet", "f-c", "box"), ("all sheets", "f-mut", "box")], 20, 46))
    META["quality_issues_total"] = int(issues["count"].sum())
    return p.svg("Horizontal bar chart of planted data problems by type and sheet, such as inconsistent period labels (16), district-name variants (10) and four different date formats (12).")


def robust_flags():
    out = []
    for dname, g in reg.groupby("district"):
        med = g.unemployment_rate_pct.median()
        mad = (g.unemployment_rate_pct - med).abs().median() or 1e-9
        z = 0.6745 * (g.unemployment_rate_pct - med) / mad
        out.append(g.assign(z=z))
    r = pd.concat(out)
    r["robust_flag"] = r.z.abs() > 3.5
    q1, q3 = reg.unemployment_rate_pct.quantile([.25, .75])
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    r["iqr_flag"] = (r.unemployment_rate_pct < lo) | (r.unemployment_rate_pct > hi)
    return r, (lo, hi)


def fig_outliers():
    r, (lo, hi) = robust_flags()
    p = Plot(720, 360, ylim=(0, 42), xlim=(2014.5, 2024.5)).frame(
        "District unemployment rate (%), 2015 to 2024: global IQR fences vs per-district robust z", "%", yticks=[0, 10, 20, 30, 40])
    p.xticks(range(2015, 2025))
    for v, nm in ((lo, "lower fence"), (hi, "upper fence")):
        if p.ylim[0] <= v <= p.ylim[1]:
            p.add(f'<line class="fence" x1="{p.ml}" x2="{p.w-p.mr}" y1="{p.Y(v):.1f}" y2="{p.Y(v):.1f}"/>')
            p.add(T(p.w - p.mr - 2, p.Y(v) - 4, f"IQR {nm} {v:.1f}", "tick", "end"))
        else:
            p.add(T(p.w - p.mr - 2, p.h - p.mb - 6, f"IQR {nm} = {v:.1f} (below zero, so it can never flag a low value)", "tick", "end"))
    for row in r.itertuples():
        flagged = row.robust_flag
        p.add(f'<circle class="{"pt-flag" if flagged else "pt"}" cx="{p.X(row.year):.1f}" cy="{p.Y(row.unemployment_rate_pct):.1f}" r="{5.5 if flagged else 3.2}"/>')
        if flagged:
            p.add(T(p.X(row.year) + 9, p.Y(row.unemployment_rate_pct) + 4, f"{row.district} {row.year}: {row.unemployment_rate_pct}", "val"))
    p.add(legend([("normal", "pt", "dot"), ("flagged by robust z (|z| > 3.5)", "pt-flag", "dot")], 112, 42))
    META["outliers"] = {"robust": sorted(map(tuple, r[r.robust_flag][["district", "year"]].values.tolist())),
                        "iqr": sorted(map(tuple, r[r.iqr_flag][["district", "year"]].values.tolist())),
                        "fences": [round(lo, 2), round(hi, 2)]}
    return p.svg("Scatter of district unemployment by year with three highlighted anomalies and horizontal IQR fences.")


def fig_trend():
    d = nat
    x = d.year + (d.quarter - 1) / 4
    p = Plot(720, 340, ylim=(-2, 20), xlim=(2012, 2026)).frame("National indicators, quarterly 2012 to 2025 (synthetic)", "%", yticks=[0, 5, 10, 15, 20])
    p.xticks([2012, 2014, 2016, 2018, 2020, 2022, 2024])
    p.add(f'<rect class="shade" x="{p.X(2020.0):.1f}" y="{p.mt}" width="{p.X(2021.0)-p.X(2020.0):.1f}" height="{p.h-p.mt-p.mb}"/>')
    p.add(T(p.X(2020.5), p.mt + 12, "2020 shock", "tick", "middle"))
    p.line(x, d.unemployment_rate_pct, "s-d").line(x, d.gdp_growth_pct, "s-a").line(x, d.inflation_pct, "s-c", dash="5 3")
    p.add(f'<line class="ax" x1="{p.ml}" x2="{p.w-p.mr}" y1="{p.Y(0):.1f}" y2="{p.Y(0):.1f}"/>')
    p.add(legend([("GDP growth", "s-a", "line"), ("Unemployment", "s-d", "line"), ("Inflation", "s-c", "dash")], 112, 42))
    return p.svg("Line chart of quarterly GDP growth, unemployment rate and inflation from 2012 to 2025 with the 2020 shock shaded.")


def fig_corr():
    cols = ["gdp_growth_pct", "unemployment_rate_pct", "inflation_pct", "exports_growth_pct", "school_enrolment_pct"]
    names = ["GDP growth", "Unemployment", "Inflation", "Exports growth", "Enrolment"]
    SHORT = ["GDP", "Unemp.", "Infl.", "Exports", "Enrol."]
    c = nat[cols].corr().values
    n = len(cols)
    cell, ox, oy = 62, 150, 56
    w, h = ox + n * cell + 150, oy + n * cell + 28
    s = [svg_open(w, h, "Correlation matrix heatmap of five national indicators."), T(16, 22, "Correlation matrix, national indicators (Pearson r)", "t")]
    for i in range(n):
        s.append(T(ox - 8, oy + i * cell + cell / 2 + 4, names[i], "tick", "end"))
        s.append(T(ox + i * cell + cell / 2, oy - 8, SHORT[i], "tick", "middle"))
        for j in range(n):
            v = c[i, j]
            a = min(abs(v), 1)
            cls = "hm-pos" if v >= 0 else "hm-neg"
            s.append(f'<rect class="{cls}" x="{ox+j*cell}" y="{oy+i*cell}" width="{cell-2}" height="{cell-2}" rx="3" style="fill-opacity:{0.12+0.8*a:.2f}"/>')
            s.append(T(ox + j * cell + cell / 2 - 1, oy + i * cell + cell / 2 + 4, f"{v:.2f}", "val", "middle"))
    lx = ox + n * cell + 22
    s.append(f'<rect class="hm-pos" x="{lx}" y="{oy}" width="14" height="14" rx="2"/>' + T(lx + 20, oy + 11, "positive", "tick"))
    s.append(f'<rect class="hm-neg" x="{lx}" y="{oy+22}" width="14" height="14" rx="2"/>' + T(lx + 20, oy + 33, "negative", "tick"))
    s.append("</svg>")
    META["corr_gdp"] = dict(zip(cols, [round(float(v), 2) for v in c[0]]))
    return "".join(s)


def forecast_models():
    from statsmodels.tsa.arima.model import ARIMA
    import statsmodels.api as sm
    y = nat.set_index("date").unemployment_rate_pct
    H = 8
    train, test = y.iloc[:-H], y.iloc[-H:]
    res = {}
    res["Naive (last value)"] = np.repeat(train.iloc[-1], H)
    res["Seasonal naive"] = train.iloc[-4:].values[np.arange(H) % 4]
    t = np.arange(len(train))
    ols = sm.OLS(train.values, sm.add_constant(t)).fit()
    tf = np.arange(len(train), len(train) + H)
    ols_pred = ols.get_prediction(sm.add_constant(tf)).summary_frame(alpha=0.10)
    res["Linear trend"] = ols_pred["mean"].values
    ar = ARIMA(train.values, order=(1, 1, 0), trend="t").fit()
    arf = ar.get_forecast(H)
    res["ARIMA(1,1,0)+drift"] = arf.predicted_mean
    ar_ci = arf.conf_int(alpha=0.10)
    rmse = {k: float(np.sqrt(np.mean((v - test.values) ** 2))) for k, v in res.items()}
    return train, test, res, rmse, {"Linear trend": (ols_pred["obs_ci_lower"].values, ols_pred["obs_ci_upper"].values),
                                    "ARIMA(1,1,0)+drift": (ar_ci[:, 0], ar_ci[:, 1])}


def fig_forecast():
    train, test, res, rmse, cis = forecast_models()
    best = min(("Linear trend", "ARIMA(1,1,0)+drift"), key=lambda k: rmse[k])
    lo, hi = cis[best]
    xs = lambda s: s.index.year + (s.index.quarter - 1) / 4
    tr_x, te_x = xs(train), xs(test)
    p = Plot(720, 340, ylim=(8, 20), xlim=(2018, 2026.2)).frame(f"Unemployment rate forecast: {best}, 90% interval, 8-quarter hold-out", "%", yticks=[8, 11, 14, 17, 20])
    p.xticks([2018, 2020, 2022, 2024, 2026])
    p.band(te_x, lo, hi, "s-a")
    m = tr_x >= 2018
    p.line(tr_x[m], train[m], "s-ink")
    p.line(te_x, res[best], "s-a", dash="6 3")
    p.line(te_x, test, "s-d")
    p.add(legend([("history", "s-ink", "line"), ("forecast", "s-a", "dash"), ("actual (held out)", "s-d", "line")], 112, 42))
    META["forecast"] = {"best": best, "rmse": {k: round(v, 3) for k, v in rmse.items()},
                        "coverage": float(np.mean((test.values >= lo) & (test.values <= hi)))}
    return p.svg("Line chart: unemployment history, dashed forecast with a shaded 90 percent interval, and the actual held-out values.")


def fig_model_cmp():
    from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    d = nat.copy()
    d["lag_gdp"] = d.gdp_growth_pct.shift(1)
    d["q_sin"] = np.sin(2 * np.pi * d.quarter / 4)
    d["covid"] = ((d.year == 2020) & (d.quarter.isin([2, 3]))).astype(int)
    feats = ["exports_growth_pct", "school_enrolment_pct", "lag_gdp", "q_sin", "covid"]
    d = d.dropna()
    tr, te = d[d.year <= 2021], d[d.year >= 2022]
    Xtr, ytr, Xte, yte = tr[feats], tr.gdp_growth_pct, te[feats], te.gdp_growth_pct
    models = {"Mean baseline": None, "Linear regression": LinearRegression(),
              "Random forest": RandomForestRegressor(300, random_state=0, min_samples_leaf=2),
              "Gradient boosting": GradientBoostingRegressor(random_state=0, max_depth=2, n_estimators=150)}
    rm, mae, fit = {}, {}, {}
    for k, m in models.items():
        pred = np.repeat(ytr.mean(), len(yte)) if m is None else m.fit(Xtr, ytr).predict(Xte)
        rm[k] = float(np.sqrt(mean_squared_error(yte, pred)))
        mae[k] = float(mean_absolute_error(yte, pred))
        fit[k] = m
    # coefficients table for the policy-brief exercise
    import statsmodels.api as sm
    ols = sm.OLS(d.gdp_growth_pct, sm.add_constant(d[["exports_growth_pct", "school_enrolment_pct", "covid"]])).fit()
    tab = pd.DataFrame({"term": ols.params.index, "coef": ols.params.values.round(3), "std_err": ols.bse.values.round(3),
                        "p_value": ols.pvalues.values.round(4)})
    tab.to_csv(PROC / "gdp_regression_results.csv", index=False)
    META["regression"] = {"r2": round(float(ols.rsquared), 3), "n": int(ols.nobs), "table": tab[["term", "coef", "std_err", "p_value"]].values.tolist()}
    # --- chart 1: RMSE
    order = list(rm)
    p = Plot(720, 320, ylim=(0, max(rm.values()) * 1.25)).frame("Hold-out error predicting GDP growth (RMSE, % points; lower is better)", "RMSE", yfmt="{:.1f}")
    step = (p.w - p.ml - p.mr) / len(order)
    for i, k in enumerate(order):
        x = p.ml + i * step + step * 0.2
        bw = step * 0.6
        cls = "f-mut" if i == 0 else ("f-a" if rm[k] == min(rm.values()) else "f-b")
        p.add(f'<rect class="{cls}" x="{x:.1f}" y="{p.Y(rm[k]):.1f}" width="{bw:.1f}" height="{p.Y(0)-p.Y(rm[k]):.1f}" rx="3"/>')
        p.add(T(x + bw / 2, p.Y(rm[k]) - 5, f"{rm[k]:.2f}", "val", "middle"))
        p.add(T(x + bw / 2, p.h - p.mb + 17, k, "tick", "middle"))
    svg_rmse = p.svg("Bar chart of hold-out RMSE for a mean baseline, linear regression, random forest and gradient boosting.")
    # --- chart 2: permutation importance for the RF
    from sklearn.inspection import permutation_importance
    rf = fit["Random forest"]
    pi = permutation_importance(rf, Xte, yte, n_repeats=30, random_state=0)
    imp = pd.Series(pi.importances_mean, index=["Exports growth", "Enrolment", "Last quarter GDP", "Seasonality", "2020 shock"]).sort_values()
    sd = pd.Series(pi.importances_std, index=imp.index.map(lambda _: None)).values
    h = 60 + 36 * len(imp)
    q = Plot(720, h, ml=150, mt=44, mb=30, xlim=(0, max(0.5, float(imp.max()) * 1.25)))
    q.add(T(16, 22, "Which inputs matter? Permutation importance, random forest, hold-out set", "t"))
    for i, (k, v) in enumerate(imp.items()):
        y = q.mt + i * 36
        q.add(T(q.ml - 8, y + 16, k, "tick", "end"))
        q.add(f'<rect class="f-b" x="{q.ml}" y="{y}" width="{max(q.X(max(v,0))-q.ml,1):.1f}" height="22" rx="3"/>')
        q.add(T(q.X(max(v, 0)) + 6, y + 16, f"{v:.2f}", "val"))
    q.add(T(q.ml, h - 8, "increase in RMSE when the input is shuffled", "tick"))
    svg_imp = q.svg("Horizontal bars of permutation importance for five inputs.")
    META["model_cmp"] = {"rmse": {k: round(v, 3) for k, v in rm.items()}, "mae": {k: round(v, 3) for k, v in mae.items()},
                         "importance": {k: round(float(v), 3) for k, v in imp.items()}}
    return svg_rmse, svg_imp


# ---- charts for the EXISTING Track 2 / Track 1 material
def fig_district_bar():
    m = t2.groupby(["province", "district"]).value.mean().reset_index().sort_values("value")
    provs = ["Kigali City", "Northern", "Southern", "Eastern", "Western"]
    pc = {p: c for p, c in zip(provs, ["f-a", "f-b", "f-c", "f-d", "f-e"])}
    h = 70 + 28 * len(m)
    p = Plot(720, h, ml=110, mt=44, mb=26, xlim=(0, 70))
    p.add(T(16, 22, "Mean value by district (synthetic sample_wellbeing_index)", "t"))
    for tck in (0, 20, 40, 60):
        p.add(f'<line class="grid" x1="{p.X(tck):.1f}" x2="{p.X(tck):.1f}" y1="{p.mt}" y2="{h-p.mb}"/>' + T(p.X(tck), h - 10, tck, "tick", "middle"))
    for i, r in enumerate(m.itertuples()):
        y = p.mt + i * 28
        p.add(T(p.ml - 8, y + 15, r.district, "tick", "end"))
        p.add(f'<rect class="{pc[r.province]}" x="{p.ml}" y="{y}" width="{p.X(r.value)-p.ml:.1f}" height="20" rx="3"/>')
        p.add(T(p.X(r.value) + 6, y + 15, f"{r.value:.1f}", "val"))
    p.add(legend([(pv, pc[pv], "box") for pv in provs[:3]], 330, 130) + legend([(pv, pc[pv], "box") for pv in provs[3:]], 330, 152))
    return p.svg("Horizontal bar chart of mean index value for each of ten districts, coloured by province.")


def fig_province_trend():
    g = t2.groupby(["province", "date"]).value.mean().reset_index()
    provs = ["Kigali City", "Northern", "Southern", "Eastern", "Western"]
    cls = ["s-a", "s-b", "s-c", "s-d", "s-e"]
    dashes = [None, "6 3", None, "2 3", "8 3 2 3"]
    p = Plot(720, 340, ylim=(30, 70), xlim=(0, 23)).frame("Provincial trend, monthly mean index, 2023 to 2024 (synthetic)", "index", yticks=[30, 40, 50, 60, 70])
    p.xticks([0, 6, 12, 18, 23])
    for i, pv in enumerate(provs):
        s = g[g.province == pv].sort_values("date")
        p.line(range(len(s)), s.value.values, cls[i], dash=dashes[i], width=2)
    # direct labels
    for i, pv in enumerate(provs):
        s = g[g.province == pv].sort_values("date").value.values
        p.add(T(p.X(23) - 2, p.Y(s[-1]) - 6, pv, f"lab {cls[i]}", "end"))
    p.add(T(p.X(0), p.h - 6, "month index (0 = Jan 2023)", "tick"))
    return p.svg("Line chart of five provinces' monthly mean index over 24 months.")


def fig_fairness():
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    X, y = t2[["feature_1", "feature_2"]], t2["outcome"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    pred = LogisticRegression().fit(Xtr, ytr).predict(Xte)
    d = pd.DataFrame({"province": t2.loc[Xte.index, "province"], "y": yte, "p": pred})
    d["ok"] = d.y == d.p
    g = d.groupby("province").agg(acc=("ok", "mean"), sel=("p", "mean"), n=("p", "size")).reset_index()
    p = Plot(720, 340, ylim=(0, 1.05)).frame("Fairness audit by province: accuracy and positive-prediction rate (hold-out)", "", yfmt="{:.0%}", yticks=[0, .25, .5, .75, 1])
    step = (p.w - p.ml - p.mr) / len(g)
    for i, r in enumerate(g.itertuples()):
        x0 = p.ml + i * step + step * 0.12
        bw = step * 0.34
        for j, (v, cls) in enumerate(((r.acc, "f-a"), (r.sel, "f-c"))):
            x = x0 + j * (bw + 4)
            p.add(f'<rect class="{cls}" x="{x:.1f}" y="{p.Y(v):.1f}" width="{bw:.1f}" height="{p.Y(0)-p.Y(v):.1f}" rx="3"/>')
            p.add(T(x + bw / 2, p.Y(v) - 4, f"{v:.0%}", "val", "middle"))
        p.add(T(x0 + bw + 2, p.h - p.mb + 16, r.province, "tick", "middle"))
        p.add(T(x0 + bw + 2, p.h - p.mb + 30, f"n = {r.n}", "tick", "middle"))
    p.add(legend([("accuracy", "f-a", "box"), ("positive-prediction rate", "f-c", "box")], 112, 42))
    spread = float(g.sel.max() - g.sel.min())
    META["fairness"] = {"demographic_parity_gap": round(spread, 3), "min_n": int(g.n.min())}
    return p.svg("Grouped bars of accuracy and positive-prediction rate for five provinces on the hold-out set.")


def fig_join_coverage():
    gaz = pd.read_csv(RAW / "cod_ab_gazetteer.csv")
    a = pd.read_csv(RAW / "partner_a_finance_export.csv")
    b = pd.read_csv(RAW / "partner_b_survey_export.csv")
    c = pd.read_csv(RAW / "partner_c_hdx_pull.csv")
    names = set(gaz.district_name)
    aliases = {"Nyarugenge Dist.": "Nyarugenge", "Rwamagana ": "Rwamagana"}
    rows = []
    for lab, s_, kind in (("Partner A (district name)", a.reg, "n"), ("Partner B (district name)", b.region_name, "n"),
                          ("Partner C (P-code)", c.district_pcode, "p")):
        if kind == "n":
            before = int((~s_.isin(names)).sum())
            after = int((~s_.replace(aliases).str.strip().isin(names)).sum())
        else:
            before = after = int((~s_.isin(set(gaz.district_pcode))).sum())
        rows.append((lab, before, after, len(s_)))
    p = Plot(720, 320, ylim=(0, 2)).frame("Rows that fail to join to the gazetteer, before and after the alias fix (of 240 rows per file)", "rows", yfmt="{:g}", yticks=[0, 1, 2])
    step = (p.w - p.ml - p.mr) / 3
    for i, (lab, bf, af, n) in enumerate(rows):
        x0 = p.ml + i * step + step * 0.12
        bw = step * 0.34
        for j, (v, cls) in enumerate(((bf, "f-d"), (af, "f-a"))):
            x = x0 + j * (bw + 4)
            if v:
                p.add(f'<rect class="{cls}" x="{x:.1f}" y="{p.Y(v):.1f}" width="{bw:.1f}" height="{p.Y(0)-p.Y(v):.1f}" rx="3"/>')
            p.add(T(x + bw / 2, p.Y(v) - 5, f"{v}", "val", "middle"))
        p.add(T(x0 + bw + 2, p.h - p.mb + 17, lab, "tick", "middle"))
    p.add(legend([("before correction", "f-d", "box"), ("after correction", "f-a", "box")], 112, 42))
    META["coverage"] = [(r[0], r[1], r[2], r[3]) for r in rows]
    return p.svg("Grouped bars: unmatched rows before and after correcting two misspelled district names. Partner A and B each have one unmatched row before, zero after; Partner C has none.")


def build():
    FIGS["fig1"], FIGS["fig2"], FIGS["fig3"] = fig1(), fig2(), fig3()
    FIGS["fig4"], FIGS["fig5"], FIGS["fig6"] = fig4(), fig5(), fig6()
    FIGS["time_savings"] = fig_time_savings()
    FIGS["quality_issues"] = fig_quality_issues()
    FIGS["outliers"] = fig_outliers()
    FIGS["trend"] = fig_trend()
    FIGS["corr"] = fig_corr()
    FIGS["forecast"] = fig_forecast()
    FIGS["model_rmse"], FIGS["model_imp"] = fig_model_cmp()
    FIGS["district_bar"] = fig_district_bar()
    FIGS["province_trend"] = fig_province_trend()
    FIGS["fairness"] = fig_fairness()
    FIGS["join_coverage"] = fig_join_coverage()


if __name__ == "__main__":
    build()
    (ROOT / "docs" / "figure_numbers.json").write_text(json.dumps(META, indent=1, default=str))
    block = "/*FIGS_BEGIN*/\nvar FIGS = " + json.dumps(FIGS, ensure_ascii=False) + ";\n/*FIGS_END*/"
    src = SITE.read_text(encoding="utf-8")
    if "/*FIGS_BEGIN*/" in src:
        src = re.sub(r"/\*FIGS_BEGIN\*/.*?/\*FIGS_END\*/", lambda m: block, src, flags=re.S)
    else:
        src = src.replace("var UNITS = [", block + "\n\nvar UNITS = [", 1)
    SITE.write_text(src, encoding="utf-8")
    print("figures:", ", ".join(FIGS))
    print(json.dumps(META, indent=1, default=str)[:3000])
