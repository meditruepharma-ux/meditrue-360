#!/usr/bin/env python3
"""Live smoke tests for the deployed Meditrue 360 registry relay."""
import json, os, sys, urllib.request, urllib.error

WORKER = os.environ.get("REPROLENS_WORKER_URL", "https://reprolens-evidence.wani-vijay.workers.dev")
ORIGIN = os.environ.get("REPROLENS_ALLOWED_ORIGIN", "https://meditruepharma-ux.github.io")

CASES = [
    ("ISRCTN", {"action": "isrctn_search", "query": "PCOS", "limit": 2}, lambda d: isinstance(d.get("raw"), str) and "<" in d["raw"]),
    ("EU CTIS", {"action": "ctis_search", "query": "polycystic ovary", "page": 1}, lambda d: isinstance(d.get("data"), dict) and isinstance(d["data"].get("data"), list) and isinstance(d["data"].get("pagination"), dict)),
    ("ANZCTR", {"action": "anzctr_search", "query": "polycystic ovary", "page": 1}, lambda d: isinstance(d.get("raw"), str) and len(d["raw"]) > 20),
]

failed = 0
for name, payload, validate in CASES:
    req = urllib.request.Request(
        WORKER,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Origin": ORIGIN, "Accept": "application/json", "User-Agent": "Meditrue360-RegistrySmokeTest/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Worker response exceeded safety limit")
            data = json.loads(body.decode("utf-8"))
            ok = response.status == 200 and validate(data)
            detail = "valid response" if ok else json.dumps(data)[:600]
    except urllib.error.HTTPError as exc:
        body = exc.read(1200).decode("utf-8", "replace")
        server = exc.headers.get("server", "")
        cf_ray = exc.headers.get("cf-ray", "")
        content_type = exc.headers.get("content-type", "")
        detail = f"HTTP {exc.code}; server={server}; cf-ray={cf_ray}; content-type={content_type}; body={body[:700]}"
        ok = False
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {str(exc)[:600]}"
    print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}")
    failed += 0 if ok else 1

print(f"RESULT: {len(CASES)-failed}/{len(CASES)} registry relay checks passed")
sys.exit(1 if failed else 0)
