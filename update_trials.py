# Meditrue360 daily trial sync: reproductive-health scope; DRKS CC BY 4.0 filter is enforced before publication.
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
import re
import io
import zipfile
import time
import os
import urllib.error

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

REGISTRY_SOURCES = ("ctgov", "isrctn", "drks", "rebec")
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
        if item["sourceKey"] in ("isrctn", "rebec"):
            item["phase"] = label
    return item

def in_scope(item):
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


def _drks_walk_records(node):
    """Yield DRKS trial objects from a JSON object, list, or nested export."""
    if isinstance(node, dict):
        if node.get("drksId") and isinstance(node.get("trialDescriptions"), list):
            yield node
            return
        for value in node.values():
            yield from _drks_walk_records(value)
    elif isinstance(node, list):
        for value in node:
            yield from _drks_walk_records(value)

def _drks_json_documents(raw_bytes):
    """Read the official DRKS JSON download, which may be delivered as a ZIP."""
    documents = []
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as archive:
            for info in archive.infolist():
                if info.is_dir() or info.file_size > 100_000_000:
                    continue
                if info.filename.lower().endswith(".json"):
                    try:
                        documents.append(json.loads(archive.read(info).decode("utf-8-sig")))
                    except Exception as exc:
                        print("DRKS JSON member skipped:", info.filename, exc)
    except zipfile.BadZipFile:
        try:
            documents.append(json.loads(raw_bytes.decode("utf-8-sig")))
        except Exception:
            # Some exports may contain one JSON object per line.
            for line in raw_bytes.decode("utf-8-sig", errors="replace").splitlines():
                line = line.strip()
                if line.startswith("{"):
                    try:
                        documents.append(json.loads(line))
                    except Exception:
                        pass
    return documents

def _drks_locale_text(rows, field):
    rows = rows if isinstance(rows, list) else []
    preferred = next((x for x in rows if (x.get("idLocale") or {}).get("locale") == "en"), None)
    selected = preferred or (rows[0] if rows else {})
    return clean_text(selected.get(field) or "")

def fetch_drks_cc_by_trials():
    """Fetch DRKS bulk export; redistribute only records covered by CC BY 4.0."""
    url = "https://drks.de/search/de/download/all-json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Meditrue360/1.0)", "Accept": "application/json, application/zip, */*"})
        raw = None
        last_error = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=180) as response:
                    raw = response.read(250_000_001)
                break
            except Exception as retry_error:
                last_error = retry_error
                print(f"DRKS download attempt {attempt + 1}/3 failed: {retry_error}")
                if attempt < 2:
                    time.sleep(5 * (attempt + 1))
        if raw is None:
            raise last_error or RuntimeError("DRKS download failed.")
        if len(raw) > 250_000_000:
            raise ValueError("DRKS bulk export exceeded the 250 MB safety limit; no partial data was published.")
        docs = _drks_json_documents(raw)
        if not docs:
            raise ValueError("DRKS bulk export was not a readable JSON/ZIP file.")
        retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        out, seen = [], set()
        for doc in docs:
            for row in _drks_walk_records(doc):
                drks_id = str(row.get("drksId") or "").strip()
                if not drks_id or drks_id in seen:
                    continue
                # BfArM permits CC BY 4.0 reuse only for records registered on/after
                # 2025-01-01 OR last updated on/after that date.
                registration = str(row.get("registrationDrks") or "")[:10]
                updated = str(row.get("lastUpdate") or "")[:10]
                if max(registration or "0000-00-00", updated or "0000-00-00") < "2025-01-01":
                    continue

                descriptions = row.get("trialDescriptions") or []
                en_desc = next((x for x in descriptions if (x.get("idLocale") or {}).get("locale") == "en"), None)
                desc = en_desc or (descriptions[0] if descriptions else {})
                title = clean_text((desc or {}).get("title") or "")
                summary = clean_text((desc or {}).get("scientificSummary") or (desc or {}).get("summary") or "")
                if not title:
                    continue

                conditions = []
                for condition in row.get("studiedHealthConditions") or []:
                    for item in condition.get("studiedHealthConditionDescriptions") or []:
                        value = clean_text(item.get("comment") or "")
                        if value:
                            conditions.append(value)
                condition_text = "; ".join(dict.fromkeys(conditions))
                hay = " ".join([title, summary, condition_text])
                if not OBGYN_REGEX.search(hay):
                    continue

                characteristic = row.get("studyCharacteristic") or {}
                allocation = str(characteristic.get("allocation") or "")
                randomized = allocation == "RANDOMIZED_CONTROLLED_TRIAL"
                if randomized:
                    ev_label, ev_cls, is_l1 = ("Level 1B • Randomized Trial", "b-lvl1b", True)
                else:
                    ev_label, ev_cls, is_l1 = classify_evidence(title, summary + " " + condition_text, "drks")

                recruitment = row.get("recruitment") or {}
                status = str(recruitment.get("status") or "Status not supplied")
                start = recruitment.get("actualStartDate") or recruitment.get("scheduledStartDate") or ""
                phase = str(characteristic.get("phase") or "Not applicable").replace("_", " ")
                outcomes = next((x for x in (characteristic.get("characteristicDescriptions") or []) if (x.get("idLocale") or {}).get("locale") == "en"), None)
                outcomes = outcomes or ((characteristic.get("characteristicDescriptions") or [{}])[0])
                primary = clean_text((outcomes or {}).get("primaryOutcome") or "")
                secondary = clean_text((outcomes or {}).get("secondaryOutcome") or "")
                participants = recruitment.get("plannedParticipants")
                countries = []
                for country in recruitment.get("countries") or []:
                    code = ((country.get("idCountry") or {}).get("code") or "").strip()
                    if code:
                        countries.append(code)
                sponsors = []
                for contact in row.get("materialSupports") or []:
                    name = clean_text(((contact.get("contact") or {}).get("affiliation") or ""))
                    if name:
                        sponsors.append(name)
                sponsor = "; ".join(dict.fromkeys(sponsors)) or "Sponsor not supplied"
                url_record = row.get("url") or f"https://drks.de/search/en/trial/{drks_id}"
                full_abstract = "\n\n".join(x for x in [
                    f"Summary: {summary}" if summary else "",
                    f"Health conditions: {condition_text}" if condition_text else "",
                    f"Primary outcome: {primary}" if primary else "",
                    f"Secondary outcome: {secondary}" if secondary else ""
                ] if x)
                out.append({
                    "uid": f"drks-{drks_id}", "topic": "DRKS Reproductive Health Trials",
                    "source": "DRKS • German Clinical Trials Register", "sourceKey": "drks",
                    "statusGroup": status_group(status, start), "statusLabel": f"DRKS: {status.replace('_',' ').title()}",
                    "badgeClass": "b-isrctn", "hasFullText": False, "pmcid": "", "doi": "",
                    "tldr": "", "evLabel": ev_label, "evClass": ev_cls, "isLevel1": is_l1,
                    "isGuideline": False, "regId": drks_id, "title": title, "authors": sponsor,
                    "journal": f"DRKS • Registered: {registration or 'not listed'} • Updated: {updated or 'not listed'} • Source: BfArM • Retrieved: {retrieved} • CC BY 4.0",
                    "startDt": start, "year": start[:4] if start else (registration[:4] if registration else ""),
                    "phase": phase, "enrollment": f"{participants} participants (planned)" if participants is not None else "Not specified",
                    "interventions": "See original DRKS record; no intervention field inferred.",
                    "outcomes": "\n\n".join(x for x in [f"PRIMARY: {primary}" if primary else "", f"SECONDARY: {secondary}" if secondary else ""] if x),
                    "eligibility": "See original DRKS record", "locations": ", ".join(countries) or "Germany / not specified",
                    "shortAbstract": (summary or condition_text or title)[:220],
                    "fullAbstract": full_abstract, "url": url_record, "isIndia": "IN" in countries,
                    "dataLicense": "CC BY 4.0", "dataRetrievedAt": retrieved,
                    "dataAttribution": f"Source: DRKS – German Clinical Trials Register, BfArM; data retrieved {retrieved}; CC BY 4.0."
                })
                seen.add(drks_id)
        print(f"DRKS: retained {len(out)} reproductive-health records with CC BY 4.0 eligibility.")
        return out
    except Exception as exc:
        print("DRKS feed unavailable; keeping other sources:", exc)
        return []

def fetch_rebec_trials():
    """Fetch ReBEC's authorised XML feed once per daily run; never log the bearer token."""
    token = os.environ.get("REBEC_API_TOKEN", "").strip()
    if not token:
        print("ReBEC skipped: repository secret REBEC_API_TOKEN is not configured.")
        return []
    base = "https://ensaiosclinicos.gov.br/api2/api/ictrp"
    headers = {
        "Authorization": "Bearer " + token,
        "User-Agent": "ReBEC-ICTRP-Client/1.0",
        "Accept": "application/xml"
    }
    try:
        status_req = urllib.request.Request(base + "/status", headers=headers)
        with urllib.request.urlopen(status_req, timeout=20) as response:
            status_data = json.loads(response.read().decode("utf-8", errors="replace"))
        if status_data.get("status") != "ok":
            raise RuntimeError("ReBEC status endpoint did not confirm service availability.")
        req = urllib.request.Request(base + "/xml/all", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=300) as response:
                raw = response.read(250_000_001)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                wait = int(exc.headers.get("Retry-After", "60"))
                time.sleep(min(max(wait, 1), 180))
                with urllib.request.urlopen(req, timeout=300) as response:
                    raw = response.read(250_000_001)
            else:
                raise
        if len(raw) > 250_000_000:
            raise ValueError("ReBEC XML feed exceeded the 250 MB safety limit.")
        root = ET.fromstring(raw)
        candidates = []
        trial_tags = {"trial", "record", "clinicaltrial", "clinical_trial", "study"}
        for node in root.iter():
            local = node.tag.split("}")[-1].lower().replace("-", "_")
            if local in trial_tags:
                candidates.append(node)
        if not candidates:
            candidates = [root]
        out = []
        seen_ids = set()
        for node in candidates:
            fields = {}
            for child in node.iter():
                key = child.tag.split("}")[-1].lower().replace("-", "_")
                value = clean_text(child.text or "")
                if value and key not in fields:
                    fields[key] = value
            def pick(*names):
                return next((fields[n] for n in names if fields.get(n)), "")
            trial_id = pick("primary_registry_trial_id", "trial_id", "trialid", "registration_number",
                            "registrationnumber", "registry_id", "id", "main_id", "rbr")
            title = pick("public_title", "publictitle", "scientific_title", "scientifictitle", "title")
            if not trial_id or not title or trial_id in seen_ids:
                continue
            description = pick("brief_description", "briefdescription", "scientific_title", "scientifictitle",
                               "condition", "health_condition", "healthcondition")
            intervention = pick("intervention", "interventions", "intervention_name")
            condition = pick("condition", "health_condition", "healthcondition")
            hay = " ".join([title, description, condition, intervention])
            if not OBGYN_REGEX.search(hay):
                continue
            seen_ids.add(trial_id)
            status = pick("recruitment_status", "recruitmentstatus", "overall_status", "status") or "Registered"
            start_dt = pick("date_of_first_enrolment", "date_first_enrolment", "start_date", "startdate",
                            "registration_date", "registrationdate") or "Not listed"
            ev_lbl, ev_cls, is_l1 = classify_evidence(title, hay, "rebec")
            brief = description or " ".join(x for x in [condition, intervention] if x)
            out.append({
                "uid": "rebec-" + re.sub(r"[^A-Za-z0-9_-]", "", trial_id),
                "topic": "ReBEC Reproductive Health Trials",
                "source": "ReBEC • Brazilian Clinical Trials Registry",
                "sourceKey": "rebec",
                "statusGroup": status_group(status, start_dt),
                "statusLabel": "ReBEC: " + status,
                "badgeClass": "b-rebec",
                "hasFullText": False,
                "pmcid": "",
                "doi": "",
                "tldr": "",
                "evLabel": ev_lbl,
                "evClass": ev_cls,
                "isLevel1": is_l1,
                "regId": trial_id,
                "title": title,
                "authors": "ReBEC Registry",
                "journal": f"ReBEC • Date: {start_dt}",
                "startDt": start_dt,
                "year": (re.search(r"\b(20\d{2})\b", start_dt).group(1) if re.search(r"\b(20\d{2})\b", start_dt) else ""),
                "phase": ev_lbl,
                "enrollment": "",
                "interventions": "",
                "outcomes": "",
                "eligibility": "",
                "locations": "Brazil / International",
                "shortAbstract": brief[:350],
                "fullAbstract": brief,
                "url": "https://ensaiosclinicos.gov.br/rg/" + urllib.parse.quote(trial_id),
                "dataAttribution": "Source: ReBEC – Brazilian Clinical Trials Registry (Fiocruz). Retrieved from the authorised ReBEC ICTRP XML API; consult the original registry record for authoritative details.",
                "isIndia": False
            })
        print(f"ReBEC: retrieved {len(out)} reproductive-health records from the authorised XML feed.")
        return out
    except Exception as exc:
        print("ReBEC feed unavailable; keeping other sources:", type(exc).__name__)
        return []


def main():
    # Keep the hand-curated/local snapshot: collectors must never erase records
    # that are not part of the daily automated query batches.
    existing_by_uid = {}
    try:
        with open("trials-db.json", "r", encoding="utf-8") as existing_file:
            existing = json.load(existing_file)
        for item in existing.get("items", []):
            if isinstance(item, dict) and item.get("uid"):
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
    add_batch(fetch_drks_cc_by_trials())
    add_batch(fetch_rebec_trials())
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
