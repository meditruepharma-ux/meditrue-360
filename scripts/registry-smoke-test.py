#!/usr/bin/env python3
"""Smoke tests for approved live registry relays.

ANZCTR's published website terms prohibit unauthorised third-party software
from collecting data. Automated ANZCTR probing is intentionally disabled
until the registry grants written permission or provides an approved feed.
"""
import json, os, urllib.request, urllib.error

WORKER = os.environ.get("REPROLENS_WORKER_URL", "https://reprolens-evidence.wani-vijay.workers.dev")
ORIGIN = os.environ.get("REPROLENS_ALLOWED_ORIGIN", "https://meditruepharma-ux.github.io")

checks = [
    ("ISRCTN", {"action": "isrctn_search", "query": "PCOS", "limit": 2},
     lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"]),
    ("EU CTIS", {"action": "ctis_search", "query": "polycystic ovary", "page": 1},
     lambda d: isinstance(d.get("data"), dict)
     and isinstance(d["data"].get("data"), list)
     and isinstance(d["data"].get("pagination"), dict)),
]
passed = 0
for name, payload, validate in checks:
    req = urllib.request.Request(
        WORKER, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Origin": ORIGIN,
                 "Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            data = json.loads(response.read(2_000_001).decode())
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
print(f"RESULT: {passed}/2 approved live relay checks passed; ANZCTR is explicitly pending authorisation.")
if passed != 2:
    raise SystemExit(1)
