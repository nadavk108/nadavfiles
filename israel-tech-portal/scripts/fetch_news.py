"""Step 4 (v0): pull Israeli tech news from RSS and keep only events
(funding, acquisition, IPO, layoffs, closure), tagged with type, amount, sector and company.

Rules, not an LLM, for now: cheap, predictable, easy to check. Swap in an LLM step later
if the rules miss too much.

Usage: python3 scripts/fetch_news.py   -> merges into data/news.json (keeps older items)
"""
import csv
import json
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import requests

FEEDS = [
    ("Globes", "https://en.globes.co.il/WebService/Rss/RssFeeder.asmx/FeederNode?iID=1725"),
]
UA = {"User-Agent": "Mozilla/5.0 (compatible; IsraelTechPortal/0.1)"}

EVENTS = [  # first match wins
    ("Layoffs", re.compile(r"\blay(s|ing)? off|layoffs?\b|cuts? \d+%? ?(of )?(jobs|staff|employees|workers)", re.I)),
    ("Closure", re.compile(r"shuts? down|shutting down|ceases? operations|insolven|bankrupt|liquidat", re.I)),
    ("IPO", re.compile(r"\bIPO\b|goes public|listing on (nasdaq|nyse)", re.I)),
    ("Acquisition", re.compile(r"\b(acquir\w*|buys?|bought|to buy|merge[sd]?|merger)\b", re.I)),
    ("Funding", re.compile(r"\braises?\b|\braised\b|funding round|\bseries [a-f]\b|\bseed round\b", re.I)),
]
TECH = re.compile(r"startup|\btech|cyber|\bAI\b|software|fintech|insurtech|\bapp\b|cloud|chip|semiconductor|platform|"
                  r"data|digital|crypto|blockchain|saas|security|online|internet|unicorn|venture|\bco\b", re.I)
NOT_TECH = re.compile(r"\b(oil|gas field|geothermal|bed chain|supermarket|carrefour|apartments?|real estate|"
                      r"insurance co|bank hapoalim|leumi|food|retail chain|shipping|franchise|teva|pharma\w*|plant|importer|mcdonald\S*)\b", re.I)
SECTOR_WORDS = [
    ("Cybersecurity", re.compile(r"cyber|security", re.I)),
    ("Fintech", re.compile(r"fintech|insurtech|payment|bank|lending|crypto|blockchain|trading", re.I)),
    ("Marketing & Advertising Tech", re.compile(r"adtech|ad tech|advertis|marketing|e-commerce|ecommerce|creator", re.I)),
]
AMOUNT = re.compile(r"(?:\$|NIS ?)(\d+(?:\.\d+)?)\s?(b|bn|billion|m|million)\b", re.I)


def amount(title):
    m = AMOUNT.search(title)
    if not m:
        return ""
    cur = "NIS " if "NIS" in m.group(0).upper() else "$"
    unit = "B" if m.group(2).lower().startswith("b") else "M"
    return f"{cur}{m.group(1)}{unit}"


def main():
    companies = list(csv.DictReader(open("data/seed_companies.csv")))
    names = []
    for c in companies:
        base = re.sub(r"\s*\(.*?\)", "", c["name"]).strip()
        variants = {base, base.replace(" Security", "").replace(" Software", "").replace(" Network", "")}
        for v in variants:
            if len(v) >= 3:
                names.append((re.compile(r"\b" + re.escape(v) + r"\b"), c["name"], c["sector"]))
    try:
        store = json.load(open("data/news.json"))
    except FileNotFoundError:
        store = {"items": []}
    seen = {i["url"] for i in store["items"]}

    added = 0
    for source, url in FEEDS:
        r = requests.get(url, headers=UA, timeout=30)
        root = ET.fromstring(r.content)
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            if not title or link in seen:
                continue
            desc = re.sub(r"<[^>]+>", " ", it.findtext("description") or "")
            text = title + " " + desc
            kind = next((k for k, p in EVENTS if p.search(title)), None)
            if not kind:
                continue
            match = next(((n, s) for p, n, s in names if p.search(title)), None)  # headline only: descriptions name founders and side deals
            if NOT_TECH.search(title) or (not match and kind not in ("Layoffs", "Closure") and not TECH.search(text)):
                continue
            sector = match[1] if match else next((s for s, p in SECTOR_WORDS if p.search(text)), "Other tech")
            when = parsedate_to_datetime(it.findtext("pubDate")).date().isoformat()
            store["items"].append({"date": when, "type": kind, "title": title, "amount": amount(title),
                                   "company": match[0] if match else "", "sector": sector,
                                   "source": source, "url": link})
            seen.add(link)
            added += 1
    store["items"].sort(key=lambda i: i["date"], reverse=True)
    json.dump(store, open("data/news.json", "w"), ensure_ascii=False, indent=1)
    print(f"added {added}; total {len(store['items'])}")
    for i in store["items"][:40]:
        print(f'  {i["date"]} {i["type"]:11} {i["sector"][:12]:12} {i["company"][:16]:16} {i["title"][:70]}')


if __name__ == "__main__":
    main()
