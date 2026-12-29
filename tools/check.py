#!/usr/bin/env python3
"""Check every local href/src/srcset/data-src in SITE/*.html points at a file that exists. Usage: check.py SITE"""
import re, sys
from pathlib import Path
from urllib.parse import unquote
site = Path(sys.argv[1]).resolve()
bad, n = {}, 0
for f in site.rglob("*.html"):
    if f.relative_to(site).parts[0] == "cdn":
        continue
    s = f.read_text(errors="ignore")
    refs = re.findall(r'(?:href|src|data-src|data-image)="([^"]+)"', s)
    for ss in re.findall(r'srcset="([^"]+)"', s):
        refs += [p.strip().split(" ")[0] for p in ss.split(",")]
    for r in refs:
        if re.match(r"^([a-z]+:|//|#|\{|data:)", r) or not r.strip():
            continue
        n += 1
        p = unquote(r.split("#")[0].split("?")[0])
        if not p:
            continue
        t = (f.parent / p).resolve()
        if t.is_dir():
            t = t / "index.html"
        if not t.exists() and not t.with_suffix(".html").exists():
            bad.setdefault(r.split("?")[0], set()).add(str(f.relative_to(site)))
print(f"local refs checked={n} missing targets={len(bad)}")
for r, fs in sorted(bad.items(), key=lambda x: -len(x[1]))[:25]:
    print(f"  {len(fs):4d} pages -> {r}")
