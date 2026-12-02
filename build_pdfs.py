#!/usr/bin/env python3
"""
Builds the downloadable PDFs in docs/pdf/ from docs/index.html.

    pip install playwright && playwright install chromium
    python3 build_pdfs.py

Produces six files (linked from the PDF menu on the site, which picks the English or
French file according to the selected language):
    docs/pdf/track-1-data-integration.pdf          docs/pdf/track-1-data-integration-fr.pdf
    docs/pdf/track-2-visualization-analytic-hubs.pdf  docs/pdf/track-2-visualization-analytic-hubs-fr.pdf
    docs/pdf/full-course.pdf                       docs/pdf/full-course-fr.pdf

Run `python3 build_pdfs.py en` or `python3 build_pdfs.py fr` to build one language only.

Re-run this after any change to the site, then commit docs/pdf/.
The site's print stylesheet (the @media print block in index.html) does the
layout work: no navigation, Python and R code both shown, light theme.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs" / "index.html"
OUT = ROOT / "docs" / "pdf"

# (language, key, filename, footer title, "Page x of y" template)
JOBS = [
    ("en", "track1", "track-1-data-integration.pdf", "Track 1: Data integration, standards, metadata & quality"),
    ("en", "track2", "track-2-visualization-analytic-hubs.pdf", "Track 2: Visualization, analytic hubs & responsible AI"),
    ("en", "all", "full-course.pdf", "Advancing data integration, innovation and capacity in Africa: Tracks 1 and 2"),
    ("fr", "track1", "track-1-data-integration-fr.pdf", "Parcours 1 : intégration des données, normes, métadonnées et qualité"),
    ("fr", "track2", "track-2-visualization-analytic-hubs-fr.pdf", "Parcours 2 : visualisation, hubs analytiques et IA responsable"),
    ("fr", "all", "full-course-fr.pdf", "Faire progresser l'intégration des données, l'innovation et les capacités en Afrique : parcours 1 et 2"),
]
PAGE_OF = {"en": "Page {n} of {t}", "fr": "Page {n} sur {t}"}

FOOTER = """
<div style="width:100%; font-size:8px; color:#6b7280; padding:0 14mm; display:flex; justify-content:space-between;
            font-family:Helvetica, Arial, sans-serif;">
  <span>__TITLE__</span>
  <span>__PAGE__</span>
</div>
"""


def footer(lang, title):
    page = PAGE_OF[lang].format(n='<span class="pageNumber"></span>', t='<span class="totalPages"></span>')
    return FOOTER.replace("__TITLE__", title.replace("&", "&amp;")).replace("__PAGE__", page)


def main():
    import sys
    only = sys.argv[1] if len(sys.argv) > 1 else None
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for lang, key, name, title in JOBS:
            if only and lang != only:
                continue
            ctx = browser.new_context(color_scheme="light", viewport={"width": 1100, "height": 1400})
            page = ctx.new_page()
            page.goto(f"{SITE.as_uri()}?pdf={key}&lang={lang}", wait_until="load")
            page.wait_for_timeout(1200)           # let the JS render modules and figures
            page.emulate_media(media="print")
            page.evaluate("document.fonts && document.fonts.ready")
            page.pdf(
                path=str(OUT / name), format="A4", print_background=True,
                margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"},
                display_header_footer=True, header_template="<span></span>",
                footer_template=footer(lang, title), outline=True, tagged=True,
            )
            ctx.close()
            print(f"wrote {OUT / name}  ({(OUT / name).stat().st_size / 1e6:.1f} MB)")
        browser.close()


if __name__ == "__main__":
    main()
