#!/usr/bin/env python3
"""Parse authorised ReBEC ICTRP XML into minimal reproductive-health factual metadata.

No XML is fetched by default. The --self-test mode is safe for CI. Live imports
must be explicitly run with --fetch and must respect ReBEC's one XML request per
token per 60 seconds. Do not publish the generated snapshot until ReBEC confirms
the permitted display fields and reuse conditions in writing.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path

API = "https://ensaiosclinicos.gov.br/api2/api/ictrp/xml/range"
OUT = Path("private-data/rebec-reproductive.json")
REPRODUCTIVE = re.compile(
    r"pregnan|gestation|maternal|antenatal|prenatal|obstetric|perinatal|"
    r"ivf|in vitro fertil|icsi|assisted reproduct|infertil|subfertil|fertilit|"
    r"reproduct|pcos|polycystic ovary|ovulat|oocyte|ovarian reserve|"
    r"endometri|adenomy|miscarriage|pregnancy loss|implantation|preconception|"
    r"menstrual|uter|ovari|fallopian|tubal|placent|preeclamp|eclamp|"
    r"gestational diabetes|preterm|intrauterine growth|sperm|semen|androlog|"
    r"testicular|prostate|lactation|breastfeeding|menopause|dysmenorrhea|"
    r"amenorrhea|abnormal uterine bleeding|fibroid|leiomyoma",
    re.I,
)

def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())

def parse_trial(node, downloaded_at):
    fields = {}
    for element in node.iter():
        if len(list(element)) == 0 and (element.text or "").strip():
            key = norm(element.tag.split("}")[-1])
            value = " ".join(element.text.split())
            if key and value and key not in fields:
                fields[key] = value

    def pick(*keys):
        return next((fields[norm(k)] for k in keys if fields.get(norm(k))), "")

    registry_id = pick("trial_id", "trialid", "registration_number",
                       "trial_registration_number", "primary_source_register")
    title = pick("public_title", "publictitle", "scientific_title", "scientifictitle", "title")
    if not registry_id or not title:
        return None

    conditions = list(dict.fromkeys(filter(None, [
        pick("hcfreetext", "health_condition_free_text", "health_condition", "condition"),
        pick("hckeyword", "health_condition_keyword", "condition_keyword"),
    ])))
    interventions = list(dict.fromkeys(filter(None, [
        pick("ifreetext", "intervention_free_text", "intervention", "interventions"),
        pick("ikeyword", "intervention_keyword"),
    ])))
    searchable = " ".join([title, *conditions, *interventions])
    if not REPRODUCTIVE.search(searchable):
        return None

    countries = [fields[k] for k in ("country1", "country2", "country3", "country4")
                 if fields.get(k)]
    city = pick("city", "recruitment_city")
    if city:
        countries.append(city)

    # Deliberately omit investigator/contact names, email, telephone, street
    # addresses, participant-level data, narrative summaries and results.
    return {
        "registry": "ReBEC",
        "registryId": registry_id,
        "utrn": pick("utrn", "who_utn"),
        "title": title,
        "status": pick("recruitment_status", "recruitmentstatus", "status"),
        "studyType": pick("study_type", "studytype"),
        "phase": pick("phase", "trial_phase"),
        "conditions": "; ".join(conditions),
        "interventions": "; ".join(interventions),
        "sponsor": pick("primary_sponsor", "primarysponsor"),
        "locations": "; ".join(dict.fromkeys(countries)),
        "registrationDate": pick("date_registration", "dateregistration", "registration_date"),
        "startDate": pick("date_enrolment", "dateenrolment", "start_date"),
        "lastUpdate": pick("date_last_updated", "datelastupdated", "date_last_refreshed"),
        "url": "https://ensaiosclinicos.gov.br/",
        "source": "Brazilian Clinical Trials Registry (ReBEC)",
        "downloadedAt": downloaded_at,
    }

def parse_xml(raw, downloaded_at):
    root = ET.fromstring(raw)
    rows = {}
    for node in root.iter():
        if norm(node.tag.split("}")[-1]) != "trial":
            continue
        row = parse_trial(node, downloaded_at)
        if row:
            rows[row["registryId"]] = row
    return sorted(rows.values(), key=lambda x: x["registryId"])

def fetch_range(date_from, date_to):
    token = os.environ.get("REBEC_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("REBEC_API_TOKEN is required in the private runner environment.")
    url = API + "?" + urllib.parse.urlencode({
        "date_from": date_from, "date_to": date_to
    })
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "Bearer " + token,
            "User-Agent": "ReBEC-ICTRP-Client/1.0",
            "Accept": "application/xml,text/xml",
        },
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        raw = response.read(20_000_001)
        if len(raw) > 20_000_000:
            raise RuntimeError("ReBEC date-range response exceeded the 20 MB safety limit.")
        return raw.decode("utf-8")

def self_test():
    xml = """<root><trials><trial><main>
      <trial_id>RBR-TEST123</trial_id><utrn>U1111-2222-3333</utrn>
      <public_title>Coenzyme Q10 in women undergoing IVF</public_title>
      <scientific_title>CoQ10 and IVF</scientific_title>
      <primary_sponsor>Public University</primary_sponsor>
      <hcfreetext>Female infertility</hcfreetext>
      <ifreetext>Coenzyme Q10</ifreetext>
      <date_registration>2026-01-05</date_registration>
      <country1>Brazil</country1><city>Rio de Janeiro</city>
      <contact_email>private@example.org</contact_email>
      <contact_name>Private Person</contact_name>
    </main></trial></trials></root>"""
    rows = parse_xml(xml, "2026-12-23T00:00:00Z")
    assert len(rows) == 1
    row = rows[0]
    assert row["registryId"] == "RBR-TEST123"
    assert "Coenzyme Q10" in row["interventions"]
    assert "private@example.org" not in json.dumps(row)
    assert "Private Person" not in json.dumps(row)
    assert parse_xml("<root><trials><trial><main><trial_id>RBR-X</trial_id><public_title>Adult insomnia</public_title></main></trial></trials></root>", "x") == []
    print("PASS: ReBEC XML parsing, reproductive filter and personal-data exclusion")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--fetch", action="store_true", help="Explicitly retrieve the specified date range")
    parser.add_argument("--from", dest="date_from")
    parser.add_argument("--to", dest="date_to")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.fetch:
        raise SystemExit("No network request made. Use --fetch with explicit --from and --to dates.")
    if not args.date_from or not args.date_to:
        raise SystemExit("Both --from and --to are required.")
    start, end = date.fromisoformat(args.date_from), date.fromisoformat(args.date_to)
    if end < start:
        raise SystemExit("--to must not precede --from.")
    downloaded_at = datetime.now(timezone.utc).isoformat()
    raw = fetch_range(start.isoformat(), end.isoformat())
    rows = parse_xml(raw, downloaded_at)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "registry": "ReBEC",
        "source": "https://ensaiosclinicos.gov.br/",
        "downloadedAt": downloaded_at,
        "dateFrom": start.isoformat(),
        "dateTo": end.isoformat(),
        "reproductiveRecords": len(rows),
        "attribution": "Source: Brazilian Clinical Trials Registry (ReBEC). Factual metadata only.",
        "licenceNote": "Private processing only. Public display, caching and redistribution are disabled pending written field-level confirmation from ReBEC.",
        "records": rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Parsed {len(rows)} reproductive ReBEC records from {start} to {end}.")
    print("PRIVATE OUTPUT ONLY: do not upload or publish this snapshot until ReBEC confirms display/reuse permission.")

if __name__ == "__main__":
    main()
