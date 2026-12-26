#!/usr/bin/env python3
"""Wake the protected ReBEC indexer once per safe rate-limit window.

The API token never enters GitHub Actions. The development Worker holds it as
a Cloudflare secret and performs one date-range request per invocation.
"""
import json
import time
import urllib.request

WORKER = "https://meditrue360-trials-dev.wani-vijay.workers.dev"
ORIGIN = "https://meditrue360-dev-preview.pages.dev"
MAX_ATTEMPTS = 120
WAIT_SECONDS = 70

def post(payload):
    request = urllib.request.Request(
        WORKER,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": ORIGIN,
            "User-Agent": "Meditrue360-ReBEC-Backfill/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read(1_000_000).decode("utf-8"))
        if response.status != 200 or data.get("error"):
            raise RuntimeError(data.get("error", "Worker request failed"))
        return data

def main():
    consecutive_errors = 0
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            status = post({"action": "rebec_status"})
            index = status.get("index") or {}
            mode = index.get("mode", "pending")
            cursor = index.get("cursor") or "n/a"
            count = index.get("records", 0)
            last_error = index.get("lastError") or ""
            print(f"ReBEC backfill {attempt}/{MAX_ATTEMPTS} | mode={mode} | next range={cursor} | indexed reproductive records={count}")
            if mode == "incremental":
                print("PASS: Initial ReBEC backfill completed; daily incremental updates are active.")
                return
            if not status.get("connected"):
                raise RuntimeError("ReBEC authenticated status is not connected")
            # This call returns promptly and starts one background range import
            # when the D1 lock says the 60-second registry quota is available.
            post({"action": "rebec_search", "query": "reproductive", "limit": 1})
            consecutive_errors = 0
            time.sleep(WAIT_SECONDS)
        except Exception as error:
            consecutive_errors += 1
            print(f"ReBEC backfill retry {attempt}: {type(error).__name__}: {error}")
            if consecutive_errors >= 5:
                raise
            time.sleep(WAIT_SECONDS)
    raise SystemExit("Backfill did not reach incremental mode within the allowed attempts.")

if __name__ == "__main__":
    main()
