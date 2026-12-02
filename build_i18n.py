#!/usr/bin/env python3
"""
Embeds the French dictionary into docs/index.html.

    python3 build_i18n.py            # copy i18n/fr_site.json into the page
    python3 build_i18n.py --check    # also list English text blocks that have no French yet

Workflow for reviewers: edit i18n/fr_site.json (English text block -> French), run this
script, reload the site and click FR. The English text is the source: if you change an
English sentence in docs/index.html, its key here must change too (the --check option
shows which blocks lost their translation).
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs" / "index.html"
FR = ROOT / "i18n" / "fr_site.json"

def main():
    fr = json.loads(FR.read_text(encoding="utf8"))
    js = json.dumps(fr, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    s = SITE.read_text(encoding="utf8")
    new, n = re.subn(r"/\*FR_BEGIN\*/.*?/\*FR_END\*/",
                     lambda m: "/*FR_BEGIN*/var FR_DICT = " + js + ";/*FR_END*/", s, count=1, flags=re.S)
    assert n == 1, "FR_BEGIN/FR_END markers not found in docs/index.html"
    SITE.write_text(new, encoding="utf8")
    print(f"embedded {len(fr)} French entries into docs/index.html")
    if "--check" in sys.argv:
        sys.path.insert(0, str(ROOT / "i18n"))
        from extract_site import segments
        missing = [x for x in segments() if x not in fr]
        print(f"{len(missing)} English blocks have no French entry (identical text such as names and numbers is fine):")
        for m in missing:
            print("  -", m[:140])

if __name__ == "__main__":
    main()
