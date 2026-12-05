"""Merge seed list, jobs and news into site/data.json for the static site.

Usage: python3 scripts/build_site.py
"""
import csv
import json
import re
from datetime import date

SECTOR_ID = {"Cybersecurity": "cyber", "Fintech": "fintech", "Marketing & Advertising Tech": "marketing"}


def slug(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", re.sub(r"\(.*?\)", "", name).lower())).strip("-")


def main():
    seed = list(csv.DictReader(open("data/seed_companies.csv")))
    try:
        jobs = json.load(open("data/jobs.json"))
    except FileNotFoundError:
        jobs = {"fetched": "", "companies": {}}
    try:
        news = json.load(open("data/news.json"))["items"]
    except FileNotFoundError:
        news = []

    companies = []
    for c in seed:
        j = jobs["companies"].get(c["name"], {"board": "", "jobs": []})
        companies.append({
            "id": slug(c["name"]), "name": c["name"], "site": c["website"], "sector": SECTOR_ID[c["sector"]],
            "sub": c["sub_sector"], "city": c["city"], "desc": c["one_line_description"],
            "board": j["board"].split(":")[0] if j["board"] else "",
            "jobs": sorted(j["jobs"], key=lambda x: (not x.get("israel"), x["title"])),
        })
    ids = {c["name"]: c["id"] for c in companies}
    for n in news:
        n["companyId"] = ids.get(n.get("company"), "")
        n["sector"] = SECTOR_ID.get(n["sector"], "other")

    out = {"built": date.today().isoformat(), "jobsFetched": jobs.get("fetched", ""),
           "companies": companies, "news": news}
    json.dump(out, open("site/data.json", "w"), ensure_ascii=False, separators=(",", ":"))
    hiring = sum(1 for c in companies if any(j.get("israel") for j in c["jobs"]))
    print(f"{len(companies)} companies, {hiring} hiring in Israel, "
          f"{sum(len(c['jobs']) for c in companies)} jobs, {len(news)} news items")


if __name__ == "__main__":
    main()
