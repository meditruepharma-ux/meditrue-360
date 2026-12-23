#!/usr/bin/env python3
"""Smoke tests for public/authorised Meditrue 360 registry connections.

ANZCTR automated collection remains disabled pending written permission.
ReBEC authentication is checked without downloading its oversized full XML feed.
"""
import json
import os
import urllib.request
import urllib.error
from urllib.parse import urlencode

WORKER = os.environ.get("REPROLENS_WORKER_URL", "https://meditrue360-trials-dev.wani-vijay.workers.dev")
ORIGIN = os.environ.get("REPROLENS_ALLOWED_ORIGIN", "https://meditruepharma-ux.github.io")
passed = 0
failed = 0

def report(name, ok, detail):
    global passed, failed
    print(("PASS" if ok else "FAIL") + " | " + name + " | " + detail)
    passed += int(ok)
    failed += int(not ok)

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
for name, url, validate in public_checks:
    try:
        req = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
        with urllib.request.urlopen(req, timeout=25) as response:
            data = json.loads(response.read(2_000_001).decode())
            ok = response.status == 200 and validate(data)
            report(name, ok, "valid response" if ok else json.dumps(data)[:400])
    except urllib.error.HTTPError as error:
        if name == "OpenAlex" and error.code == 429:
            print("HOLD | " + name + " | upstream rate limit; no failure counted")
        else:
            report(name, False, "HTTP " + str(error.code))
    except Exception as error:
        report(name, False, type(error).__name__ + ": " + str(error)[:300])

health_req = urllib.request.Request(WORKER + "/health/rebec", headers={"Accept":"application/json","Origin":ORIGIN,"User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
try:
    with urllib.request.urlopen(health_req, timeout=20) as response:
        health_data = json.loads(response.read(100_000).decode())
        health_ok = response.status == 200 and health_data.get("ok") is True and health_data.get("rebec") == "authenticated"
        report("ReBEC authentication health", health_ok, "authenticated; secret value not exposed" if health_ok else json.dumps(health_data)[:300])
except Exception as error:
    report("ReBEC authentication health", False, type(error).__name__ + ": " + str(error)[:250])

relay_checks = [
    ("ISRCTN", {"action":"isrctn_search","query":"pregnancy","limit":2},
     lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"]),
    ("EU CTIS", {"action":"ctis_search","query":"pregnancy","page":1},
     lambda d: isinstance(d.get("data"), dict) and isinstance(d["data"].get("data"), list) and isinstance(d["data"].get("pagination"), dict)),
]
for name, payload, validate in relay_checks:
    try:
        req = urllib.request.Request(WORKER, data=json.dumps(payload).encode(),
            headers={"Content-Type":"application/json","Origin":ORIGIN,"Accept":"application/json",
                     "User-Agent":"Meditrue360-RegistrySmokeTest/1.0"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read(2_000_001).decode())
            ok = response.status == 200 and validate(data)
            report(name + " relay", ok, "valid response" if ok else json.dumps(data)[:400])
    except urllib.error.HTTPError as error:
        report(name + " relay", False, "HTTP " + str(error.code))
    except Exception as error:
        report(name + " relay", False, type(error).__name__ + ": " + str(error)[:250])

print("HOLD | ReBEC XML | authentication is verified; full export is ~83 MB and segmented retrieval is pending.")
print("HOLD | ANZCTR | automated access disabled pending written permission / approved feed.")
print(f"RESULT: {passed} passed; {failed} failed; 2 registry integrations explicitly on hold.")
if failed:
    raise SystemExit(1)
