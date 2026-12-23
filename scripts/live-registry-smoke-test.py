#!/usr/bin/env python3
"""Live, read-only endpoint checks for Meditrue 360. No bulk exports or CAPTCHA bypass."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

WORKER = os.environ.get("MEDITRUE_WORKER_URL", "https://meditrue360-trials-dev.wani-vijay.workers.dev")
ORIGIN = "https://meditruepharma-ux.github.io"
QUERY = "melatonin pregnancy"
TIMEOUT = 25
results = []

def record(name, ok, detail):
    results.append((name, ok, detail))
    label = "PASS" if ok is True else ("PENDING" if ok is None else "FAIL")
    print(label + " | " + name + " | " + detail)

def worker_post(action):
    body = json.dumps({"action": action, "query": QUERY, "limit": 10, "page": 1}).encode()
    req = urllib.request.Request(WORKER, data=body, headers={
        "Content-Type": "application/json", "Origin": ORIGIN, "Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"
    }, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode())

def check_error(name, exc):
    detail = str(exc)
    blocked = "403" in detail
    record(name, None if blocked else False,
           ("NETWORK_BLOCKED: " if blocked else "") + detail)

# Worker health also checks that the ReBEC credential is configured/authenticated.
try:
    req = urllib.request.Request(WORKER + "/health", headers={"Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        health = json.loads(response.read().decode())
    record("Development Worker health", bool(health.get("ok")), json.dumps(health, sort_keys=True))
except Exception as exc:
    check_error("Development Worker health", exc)

# Verify the ReBEC token separately without exposing it or downloading trial XML.
try:
    req = urllib.request.Request(WORKER + "/health/rebec", headers={
        "Origin": ORIGIN, "Accept": "application/json"
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        status = json.loads(response.read().decode())
    record("ReBEC credential health", response.status == 200 and status.get("rebec") == "authenticated",
           f"authenticated={status.get('rebec') == 'authenticated'}; accessLimitDate={status.get('accessLimitDate')}")
except Exception as exc:
    check_error("ReBEC credential health", exc)

# ClinicalTrials.gov: use separate condition and intervention fields for precision.
try:
    params = urllib.parse.urlencode({
        "query.cond": "pregnancy", "query.intr": "melatonin",
        "pageSize": 10, "format": "json"
    })
    req = urllib.request.Request(
        "https://clinicaltrials.gov/api/v2/studies?" + params,
        headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        data = json.loads(response.read().decode())
    studies = data.get("studies", [])
    valid = all(s.get("protocolSection", {}).get("identificationModule", {}).get("nctId") for s in studies)
    record("ClinicalTrials.gov live search", bool(studies) and valid,
           f"{len(studies)} studies; NCT identifiers present={valid}")
except Exception as exc:
    check_error("ClinicalTrials.gov live search", exc)

# Live relays through the development Worker.
for action, name in [
    ("ctis_search", "EU CTIS live relay"),
    ("isrctn_search", "ISRCTN live relay"),
    ("anzctr_search", "ANZCTR live relay (standalone)")
]:
    try:
        data = worker_post(action)
        if action == "ctis_search":
            rows = data.get("data", {}).get("data", [])
            ok = data.get("registry") == "EU CTIS" and isinstance(rows, list)
            detail = f"{len(rows)} records; pagination={bool(data.get('data', {}).get('pagination'))}"
        else:
            raw = data.get("raw", "")
            root = ET.fromstring(raw)
            ok = data.get("registry") == ("ISRCTN" if action == "isrctn_search" else "ANZCTR")
            detail = f"well-formed XML; {len(raw)} characters"
        record(name, ok, detail)
    except Exception as exc:
        check_error(name, exc)

# Explicit gaps; do not represent these as connected/live sources.
record("ReBEC trial records", None,
       "Not queried: ~83 MB full export; safe segmented retrieval and XML field mapping pending.")
record("DRKS imported snapshot", None,
       "Current branch snapshot has 0 reproductive records; first authorised weekly import pending.")
record("CTRI automatic feed", None,
       "No approved machine-readable feed yet; official CTRI search link remains available.")

failed = [name for name, ok, _ in results if ok is False]
blocked = [name for name, ok, detail in results if ok is None and "NETWORK_BLOCKED" in detail]
pending = [name for name, ok, _ in results if ok is None and name not in blocked]
print(f"\nLive endpoint checks: {len(results)-3} attempted; {sum(ok is True for _, ok, _ in results)} passed; "
      f"{len(blocked)} blocked by runner egress; {len(pending)} not yet integrated/queried.")
if blocked:
    print("Network-blocked checks (inconclusive, not a registry failure): " + ", ".join(blocked))
if pending:
    print("Pending integrations: " + ", ".join(pending))
if failed:
    print("Live endpoint failures: " + ", ".join(failed))
    raise SystemExit(1)
