#!/usr/bin/env python3
"""Build French copies of every notebook into notebooks-fr/.

* Markdown cells are translated paragraph by paragraph using i18n/notebooks_fr.json
  (key = English paragraph, value = French paragraph).
* Code cells, outputs and metadata are copied unchanged (code comments stay in English).
* Fenced code blocks inside markdown are left as they are.

Edit the French in i18n/notebooks_fr.json, then run:
    python3 build_fr_notebooks.py          # rebuild notebooks-fr/
    python3 build_fr_notebooks.py --check  # list English paragraphs with no French yet
Re-run it after regenerating the English notebooks (generate_repo.py, generate_track1_notebooks.py).
"""
import json, sys, glob, os, re
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'i18n'))
from nb_split import split_md, join_md

SRC, DST = os.path.join(ROOT, 'notebooks'), os.path.join(ROOT, 'notebooks-fr')
FR = json.load(open(os.path.join(ROOT, 'i18n', 'notebooks_fr.json'), encoding='utf-8'))

def tr(p, missing):
    if not p.strip() or p.lstrip().startswith('```'):
        return p
    fr = FR.get(p)
    if fr is None:
        missing.append(p); return p
    lead = p[:len(p) - len(p.lstrip())]
    trail = p[len(p.rstrip()):]
    return lead + fr.strip() + trail

def main(check=False):
    missing, n = [], 0
    for f in sorted(glob.glob(os.path.join(SRC, '**', '*.ipynb'), recursive=True)):
        nb = json.load(open(f, encoding='utf-8'))
        for c in nb['cells']:
            if c['cell_type'] != 'markdown': continue
            s = ''.join(c['source'])
            new = join_md([tr(p, missing) for p in split_md(s)])
            c['source'] = new.splitlines(keepends=True)
        n += 1
        if check: continue
        out = os.path.join(DST, os.path.relpath(f, SRC))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8') as fh:
            json.dump(nb, fh, ensure_ascii=False, indent=1); fh.write('\n')
    uniq = list(dict.fromkeys(missing))
    print(f"{n} notebooks {'checked' if check else 'written to notebooks-fr/'}; {len(uniq)} English paragraph(s) without French")
    for m in uniq: print('  -', m[:90].replace('\n', ' '))

if __name__ == '__main__':
    main('--check' in sys.argv)
