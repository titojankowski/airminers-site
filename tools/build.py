#!/usr/bin/env python3
"""Turn the wget copy of airminers.com (raw/) into a static site folder for GitHub Pages.

Usage: python3 -I build.py RAW_DIR OUT_DIR

- raw/airminers.com/*        -> OUT/
- raw/<cdn host>/*           -> OUT/cdn/<cdn host>/
- files named 'x.png?format=1500w' -> one 'x.png' (the largest one), so any '?format=...' request works
  (GitHub Pages ignores the query string).
- links in the pages are made to point at OUT/cdn/... with a real '?' (not '%3F').
Writes a report to stdout. Never deletes anything in RAW_DIR.
"""
import os, re, shutil, sys
from pathlib import Path

raw, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
extra = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
SITE = "airminers.com"
# other AirMiners sites wget followed: keep them as links to the live site, do not copy
LIVE = {"bootup.airminers.com", "hats.airminers.com"}
hosts = sorted(p.name for p in raw.iterdir() if p.is_dir() and p.name != SITE and p.name not in LIVE)

if out.exists() and any(p.name != ".git" for p in out.iterdir()):
    for p in out.iterdir():
        if p.name == ".git":
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()
out.mkdir(parents=True, exist_ok=True)


def page_name(name):
    # 'newsletter?offset=1&reversePaginate=true.html' -> 'newsletter-offset-1-reversePaginate-true.html'
    return re.sub(r"[?&=]", "-", name)


def copy_tree(src: Path, dst: Path, site=False):
    best = {}  # base path -> (size, src file)
    for f in src.rglob("*"):
        if not f.is_file() or f.name.endswith(".orig"):
            continue
        rel = f.relative_to(src)
        name = rel.name
        if "?" in name and site:
            if name.endswith(".html"):
                t = dst / rel.with_name(page_name(name))
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, t)
            continue
        if "?" in name:
            base = rel.with_name(name.split("?", 1)[0])
            size = f.stat().st_size
            if base not in best or size > best[base][0]:
                best[base] = (size, f)
            continue
        t = dst / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, t)
    for base, (_, f) in best.items():
        t = dst / base
        if t.exists():
            continue
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, t)


copy_tree(raw / SITE, out, site=True)
for h in hosts:
    copy_tree(raw / h, out / "cdn" / h)
if extra:
    for h in sorted(p.name for p in extra.iterdir() if p.is_dir()):
        copy_tree(extra / h, out / "cdn" / h)
        if h not in hosts:
            hosts.append(h)

host_re = "|".join(re.escape(h) for h in hosts)
rel_re = re.compile(r"((?:\.\./)+)(" + host_re + r")/")
qfix_re = re.compile(r"(cdn/(?:" + host_re + r")/[^\"'\s>]*?)%3F")
remote_left = 0
pages = 0
for f in out.rglob("*.html"):
    if "cdn" in f.relative_to(out).parts[:1]:
        continue
    pages += 1
    depth = len(f.relative_to(out).parts) - 1
    s = f.read_text(encoding="utf-8", errors="surrogateescape")

    def fix(m):
        return "../" * depth + "cdn/" + m.group(2) + "/"

    s = rel_re.sub(fix, s)
    # root links wget left (nav folders): '/buyers' -> 'buyers.html' (the site lives under a sub path on GitHub Pages)
    s = re.sub(r'href="/([a-z0-9][a-z0-9-]*)"',
               lambda m: 'href="' + "../" * depth + m.group(1) + '.html"' if (out / (m.group(1) + ".html")).is_file() else m.group(0), s)
    # links to the other live AirMiners sites
    s = re.sub(r"(?:\.\./)+(" + "|".join(map(re.escape, LIVE)) + r")/([^\"'\s#]*)",
               lambda m: "https://" + m.group(1) + "/" + re.sub(r"(index)?\.html$", "", m.group(2)), s)
    # newsletter pages with '?' in the name
    s = re.sub(r'href="((?:\.\./)*)newsletter%3F([^"#]*?)\.html',
               lambda m: 'href="' + m.group(1) + page_name("newsletter?" + m.group(2).replace("&amp;", "&")) + ".html", s)
    s = re.sub(r'href="(?:\.\./)*newsletter%3Fformat=rss"', 'href="https://airminers.com/newsletter?format=rss"', s)

    # absolute Squarespace image links whose file we have -> local
    def localize(m):
        host, path, q = m.group(1), m.group(2), m.group(3) or ""
        if (out / "cdn" / host / path).is_file():
            return "../" * depth + "cdn/" + host + "/" + path + q
        return m.group(0)

    s = re.sub(r"(?:https?:)?//(images\.squarespace-cdn\.com|static1\.squarespace\.com)/([^\"'\s?,)]+)(\?[^\"'\s,)]*)?", localize, s)
    for _ in range(3):
        s = qfix_re.sub(r"\1?", s)
    remote_left += len(re.findall(r"(?:https?:)?//(?:images\.squarespace-cdn\.com|static1\.squarespace\.com)", s))
    f.write_text(s, encoding="utf-8", errors="surrogateescape")

(out / ".nojekyll").write_text("")
print(f"pages={pages} hosts={hosts} remote_refs_left={remote_left}")
