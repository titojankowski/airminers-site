# AirMiners website: static copy

A static copy of https://airminers.com (Squarespace), made on 2026-12-29 by Cody, for GitHub Pages.

- 210 pages (all 202 pages in the Squarespace sitemap, plus the home page and newsletter list pages).
- Images, styles and scripts are in `cdn/` (copied from Squarespace's servers).
- `tools/build.py` turns a fresh `wget` copy into this folder; `tools/check.py` checks every local link.

What does not work in a static copy:
- Forms (newsletter sign-up, contact) still send to Squarespace. They stop when Squarespace is cancelled.
- Fonts come from Adobe Typekit through the Squarespace account.
- Some Squarespace scripts still load from assets.squarespace.com.
- bootup.airminers.com and hats.airminers.com are separate sites and are not in this copy.

Not done here (Tito decides): pointing airminers.com at GitHub Pages (DNS, a CNAME file) or cancelling Squarespace.

To copy the site again:

    wget -e robots=on -U Claude --wait=0.2 --random-wait -r -l 2 -p -E -k -K -H \
      -D airminers.com,images.squarespace-cdn.com,static1.squarespace.com,assets.squarespace.com \
      --reject-regex '(/cart|/account|/api/|/config|/commerce|format=ical|format=json|/s/|search\?)' \
      -P raw -i tools/urls.txt
    python3 -I tools/build.py raw OUT_DIR [extra]
