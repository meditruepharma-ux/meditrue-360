#!/usr/bin/env python3
"""Free India/CTRI discovery smoke test. Uses public APIs only; no CTRI-site scraping."""
import json, re, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET

CTRI_RE = re.compile(r"CTRI/\d{4}/\d{2,3}/\d+", re.I)
WHO_SAMPLE = """<?xml version="1.0"?>
<WHOTrials><Trial>
<TrialID>CTRI/2024/01/061234</TrialID>
<Public_title>Sample myo-inositol trial in PCOS</Public_title>
<Scientific_title>Randomized study of myo-inositol in PCOS</Scientific_title>
<Recruitment_Status>Completed</Recruitment_Status>
<Primary_sponsor>Sample public institution</Primary_sponsor>
<Intervention>Myo-inositol</Intervention><Condition>PCOS</Condition>
<Primary_outcome>Ovulation rate</Primary_outcome><Target_size>100</Target_size>
<Date_registration>2024-01-10</Date_registration><Phase>Not Applicable</Phase>
<Study_type>Interventional</Study_type>
<web_address>https://ctri.nic.in/Clinicaltrials/advsearch.php</web_address>
</Trial></WHOTrials>"""

def parse_who_xml(source):
    root = ET.fromstring(source)
    records = []
    for node in root.iter():
        fields = {
            child.tag.split("}")[-1].strip(): "".join(child.itertext()).strip()
            for child in list(node) if len(list(child)) == 0
        }
        trial_id = fields.get("TrialID", "")
        title = fields.get("Public_title") or fields.get("Scientific_title") or ""
        if CTRI_RE.fullmatch(trial_id) and title:
            records.append({"trial_id": trial_id.upper(), "title": title, **fields})
    return records

def get_json(url):
    req = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Meditrue360-IndiaCTRI-Smoke/1.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))

def get_text(url):
    req = urllib.request.Request(url, headers={"Accept":"application/xml","User-Agent":"Meditrue360-IndiaCTRI-Smoke/1.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return response.read().decode("utf-8", "replace")

def main():
    total_ctgov = 0
    epmc_ctr_ids = set()
    pubmed_ctr_ids = set()
    for term in ("myo-inositol PCOS", "ashwagandha gynecology"):
        params = {"query.term":term, "query.locn":"India", "format":"json", "pageSize":100, "countTotal":"true"}
        ct = get_json("https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(params))
        rows = ct.get("studies", [])
        total_ctgov += len(rows)
        print(f"ClinicalTrials.gov India | {term} | returned={len(rows)} | totalCount={ct.get('totalCount', 'not supplied')}")
        q = f'("CTRI/" OR "Clinical Trials Registry-India" OR "Clinical Trials Registry India" OR "ctri.nic.in") AND (gynecology OR obstetric OR pregnancy OR infertility OR IVF OR PCOS OR reproductive) AND ({term})'
        ep = get_json("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode({"query":q,"format":"json","pageSize":100,"resultType":"core"}))
        ep_rows = ep.get("resultList", {}).get("result", [])
        ep_ids = {m.group(0).upper() for x in ep_rows for m in CTRI_RE.finditer(" ".join([x.get("title",""), x.get("abstractText","")]))}
        epmc_ctr_ids.update(ep_ids)
        print(f"Europe PMC CTRI indexed | {term} | papers={len(ep_rows)} | unique CTRI IDs={len(ep_ids)}")
        pmq = f'(("CTRI/"[All Fields] OR "Clinical Trials Registry-India"[All Fields] OR "Clinical Trials Registry India"[All Fields] OR "ctri.nic.in"[All Fields]) AND (gynecology OR obstetric OR pregnancy OR infertility OR IVF OR PCOS OR reproductive) AND ({term}))'
        pmids = []
        matched = set()
        try:
            es = get_text("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode({"db":"pubmed","term":pmq,"retmode":"json","retmax":100}))
            pmids = json.loads(es).get("esearchresult", {}).get("idlist", [])
        except urllib.error.HTTPError as error:
            if error.code == 429:
                print(f"PubMed E-utilities | {term} | HOLD: NIH rate limit (HTTP 429); Europe PMC results remain available.")
            else:
                raise
        if pmids:
            try:
                xml = get_text("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urllib.parse.urlencode({"db":"pubmed","id":",".join(pmids),"retmode":"xml"}))
                root = ET.fromstring(xml)
                for article in root.findall(".//PubmedArticle"):
                    paper_text = " ".join(
                        [article.findtext(".//ArticleTitle", default="")] +
                        [x.text or "" for x in article.findall(".//Abstract/AbstractText")]
                    )
                    matched.update(m.group(0).upper() for m in CTRI_RE.finditer(paper_text))
            except urllib.error.HTTPError as error:
                if error.code == 429:
                    print(f"PubMed E-utilities | {term} | HOLD: NIH rate limit (HTTP 429); Europe PMC results remain available.")
                else:
                    raise
        pubmed_ctr_ids.update(matched)
        print(f"PubMed CTRI indexed | {term} | PMID hits={len(pmids)} | unique CTRI IDs={len(matched)}")
    sample = parse_who_xml(WHO_SAMPLE)
    assert len(sample) == 1 and sample[0]["trial_id"] == "CTRI/2024/01/061234"
    print(f"Imported WHO XML parser unit test | sample valid records={len(sample)} | PASS")
    print("EXACT SOURCE COUNTS (unique IDs across the tested query set):")
    print(f"ClinicalTrials.gov India records returned across both queries: {total_ctgov}")
    print(f"Europe PMC unique CTRI IDs: {len(epmc_ctr_ids)}")
    print(f"PubMed unique CTRI IDs: {len(pubmed_ctr_ids)}")
    print(f"Combined deduplicated Europe PMC + PubMed CTRI IDs: {len(epmc_ctr_ids | pubmed_ctr_ids)}")
    print(f"Imported WHO XML parser sample records: {len(sample)}")
    print("No API keys, paid services, CTRI scraping, or CAPTCHA bypass used.")

if __name__ == "__main__":
    main()
