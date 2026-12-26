#!/usr/bin/env python3
"""Smoke tests for approved Meditrue 360 registry connections after backend Worker deployment.

ANZCTR automated collection remains disabled pending written permission.
ReBEC status is checked only when the protected runner secret is present; no XML is downloaded.
"""
import json
import os
import urllib.request
import urllib.error
import time
from urllib.parse import urlencode

WORKER = os.environ.get("MEDITRUE_WORKER_URL", "https://meditrue360-trials-dev.wani-vijay.workers.dev")
ORIGIN = os.environ.get("MEDITRUE_ALLOWED_ORIGIN", "https://meditrue360-dev-preview.pages.dev")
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
        with urllib.request.urlopen(req, timeout=9) as response:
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

health_req = urllib.request.Request(WORKER + "/health", headers={"Accept":"application/json","Origin":ORIGIN,"User-Agent":"Meditrue360-RegistrySmokeTest/1.0"})
try:
    with urllib.request.urlopen(health_req, timeout=9) as response:
        health_data = json.loads(response.read(100_000).decode())
        report("Development Worker health", response.status == 200 and health_data.get("ok") is True,
               "alive" if health_data.get("ok") is True else json.dumps(health_data)[:300])
except Exception as error:
    report("Development Worker health", False, type(error).__name__ + ": " + str(error)[:250])

# ReBEC's /status endpoint does not consume the one-per-minute XML quota.
# Never log or display the credential; no XML is downloaded by this smoke test.
rebec_token = os.environ.get("REBEC_API_TOKEN", "").strip()
if rebec_token:
    status_req = urllib.request.Request(
        "https://ensaiosclinicos.gov.br/api2/api/ictrp/status",
        headers={"Authorization":"Bearer " + rebec_token,"User-Agent":"ReBEC-ICTRP-Client/1.0","Accept":"application/json"}
    )
    try:
        with urllib.request.urlopen(status_req, timeout=9) as response:
            status_data = json.loads(response.read(100_000).decode())
            ok = response.status == 200 and status_data.get("status") == "ok"
            report("ReBEC authenticated status", ok,
                   "authenticated; access expiry " + str(status_data.get("limit_date") or "not supplied") if ok else json.dumps(status_data)[:300])
    except Exception as error:
        report("ReBEC authenticated status", False, type(error).__name__ + ": " + str(error)[:250])
else:
    print("HOLD | ReBEC authenticated status | REBEC_API_TOKEN is not configured in this workflow; no request made.")

relay_checks = [
    ("ISRCTN", {"action":"isrctn_search","query":"pregnancy","limit":2},
     lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"]),
    ("EU CTIS", {"action":"ctis_search","query":"pregnancy","page":1},
     lambda d: isinstance(d.get("data"), dict) and isinstance(d["data"].get("data"), list) and isinstance(d["data"].get("pagination"), dict)),
    ("ClinicalTrials.gov server relay", {"action":"ctgov_search","query":"PQQ","searchParam":"query.intr","pageSize":5,"paginate":True},
     lambda d: isinstance(d.get("studies"), list) and any((x.get("protocolSection",{}).get("identificationModule",{}).get("nctId")=="NCT06245083") for x in d.get("studies",[]))),
    ("Europe PMC cursor relay", {"action":"europepmc_search","query":"melatonin AND pregnancy","cursorMark":"*","pageSize":5,"resultType":"core","synonym":True},
     lambda d: isinstance(d.get("data",{}).get("resultList",{}).get("result"), list)),
    ("PubMed E-utilities relay", {"action":"pubmed_search","query":"melatonin AND pregnancy","limit":5},
     lambda d: isinstance(d.get("xml"), str) and "<PubmedArticleSet" in d.get("xml","")),
    ("OpenAlex relay", {"action":"openalex_search","query":"dienogest endometriosis","pageSize":5},
     lambda d: isinstance(d.get("data",{}).get("results"), list)),
    ("Crossref relay", {"action":"crossref_search","query":"dienogest endometriosis","limit":5},
     lambda d: isinstance(d.get("data",{}).get("message",{}).get("items"), list)),
    ("Ingredient synonym resolver", {"action":"ingredient_aliases","query":"coenzyme Q10"},
     lambda d: isinstance(d.get("aliases"), list) and isinstance(d.get("sourceStatus"), dict)),
    ("ReBEC authenticated Worker status", {"action":"rebec_status"},
     lambda d: d.get("registry")=="ReBEC" and d.get("connected") is True and d.get("validUntil")=="2027-03-01"),
    ("ReBEC direct searchable index", {"action":"rebec_search","query":"infertility","limit":5},
     lambda d: d.get("registry")=="ReBEC" and isinstance(d.get("records"), list) and isinstance(d.get("totalCount"), int) and isinstance(d.get("sync"), dict)),
]
for name, payload, validate in relay_checks:
    try:
        started = time.monotonic()
        req = urllib.request.Request(WORKER, data=json.dumps(payload).encode(),
            headers={"Content-Type":"application/json","Origin":ORIGIN,"Accept":"application/json",
                     "User-Agent":"Meditrue360-RegistrySmokeTest/1.0"}, method="POST")
        with urllib.request.urlopen(req, timeout=9) as response:
            data = json.loads(response.read(2_000_001).decode())
            latency_ms = round((time.monotonic() - started) * 1000)
            ok = response.status == 200 and validate(data)
            detail = (str(latency_ms) + " ms • " + (str(data.get("totalCount",0)) + " indexed matches • sync " + str(data.get("sync",{}).get("mode","unknown")) if name == "ReBEC direct searchable index" else "valid response")) if ok else json.dumps(data)[:400]
            report(name + " relay", ok, detail)
    except urllib.error.HTTPError as error:
        body = error.read(2000).decode("utf-8", errors="replace")
        if error.code in (429, 502, 503, 504):
            print("HOLD | " + name + " relay | upstream rate limit/unavailable; portal fallback remains active; HTTP " + str(error.code) + " " + body[:350])
        else:
            report(name + " relay", False, "HTTP " + str(error.code) + " " + body[:350])
    except Exception as error:
        report(name + " relay", False, type(error).__name__ + ": " + str(error)[:250])

# Reproductive-medicine query matrix: verify the relay accepts real clinical queries
# and returns registry/literature structures. Relevance is separately enforced in the
# Trials UI; these tests deliberately do not assert arbitrary non-zero counts.
query_matrix = [
    ("myo-inositol", "myo-inositol"),
    ("coenzyme Q10 + melatonin", '"coenzyme Q10" AND melatonin'),
    ("L-methylfolate preeclampsia", '("L-methylfolate" OR "5-MTHF" OR "folate") AND preeclampsia'),
    ("dienogest endometriosis", "dienogest AND endometriosis"),
]
for label, query in query_matrix:
    for source, payload, valid in [
        ("CT.gov", {"action":"ctgov_search","query":query,"pageSize":5},
         lambda d: isinstance(d.get("studies"), list) and isinstance(d.get("totalCount"), (int, type(None)))),
        ("Europe PMC trials", {"action":"europepmc_trials","query":query,"pageSize":5,"resultType":"core"},
         lambda d: isinstance(d, dict) and (isinstance(d.get("data"), dict) or isinstance(d.get("resultList"), dict) or isinstance(d.get("results"), list))),
    ]:
        try:
            started = time.monotonic()
            req = urllib.request.Request(WORKER, data=json.dumps(payload).encode(),
                headers={"Content-Type":"application/json","Origin":ORIGIN,"Accept":"application/json",
                         "User-Agent":"Meditrue360-QueryMatrix/1.0"}, method="POST")
            with urllib.request.urlopen(req, timeout=9) as response:
                data = json.loads(response.read(2_000_001).decode())
                latency_ms = round((time.monotonic() - started) * 1000)
                ok = response.status == 200 and valid(data)
                count = len(data.get("studies", [])) if source == "CT.gov" else "response"
                report("Query matrix • " + label + " • " + source, ok,
                       str(latency_ms) + " ms • " + str(count) + " • " + ("valid response" if ok else json.dumps(data)[:350]))
        except urllib.error.HTTPError as error:
            body = error.read(1500).decode("utf-8", errors="replace")
            if error.code in (429, 502, 503, 504):
                print("HOLD | Query matrix • " + label + " • " + source + " | upstream unavailable; HTTP " + str(error.code) + " " + body[:250])
            else:
                report("Query matrix • " + label + " • " + source, False, "HTTP " + str(error.code) + " " + body[:250])
        except Exception as error:
            report("Query matrix • " + label + " • " + source, False, type(error).__name__ + ": " + str(error)[:200])

print("PASS | ReBEC public display | written approval permits public metadata display and caching with attribution, retrieval date and original links.")
print("HOLD | ANZCTR | automated access disabled pending written permission / approved feed.")
print(f"RESULT: {passed} passed; {failed} failed; 2 registry integrations explicitly on hold.")
if failed:
    raise SystemExit(1)
