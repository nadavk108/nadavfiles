# Israel Tech Portal

A free, mobile-first site for Israeli tech: news, companies by sector, and who is hiring.
Status: **working v0 site** (seed list, jobs, news feed). Live preview: https://claude.ai/artifact/299i1Q3ucXa1LjMLyGYy7g

## Files

| File | What it is |
|---|---|
| `data/seed_companies.csv` | **The seed list to review.** 195 companies in 3 sectors. |
| `data/excluded.csv` | 21 candidates removed (acquired and absorbed, or closed), each with a reason and source. |
| `data/candidates.psv` | Raw candidate list before corrections. |
| `data/site_check.csv` | Automatic website check: status, redirect target, title, meta description. |
| `scripts/check_sites.py` | Runs the website check. |
| `scripts/fetch_jobs.py` | Finds each company's job board (Greenhouse, Lever, Ashby, Comeet, SmartRecruiters) and pulls open jobs. |
| `scripts/fetch_news.py` | Pulls the Globes RSS feed and keeps funding, acquisition, IPO, layoff and closure items. |
| `scripts/build_site.py` | Builds `site/data.json`. |
| `site/` | The website. |
| `scripts/build_seed.py` | Applies the corrections and builds the seed list. All manual decisions live here, with sources. |

Rebuild everything:

```
python3 scripts/check_sites.py data/candidates.psv data/site_check.csv
python3 scripts/build_seed.py     # seed list
python3 scripts/fetch_jobs.py     # job boards + open jobs (about 10 minutes)
python3 scripts/fetch_news.py     # news feed (adds new items, keeps old ones)
python3 scripts/build_site.py     # site/data.json
```

The site is `site/index.html` + `site/data.json`: static files, any host works (Vercel, Netlify, GitHub Pages).

## How the list was made (Dec 5, 2026)

1. startupnation.io is offline and Finder closed on Aug 31, 2026, so there was no open dataset to start from.
2. Candidates came from knowledge of the ecosystem plus public rankings (Seedtable, israelrounds.com).
3. Every website was fetched automatically. A redirect to another company's domain marks an acquisition.
   This caught 11 absorbed companies (for example CyberArk to Palo Alto, LayerX to Akamai, Astrix to Cisco).
4. Calcalist's full 2025 and 2026 Israeli M&A lists were checked against every row.
5. Unclear cases were checked with web search (Jit, Opus, Fordefi, Sproutt, Esh, Upwind, Armis, Wiz).

## Confidence

- **high**: well-known, active, Israeli-founded or with main R&D in Israel, site live.
- **medium**: active, but something needs a look: acquisition pending or recently closed, HQ abroad, city not verified, or borderline sector fit.
- **low**: smaller or less-known company, or one where the fit or activity is unclear. Check these first.

Known weak spot: the `city` column is mostly the known Israeli office, not verified row by row.

## Build order

1. Seed list (this step)
2. Jobs: detect job board (Comeet, Greenhouse, Lever, Ashby) and pull open jobs
3. Static site: sector list + company page
4. News feed
5. Size ranges
6. Test with 20 people
