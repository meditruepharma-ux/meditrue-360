#!/usr/bin/env python3
"""Create a deterministic gzip/base64 delivery asset for Cloudflare Pages.

The source JSON remains the canonical weekly DRKS snapshot in GitHub. The
Pages deployment publishes the compressed bytes at the same .json URL and
sets Content-Encoding: gzip, so browsers transparently receive JSON.
"""
import base64
import gzip
import hashlib
import json
from pathlib import Path

SOURCE = Path("data/drks-reproductive.json")
OUTPUT = Path("data/drks-reproductive.json.gz.b64")
META = Path("data/drks-reproductive.json.gz.meta.json")

def main():
    if not SOURCE.exists():
        raise SystemExit("DRKS source snapshot is missing.")
    raw = SOURCE.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if not payload.get("downloadedAt") or not payload.get("records"):
        raise SystemExit("DRKS snapshot is incomplete; refusing compression.")
    compressed = gzip.compress(raw, compresslevel=9, mtime=0)
    encoded = base64.b64encode(compressed).decode("ascii")
    OUTPUT.write_text(encoded + "\n", encoding="ascii")
    metadata = {
        "downloadedAt": payload["downloadedAt"],
        "totalTrialRecords": payload.get("totalTrialRecords"),
        "reproductiveRecords": payload.get("reproductiveRecords"),
        "sourceBytes": len(raw),
        "gzipBytes": len(compressed),
        "base64Bytes": len(encoded),
        "gzipSha256": hashlib.sha256(compressed).hexdigest(),
        "contentEncoding": "gzip",
        "servedAtPath": "/data/drks-reproductive.json",
    }
    META.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(
        "DRKS Pages asset prepared: "
        f"{len(raw)} bytes JSON -> {len(compressed)} bytes gzip "
        f"({len(encoded)} base64 chars); "
        f"{payload.get('reproductiveRecords')} reproductive records."
    )

if __name__ == "__main__":
    main()
