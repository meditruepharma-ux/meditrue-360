# Meditrue360 daily trial sync: approved reproductive-health feeds only; DRKS uses a separate weekly CC BY 4.0 snapshot and ReBEC public display is permission-gated.
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
import re
import time
import os

OBGYN_REGEX = re.compile(
    r'\b(pregnan\w*|obstetric\w*|gynecolog\w*|gynaecolog\w*|maternal|fetal|foetal|antenatal|prenatal|postpartum|perinatal|trimester|gestation\w*|preeclampsia|eclampsia|placenta\w*|pcos|polycystic\s*ovar\w*|ovari\w*|ovulat\w*|endometriosis|adenomyosis|fibroid\w*|myoma\w*|uter\w*|cervix|cervicitis|tenaculum|cervical\s+stabili[sz]er|cervical\s+(?:cancer|carcinoma|neoplas\w*|intraepithelial|dysplasia|screening|cytology|smear|lesions?|length|insufficiency|incompetence|cerclage|ripening|dilat\w*|mucus|pregnancy|pessary|coni[sz]ation)|vagin\w*|vulv\w*|menstrua\w*|amenorrhea|dysmenorrhea|menopaus\w*|infertil\w*|subfertil\w*|fertil\w*|sperm\w*|semen|spermat\w*|azoospermia|oligospermia|asthenozoospermia|teratozoospermia|male\s+factor|androlog\w*|testicular|varicocele|ivf|icsi|iui|embryo\w*|oocyte\w*|follicles?|folliculogenesis|follicular(?!\s+(?:lymphoma|unit|occlusion|thyroid))|endometri\w*|luteal|progesterone|estrogen|estradiol|miscarriage|abortion|stillbirth|preterm|neonat\w*|lactat\w*|breastfeed\w*|neural\s*tube|hyperemesis)\b',
    re.I
)

TOPICS = [
    ("PCOS & Myo-Inositol", "myo-inositol PCOS ovulation insulin", "myo-inositol PCOS"),
    ("Anemia & Lactoferrin", "lactoferrin iron deficiency anemia pregnancy", "lactoferrin anemia pregnancy"),
    ("Active Folate (5-MTHF)", "methylfolate OR 5-MTHF pregnancy folate", "methylfolate pregnancy"),
    ("DHA + Choline Brain", "DHA choline pregnancy neurodevelopment", "DHA choline pregnancy"),
    ("Recurrent Pregnancy Loss", "recurrent pregnancy loss progesterone folate", "recurrent pregnancy loss"),
    ("Gestational Diabetes", "gestational diabetes mellitus myo-inositol", "gestational diabetes inositol"),
    ("Preeclampsia / PIH", "preeclampsia prevention aspirin calcium pregnancy", "preeclampsia prevention"),
    ("Magnesium in Pregnancy", "magnesium supplementation pregnancy cramps preeclampsia", "magnesium pregnancy"),
    ("IVF Luteal Support", "IVF luteal phase support progesterone", "IVF luteal support"),
    ("Male Factor Infertility", "male infertility sperm semen quality oligospermia azoospermia varicocele", "male infertility sperm quality"),
    ("Female Infertility & Ovarian Reserve", "female infertility diminished ovarian reserve AMH ovulation", "female infertility ovarian reserve AMH"),
    ("Assisted Reproduction & IVF", "IVF ICSI IUI assisted reproductive technology embryo transfer", "IVF ICSI embryo transfer"),
    ("Endometriosis", "endometriosis fertility dienogest", "endometriosis fertility"),
    ("Preterm Birth", "preterm birth vaginal progesterone cervical", "preterm birth progesterone"),
    ("Vaginal Microbiome", "lactobacillus vaginal microbiome pregnancy fertility", "vaginal microbiome pregnancy"),
]

def clean_text(raw):
    if not raw:
        return ""
    s = re.sub(r'</(h[1-6]|p|div|li|br)>', ' ', str(raw), flags=re.I)
    s = re.sub(r'<[^>]*>', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

REGISTRY_SOURCES = ("ctgov", "isrctn", "drks")
NOT_RANDOMISED = re.compile(r'\b(?:non[-\s]?|not\s+|un)randomi[sz]ed(?:\s+controlled\s+(?:trial|study))?', re.I)

def classify_evidence(title, abs_txt, source_key, phase_str=""):
    txt = NOT_RANDOMISED.sub(" ", f"{title} {abs_txt}")
    is_registry = source_key in REGISTRY_SOURCES
    # A registry entry describes a planned or running study, never a finished meta-analysis.
    if not is_registry and re.search(r'meta-analysis|systematic\s+review|cochrane', txt, re.I):
        return ("Level 1A • Meta-Analysis", "b-lvl1a", True)
    if re.search(r'randomi[sz]ed|double-blind|placebo-controlled|\brct\b', txt, re.I):
        return ("Level 1B • RCT", "b-lvl1b", True)
    if is_registry:
        if re.search(r'observational', f"{txt} {phase_str}", re.I):
            return ("Registered Trial • Observational", "b-meth", False)
        detail = f" • {phase_str}" if re.search(r'phase', phase_str or "", re.I) else ""
        return ("Registered Trial" + detail, "b-meth", False)
    if re.search(r'cohort|prospective|retrospective|case-control|observational', txt, re.I):
        return ("Level 2 • Cohort", "b-lvl2", False)
    return ("Clinical Study", "b-lvl2", False)

def status_group(status, start_dt=""):
    """Map a registry's recruitment status to the portal's tabs."""
    s = re.sub(r'[_\s]+', ' ', str(status or "")).lower()
    if re.search(r'terminat|suspend|withdrawn|stopped|halted', s):
        return "registry"
    if re.search(r'not yet recruit|pending', s):
        start = str(start_dt or "")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # "Upcoming" requires a known start date that is still ahead.
        is_future = bool(re.match(r'\d{4}-\d{2}', start)) and start[:10] > today[:len(start[:10])]
        return "future" if is_future else "registry"
    if "active not recruiting" in s:
        return "ongoing"
    if "complet" in s:
        return "completed"
    if re.search(r'not recruiting|no longer|closed', s):
        return "registry"
    if re.search(r'\brecruiting|\bongoing|\bactive\b|enrolling|invite only', s):
        return "ongoing"
    return "registry"

def normalise_registry_record(item):
    """Re-apply the current rules, so retained records do not keep outdated labels."""
    if item.get("sourceKey") not in REGISTRY_SOURCES:
        return item
    status = str(item.get("statusLabel") or "").split(":", 1)[-1].strip()
    group = status_group(status, item.get("startDt"))
    item["statusGroup"] = group
    if item["sourceKey"] == "ctgov":
        prefix = {"future": "Upcoming", "ongoing": "Ongoing"}.get(group, "Registered")
        item["statusLabel"] = f"{prefix}: {status}"
    if item.get("evLabel") != "Level 1B • Randomized Trial":  # DRKS design field
        phase = item.get("phase") or ""
        label, css, level1 = classify_evidence(item.get("title", ""), item.get("fullAbstract", ""), item["sourceKey"], phase)
        item.update({"evLabel": label, "evClass": css, "isLevel1": level1})
        if item["sourceKey"] == "isrctn":
            item["phase"] = label
    return item

def in_scope(item):
    if item.get("sourceKey") == "rebec" or "rebec" in str(item.get("source", "")).lower():
        return False
    if item.get("sourceKey") not in REGISTRY_SOURCES:
        return True
    keys = ("title", "fullAbstract", "shortAbstract", "interventions", "outcomes", "eligibility")
    return bool(OBGYN_REGEX.search(" ".join(str(item.get(k) or "") for k in keys)))

def get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Meditrue360-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))

def get_xml(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Meditrue360-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def fetch_isrctn_topic(topic_label, query):
    """Use the ISRCTN API only for low-volume, sequential, approved metadata queries."""
    results = []
    try:
        url = f"https://www.isrctn.com/api/query/format/who?q={urllib.parse.quote(query)}&limit=10"
        xml_data = get_xml(url, timeout=20)
        root = ET.fromstring(xml_data)
        for tr in root.findall(".//Trial") + root.findall(".//trial"):
            def tag(names):
                for n in names:
                    el = tr.find(f".//{n}")
                    if el is not None and el.text and el.text.strip():
                        return clean_text(el.text)
                return ""
            tid = tag(["TrialID", "isrctn", "Main_ID"])
            if not tid or tid.upper() == "ISRCTN-0":
                continue
            title = tag(["Public_title", "Scientific_title", "title"]) or tid
            status = tag(["Recruitment_status", "recruitmentStatus"]) or "Registered"
            start_dt = tag(["Date_enrollement", "overallStartDate", "Registration_date"]) or "Not listed"
            description = tag(["Brief_description", "briefDescription", "Condition", "condition", "Intervention", "intervention"])
            hay = f"{title} {description}"
            if not OBGYN_REGEX.search(hay):
                continue
            ev_lbl, ev_cls, is_l1 = classify_evidence(title, hay, "isrctn")
            results.append({
                "uid": f"isrctn-{tid}",
                "topic": topic_label,
                "source": "ISRCTN Registry",
                "sourceKey": "isrctn",
                "statusGroup": status_group(status, start_dt),
                "statusLabel": f"ISRCTN: {status}",
                "badgeClass": "b-isrctn",
                "hasFullText": False,
                "pmcid": "",
                "doi": "",
                "tldr": "",
                "evLabel": ev_lbl,
                "evClass": ev_cls,
                "isLevel1": is_l1,
                "regId": tid,
                "title": title,
                "authors": "ISRCTN Registry",
                "journal": f"{tid} • Date: {start_dt}",
                "startDt": start_dt,
                "year": (re.search(r'\b(20\d{2})\b', start_dt).group(1) if re.search(r'\b(20\d{2})\b', start_dt) else ""),
                "phase": ev_lbl,
                "enrollment": "",
                "interventions": "",
                "outcomes": "",
                "eligibility": "",
                "locations": "",
                "shortAbstract": description[:350] if description else "Open the original ISRCTN record for the registered study description.",
                "fullAbstract": description,
                "url": f"https://www.isrctn.com/{urllib.parse.quote(tid)}",
                "dataAttribution": "Source: ISRCTN Registry. Selected metadata retrieved via the ISRCTN API; see the original record for the authoritative details.",
                "isIndia": bool(re.search(r'\bindia\b', f"{title} {description}", re.I))
            })
    except Exception as e:
        print("ISRCTN skip:", topic_label, type(e).__name__)
    return results

def fetch_s2_topic(topic_label, query):
    results = []
    try:
        fields = "title,abstract,year,authors,venue,citationCount,openAccessPdf,externalIds,tldr"
        url = f"https://api.semanticscholar.org/graph/v1/paper/search?query={urllib.parse.quote(query + ' pregnancy gynecology')}&limit=10&fields={fields}"
        data = get_json(url)
        for i, p in enumerate(data.get("data") or []):
            title = clean_text(p.get("title"))
            if not title:
                continue
            tldr_obj = p.get("tldr") or {}
            tldr = clean_text(tldr_obj.get("text"))
            abs_txt = clean_text(p.get("abstract")) or tldr or "Open full record via DOI."
            if not OBGYN_REGEX.search(f"{title} {abs_txt}"):
                continue
            yr = str(p.get("year") or "")
            venue = p.get("venue") or "Semantic Scholar Indexed"
            ext = p.get("externalIds") or {}
            doi = ext.get("DOI") or ""
            pmcid = f"PMC{ext['PubMedCentral']}" if ext.get("PubMedCentral") else ""
            reg_id = f"DOI: {doi}" if doi else (f"PMID: {ext['PubMed']}" if ext.get("PubMed") else f"S2-{i}")
            oa_url = (p.get("openAccessPdf") or {}).get("url") or ""
            ev_lbl, ev_cls, is_l1 = classify_evidence(title, abs_txt, "s2")
            authors = ", ".join([a.get("name") for a in (p.get("authors") or [])[:4] if a.get("name")]) or "Authors not listed"
            results.append({
                "uid": f"s2-{p.get('paperId') or i}",
                "topic": topic_label,
                "source": "Semantic Scholar",
                "sourceKey": "s2",
                "statusGroup": "published",
                "statusLabel": "Published",
                "badgeClass": "b-s2",
                "hasFullText": bool(oa_url or pmcid),
                "pmcid": pmcid,
                "doi": doi,
                "tldr": tldr,
                "evLabel": ev_lbl,
                "evClass": ev_cls,
                "isLevel1": is_l1,
                "regId": reg_id,
                "title": title,
                "authors": authors,
                "journal": f"{venue} ({yr})" if yr else venue,
                "startDt": "",
                "year": yr,
                "phase": ev_lbl,
                "enrollment": f"Citations: {p.get('citationCount') or 0}",
                "interventions": "See study abstract below",
                "outcomes": "See study abstract below",
                "locations": "Global Biomedical Index",
                "shortAbstract": abs_txt[:220] + ("..." if len(abs_txt) > 220 else ""),
                "fullAbstract": abs_txt,
                "url": oa_url or (f"https://doi.org/{doi}" if doi else f"https://www.semanticscholar.org/paper/{p.get('paperId')}"),
                "isIndia": bool(re.search(r'\bindia\b|\bindian\b', f"{title} {abs_txt}", re.I))
            })
    except Exception as e:
        print("S2 skip:", topic_label, e)
    return results

def fetch_ctgov_india_and_future():
    results = []
    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")
    queries = [
        ("India OB/GYN Trials", "pregnancy OR PCOS OR IVF OR preeclampsia OR anemia", "RECRUITING,ACTIVE_NOT_RECRUITING,NOT_YET_RECRUITING", "India", ""),
        ("Upcoming OB/GYN Trials", "PCOS OR IVF OR preeclampsia OR gestational diabetes OR anemia pregnancy", "NOT_YET_RECRUITING", "", f"AREA[StartDate]RANGE[{tomorrow},MAX]")
    ]
    for label, q, st, country, adv in queries:
        try:
            url = f"https://clinicaltrials.gov/api/v2/studies?query.term={urllib.parse.quote(q)}&filter.overallStatus={urllib.parse.quote(st)}&pageSize=20"
            if country:
                url += f"&query.locn={urllib.parse.quote(country)}"
            if adv:
                url += f"&filter.advanced={urllib.parse.quote(adv)}"
            data = get_json(url)
            for s in data.get("studies") or []:
                p = s.get("protocolSection") or {}
                id_m = p.get("identificationModule") or {}
                st_m = p.get("statusModule") or {}
                desc_m = p.get("descriptionModule") or {}
                des_m = p.get("designModule") or {}
                arms_m = p.get("armsInterventionsModule") or {}
                out_m = p.get("outcomesModule") or {}
                elig_m = p.get("eligibilityModule") or {}
                loc_m = p.get("contactsLocationsModule") or {}
                spon_m = p.get("sponsorCollaboratorsModule") or {}

                nct = id_m.get("nctId") or ""
                title = id_m.get("briefTitle") or id_m.get("officialTitle") or nct
                full_sum = "\n\n".join([x for x in [desc_m.get("briefSummary"), desc_m.get("detailedDescription")] if x]) or "Registered clinical trial."
                if not OBGYN_REGEX.search(f"{title} {full_sum}"):
                    continue
                raw_st = st_m.get("overallStatus") or "REGISTERED"
                nice_st = raw_st.replace("_", " ")
                start_dt = (st_m.get("startDateStruct") or {}).get("date") or "Not listed"
                comp_dt = (st_m.get("primaryCompletionDateStruct") or {}).get("date") or "Not listed"
                is_fut = raw_st == "NOT_YET_RECRUITING" and len(start_dt) >= 7 and start_dt >= tomorrow[:len(start_dt)]
                phases = ", ".join(des_m.get("phases") or []) or (des_m.get("studyType") or "Interventional")
                enr = des_m.get("enrollmentInfo") or {}
                enroll_str = f"{enr.get('count', '?')} participants ({enr.get('type', 'Est.')})" if enr else "Not specified"
                ev_lbl, ev_cls, is_l1 = classify_evidence(title, full_sum, "ctgov", phases)
                locs = loc_m.get("locations") or []
                ind_locs = [l for l in locs if (l.get("country") or "").strip().lower() == "india"]
                loc_str = f"India Sites ({len(ind_locs)}): " + "; ".join([f"{l.get('facility','Site')}, {l.get('city','India')}" for l in ind_locs[:4]]) if ind_locs else ("; ".join([f"{l.get('city','')}, {l.get('country','')}" for l in locs[:4]]) or "Global")
                yr = start_dt[:4] if re.match(r'^\d{4}', start_dt) else ""
                results.append({
                    "uid": f"ct-{nct}",
                    "topic": label,
                    "source": "ClinicalTrials.gov",
                    "sourceKey": "ctgov",
                    "statusGroup": "future" if is_fut else "ongoing",
                    "statusLabel": f"Upcoming: {nice_st}" if is_fut else f"Ongoing: {nice_st}",
                    "badgeClass": "b-ct",
                    "hasFullText": True,
                    "pmcid": "",
                    "doi": "",
                    "tldr": "",
                    "evLabel": ev_lbl,
                    "evClass": ev_cls,
                    "isLevel1": is_l1,
                    "regId": nct,
                    "title": title,
                    "authors": (spon_m.get("leadSponsor") or {}).get("name") or "Clinical Trial Sponsor",
                    "journal": f"{nct} • Start: {start_dt} • Est. End: {comp_dt}",
                    "startDt": start_dt,
                    "year": f"Starts {yr}" if yr else "",
                    "phase": phases,
                    "enrollment": enroll_str,
                    "interventions": "\n".join([f"• {iv.get('type','Intervention')}: {iv.get('name','')}" for iv in (arms_m.get("interventions") or [])]) or "See summary",
                    "outcomes": "\n".join([f"• {o.get('measure','')} [{o.get('timeFrame','')}]" for o in (out_m.get("primaryOutcomes") or [])]) or "See summary",
                    "eligibility": elig_m.get("eligibilityCriteria") or "See registry link",
                    "locations": loc_str,
                    "shortAbstract": full_sum[:220] + "...",
                    "fullAbstract": full_sum,
                    "url": f"https://clinicaltrials.gov/study/{nct}",
                    "isIndia": len(ind_locs) > 0
                })
        except Exception as e:
            print("CT.gov skip:", label, e)
    return results


# DRKS uses the separate weekly, licence-filtered snapshot workflow.
# ReBEC public display is disabled until written field-level reuse permission is received.

def main():
    # Keep the hand-curated/local snapshot: collectors must never erase records
    # that are not part of the daily automated query batches.
    existing_by_uid = {}
    try:
        with open("trials-db.json", "r", encoding="utf-8") as existing_file:
            existing = json.load(existing_file)
        for item in existing.get("items", []):
            if isinstance(item, dict) and item.get("uid") and item.get("sourceKey") != "rebec" and "rebec" not in str(item.get("source", "")).lower():
                existing_by_uid[item["uid"]] = item
    except FileNotFoundError:
        pass
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError("Existing trials-db.json could not be safely read; refusing to overwrite it.") from exc

    fresh_by_uid = {}

    def add_batch(items):
        for item in items:
            uid = item.get("uid") if isinstance(item, dict) else None
            if uid:
                fresh_by_uid[uid] = item

    add_batch(fetch_ctgov_india_and_future())
    for label, pub_q, ct_q in TOPICS:
        add_batch(fetch_isrctn_topic(label, ct_q))
        time.sleep(2)  # ISRCTN permission: low-volume sequential requests only.
        add_batch(fetch_s2_topic(label, ct_q))

    # Fresh collector data updates matching UIDs; unrelated curated records remain.
    merged = dict(existing_by_uid)
    merged.update(fresh_by_uid)
    all_items = [normalise_registry_record(x) for x in merged.values() if in_scope(x)]
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    out = {"updatedAt": ist_now, "count": len(all_items), "items": all_items}
    temp_path = "trials-db.json.tmp"
    with open(temp_path, "w", encoding="utf-8") as output_file:
        json.dump(out, output_file, ensure_ascii=False, indent=2)
    os.replace(temp_path, "trials-db.json")
    print(f"Generated trials-db.json with {len(all_items)} merged records at {ist_now} "
          f"({len(fresh_by_uid)} fresh/updated; {len(existing_by_uid)} prior records loaded)")

if __name__ == "__main__":
    main()
