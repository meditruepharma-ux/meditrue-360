#!/usr/bin/env python3
"""Smoke tests for approved public indexes and development registry relays.

ANZCTR automation remains disabled pending written permission. ReBEC access and public metadata reuse are explicitly authorised in writing until 2027-03-01. ReBEC and
Semantic Scholar are probed as optional sources because both apply strict
shared rate limits; 429/timeouts are reported as HOLD, never as PASS.
"""
import json, os, urllib.request, urllib.error
from urllib.parse import urlencode

# Validate the same production relay used by the doctor-facing Trials portal.
# Legacy environment-variable names remain accepted for existing workflow overrides.
WORKER = os.environ.get(
    "MEDITRUE_TRIALS_API_URL",
    os.environ.get("REPROLENS_WORKER_URL", "https://meditrue360-trials-api.wani-vijay.workers.dev"),
)
ORIGIN = os.environ.get(
    "MEDITRUE_PORTAL_ORIGIN",
    os.environ.get("REPROLENS_ALLOWED_ORIGIN", "https://360.meditrue.in"),
)

core_checks = [
    ("EU CTIS", {"action": "ctis_search", "query": "pregnancy", "page": 1},
     lambda d: isinstance(d.get("data"), dict)
     and isinstance(d["data"].get("data"), list)
     and isinstance(d["data"].get("pagination"), dict)),
]
optional_checks = [
    ("ISRCTN", {"action": "isrctn_search", "query": "pregnancy", "limit": 2},
     lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"]),
    ("ReBEC authorised XML feed", {"action": "rebec_search", "query": "pregnancy"},
     lambda d: (isinstance(d.get("raw"), str) and "<" in d["raw"] and "RBR" in d["raw"]) or (d.get("sourceMode") == "bulk-sync" and isinstance(d.get("records"), list) and len(d["records"]) > 0 and all(isinstance(r, dict) and r.get("registryId") and r.get("title") for r in d["records"][:5]))),
    ("Semantic Scholar", {"action": "semantic_scholar_search", "query": "PCOS infertility", "limit": 3},
     lambda d: isinstance(d.get("data", {}).get("data"), list)),
]
optional_public_checks = [
    ("OpenAlex", "https://api.openalex.org/works?" + urlencode({"search":"pregnancy","per-page":2}),
     lambda d: isinstance(d.get("results"), list)),
]
passed = 0
optional_holds = 0
optional_failures = 0

public_checks = [
    ("ClinicalTrials.gov API v2",
     "https://clinicaltrials.gov/api/v2/studies?" + urlencode({"query.term":"pregnancy","format":"json","pageSize":2}),
     lambda d: isinstance(d.get("studies"), list)),
    ("Europe PMC",
     "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urlencode({"query":"pregnancy","format":"json","pageSize":2,"resultType":"core"}),
     lambda d: isinstance(d.get("resultList", {}).get("result"), list)),
    ("NIH DSLD ingredient-group factsheet API",
     "https://api.ods.od.nih.gov/dsld/v9/ingredient-groups/?" + urlencode({"method":"factsheet","term":"Folic Acid","size":10}),
     lambda d: isinstance(d.get("hits"), list)
     and all(isinstance(hit, dict) and isinstance(hit.get("_source", {}), dict) for hit in d.get("hits", []))),
]

def post_check(name, payload, validate, timeout=25, max_bytes=2_000_001):
    req = urllib.request.Request(
        WORKER, data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json","Origin":ORIGIN,
                 "Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"},
        method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.loads(response.read(max_bytes).decode())
        ok = response.status == 200 and validate(data)
        return ok, "valid response" if ok else json.dumps(data)[:500]

for name, url, validate in public_checks:
    req = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            data = json.loads(response.read(2_000_001).decode())
            ok = response.status == 200 and validate(data)
            detail = "valid response" if ok else json.dumps(data)[:500]
    except urllib.error.HTTPError as error:
        ok = False
        detail = f"HTTP {error.code}: {error.read(500).decode('utf-8','replace')}"
    except Exception as error:
        ok = False
        detail = f"{type(error).__name__}: {str(error)[:400]}"
    print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}")
    passed += int(ok)

for name, payload, validate in core_checks:
    try:
        ok, detail = post_check(name, payload, validate)
    except Exception as error:
        ok = False
        detail = f"{type(error).__name__}: {str(error)[:400]}"
    print(f"{'PASS' if ok else 'FAIL'} | {name} relay | {detail}")
    passed += int(ok)

for name, url, validate in optional_public_checks:
    try:
        req = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
        with urllib.request.urlopen(req, timeout=25) as response:
            data = json.loads(response.read(2_000_001).decode())
            if response.status == 200 and validate(data):
                print(f"PASS | {name} | valid response")
            else:
                print(f"FAIL | {name} | invalid response")
                optional_failures += 1
    except urllib.error.HTTPError as error:
        if error.code in (429, 502, 503, 504):
            print(f"HOLD | {name} | provider temporarily rate-limited/unavailable (HTTP {error.code})")
            optional_holds += 1
        else:
            print(f"FAIL | {name} | HTTP {error.code}")
            optional_failures += 1
    except Exception as error:
        print(f"HOLD | {name} | {type(error).__name__}: {str(error)[:250]}")
        optional_holds += 1

for name, payload, validate in optional_checks:
    try:
        timeout = 150 if name == "ReBEC authorised XML feed" else 25
        max_bytes = 8_000_001 if name == "ReBEC authorised XML feed" else 2_000_001
        ok, detail = post_check(name, payload, validate, timeout, max_bytes)
        if ok:
            print(f"PASS | {name} relay | {detail}")
        else:
            print(f"FAIL | {name} relay | {detail}")
            optional_failures += 1
    except urllib.error.HTTPError as error:
        body = error.read(1000).decode("utf-8", "replace")
        if error.code in (429, 502, 503, 504) or "HTTP 429" in body:
            print(f"HOLD | {name} relay | provider rate limit (HTTP 429)")
            optional_holds += 1
        elif name == "ReBEC authorised XML feed" and "REBEC_RANGE_TOO_LARGE" in body:
            print(f"HOLD | {name} relay | feed exceeds safe response size; segmented retrieval is required")
            optional_holds += 1
        else:
            print(f"FAIL | {name} relay | HTTP {error.code}; {body[:300]}")
            optional_failures += 1
    except TimeoutError:
        print(f"HOLD | {name} relay | provider response timed out")
        optional_holds += 1
    except Exception as error:
        print(f"FAIL | {name} relay | {type(error).__name__}: {str(error)[:300]}")
        optional_failures += 1

print("HOLD | ANZCTR | automated access disabled pending written permission / approved feed")
print(f"RESULT: {passed}/4 core checks passed; optional provider holds: {optional_holds}; optional failures: {optional_failures}.")
if passed != 4 or optional_failures:
    raise SystemExit(1)
