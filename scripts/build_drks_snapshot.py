#!/usr/bin/env python3
"""Build a reproductive-health-only DRKS snapshot from the official public JSON export.

Only factual metadata is retained. Narrative text, uploaded documents, contacts,
investigator names, emails and telephone numbers are intentionally excluded.
"""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE = "https://drks.de/search/en/download/all-json"
OUT = Path("data/drks-reproductive.json")
MAX_BYTES = 150 * 1024 * 1024
REPRO = re.compile(
    r"pregnan|maternal|obstetric|gynae|gyne|fertilit|infertil|ivf|icsi|"
    r"assisted reproduct|reproductive|preconception|pre-conception|"
    r"pcos|pcod|polycystic ovary|ovulation|ovarian reserve|endometriosis|"
    r"adenomyosis|implantation|miscarriage|recurrent pregnancy loss|"
    r"menstrual|uterine|endometr|cervical|vaginal|oocyte|embryo|"
    r"semen|sperm|androlog|testicular|prostate|erectile dysfunction",
    re.I
)

def normkey(k):
    return re.sub(r"[^a-z0-9]", "", str(k).lower())

ALIASES = {
    "id": {"drksid", "trialid", "registrationnumber", "registrationid", "primaryid"},
    "title": {"title", "publictitle", "scientifictitle", "scientificstudytitle", "studytitle"},
    "status": {"recruitmentstatus", "status", "overallstatus", "recruitingstatus"},
    "conditions": {"healthcondition", "healthconditions", "condition", "conditions", "healthproblem", "healthproblems"},
    "studyType": {"studytype", "studydesign", "studydesignmethod", "typeofstudy"},
    "locations": {"recruitmentsite", "recruitmentsites", "location", "locations", "country", "countries"},
    "startDate": {"startdate", "study_start", "dateofstart", "trialstartdate"},
    "lastUpdate": {"lastupdate", "lastupdated", "dateoflastupdate", "lastupdatedate", "dateupdated"},
    "registrationDate": {"registrationdate", "dateofregistration", "registered"},
}

def flatten(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            nk = normkey(k)
            if nk in {a for vals in ALIASES.values() for a in vals}:
                out.setdefault(nk, v)
            if isinstance(v, (dict, list)):
                flatten(v, out)
    elif isinstance(obj, list):
        for v in obj:
            flatten(v, out)

def textval(v):
    if v is None: return ""
    if isinstance(v, (str, int, float, bool)): return str(v).strip()
    if isinstance(v, list):
        return "; ".join(x for x in (textval(i) for i in v) if x)[:700]
    if isinstance(v, dict):
        # Keep only short factual scalar members; never dump arbitrary narrative objects.
        vals = [textval(x) for x in v.values() if isinstance(x, (str, int, float, bool))]
        return "; ".join(x for x in vals if x)[:700]
    return ""

def first(d, field):
    for alias in ALIASES[field]:
        if alias in d:
            v = textval(d[alias])
            if v: return v
    return ""

def iter_records(root):
    if isinstance(root, list):
        for x in root:
            if isinstance(x, dict): yield x
    elif isinstance(root, dict):
        for key in ("studies", "trials", "records", "data", "items", "results"):
            val = root.get(key)
            if isinstance(val, list):
                for x in val:
                    if isinstance(x, dict): yield x
                return
        # Handle object keyed by DRKS identifiers.
        for k, v in root.items():
            if isinstance(v, dict) and re.search(r"DRKS\\d{5,}", k, re.I):
                v.setdefault("drksId", k)
                yield v

def main():
    req = Request(SOURCE, headers={"User-Agent": "Meditrue360-DRKS-public-data/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=90) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise RuntimeError("DRKS export exceeded the 150 MB safety limit.")
    root = json.loads(raw.decode("utf-8-sig"))
    out, seen = [], set()
    total = 0
    for record in iter_records(root):
        total += 1
        flat = {}
        flatten(record, flat)
        row = {field: first(flat, field) for field in ALIASES}
        rid = row["id"]
        title = row["title"]
        if not rid or not title or not rid.upper().startswith("DRKS"):
            continue
        hay = " ".join([title, row["conditions"], row["studyType"]])
        if not REPRO.search(hay):
            continue
        if rid in seen: continue
        seen.add(rid)
        row["registry"] = "DRKS"
        row["url"] = "https://drks.de/search/en/trial/" + rid
        row["sourceAttribution"] = "Source: BfArM – German Clinical Trials Register (DRKS)"
        row["licenceNote"] = "Factual metadata only; no narrative or personal data reproduced."
        out.append(row)
    if total == 0:
        raise RuntimeError("No trial records recognised; refusing to publish an empty snapshot.")
    if not out:
        raise RuntimeError("No reproductive records recognised; refusing to overwrite the previous snapshot.")
    payload = {
        "registry": "DRKS",
        "source": SOURCE,
        "downloadedAt": datetime.now(timezone.utc).isoformat(),
        "totalTrialLikeRecords": total,
        "reproductiveRecords": len(out),
        "attribution": "Source: BfArM – German Clinical Trials Register (DRKS). Factual metadata only.",
        "records": out,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"Recognised {total} trial-like records; retained {len(out)} reproductive-health records.")

if __name__ == "__main__":
    main()
