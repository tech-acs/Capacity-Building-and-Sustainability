#!/usr/bin/env python3
"""
Lists every English text block on the site that needs a French translation.

    python3 i18n/extract_site.py            # writes i18n/en_site_segments.json and prints a summary

The page's own walker (window.__i18n.collect) is used, so the keys are exactly what the
page looks up at runtime.
"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "docs" / "index.html"

def segments():
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1280, "height": 900})
        page.goto(SITE.as_uri() + "?lang=en")
        page.wait_for_timeout(1500)
        recs = page.evaluate("window.__i18n.collect().map(r => [r.kind, r.key])")
        b.close()
    seen, out = set(), []
    for kind, key in recs:
        if key not in seen:
            seen.add(key); out.append(key)
    return out

if __name__ == "__main__":
    segs = segments()
    (ROOT / "i18n" / "en_site_segments.json").write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf8")
    chars = sum(len(s) for s in segs)
    print(f"{len(segs)} unique segments, {chars/1000:.0f}k characters")
