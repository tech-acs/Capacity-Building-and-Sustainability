#!/usr/bin/env python3
"""One-time helper: merge i18n/chunks/site_*.json (index -> French) into i18n/fr_site.json (English -> French).
After this, fr_site.json is the file reviewers edit; the chunks are only kept as history."""
import glob, json
from pathlib import Path
R = Path(__file__).resolve().parent
segs = json.load(open(R / "en_site_segments.json"))
fr = {}
for f in sorted(glob.glob(str(R / "chunks" / "site_*.json"))):
    for k, v in json.load(open(f)).items():
        en = segs[int(k)]
        if v != "=":
            fr[en] = v
json.dump(fr, open(R / "fr_site.json", "w"), ensure_ascii=False, indent=1)
print(len(fr), "translations written to fr_site.json")
