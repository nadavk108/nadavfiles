"""Check each candidate company website: is it live, where does it redirect,
and what do its title and meta description say.

Usage: python3 scripts/check_sites.py data/candidates.psv data/site_check.csv
"""
import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import requests

UA = "Mozilla/5.0 (compatible; IsraelTechPortalSeedCheck/0.1)"


def meta(text, pattern):
    m = re.search(pattern, text, re.I | re.S)
    return html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()[:300] if m else ""


def check(row):
    url = "https://" + row["website"]
    out = {"name": row["name"], "website": row["website"], "status": "", "final_url": "",
           "redirected_off_domain": "", "title": "", "description": "", "error": ""}
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=25, allow_redirects=True)
        out["status"] = r.status_code
        out["final_url"] = r.url
        start = urlparse(url).netloc.removeprefix("www.")
        end = urlparse(r.url).netloc.removeprefix("www.")
        out["redirected_off_domain"] = "yes" if not (end == start or end.endswith("." + start)) else ""
        text = r.text[:400000]
        out["title"] = meta(text, r"<title[^>]*>(.*?)</title>")
        out["description"] = (meta(text, r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']')
                              or meta(text, r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\'](.*?)["\']'))
    except Exception as e:  # network errors are data here, not crashes
        out["error"] = type(e).__name__ + ": " + str(e)[:150]
    return out


def main(src, dst):
    with open(src, newline="") as f:
        rows = list(csv.DictReader(f, delimiter="|"))
    with ThreadPoolExecutor(16) as ex:
        results = list(ex.map(check, rows))
    with open(dst, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    bad = [r for r in results if r["error"] or str(r["status"]) not in ("200",) or r["redirected_off_domain"]]
    print(f"checked {len(results)}; needs a look: {len(bad)}")
    for r in bad:
        print(f'  {r["name"]:28} {r["status"]!s:4} {r["final_url"][:60]:60} {r["error"][:70]}')


if __name__ == "__main__":
    main(*sys.argv[1:3])
