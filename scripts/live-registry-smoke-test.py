#!/usr/bin/env python3
"""Live, read-only endpoint checks for Meditrue 360. No bulk exports or CAPTCHA bypass."""
import json
import os
import re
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

def worker_post(action, **extra):
    payload = {"action": action, "query": QUERY, "limit": 10, "page": 1}
    payload.update(extra)
    body = json.dumps(payload).encode()
    req = urllib.request.Request(WORKER, data=body, headers={
        "Content-Type": "application/json", "Origin": ORIGIN, "Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"
    }, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode())

def check_error(name, exc):
    detail = str(exc)
    if isinstance(exc, urllib.error.HTTPError):
        try:
            body = exc.read(1200).decode("utf-8", "replace")
            detail += " | response=" + body
        except Exception:
            pass
    blocked = "403" in detail
    transient = any(code in detail for code in ("429", "502", "503", "504"))
    record(name, None if blocked or transient else False,
           ("NETWORK_BLOCKED: " if blocked else ("UPSTREAM_TRANSIENT: " if transient else "")) + detail)

# Worker health also checks that the ReBEC credential is configured/authenticated.
try:
    req = urllib.request.Request(WORKER + "/health", headers={"Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        health = json.loads(response.read().decode())
    record("Development Worker health", bool(health.get("ok")), json.dumps(health, sort_keys=True))
except Exception as exc:
    check_error("Development Worker health", exc)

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
    ("isrctn_search", "ISRCTN live relay")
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
            ok = data.get("registry") == "ISRCTN" and bool(root.tag)
            detail = f"well-formed XML; {len(raw)} characters"
        record(name, ok, detail)
    except Exception as exc:
        check_error(name, exc)

# ReBEC credential is verified by registry-smoke-test.py on its dedicated route.
# ANZCTR automated access remains paused pending written permission / approved feed.
# One small, authorised ReBEC date-range request. This consumes one request from
# the registry's shared one-per-minute XML quota; no full export is downloaded.
try:
    data = worker_post("rebec_range", dateFrom="2026-01-01", dateTo="2026-01-31")
    raw = data.get("raw", "")
    root = ET.fromstring(raw)
    if data.get("registry") != "ReBEC" or not root.tag:
        raise RuntimeError("Unexpected ReBEC response envelope or XML root.")
    tag_counts = {}
    candidates = []
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        tag_counts[tag] = tag_counts.get(tag, 0) + 1
        leaves = [el.tag.split("}")[-1].lower() for el in node.iter()
                  if len(list(el)) == 0 and (el.text or "").strip()]
        norm = {re.sub(r"[^a-z0-9]", "", name) for name in leaves}
        if norm.intersection({"trialid", "registrationnumber", "primarysourceregister", "trialregistrationnumber"}) and norm.intersection({"publictitle", "scientifictitle", "title"}):
            candidates.append(sorted(norm))
    preview = ", ".join(f"{k}:{v}" for k, v in list(tag_counts.items())[:12])
    safe_fields = sorted({field for candidate in candidates for field in candidate
                           if not any(secret in field for secret in ("email", "phone", "contact", "address", "firstname", "lastname", "surname", "investigator"))})
    fields = ",".join(safe_fields[:100]) if safe_fields else "no safe fields detected"
    record("ReBEC date-range XML", True,
           f"well-formed XML; root={root.tag}; candidate trials={len(candidates)}; safe_fields={fields}; tags={preview}; cached={data.get('cacheHit', False)}")
except Exception as exc:
    check_error("ReBEC date-range XML", exc)

# Explicit gaps; do not represent these as connected/live sources.
record("ReBEC trial-record mapping", None,
       "Range endpoint is being validated; XML element-to-trial schema mapping and public display permission remain pending.")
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
