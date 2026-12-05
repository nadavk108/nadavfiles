"""Step 2: find each company's job board and pull its open jobs.

Supported boards (all public, no login): Greenhouse, Lever, Ashby, Comeet, SmartRecruiters.
Detection: scan the homepage and common careers pages for board links,
then fall back to guessing the board slug from the name and domain.

Usage: python3 scripts/fetch_jobs.py   -> writes data/jobs.json and data/job_boards.csv
"""
import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; IsraelTechPortal/0.1)"}
TIMEOUT = 20
ISRAEL = re.compile(r"israel|tel[- ]?aviv|\btlv\b|herzliya|haifa|jerusalem|petah|petach|ramat[- ]?gan|ra'?anana|"
                    r"netanya|beer[- ]?sheva|be'er|beersheba|rehovot|hod hasharon|kfar saba|givatayim|holon|"
                    r"rishon|yokneam|caesarea|bnei brak|rosh ha|modiin|airport city|or yehuda", re.I)

PATTERNS = [
    ("greenhouse", re.compile(r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board(?:/js)?\?for=)?([A-Za-z0-9_-]+)")),
    ("greenhouse", re.compile(r"boards-api\.greenhouse\.io/v1/boards/([A-Za-z0-9_-]+)")),
    ("lever", re.compile(r"jobs\.(?:eu\.)?lever\.co/([A-Za-z0-9_.-]+)")),
    ("ashby", re.compile(r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)")),
    ("comeet", re.compile(r"comeet\.(?:com|co)/jobs/([A-Za-z0-9_.-]+)/([0-9A-F]{2}\.[0-9A-F]{3})", re.I)),
    ("smartrecruiters", re.compile(r"(?:careers|jobs)\.smartrecruiters\.com/([A-Za-z0-9_-]+)")),
]
BAD_SLUGS = {"embed", "js", "v1", "job_board", "search", "api", "jobs", "careers"}
CAREER_PATHS = ["", "/careers", "/careers/", "/jobs", "/company/careers", "/about/careers", "/join-us", "/careers/open-positions"]


def get(url, **kw):
    try:
        return requests.get(url, headers=UA, timeout=TIMEOUT, **kw)
    except Exception:
        return None


def detect_from_pages(site):
    for path in CAREER_PATHS:
        r = get(f"https://{site}{path}")
        if not r or r.status_code >= 400:
            continue
        text = r.text
        for kind, pat in PATTERNS:
            for m in pat.finditer(text):
                slug = m.group(1)
                if slug.lower() in BAD_SLUGS:
                    continue
                return (kind, m.groups(), f"https://{site}{path}")
    return None


def slug_guesses(name, site):
    base = re.sub(r"\(.*?\)", "", name).strip().lower()
    dom = site.split("/")[0].split(".")[0].lower()
    words = re.sub(r"[^a-z0-9 ]", "", base).split()
    cands = [dom, "".join(words), "-".join(words), words[0] if words else dom]
    out = []
    for c in cands:
        if c and c not in out:
            out.append(c)
    return out


def jobs_greenhouse(slug):
    r = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    if not r or r.status_code != 200:
        return None
    return [{"title": j["title"], "location": (j.get("location") or {}).get("name", ""),
             "team": "", "url": j["absolute_url"]} for j in r.json().get("jobs", [])]


def jobs_lever(slug):
    r = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if not r or r.status_code != 200 or not isinstance(r.json(), list):
        return None
    return [{"title": j["text"], "location": (j.get("categories") or {}).get("location", "") or "",
             "team": (j.get("categories") or {}).get("team", "") or "", "url": j["hostedUrl"]} for j in r.json()]


def jobs_ashby(slug):
    r = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    if not r or r.status_code != 200:
        return None
    return [{"title": j["title"], "location": j.get("location", "") or "", "team": j.get("department", "") or "",
             "url": j.get("jobUrl", "")} for j in r.json().get("jobs", []) if j.get("isListed", True)]


def jobs_smartrecruiters(slug):
    r = get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100")
    if not r or r.status_code != 200 or not r.json().get("totalFound"):
        return None
    out = []
    for j in r.json().get("content", []):
        loc = j.get("location") or {}
        out.append({"title": j["name"], "location": ", ".join(x for x in [loc.get("city"), loc.get("country")] if x),
                    "team": (j.get("department") or {}).get("label", ""),
                    "url": f"https://jobs.smartrecruiters.com/{slug}/{j['id']}"})
    return out


def jobs_comeet(slug, uid):
    r = get(f"https://www.comeet.com/jobs/{slug}/{uid}")
    if not r or r.status_code != 200:
        return None
    m = re.search(r"COMPANY_POSITIONS_DATA\s*=\s*(\[.*?\]);\s*\n", r.text, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError:
        return None
    out = []
    for j in data:
        loc = j.get("location") or {}
        out.append({"title": j.get("name", ""), "location": ", ".join(x for x in [loc.get("city"), loc.get("country")] if x),
                    "team": j.get("department") or "", "url": j.get("url_comeet_hosted_page") or j.get("url_active_page") or ""})
    return out


def fetch(kind, groups):
    if kind == "greenhouse":
        return jobs_greenhouse(groups[0])
    if kind == "lever":
        return jobs_lever(groups[0])
    if kind == "ashby":
        return jobs_ashby(groups[0])
    if kind == "smartrecruiters":
        return jobs_smartrecruiters(groups[0])
    if kind == "comeet":
        return jobs_comeet(*groups)
    return None


def process(row):
    name, site = row["name"], row["website"]
    found = detect_from_pages(site)
    jobs, board, how = None, "", ""
    if found:
        kind, groups, page = found
        jobs = fetch(kind, groups)
        if jobs is not None:
            board, how = f"{kind}:{'/'.join(groups)}", f"link on {page}"
    if jobs is None:
        for slug in slug_guesses(name, site):
            for kind, fn in (("greenhouse", jobs_greenhouse), ("lever", jobs_lever), ("ashby", jobs_ashby)):
                res = fn(slug)
                # A guessed slug can belong to a different company with the same name
                # (e.g. "tailor", "clutch"). Only accept it if it lists at least one job in Israel.
                if res and any(ISRAEL.search(j["location"] or "") for j in res):
                    jobs, board, how = res, f"{kind}:{slug}", "slug guess"
                    break
            if jobs:
                break
    jobs = jobs or []
    for j in jobs:
        j["israel"] = bool(ISRAEL.search(j["location"] or ""))
    return {"name": name, "board": board, "how": how, "jobs": jobs}


def main():
    rows = list(csv.DictReader(open("data/seed_companies.csv")))
    with ThreadPoolExecutor(12) as ex:
        results = list(ex.map(process, rows))
    out = {"fetched": date.today().isoformat(), "companies": {r["name"]: {"board": r["board"], "jobs": r["jobs"]} for r in results}}
    json.dump(out, open("data/jobs.json", "w"), ensure_ascii=False, indent=1)
    with open("data/job_boards.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "board", "how_found", "jobs_total", "jobs_israel"])
        for r in results:
            w.writerow([r["name"], r["board"], r["how"], len(r["jobs"]), sum(j["israel"] for j in r["jobs"])])
    found = [r for r in results if r["board"]]
    print(f"boards found: {len(found)}/{len(results)}; jobs: {sum(len(r['jobs']) for r in results)}; "
          f"Israel jobs: {sum(j['israel'] for r in results for j in r['jobs'])}")


if __name__ == "__main__":
    sys.exit(main())
