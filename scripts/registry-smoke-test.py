#!/usr/bin/env python3
"""Live smoke tests for verified registry relays and ANZCTR's public crawl index."""
import json, os, re, sys, urllib.request, urllib.error
from html.parser import HTMLParser
from urllib.parse import urljoin

WORKER = os.environ.get("REPROLENS_WORKER_URL", "https://reprolens-evidence.wani-vijay.workers.dev")
ORIGIN = os.environ.get("REPROLENS_ALLOWED_ORIGIN", "https://meditruepharma-ux.github.io")
BASE = "https://www.anzctr.org.au/"

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.hrefs=[]
    def handle_starttag(self, tag, attrs):
        if tag.lower()=="a":
            href=dict(attrs).get("href")
            if href: self.hrefs.append(href)

def get(url, limit=2_000_000):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; Meditrue360ResearchPortal/1.0)","Accept":"text/html,application/xhtml+xml"})
    with urllib.request.urlopen(req,timeout=25) as r:
        data=r.read(limit+1)
        if len(data)>limit: raise ValueError("response exceeded size limit")
        return data.decode("utf-8","replace")

failed=0
for name,payload,validate in [
    ("ISRCTN",{"action":"isrctn_search","query":"PCOS","limit":2},lambda d:isinstance(d.get("raw"),str) and "<" in d["raw"]),
    ("EU CTIS",{"action":"ctis_search","query":"polycystic ovary","page":1},lambda d:isinstance(d.get("data"),dict) and isinstance(d["data"].get("data"),list) and isinstance(d["data"].get("pagination"),dict)),
]:
    req=urllib.request.Request(WORKER,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","Origin":ORIGIN,"Accept":"application/json","User-Agent":"Meditrue360-RegistrySmokeTest/1.0"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=25) as r:
            d=json.loads(r.read(2_000_001).decode())
            ok=r.status==200 and validate(d); detail="valid response" if ok else json.dumps(d)[:500]
    except urllib.error.HTTPError as e:
        body=e.read(1000).decode("utf-8","replace"); ok=False
        detail=f"HTTP {e.code}; cf-ray={e.headers.get('cf-ray','')}; body={body[:500]}"
    except Exception as e: ok=False; detail=f"{type(e).__name__}: {str(e)[:400]}"
    print(f"{'PASS' if ok else 'FAIL'} | {name} relay | {detail}")
    failed += not ok

# ANZCTR: test only its deliberately public search-engine crawl index and a linked public record.
try:
    index=get(urljoin(BASE,"crawl.aspx"))
    parser=Links(); parser.feed(index)
    crawl_links=[urljoin(BASE,h) for h in parser.hrefs if re.search(r"/crawl\\d+\\.aspx",h,re.I)]
    if not crawl_links: raise ValueError("public crawl index exposed no dated crawl pages")
    latest=crawl_links[-1]
    page=get(latest)
    p=Links(); p.feed(page)
    record_links=[urljoin(BASE,h) for h in p.hrefs if "TrialReview.aspx?id=" in h]
    if not record_links: raise ValueError("latest public crawl page exposed no trial record links")
    record=get(record_links[0])
    if "ACTRN" not in record or "Trial Review" not in record: raise ValueError("linked public record did not contain expected ANZCTR fields")
    print(f"PASS | ANZCTR public crawl + record | index={latest}; records_on_page={len(record_links)}; sample_record_accessible")
except Exception as e:
    failed += 1
    print(f"FAIL | ANZCTR public crawl + record | {type(e).__name__}: {str(e)[:500]}")

print(f"RESULT: {3-failed}/3 registry access checks passed (ANZCTR crawl is a public-index check, not full keyword-search coverage)")
sys.exit(1 if failed else 0)
