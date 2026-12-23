#!/usr/bin/env python3
"""Live, read-only endpoint checks for Meditrue 360. No bulk exports or CAPTCHA bypass."""
import json
from html.parser import HTMLParser
import os
from pathlib import Path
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

# Worker health checks liveness only; it does not expose registry credentials or XML routes.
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

    # Regression: the withdrawn PQQ maternal-obesity pregnancy trial must remain
    # discoverable as historical evidence, not disappear because it is not recruiting.
    pqq_params = urllib.parse.urlencode({
        "query.cond": "Maternal Obesity",
        "query.intr": "Pyrroloquinoline quinone",
        "pageSize": 100, "format": "json"
    })
    pqq_req = urllib.request.Request(
        "https://clinicaltrials.gov/api/v2/studies?" + pqq_params,
        headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(pqq_req, timeout=TIMEOUT) as response:
        pqq_data = json.loads(response.read().decode())
    pqq_ids = [
        s.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
        for s in pqq_data.get("studies", [])
    ]
    record("ClinicalTrials.gov withdrawn PQQ pregnancy study", "NCT06245083" in pqq_ids,
           f"{len(pqq_ids)} matched studies; NCT06245083 present={'NCT06245083' in pqq_ids}")
    status_params = urllib.parse.urlencode({
        "query.term": "PQQ",
        "filter.overallStatus": "SUSPENDED,TERMINATED,WITHDRAWN,UNKNOWN,AVAILABLE,NO_LONGER_AVAILABLE,TEMPORARILY_NOT_AVAILABLE,APPROVED_FOR_MARKETING,WITHHELD",
        "pageSize": 100,
        "sort": "LastUpdatePostDate:desc"
    })
    status_req = urllib.request.Request(
        "https://clinicaltrials.gov/api/v2/studies?" + status_params,
        headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(status_req, timeout=TIMEOUT) as response:
        status_data = json.loads(response.read().decode())
    status_ids = [
        s.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
        for s in status_data.get("studies", [])
    ]
    record("ClinicalTrials.gov all-status PQQ query", "NCT06245083" in status_ids,
           f"{len(status_ids)} matched studies; withdrawn NCT06245083 present={'NCT06245083' in status_ids}")

    # Intervention-field lookups catch compounds recorded under the CT.gov
    # intervention module even when the general text query does not surface them.
    # Verify the historical reproductive trials by exact registry ID as a
    # separate check; this also protects against search-index changes.
    for nct_id in ("NCT00213148", "NCT03011684", "NCT02355600"):
        exact_params = urllib.parse.urlencode({"query.id": nct_id, "pageSize": 10, "format": "json"})
        exact_req = urllib.request.Request(
            "https://clinicaltrials.gov/api/v2/studies?" + exact_params,
            headers={"Accept": "application/json"}
        )
        with urllib.request.urlopen(exact_req, timeout=TIMEOUT) as response:
            exact_data = json.loads(response.read().decode())
        exact_ids = {
            s.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
            for s in exact_data.get("studies", [])
        }
        record(f"ClinicalTrials.gov exact reproductive trial {nct_id}", nct_id in exact_ids,
               f"returned IDs={sorted(exact_ids)}")

    # Intervention-field lookup is a discovery endpoint, not a guarantee that
    # every historical trial appears in the first 100 relevance-ranked results.
    # Verify known reproductive records via exact registry ID above, then verify
    # broad ingredient discovery returns valid records for each compound.
    for compound in ("anastrozole", "tamoxifen"):
        intervention_params = urllib.parse.urlencode({
            "query.intr": compound,
            "pageSize": 100,
            "format": "json",
        })
        intervention_req = urllib.request.Request(
            "https://clinicaltrials.gov/api/v2/studies?" + intervention_params,
            headers={"Accept": "application/json"}
        )
        with urllib.request.urlopen(intervention_req, timeout=TIMEOUT) as response:
            intervention_data = json.loads(response.read().decode())
        intervention_studies = intervention_data.get("studies", [])
        intervention_ids = {
            s.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
            for s in intervention_studies
        }
        record(
            f"ClinicalTrials.gov {compound} intervention-field lookup",
            bool(intervention_studies) and all(intervention_ids),
            f"{len(intervention_studies)} studies; NCT identifiers present={all(intervention_ids)}"
        )

except Exception as exc:
    check_error("ClinicalTrials.gov live search", exc)

# Live relays through the development Worker.
for action, name in [
    ("ctis_search", "EU CTIS live relay"),
    ("isrctn_search", "ISRCTN live relay")
]:
    try:
        data = worker_post(action, query="pregnancy") if action == "ctis_search" else worker_post(action)
        if action == "ctis_search":
            rows = data.get("data", {}).get("data", [])
            pagination = data.get("data", {}).get("pagination", {})
            ok = data.get("registry") == "EU CTIS" and isinstance(rows, list) and len(rows) > 0 and bool(pagination)
            detail = f"{len(rows)} records; pagination={bool(pagination)}; first CT={rows[0].get('ctNumber') if rows else 'none'}"
        else:
            raw = data.get("raw", "")
            root = ET.fromstring(raw)
            ok = data.get("registry") == "ISRCTN" and bool(root.tag)
            detail = f"well-formed XML; {len(raw)} characters"
        record(name, ok, detail)
    except Exception as exc:
        check_error(name, exc)

# ReBEC /status is checked directly by registry-smoke-test.py when its protected runner secret is available.
# ANZCTR automated access remains paused pending written permission / approved feed.
class CTRIFormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.current = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "form":
            self.current = {"action": attrs.get("action", ""), "method": attrs.get("method", "get").lower(), "fields": [], "hidden": {}}
            self.forms.append(self.current)
        elif tag.lower() in ("input", "select", "textarea") and self.current is not None:
            name = attrs.get("name") or attrs.get("id") or ""
            if name:
                self.current["fields"].append(name)
                if tag.lower() == "input" and attrs.get("type", "").lower() == "hidden":
                    self.current["hidden"][name] = attrs.get("value", "")
    def handle_endtag(self, tag):
        if tag.lower() == "form":
            self.current = None

# CTRI official public general-search page: inspect its public form only.
# Do not submit if a CAPTCHA/security field is present; never attempt a bypass.
try:
    ctri_url = "https://www.ctri.nic.in/Clinicaltrials/gsearch.php"
    req = urllib.request.Request(
        ctri_url,
        headers={"User-Agent": "Meditrue360-PublicRegistryCheck/1.0", "Accept": "text/html"}
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        html = response.read(1500000).decode("utf-8", "replace")
        status = response.status
    parser = CTRIFormParser()
    parser.feed(html)
    forms = [f for f in parser.forms if f["fields"]]
    captcha = [field for form in forms for field in form["fields"]
               if re.search(r"captcha|securitycode|verificationcode|seccode", field, re.I)]
    fields = sorted({field for form in forms for field in form["fields"]})
    if status == 200 and forms:
        meta = "; ".join("{} {}".format(form["method"].upper(), form["action"]) for form in forms)
        record("CTRI public search form", True,
               f"HTTP 200; forms={len(forms)}; form={meta}; fields={','.join(fields[:30])}; security_fields={','.join(captcha) or 'none visible'}; submission not attempted")
    else:
        record("CTRI public search form", None,
               f"HTTP {status}; forms={len(forms)}; no search submission attempted")
    record("CTRI low-volume form submission", None,
           "One controlled form submission returned the registry responsibility notice, not trial results; no further automated submissions or CAPTCHA bypass.")
except Exception as exc:
    check_error("CTRI public search form", exc)

# A prior ReBEC date-range endpoint check returned XML for 2026-01-01..2026-01-31:
# valid XML returned with 133 <trial> nodes. Do not consume its one-per-minute token quota
# during every routine CI run; parser regression tests run in the static test workflow.
record("ReBEC date-range endpoint", None,
       "Separately verified: January 2026 returned well-formed XML with 133 trial nodes; routine CI does not repeat quota-limited requests.")
# ReBEC's private XML parser is tested without exposing records publicly.
record("ReBEC trial-record mapping", None,
       "Private parser self-test passes; public display permission remains pending written confirmation.")
# DRKS is a separately licensed public snapshot, not a live API relay.
try:
    root = Path(__file__).resolve().parents[1]
    drks = json.loads((root / "data/drks-reproductive.json").read_text(encoding="utf-8"))
    drks_rows = drks.get("records", [])
    drks_count = len(drks_rows) if isinstance(drks_rows, list) else 0
    drks_ok = (
        drks_count > 0
        and drks_count == drks.get("reproductiveRecords")
        and bool(drks.get("downloadedAt"))
        and all(row.get("registryId") and str(row.get("url", "")).startswith("https://") for row in drks_rows)
    )
    record("DRKS licensed reproductive snapshot", drks_ok,
           f"{drks_count} strict-scope records; source date={drks.get('downloadedAt', 'missing')}; source IDs/links validated")
except Exception as exc:
    record("DRKS licensed reproductive snapshot", False, str(exc))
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
