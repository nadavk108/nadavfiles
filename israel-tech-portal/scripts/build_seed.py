"""Build the reviewed seed list from the candidate list, the site check,
and the manual corrections found by research (2026-12-05).

Usage: python3 scripts/build_seed.py
Writes data/seed_companies.csv and data/excluded.csv.
"""
import csv

CHECKED = "2026-12-05"
CALC_2026 = "https://www.calcalistech.com/ctechnews/article/rkzb4e24bl"
CALC_2025 = "https://www.calcalistech.com/ctechnews/article/h1k11bgtije"

# Acquired and absorbed, or closed: removed from the list.
EXCLUDE = {
    "CyberArk": ("Acquired by Palo Alto Networks; site redirects to paloaltonetworks.com/idira", CALC_2025),
    "Astrix Security": ("Acquired by Cisco (2026); site redirects to cisco.com", CALC_2026),
    "Votiro": ("Site redirects to Menlo Security (acquired)", "https://votiro.com"),
    "Seraphic Security": ("Acquired by CrowdStrike (2026); site redirects to crowdstrike.com", CALC_2026),
    "LayerX": ("Acquired by Akamai (2026); site redirects to akamai.com", CALC_2026),
    "Apono": ("Acquired by 1Password (2026); site redirects to 1password.com", CALC_2026),
    "Entro Security": ("Acquired by SailPoint (2026); site redirects to sailpoint.com", CALC_2026),
    "Cyata": ("Acquired by Check Point (2026); site redirects to checkpoint.com", CALC_2026),
    "SAM Seamless Network": ("Acquired by Qualcomm (2026); site redirects to qualcomm.com", CALC_2026),
    "Cybereason": ("Acquired by LevelBlue (2025); site redirects to levelblue.com", CALC_2025),
    "Jit": ("Acquired by Torq (May 2026); team of ~30 folded into Torq", "https://torq.io/news/torq-acquires-jit/"),
    "Opus Security": ("Acquired by Orca Security (May 2025)", "https://orca.security/resources/press-releases/orca-security-acquires-opus-ai-cloud-remediation/"),
    "Oasis Security": ("Acquired by Cyera (2026)", CALC_2026),
    "Pillar Security": ("Acquired by Vanta (2026)", CALC_2026),
    "Finaro": ("Site redirects to shift4.com (acquired)", "https://finaro.com"),
    "Sproutt": ("Declared insolvency in 2024; site down", "https://coverager.com/sproutt-declares-insolvency/"),
    "Fordefi": ("Acquired by Paxos (Nov 2025)", "https://www.paxos.com/newsroom/paxos-acquires-fordefi-to-build-the-custody-infrastructure-layer-to-power-the-on-chain-economy"),
    "Zengo": ("Acquired by eToro (2026)", CALC_2026),
    "Namogoo": ("Site redirects to AB Tasty (acquired)", "https://namogoo.com"),
    "AdExtent": ("Website not reachable", "https://adextent.com"),
    "Viewbix": ("Website not reachable", "https://viewbix.com"),
}

# Field corrections: name -> dict of fields to overwrite.
FIX = {
    "Wing Security": {"name": "Wings (formerly Wing Security)", "website": "withwings.ai", "sub_sector": "AI agent security",
                      "one_line_description": "Finds AI agents across SaaS apps and limits what they can access.",
                      "notes": "Rebranded; old domain redirects to withwings.ai."},
    "ActiveFence": {"name": "Alice (formerly ActiveFence)", "website": "alice.io", "sub_sector": "AI safety",
                    "one_line_description": "Safety and security for AI applications (formerly trust & safety).",
                    "notes": "Rebranded; activefence.com redirects to alice.io. Borderline sector fit."},
    "Minute Media": {"name": "Minute (formerly Minute Media)", "website": "minutegroup.com",
                     "notes": "Rebranded; old domain redirects to minutegroup.com."},
    "Upstream Security": {"website": "upstream.io", "one_line_description": "Cybersecurity and data intelligence for vehicles and physical AI."},
    "Liquidity Group": {"name": "Liquidity", "website": "liquidity.com", "notes": "Rebranded from Liquidity Group."},
    "Obligo": {"website": "obligo.com"},
    "Riverside": {"website": "riverside.com"},
    "Melio": {"website": "melio.com"},
    "Kaltura": {"website": "corp.kaltura.com"},
    "Esh Bank": {"website": "esh.com", "confidence": "medium", "source_url": "https://en.globes.co.il/en/article-1001521719",
                 "notes": "Licensed digital bank; invite-only so far, public launch pending. Isracard deal collapsed in 2026."},
    "Balance": {"website": "getbalance.com", "notes": ""},
    "Wiz": {"notes": "Acquired by Google (closed Mar 2026); keeps the Wiz brand and Israeli R&D.",
            "source_url": "https://cloud.google.com/blog/products/identity-security/google-completes-acquisition-of-wiz"},
    "Armis": {"notes": "Acquired by ServiceNow (closed Apr 2026); Armis Centrix still sold as a standalone product.",
              "source_url": "https://newsroom.servicenow.com/press-releases/details/2026/ServiceNow-completes-Armis-acquisition-closing-the-gap-between-asset-visibility-and-cyber-risk/default.aspx"},
    "Upwind": {"confidence": "high", "notes": "Raised $400M Series C in Oct 2026; Datadog bid reported but not accepted.",
               "source_url": "https://israelrounds.com/2026"},
    "Varonis": {"confidence": "medium", "notes": "Proofpoint agreed to buy Varonis for $6.3B (2026); check if closed.", "source_url": CALC_2026},
    "Zenity": {"confidence": "medium", "notes": "F5 agreed to buy Zenity for $900M (2026); check if closed and absorbed.", "source_url": CALC_2026},
    "Payoneer": {"confidence": "medium", "notes": "Nuvei agreed to buy Payoneer for $2.75B (2026); still a major Israeli employer.", "source_url": CALC_2026},
    "Perion Network": {"notes": "Affle (India) agreed to buy Perion for $420M (2026); check status.", "source_url": CALC_2026},
    "Bluevine": {"confidence": "low", "notes": "Acquired by Valley National Bank for $340M (2026); check if Israeli R&D continues.", "source_url": CALC_2026},
    "Sapiens": {"source_url": CALC_2025},
    "Next Insurance": {"source_url": CALC_2025},
    "Island": {"notes": "HQ Dallas, R&D Tel Aviv. Raised $400M in Sep 2026."},
    "Cyera": {"notes": "Raised several large rounds in 2026; acquiring other Israeli startups (Oasis, Ryft)."},
    "AppsFlyer": {"notes": "Reported $1B growth round in Jun 2026."},
    "Fireblocks": {"notes": "HQ New York, R&D Tel Aviv. Raised $550M in Oct 2026."},
    "Fundbox": {"confidence": "medium", "notes": "Site live; now positioned as embedded financing for platforms."},
    "Feedvisor": {"confidence": "medium", "notes": "Site live, active product messaging (Agentis)."},
    "Leadspace": {"confidence": "medium", "notes": "Site live, active product messaging."},
    "Sett": {"source_url": "https://israelrounds.com/2026"},
}


def main():
    checks = {r["name"]: r for r in csv.DictReader(open("data/site_check.csv"))}
    rows = list(csv.DictReader(open("data/candidates.psv"), delimiter="|"))
    keep, excluded = [], []
    for r in rows:
        if r["name"] in EXCLUDE:
            reason, src = EXCLUDE[r["name"]]
            excluded.append({"name": r["name"], "sector": r["sector"], "reason": reason, "source_url": src})
            continue
        original_name = r["name"]
        r["source_url"] = "https://" + r["website"]
        r.update(FIX.get(original_name, {}))
        c = checks.get(original_name)
        live = c and (c["status"] in ("200", "403", "429") and not c["error"])
        tag = f"Site checked {CHECKED}: " + ("live" if live else "NOT reachable")
        r["notes"] = (r["notes"] + " " + tag).strip() if r.get("notes") else tag
        if not live:
            r["confidence"] = "low"
        keep.append(r)

    order = {"Marketing & Advertising Tech": 0, "Cybersecurity": 1, "Fintech": 2}
    keep.sort(key=lambda r: (order[r["sector"]], r["name"].lower()))
    cols = ["name", "website", "sector", "sub_sector", "city", "one_line_description", "source_url", "confidence", "notes"]
    with open("data/seed_companies.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(keep)
    with open("data/excluded.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "sector", "reason", "source_url"])
        w.writeheader()
        w.writerows(excluded)

    print(f"kept {len(keep)}, excluded {len(excluded)}")
    for s in order:
        sub = [r for r in keep if r["sector"] == s]
        by = {k: sum(r["confidence"] == k for r in sub) for k in ("high", "medium", "low")}
        print(f"  {s}: {len(sub)}  {by}")
    print("LOW:")
    for r in keep:
        if r["confidence"] == "low":
            print(f'  [{r["sector"][:4]}] {r["name"]}: {r["notes"]}')


if __name__ == "__main__":
    main()
