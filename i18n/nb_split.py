"""Shared helper: split a markdown cell into paragraphs (code fences stay whole)."""
def split_md(s):
    parts = s.split('\n\n')
    out, buf, infence = [], [], False
    for p in parts:
        fences = p.count('```')
        if infence:
            buf.append(p)
            if fences % 2 == 1: infence = False; out.append('\n\n'.join(buf)); buf = []
        else:
            if fences % 2 == 1: infence = True; buf = [p]
            else: out.append(p)
    if buf: out.append('\n\n'.join(buf))
    return out
def join_md(parts): return '\n\n'.join(parts)
