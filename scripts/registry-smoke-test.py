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
    ("ReBEC authorised XML snapshot", {"action": "rebec_snapshot"},
     lambda d: isinstance(d.get("raw"), str) and len(d["raw"]) > 1000 and "<" in d["raw"]),
]
passed = 0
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
health_req = urllib.request.Request(WORKER + "/health", headers={"Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
try:
    with urllib.request.urlopen(health_req, timeout=20) as response:
        health_data = json.loads(response.read(100_000).decode())
        health_ok = response.status == 200 and health_data.get("ok") is True and health_data.get("rebec") == "authenticated"
        health_detail = "authenticated ReBEC token; no secret value returned" if health_ok else json.dumps(health_data)[:400]
except Exception as error:
    health_ok = False
    health_detail = type(error).__name__ + ": " + str(error)[:300]
print(("PASS" if health_ok else "FAIL") + " | ReBEC authentication health | " + health_detail)
passed += int(health_ok)

for name, payload, validate in checks:
    req = urllib.request.Request(
        WORKER, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Origin": ORIGIN,
                 "Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            data = json.loads(response.read(22_000_001).decode())
            ok = response.status == 200 and validate(data)
            if name == "ReBEC authorised XML snapshot" and ok:
                import xml.etree.ElementTree as ET
                root = ET.fromstring(data["raw"])
                norm = lambda s: "".join(ch.lower() for ch in s if ch.isalnum())
                candidate_names = {"clinicaltrial", "clinicalstudy", "trial", "study", "record"}
                candidates = [node for node in root.iter() if norm(node.tag.split("}")[-1]) in candidate_names]
                parsed = 0
                for node in candidates:
                    leaves = {norm(el.tag.split("}")[-1]): (el.text or "").strip() for el in node.iter() if len(list(el)) == 0 and (el.text or "").strip()}
                    if any(leaves.get(k) for k in ("trialid", "registrationnumber", "primarysourceregister", "trialregistrationnumber", "id")) and any(leaves.get(k) for k in ("publictitle", "scientifictitle", "title")):
                        parsed += 1
                ok = parsed > 0
                detail = f"valid XML; {len(candidates)} candidate records; {parsed} records match the portal parser"
            else:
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
print(f"RESULT: {passed}/{len(public_checks) + len(checks) + 1} checks passed; ANZCTR remains pending authorisation.")
if passed != len(public_checks) + len(checks) + 1:
    raise SystemExit(1)
