#!/usr/bin/env python3
"""Smoke tests for approved live registry relays.

ANZCTR's published website terms prohibit unauthorised third-party software
from collecting data. Automated ANZCTR probing is intentionally disabled
until the registry grants written permission or provides an approved feed.
"""
import json, os, urllib.request, urllib.error
from urllib.parse import urlencode

WORKER = os.environ.get("REPROLENS_WORKER_URL", "https://meditrue360-trials-dev.wani-vijay.workers.dev")
ORIGIN = os.environ.get("REPROLENS_ALLOWED_ORIGIN", "https://meditruepharma-ux.github.io")

checks = [
    ("ISRCTN", {"action": "isrctn_search", "query": "pregnancy", "limit": 2},
     lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"]),
    ("EU CTIS", {"action": "ctis_search", "query": "pregnancy", "page": 1},
     lambda d: isinstance(d.get("data"), dict)
     and isinstance(d["data"].get("data"), list)
     and isinstance(d["data"].get("pagination"), dict)),
    ("ReBEC authorised XML feed", {"action": "rebec_search", "query": "pregnancy"},
     lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"] and "RBR" in d["raw"]),
    ("Semantic Scholar", {"action": "semantic_scholar_search", "query": "PCOS infertility", "limit": 3},
     lambda d: isinstance(d.get("data", {}).get("data"), list)),
]
passed = 0
public_checks = [
    ("ClinicalTrials.gov API v2",
     "https://clinicaltrials.gov/api/v2/studies?" + urlencode({"query.term":"pregnancy","format":"json","pageSize":2}),
     lambda d: isinstance(d.get("studies"), list)),
    ("Europe PMC",
     "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urlencode({"query":"pregnancy","format":"json","pageSize":2,"resultType":"core"}),
     lambda d: isinstance(d.get("resultList", {}).get("result"), list)),
    ("OpenAlex",
     "https://api.openalex.org/works?" + urlencode({"search":"pregnancy","per-page":2}),
     lambda d: isinstance(d.get("results"), list)),
    ("NIH DSLD ingredient-group factsheet API",
     "https://api.ods.od.nih.gov/dsld/v9/ingredient-groups/?" + urlencode({"method":"factsheet","term":"Folic Acid","size":10}),
     lambda d: isinstance(d.get("hits"), list)
     and all(isinstance(hit, dict) and isinstance(hit.get("_source", {}), dict) for hit in d.get("hits", []))),
]
for name, url, validate in public_checks:
    req = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            data = json.loads(response.read(2_000_001).decode())
            ok = response.status == 200 and validate(data)
            detail = "valid response" if ok else json.dumps(data)[:500]
    except Exception as error:
        ok = False
        detail = f"{type(error).__name__}: {str(error)[:400]}"
    print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}")
    passed += int(ok)

for name, payload, validate in checks:
    req = urllib.request.Request(
        WORKER, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Origin": ORIGIN,
                 "Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"},
        method="POST")
    try:
        timeout = 150 if name == "ReBEC authorised XML feed" else 25
        max_bytes = 8_000_001 if name == "ReBEC authorised XML feed" else 2_000_001
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read(max_bytes).decode())
            ok = response.status == 200 and validate(data)
            detail = "valid response" if ok else json.dumps(data)[:500]
    except urllib.error.HTTPError as error:
        body = error.read(1000).decode("utf-8", "replace")
        ok = False
        detail = f"HTTP {error.code}; cf-ray={error.headers.get('cf-ray', '')}; body={body[:500]}"
    except Exception as error:
        ok = False
        detail = f"{type(error).__name__}: {str(error)[:400]}"
    print(f"{'PASS' if ok else 'FAIL'} | {name} relay | {detail}")
    passed += int(ok)

print("HOLD | ANZCTR | automated access disabled pending written permission / approved feed")
print(f"RESULT: {passed}/8 public and approved API checks passed; ANZCTR is explicitly pending authorisation.")
if passed != 8:
    raise SystemExit(1)
