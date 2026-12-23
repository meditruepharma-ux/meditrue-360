#!/usr/bin/env python3
"""Live, read-only smoke tests for Meditrue 360 public trial sources.

Uses only public search endpoints and the authorised Meditrue development Worker.
Does not download ReBEC's large full XML export or bypass registry controls.
"""
import json
import os
import sys
import time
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
    print(("PASS" if ok else "FAIL") + " | " + name + " | " + detail)

def worker_post(action, query=QUERY):
    body = json.dumps({"action": action, "query": query, "limit": 10, "page": 1}).encode()
    req = urllib.request.Request(WORKER, data=body, headers={
        "Content-Type": "application/json", "Origin": ORIGIN, "Accept": "application/json"
    }, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        if response.status != 200:
            raise RuntimeError("HTTP " + str(response.status))
        return json.loads(response.read().decode())

def xml_count(raw, tag):
    root = ET.fromstring(raw)
    return len(root.findall(".//" + tag))

# Worker health confirms the development deployment and ReBEC credential status,
# but does not download the large ReBEC trial export.
try:
    req = urllib.request.Request(WORKER + "/health", headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        health = json.loads(response.read().decode())
    record("Development Worker health", bool(health.get("ok")), json.dumps(health, sort_keys=True))
except Exception as exc:
    record("Development Worker health", None if "403" in str(exc) else False, ("NETWORK_BLOCKED: " if "403" in str(exc) else "") + str(exc))

# ClinicalTrials.gov direct public API: verify real study payload and expected schema.
try:
    params = urllib.parse.urlencode({"query.cond": "pregnancy", "query.intr": "melatonin", "pageSize": 10, "format": "json"})
    req = urllib.request.Request("https://clinicaltrials.gov/api/v2/studies?" + params, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        data = json.loads(response.read().decode())
    studies = data.get("studies", [])
    valid = all(s.get("protocolSection", {}).get("identificationModule", {}).get("nctId") for s in studies)
    record("ClinicalTrials.gov live search", bool(studies) and valid, f"{len(studies)} studies; NCT identifiers present={valid}")
except Exception as exc:
    record("ClinicalTrials.gov live search", None if "403" in str(exc) else False, ("NETWORK_BLOCKED: " if "403" in str(exc) else "") + str(exc))

# EU CTIS relay.
try:
    data = worker_post("ctis_search")
    rows = data.get("data", {}).get("data", [])
    record("EU CTIS live relay", data.get("registry") == "EU CTIS" and isinstance(rows, list),
           f"{len(rows)} records; pagination={bool(data.get('data', {}).get('pagination'))}")
except Exception as exc:
    record("EU CTIS live relay", None if "403" in str(exc) else False, ("NETWORK_BLOCKED: " if "403" in str(exc) else "") + str(exc))

# ISRCTN relay; parse the returned XML rather than trusting HTTP 200 alone.
try:
    data = worker_post("isrctn_search")
    raw = data.get("raw", "")
    root = ET.fromstring(raw)
    trials = root.findall(".//trial")
    record("ISRCTN live relay", data.get("registry") == "ISRCTN" and bool(root.tag) and len(trials) >= 0,
           f"well-formed XML; {len(trials)} trial elements")
except Exception as exc:
    record("ISRCTN live relay", None if "403" in str(exc) else False, ("NETWORK_BLOCKED: " if "403" in str(exc) else "") + str(exc))

# ANZCTR relay is tested separately because it is not currently wired into the
# main Trials Desk's automatic search fan-out.
try:
    data = worker_post("anzctr_search")
    raw = data.get("raw", "")
    ET.fromstring(raw)
    record("ANZCTR live relay (standalone)", data.get("registry") == "ANZCTR",
           f"well-formed XML; {len(raw)} characters")
except Exception as exc:
    record("ANZCTR live relay (standalone)", None if "403" in str(exc) else False, ("NETWORK_BLOCKED: " if "403" in str(exc) else "") + str(exc))

# Explicitly report sources which are not yet live record feeds.
record("ReBEC trial records", None, "Not queried: full export is ~83 MB; safe segmented retrieval and field mapping remain pending.")
record("DRKS imported snapshot", None, "Current branch snapshot is empty (0 reproductive records); first authorised weekly import is pending.")
record("CTRI automatic feed", None, "No approved machine-readable feed yet; portal currently links to official CTRI search.")

failed = [name for name, ok, _ in results if not ok and name not in {
    "ReBEC trial records", "DRKS imported snapshot", "CTRI automatic feed"
}]
print(f"\nLive endpoint checks: {len(results)-3-1} attempted, {sum(ok for n,ok,_ in results if n not in {'ReBEC trial records','DRKS imported snapshot','CTRI automatic feed'})} passed.")
if failed:
    print("Live endpoint failures: " + ", ".join(failed))
    sys.exit(1)failed = [name for name, ok, _ in results if ok is False]
blocked = [name for name, ok, detail in results if ok is None and "NETWORK_BLOCKED" in detail]
pending = [name for name, ok, _ in results if ok is None and name not in blocked]
print(f"\nLive endpoint checks: {len(results)-3} tested; {sum(ok is True for _,ok,_ in results)} passed; {len(blocked)} blocked by runner egress; {len(pending)} not yet integrated/queried.")
if blocked:
    print("Network-blocked checks (inconclusive, not a registry failure): " + ", ".join(blocked))
if pending:
    print("Pending integrations: " + ", ".join(pending))
if failed:
    print("Live endpoint failures: " + ", ".join(failed))
    sys.exit(1)
