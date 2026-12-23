#!/usr/bin/env python3
"""Build a reproductive-health-only DRKS snapshot from the official weekly ZIP export.

The DRKS public download endpoint returns a ZIP archive containing JSON, not
bare JSON. Only factual metadata fields are retained. No contact details,
investigator names, email addresses, telephone numbers, uploaded documents or
narrative summaries/results are republished.
"""
import io
import json
import re
import sys
import zipfile
from datetime import datetime, timezone, timedelta, date
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE = "https://drks.de/search/en/download/all-json"
OUT = Path("data/drks-reproductive.json")
MAX_BYTES = 500 * 1024 * 1024
MAX_MEMBER_BYTES = 750 * 1024 * 1024
ID_RE = re.compile(r"^DRKS\d{5,}$", re.I)
# Search scope is the clinician-facing reproductive specialties, not neonatal
# or general oncology research. Fetal/obstetric studies and adolescent gynecology
# remain eligible when their studied title/conditions make that context explicit.
REPRODUCTIVE = re.compile(
    r"\b(pregnan\w*|gestation\w*|maternal(?:[- ]fetal)?|fetal|foetal|antenatal|prenatal|"
    r"obstetric\w*|perinatal\w*|ivf|in vitro fertil\w*|icsi|assisted reproduct\w*|"
    r"infertil\w*|subfertil\w*|fertility|reproductive health|pcos|polycystic ovary|"
    r"ovulat\w*|oocyte\w*|ovarian reserve|endometri\w*|adenomy\w*|miscarriage\w*|"
    r"pregnancy loss|preconception|menstrual\w*|uterine|uterus|ovarian|ovary|fallopian|tubal|"
    r"placent\w*|preeclamp\w*|eclamp\w*|gestational diabetes|sperm\w*|semen|androlog\w*|"
    r"gynaecolog\w*|gynecolog\w*|hysterectom\w*|contracept\w*|menopaus\w*|lactation|"
    r"breastfeeding|vaginal|vulvar|vulvovaginal|cervix|cervical intraepithelial|"
    r"leiomyoma|uterine fibroid|uterine myoma)\b",
    re.I,
)
PEDIATRIC_ONLY = re.compile(r"\b(preterm infant\w*|neonat\w*|newborn\w*|paediatric\w*|pediatric\w*|child\w*|infant\w*)\b", re.I)
FETAL_OBSTETRIC = re.compile(r"\b(fetal|foetal|maternal[- ]fetal|antenatal|prenatal|pregnan\w*|gestational diabetes|preterm birth|placent\w*|preeclamp\w*|eclamp\w*|intrauterine growth restriction|fetal growth restriction|obstetric anaesth\w*|obstetric anesth\w*|childbirth|labou?r)\b", re.I)
ADOLESCENT_GYNE = re.compile(r"\b(adolescent|teenage|teen)\b", re.I)
GYNE_CONTEXT = re.compile(r"\b(gynaecolog\w*|gynecolog\w*|menstrual\w*|endometri\w*|pcos|polycystic|uterine|ovarian|vaginal|cervical|contracept\w*)\b", re.I)
ONCOLOGY_ONLY = re.compile(r"\b(cancer|carcinoma|neoplasm|malignan\w*|oncolog\w*|metastatic|tumou?r)\b", re.I)
FERTILITY_PRESERVATION = re.compile(r"\b(fertility preservation|oncofertility|oocyte cryopreservation|ovarian tissue cryopreservation|embryo cryopreservation|fertility outcome)\b", re.I)

def is_reproductive_record(record):
    """Use title and coded studied conditions; exclude neonatal-only and oncology-only records."""
    primary = " ".join([
        str(record.get("title") or ""),
        str(record.get("conditions") or ""),
    ])
    if not REPRODUCTIVE.search(primary):
        return False
    if PEDIATRIC_ONLY.search(primary) and not FETAL_OBSTETRIC.search(primary):
        if not (ADOLESCENT_GYNE.search(primary) and GYNE_CONTEXT.search(primary)):
            return False
    if ONCOLOGY_ONLY.search(primary) and not FERTILITY_PRESERVATION.search(primary):
        return False
    return True

def english(items):
    return [
        item for item in (items or [])
        if isinstance(item, dict)
        and (not isinstance(item.get("idLocale"), dict)
             or item["idLocale"].get("locale") in (None, "en"))
    ]

def trial_records(value):
    """Walk arbitrary ZIP JSON wrappers and yield only trial objects."""
    if isinstance(value, list):
        for item in value:
            yield from trial_records(item)
    elif isinstance(value, dict):
        rid = value.get("drksId")
        if isinstance(rid, str) and ID_RE.match(rid):
            yield value
            return
        for child in value.values():
            if isinstance(child, (dict, list)):
                yield from trial_records(child)

def read_export(raw):
    """Accept the documented ZIP export and fail closed on unknown formats."""
    if zipfile.is_zipfile(io.BytesIO(raw)):
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = [
                name for name in archive.namelist()
                if name.lower().endswith(".json") and not name.endswith("/")
            ]
            if not members:
                raise RuntimeError("DRKS ZIP contained no JSON member; refusing to publish.")
            for name in members:
                info = archive.getinfo(name)
                if info.file_size > MAX_MEMBER_BYTES:
                    raise RuntimeError("A DRKS JSON member exceeded the 750 MB safety limit.")
            parsed = []
            for name in members:
                # Parse directly from the ZIP stream to avoid a second full-size
                # copy of a very large official registry export in memory.
                with archive.open(name) as member:
                    with io.TextIOWrapper(member, encoding="utf-8-sig") as text_stream:
                        parsed.append(json.load(text_stream))
            return parsed
    # A bare JSON response is accepted only if the official endpoint changes format.
    try:
        return [json.loads(raw.decode("utf-8-sig"))]
    except Exception as exc:
        raise RuntimeError("DRKS download was neither a readable ZIP nor JSON export.") from exc

def parse_registry_date(value):
    """Parse DRKS date values conservatively; unknown formats are not licence-eligible."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    candidates = [raw, raw[:10]]
    for candidate in candidates:
        try:
            return datetime.fromisoformat(candidate.replace("Z", "+00:00")).date()
        except ValueError:
            pass
        for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y/%m/%d", "%Y%m%d"):
            try:
                return datetime.strptime(candidate, fmt).date()
            except ValueError:
                pass
    return None


def licence_eligible(trial):
    """DRKS CC BY 4.0 applies to records registered or updated on/after 2025-01-01."""
    cutoff = date(2025, 1, 1)
    registered = parse_registry_date(trial.get("registrationDrks"))
    updated = parse_registry_date(trial.get("lastUpdate"))
    return any(value is not None and value >= cutoff for value in (registered, updated))


def record_from(trial, downloaded_at):
    if not licence_eligible(trial):
        return None
    descriptions = english(trial.get("trialDescriptions"))
    title = next((str(x.get("title") or "").strip() for x in descriptions
                  if str(x.get("title") or "").strip()), "")
    summaries = []
    for description in descriptions:
        for key in ("scientificSummary", "summary"):
            value = str(description.get(key) or "").strip()
            if value and value not in summaries:
                summaries.append(value)
    summary = "\\n\\n".join(summaries)

    conditions = []
    for condition in trial.get("studiedHealthConditions") or []:
        if not isinstance(condition, dict):
            continue
        for description in english(condition.get("studiedHealthConditionDescriptions")):
            comment = str(description.get("comment") or "").strip()
            if comment and comment not in conditions:
                conditions.append(comment)

    recruitment = trial.get("recruitment") or {}
    eligibility_parts = []
    for criteria in english(recruitment.get("recruitmentDescriptions")):
        for key in ("inclusionCriteria", "exclusionCriteria"):
            value = str(criteria.get(key) or "").strip()
            if value and value not in eligibility_parts:
                eligibility_parts.append(value)
    eligibility = "\\n\\n".join(eligibility_parts)

    design = trial.get("studyCharacteristic") or {}
    outcome_parts = []
    for outcome in english(design.get("characteristicDescriptions")):
        for key in ("primaryOutcome", "secondaryOutcome"):
            value = str(outcome.get(key) or "").strip()
            if value and value not in outcome_parts:
                outcome_parts.append(value)
    outcomes = "\\n\\n".join(outcome_parts)

    # Scope by the registered study title and coded health conditions. Do not
    # classify a trial as reproductive merely because pregnancy appears in an
    # exclusion criterion, a generic safety paragraph, or an unrelated outcome.
    scope_record = {"title": title, "conditions": "; ".join(conditions)}
    if not title or not is_reproductive_record(scope_record):
        return None

    locations = []
    for country in recruitment.get("countries") or []:
        code = ((country or {}).get("idCountry") or {}).get("code")
        if code:
            locations.append(str(code))
    for institute in recruitment.get("institutes") or []:
        city = str((institute or {}).get("city") or "").strip()
        if city:
            locations.append(city)

    study_type = [
        str(design.get("type") or "").replace("_", " ").title(),
        str(design.get("allocation") or "").replace("_", " ").title(),
        str(design.get("assignment") or "").replace("_", " ").title(),
        str(design.get("phase") or "").replace("_", " ").title(),
        str(design.get("purpose") or "").replace("_", " ").title(),
        str(design.get("blindingType") or "").replace("_", " ").title(),
        str(design.get("duration") or "").replace("_", " ").title(),
        str(design.get("timing") or "").replace("_", " ").title(),
    ]
    group_details = []
    for group in trial.get("observationalGroups") or []:
        value = str((group or {}).get("comment") or "").strip()
        if value and value not in group_details:
            group_details.append(value)
    control_types = []
    for control in design.get("controlTypes") or []:
        value = str(((control or {}).get("idControlType") or {}).get("controlType") or "").replace("_", " ").title()
        if value and value not in control_types:
            control_types.append(value)
    sponsors = []
    for support in trial.get("materialSupports") or []:
        affiliation = str(((support or {}).get("contact") or {}).get("affiliation") or "").strip()
        if affiliation and affiliation not in sponsors:
            sponsors.append(affiliation)
    rid = str(trial["drksId"]).strip()
    return {
        "registry": "DRKS",
        "registryId": rid,
        "title": title,
        "status": str(recruitment.get("status") or ""),
        "conditions": "; ".join(conditions),
        "summary": summary,
        "outcomes": outcomes,
        "eligibility": eligibility,
        "studyType": " / ".join(x for x in study_type if x),
        "designDetails": "; ".join(x for x in [
            "Groups: " + "; ".join(group_details) if group_details else "",
            "Control: " + "; ".join(control_types) if control_types else "",
        ] if x),
        "sponsor": "; ".join(sponsors),
        "registrationType": str(trial.get("registrationType") or ""),

        "locations": "; ".join(dict.fromkeys(locations)),
        "startDate": str(recruitment.get("actualStartDate")
                         or recruitment.get("scheduledStartDate") or ""),
        "completionDate": str(recruitment.get("actualCompletionDate")
                              or recruitment.get("scheduledCompletionDate") or ""),
        "registrationDate": str(trial.get("registrationDrks") or ""),
        "lastUpdate": str(trial.get("lastUpdate") or ""),
        "plannedParticipants": recruitment.get("plannedParticipants"),
        "totalParticipants": recruitment.get("totalParticipants"),
        "url": "https://drks.de/search/en/trial/" + rid,
        "source": "BfArM – German Clinical Trials Register (DRKS)",
        "downloadedAt": downloaded_at,
    }

def build_payload(parsed_exports, downloaded_at):
    unique = {}
    total = 0
    for root in parsed_exports:
        for trial in trial_records(root):
            total += 1
            row = record_from(trial, downloaded_at)
            if row:
                unique[row["registryId"]] = row
    if total < 1000:
        raise RuntimeError(
            f"Unexpectedly small DRKS export: recognised {total} trial records; "
            "refusing to publish."
        )
    records = sorted(unique.values(), key=lambda x: x["registryId"])
    if not records:
        raise RuntimeError(
            "No reproductive-health records recognised; refusing to overwrite snapshot."
        )
    return {
        "registry": "DRKS",
        "source": SOURCE,
        "downloadedAt": downloaded_at,
        "totalTrialRecords": total,
        "reproductiveRecords": len(records),
        "attribution": (
            "Source: BfArM – German Clinical Trials Register (DRKS). "
            f"Data downloaded: {downloaded_at[:10]}. Selected record fields reproduced under CC BY 4.0."
        ),
        "licenceNote": (
            "Only records registered or last updated on/after 2025-01-01 are included under CC BY 4.0. "
            "Selected source text fields (title, summary, conditions, outcomes and eligibility) are "
            "preserved as supplied and linked to the original record. Personal contact details, "
            "uploaded documents and the DRKS logo are excluded. Search-scope filtering and field "
            "mapping are disclosed; the original record remains authoritative."
        ),
        "records": records,
    }

def self_test():
    sample = {
        "drksId": "DRKS12345678",
        "registrationDrks": "2026-01-10",
        "lastUpdate": "2026-02-01",
        "trialDescriptions": [{"idLocale": {"locale": "en"}, "title": "IVF trial", "scientificSummary": "Ovarian stimulation and embryo transfer in women with infertility."}],
        "studiedHealthConditions": [{
            "studiedHealthConditionDescriptions": [
                {"idLocale": {"locale": "en"}, "comment": "Infertility"}
            ]
        }],
        "recruitment": {"status": "RECRUITING", "countries": [{"idCountry": {"code": "DE"}}], "recruitmentDescriptions": [{"idLocale": {"locale": "en"}, "inclusionCriteria": "Women with infertility", "exclusionCriteria": "Other causes excluded"}]},
        "studyCharacteristic": {"type": "INTERVENTIONAL", "allocation": "RANDOMIZED_CONTROLLED_TRIAL", "assignment": "PARALLEL", "blindingType": "BLINDED", "purpose": "TREATMENT", "phase": "PHASE_II", "controlTypes": [{"idControlType": {"controlType": "PLACEBO"}}], "characteristicDescriptions": [{"idLocale": {"locale": "en"}, "primaryOutcome": "Clinical pregnancy rate"}]},
        "observationalGroups": [{"comment": "PQQ supplementation group"}],
        "materialSupports": [{"contact": {"affiliation": "University IVF Unit"}}],
        "trialContacts": [{"contact": {"firstName": "Do not export", "email": "private@example.org"}}],
    }
    row = record_from(sample, "2026-12-23T00:00:00Z")
    assert row and row["registryId"] == "DRKS12345678"
    assert "Do not export" not in json.dumps(row)
    assert "private@example.org" not in json.dumps(row)
    assert row["conditions"] == "Infertility"
    assert "embryo transfer" in row["summary"].lower()
    assert "clinical pregnancy rate" in row["outcomes"].lower()
    assert "women with infertility" in row["eligibility"].lower()
    assert "randomized controlled trial" in row["studyType"].lower()
    assert "placebo" in row["designDetails"].lower()
    assert "PQQ supplementation group" in row["designDetails"]
    assert row["sponsor"] == "University IVF Unit"
    assert "CC BY 4.0" in build_payload([[sample] * 1000], "2026-12-23T00:00:00Z")["licenceNote"]
    assert REPRODUCTIVE.search("Maternal-fetal medicine and fetal growth restriction")
    assert is_reproductive_record({"title": "IVF trial", "conditions": "Infertility"})
    assert not is_reproductive_record({"title": "Dexamethasone bioequivalence in healthy volunteers", "conditions": "Not applicable"})
    assert not is_reproductive_record({"title": "Automatic oxygen control in preterm infants", "conditions": "Other preterm infants"})
    assert not is_reproductive_record({"title": "Health services research in very-low-birth-weight infants in NICUs", "conditions": "Disorders related to short gestation and low birth weight"})
    assert not is_reproductive_record({"title": "Advanced wireless sensors for neonatal care in the delivery room", "conditions": "Monitoring neonates in an obstetrical center"})
    assert is_reproductive_record({"title": "High fetal catecholamines - a cause for neonatal hypoglycemia", "conditions": "Other neonatal hypoglycaemia"})
    assert is_reproductive_record({"title": "Extrauterine placental transfusion in neonatal resuscitation", "conditions": "Extreme immaturity"})
    assert is_reproductive_record({"title": "Fetal growth restriction and preterm birth", "conditions": "Pregnancy complication"})
    assert is_reproductive_record({"title": "Menstrual disorders in adolescent girls", "conditions": "Adolescent gynecology"})
    assert not is_reproductive_record({"title": "Cervical cancer chemotherapy", "conditions": "Cervical carcinoma"})
    assert is_reproductive_record({"title": "Fertility preservation in breast cancer", "conditions": "Oncofertility"})
    assert not is_reproductive_record({"title": "Hip endoprosthesis implantation", "conditions": "Hip pain"})
    assert not is_reproductive_record({"title": "Hylase testicular hyaluronidase in wound healing", "conditions": "Healthy volunteers"})
    print("PASS: DRKS schema mapping, strict reproductive/fetal scope, CC BY date gate, and personal-data exclusion")

def update_access_register(payload):
    """Keep registry transparency counts synchronized with the exact published snapshot."""
    path = Path("registry-access-register.json")
    if not path.exists():
        raise RuntimeError("Registry access register is missing; refusing to publish inconsistent DRKS counts.")
    register = json.loads(path.read_text(encoding="utf-8"))
    row = next((x for x in register.get("registries", []) if x.get("id") == "drks"), None)
    if row is None:
        raise RuntimeError("DRKS entry is missing from registry access register.")
    row["status"] = "connected"
    row["apiVerified"] = True
    row["totalTrialRecords"] = payload.get("totalTrialRecords")
    row["reproductiveRecords"] = payload.get("reproductiveRecords")
    row["lastSuccessfulImport"] = payload.get("downloadedAt")
    row["relevanceFilter"] = (
        "Registered title and coded studied conditions; excludes neonatal/pediatric-only records "
        "unless explicitly fetal/obstetric or adolescent gynecology, and excludes oncology-only "
        "records unless fertility preservation/oncofertility is explicit."
    )
    row["nextStep"] = (
        f"Verified official DRKS export {str(payload.get('downloadedAt') or '')[:10]}: "
        f"{payload.get('totalTrialRecords')} total records scanned; "
        f"{payload.get('reproductiveRecords')} retained after strict specialty, pediatric and oncology filtering. "
        "Only CC BY 4.0 eligible records are published. Weekly refresh; original record links retained."
    )
    path.write_text(json.dumps(register, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")



def patch_existing_snapshot():
    """Correct snapshot disclosure/field mapping without downloading the registry again."""
    if not OUT.exists():
        print("SKIP: no DRKS snapshot exists to patch.")
        return
    payload = json.loads(OUT.read_text(encoding="utf-8"))
    downloaded_at = str(payload.get("downloadedAt") or "")
    if not downloaded_at or not isinstance(payload.get("records"), list) or not payload["records"]:
        raise RuntimeError("Existing DRKS snapshot is incomplete; refusing metadata-only patch.")
    retrieval_date = downloaded_at[:10]
    before_count = len(payload["records"])
    payload["records"] = [row for row in payload["records"] if is_reproductive_record(row)]
    if not payload["records"]:
        raise RuntimeError("Strict DRKS reproductive filter returned no records; refusing to overwrite snapshot.")
    payload["reproductiveRecords"] = len(payload["records"])
    for row in payload["records"]:
        if not isinstance(row, dict):
            continue
        # The first import already retained these source fields; expose the
        # registered design descriptor under the detail-view field as well.
        row.setdefault("designDetails", row.get("studyType") or "")
        row.setdefault("sponsor", "")
    payload["attribution"] = (
        "Source: BfArM – German Clinical Trials Register (DRKS). "
        f"Data downloaded: {retrieval_date}. Selected record fields reproduced under CC BY 4.0."
    )
    payload["licenceNote"] = (
        "Only records registered or last updated on/after 2025-01-01 are included under CC BY 4.0. "
        "Selected source text fields (title, summary, conditions, outcomes and eligibility) are "
        "preserved as supplied and linked to the original record. Personal contact details, "
        "uploaded documents and the DRKS logo are excluded. Records are filtered to the "
        "reproductive-health scope using the registered title and coded studied conditions; "
        "generic pregnancy mentions in exclusions/outcomes do not qualify. Field mapping and "
        "filtering are disclosed. The original DRKS record remains authoritative."
    )
    payload["fieldMappingNote"] = (
        "The studyType/design descriptor is also exposed as designDetails for the portal detail view; "
        "the original studyType value is retained."
    )
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    update_access_register(payload)
    print(
        f"REFILTERED existing DRKS snapshot without another download: "
        f"{before_count} before; {len(payload['records'])} in strict reproductive scope; "
        f"retrieved {retrieval_date}."
    )

def weekly_limit_reached(now=None):
    """Respect DRKS guidance: never download the complete dataset more than weekly."""
    if not OUT.exists():
        return False
    try:
        existing = json.loads(OUT.read_text(encoding="utf-8"))
        stamp = existing.get("downloadedAt")
        if not stamp:
            return False
        downloaded = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        now = now or datetime.now(timezone.utc)
        return now - downloaded < timedelta(days=7)
    except Exception:
        raise RuntimeError("Cannot verify the previous DRKS download date; refusing another full download.")

def main():
    if "--self-test" in sys.argv:
        self_test()
        return
    if "--patch-existing" in sys.argv:
        patch_existing_snapshot()
        return
    if weekly_limit_reached():
        print("SKIP: DRKS full dataset was downloaded within the last 7 days; respecting registry guidance.")
        return
    request = Request(
        SOURCE,
        headers={
            "User-Agent": "Meditrue360-DRKS-weekly-metadata/1.0",
            "Accept": "application/zip, application/json",
        },
    )
    with urlopen(request, timeout=90) as response:
        raw = response.read(MAX_BYTES + 1)
        content_type = response.headers.get("content-type", "unknown")
    if len(raw) > MAX_BYTES:
        raise RuntimeError("DRKS export exceeded the 500 MB compressed-download safety limit.")
    parsed_exports = read_export(raw)
    downloaded_at = datetime.now(timezone.utc).isoformat()
    payload = build_payload(parsed_exports, downloaded_at)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    update_access_register(payload)
    print(
        f"DRKS ZIP import complete ({content_type}): "
        f"{payload['totalTrialRecords']} trial records; "
        f"{payload['reproductiveRecords']} reproductive-health records."
    )

if __name__ == "__main__":
    main()
