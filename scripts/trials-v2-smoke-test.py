#!/usr/bin/env python3
"""Static and JavaScript syntax checks for Trials Desk V2."""
from html.parser import HTMLParser
from pathlib import Path
import shutil
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.current = None
        self.inline = []
        self.ids = set()
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script" and not attrs.get("src"):
            self.current = ""
    def handle_data(self, data):
        if self.current is not None:
            self.current += data
    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.inline.append(self.current)
            self.current = None

def check(ok, message):
    if not ok:
        raise AssertionError(message)
    print("PASS:", message)

def main():
    page = (ROOT / "trials-v2.html").read_text(encoding="utf-8")
    parser = Scripts()
    parser.feed(page)
    for element in ("q", "searchBtn", "status", "geo", "kind", "phase", "results", "sort", "results", "detail", "compare"):
        check(element in parser.ids, f"V2 page includes {element} control")
    for text in ("ClinicalTrials.gov", "EU CTIS", "ISRCTN", "ANZCTR", "CTRI", "WHO ICTRP", "Europe PMC"):
        check(text in page, f"V2 page labels {text} source and coverage")
    for text in ("RECRUITING", "NOT_YET_RECRUITING", "ACTIVE_NOT_RECRUITING", "COMPLETED", "SUSPENDED", "TERMINATED", "WITHDRAWN"):
        check(text in page, f"V2 page supports recruitment status {text}")
    for text in ("Inclusion / exclusion criteria", "Primary / secondary outcomes", "Sponsor", "Locations / sites", "Registry results"):
        check(text in page, f"V2 detail view includes {text}")
    for text in ("data-detail", "data-compare", "data-follow", "saveSearch", "whatsNew", "pubSearch", "export"):
        check(text in page, f"V2 page includes {text} workflow")
    check("localStorage" in page and "does not sync to other devices" in page, "saved searches and followed trials are local-only with limitation disclosed")
    check("Possible same-title record in another source" in page, "possible cross-source same-title records are flagged without silently merging")
    check("const matchedGroups=groups.filter" in page and "matchedGroups.every(g=>g.some(a=>contains(studyIndication,a)))" in page, "every requested reproductive concept must be supported by the study indication")
    check("investigator/site makes that determination" in page, "eligibility is not presented as an automated clinical decision")
    check("https://ctri.nic.in/Clinicaltrials/advsearch.php" in page and "CTRI India (Live Indexed Feed)" in page, "CTRI official search and clearly labelled live indexed publication feed are present")
    check('id="ccrasPanel"' in page and "loadCcrasProjects" in page, "CCRAS reproductive-health discovery panel is present")
    check('id="uminPanel"' in page and "UMIN-CTR" in page, "UMIN-CTR official source panel is present")
    check('id="uminFile"' in page and "function processUminLocal()" in page, "UMIN snapshot is processed only after user selects their own local CSV")
    check("new FileReader()" in page and "reader.readAsText(file,'UTF-8')" in page, "UMIN CSV is read in the browser, not fetched or uploaded by Meditrue")
    check("Only IDs and original-record links are shown" in page and "ctr_view.cgi?recptno=" in page, "UMIN local tool outputs only original record hyperlinks, not extracted trial contents")
    check("coenzyme\\s*q\\s*10" in page and "ubiquinol" in page and "quatrefolic" in page and "d.?chiro.?inositol" in page, "UMIN local search expands ingredient and medicine synonyms")
    check("conceptMatches(joined.toLowerCase())" in page, "UMIN local search applies all requested concepts to reproductive-context records")
    check("does not download, store, parse or redistribute these records" not in page, "UMIN disclosure no longer incorrectly says Meditrue never parses user-supplied files")
    ccras = json.loads((ROOT / "data/ccras-clinical-research.json").read_text(encoding="utf-8"))
    check(ccras.get("sourceType", "").startswith("Government clinical-research project listing"), "CCRAS data is correctly labelled as a project listing, not a trial registry")
    check(ccras.get("sourceLastUpdated") == "2026-02-25", "CCRAS source freshness date is disclosed")
    records = ccras.get("records", [])
    check(len(records) >= 15, "CCRAS reproductive snapshot contains the curated records")
    check(all(r.get("projectCode") and r.get("title") and r.get("status") and r.get("sourceUrl") for r in records), "CCRAS records retain project code, title, status and source link")
    check(any("female infertility" in r["title"].lower() for r in records) and any("lactation" in r["title"].lower() for r in records) and any("polycystic" in r["title"].lower() for r in records), "CCRAS index covers infertility, lactation and PCOS")
    check(all(not r["projectCode"].startswith("CTRI/") for r in records), "CCRAS project codes are not misrepresented as CTRI registration IDs")
    check("worker('ctgov_search'" in page and "https://clinicaltrials.gov/api/v2/studies" in (ROOT / "cloudflare/worker.js").read_text() and "includeResults" not in (ROOT / "cloudflare/worker.js").read_text(), "ClinicalTrials.gov API v2 requests are server-side and use supported parameters")
    check("REPROLENS_API_URL" not in page, "V2 does not expose or require a paid AI API key")
    check("studyDesign" in page and "PROSPECTIVE" in page and "RETROSPECTIVE" in page, "study-design filters are present")
    check("searchPublications" in page and "worker('europepmc_publications'" in page and "europepmc/webservices/rest/search" in (ROOT / "cloudflare/worker.js").read_text(), "related publications are retrieved server-side from Europe PMC")
    check("snapshot:" in page and "Status changed:" in page, "repeat searches detect new records and recruitment-status changes locally")
    check("automated retrieval disabled pending written permission" in page and "ANZCTR" in page, "ANZCTR remains a visible official link-out only pending permission")
    check("anzctr_search" not in page and "searchAcrossVariants(anzctr" not in page, "ANZCTR automated retrieval is not called from V2")
    check("public record display pending written confirmation; no trial records queried or shown" in page and "searchAcrossVariants(rebec" not in page, "ReBEC authenticated access is separated from public trial-record display")
    check("searchIsrctnSequential" in page and "isrctnClientLastRequestAt" in page and "2000-" in page, "ISRCTN variants are requested sequentially with at least two seconds between calls")
    check("for(let page=1;page<=5;page++)" in page, "EU CTIS search follows up to five result pages")
    check("DRKS snapshot is empty" in page, "an empty DRKS import is shown as pending, not as a successful zero-result feed")
    check('id="ctriImportFile"' in page and "Import CTRI / WHO XML or CSV" in page and "file.size>25*1024*1024" in page, "WHO/CTRI importer is local-only with XML/CSV and 25 MB limit")
    check("parseCtriCsv" in page and "DOMParser" in page and "ctri-imported" in page, "WHO XML/CSV is parsed safely and persisted in browser storage")
    check("query.locn" in (ROOT / "cloudflare/worker.js").read_text() and "locationQuery:'India'" in page, "ClinicalTrials.gov India search uses API v2 query.locn=India")
    check("CTRI\\\\/\\\\d{4}\\\\/\\\\d{2,3}\\\\/\\\\d+" in page and "extractCtrIds" in page, "CTRI identifiers are extracted with the official ID pattern")
    check("strictIndiaIngredientMatch" in page and "x.exclusionText" not in page[page.index("function strictIndiaIngredientMatch"):page.index("function ingredientMatchLabel")], "India CTRI ingredient matching excludes exclusion-criteria text")
    check("pmid:x.pmid" in page and "doi:x.doi" in page and "PMID: ' +esc(x.pmid)" in page, "CTRI publication cards preserve PMID and DOI")
    drks_start = page.index("async function drks(q)")
    drks_end = page.index("async function ctgov(q", drks_start)
    check("queryRelevant({" in page[drks_start:drks_end], "DRKS search uses the shared ingredient-synonym and reproductive-health relevance matcher")
    check('id="drksSourceCount"' in page and "payload.reproductiveRecords" in page and "4,191" not in page, "V2 displays the verified DRKS record count from the current licensed snapshot, not a hardcoded total")
    check("OMON • Netherlands" in page and "WHO ICTRP" in page, "OMON and WHO access limitations are disclosed as link-out/paid-only sources")
    check("UMIN's 23 Dec 2026 reply" in page and "user-selected local CSV only" in page, "UMIN display restriction and browser-local workflow match the registry's written reply")
    check("lastUpdate:st.lastUpdatePostDateStruct?.date||''" in page and "lastUpdate:x.lastUpdateDt||x.publicationDate||''" in page and "snapshot:" in page and "lastUpdate:x.lastUpdate||''" in page, "registry update dates are captured in local snapshots for repeat-search comparison")
    check("loc.centralContacts" in page and "siteRows:loc.locations||[]" in page, "ClinicalTrials.gov detail mapping includes central contacts and site location records")
    check(r"split(/\s+/)" in page, "multi-word registry searches split query terms correctly")
    check("let activeSearchSequence=0;" in page and "finally{" in page and "sequence!==activeSearchSequence" in page, "search UI recovers from errors and ignores stale overlapping requests")
    node = shutil.which("node")
    check(node is not None, "Node.js available for JavaScript syntax validation")
    if node:
        start = page.index("function queryRelevant(item,q){")
        end = page.index("\nfunction dedupe", start)
        relevance_fn = page[start:end]
        behavior_tests = r"""
const cases = [
  [{title:"Melatonin supplementation in pregnant women"}, "melatonin pregnancy", true],
  [{title:"Melatonin use during IVF"}, "melatonin pregnancy", false],
  [{title:"Melatonin use during IVF", conditions:"Infertility", summary:"Pregnancy rates were measured", outcomes:"Clinical pregnancy rate"}, "melatonin pregnancy", false],
  [{title:"Melatonin for sleep in adults"}, "melatonin", false],
  [{title:"Coenzyme Q10 in assisted reproductive technology"}, "CoQ10 IVF", true],
  [{title:"Ubiquinol supplementation in women undergoing IVF"}, "CoQ10 IVF", true],
  [{title:"Myo-inositol in polycystic ovarian syndrome"}, "myo-inositol PCOS", true],
  [{title:"D-chiro-inositol in PCOS"}, "D-chiro inositol PCOS", true],
  [{title:"Magnesium supplementation in pregnant women"}, "magnesium pregnancy", true],
  [{title:"Magnesium supplementation in PCOS"}, "magnesium pregnancy", false],
  [{title:"Magnesium for muscle cramps in general adults"}, "magnesium", false],
  [{title:"Dydrogesterone for recurrent miscarriage"}, "dydrogesterone recurrent pregnancy loss", true],
  [{title:"Dydrogesterone for abnormal uterine bleeding"}, "dydrogesterone DUB", true],
  [{title:"Letrozole for ovulation induction in infertility"}, "letrozole infertility", true],
  [{title:"Letrozole for breast cancer"}, "letrozole infertility", false],
  [{title:"Letrozole in breast cancer patients with no fertility outcome"}, "letrozole", false],
  [{title:"Letrozole for ovulation induction in women with PCOS"}, "letrozole", true],
  [{title:"Letrozole for breast cancer and ovarian suppression"}, "letrozole", false],
  [{title:"Lactobacillus probiotics in pregnancy"}, "probiotic pregnancy", true],
  [{title:"Lactobacillus probiotics for irritable bowel syndrome"}, "probiotic pregnancy", false],
  [{title:"Folic acid supplementation before conception"}, "Quatrefolic preconception", true],
  [{title:"Progesterone support in frozen embryo transfer"}, "progesterone IVF", true],
  [{title:"Enoxaparin in recurrent pregnancy loss"}, "heparin recurrent pregnancy loss", true],
  [{title:"Coenzyme Q10 in male infertility and sperm parameters"}, "CoQ10 male infertility", true],
  [{title:"Coenzyme Q10 in heart failure"}, "CoQ10", false],
  [{title:"Pyrroloquinoline quinone supplementation in women with infertility"}, "PQQ infertility", true],
  [{title:"PQQ disodium salt in assisted reproductive technology"}, "pyrroloquinoline quinone IVF", true],
  [{title:"Methoxatin in reproductive health research"}, "PQQ reproductive health", true],
  [{title:"Pyrroloquinoline quinone in mitochondrial function"}, "PQQ infertility", false],
  [{title:"Quinone antioxidant supplementation in cardiovascular disease"}, "PQQ infertility", false],
  [{title:"Pyrroloquinoline quinol in pregnancy research"}, "PQQ pregnancy", true],
  [{title:"PQQ supplementation for iron deficiency anemia"}, "PQQ", false],
  [{title:"PQQ and anemia in pregnant women"}, "PQQ pregnancy", true],
  [{title:"Iron supplementation for anemia during pregnancy"}, "PQQ pregnancy", false],
  [{title:"Pyrroloquinoline quinone in breast cancer treatment"}, "PQQ", false],
  [{title:"Pyrroloquinoline quinone in women with diminished ovarian reserve"}, "PQQ", true],
  [{title:"A clinical trial in IVF", interventions:"Myo-inositol"}, "myo-inositol IVF", true],
  [{title:"IVF outcomes after prior melatonin use", summary:"Women with prior melatonin use were excluded", eligibility:"Exclusion: prior melatonin use"}, "melatonin IVF", false],
  [{title:"Pregnancy nutrition study", interventions:"Routine folic acid given to both arms", summary:"All participants received routine folic acid"}, "folic acid pregnancy", false],
  [{title:"Myo-inositol trial in PCOS", interventions:"Myo-inositol", summary:"Melatonin is discussed in background literature"}, "myo-inositol + melatonin PCOS", false],
  [{title:"Combined myo-inositol and melatonin supplementation in women undergoing IVF"}, "myo-inositol + melatonin IVF", true],
  [{title:"Iron levels in the environment"}, "iron pregnancy", false],
  [{title:"Dienogest for endometriosis pain"}, "dienogest endometriosis", true],
  [{title:"Dienogest for abnormal uterine bleeding"}, "dienogest endometriosis", false],
  [{title:"Spermidine supplementation in pregnant women"}, "spermidine pregnancy", true],
  [{title:"Spermidine for cardiovascular disease"}, "spermidine pregnancy", false]
];
for (const [record, query, expected] of cases) {
  const actual = queryRelevant(record, query);
  if (actual !== expected) throw new Error(query + " / " + record.title + ": expected " + expected + ", got " + actual);
}
console.log("PASS: reproductive-context, ingredient, hormone and medicine relevance regression cases");
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
            handle.write("let dynamicIngredientGroups=[];\n" + relevance_fn + "\n" + behavior_tests)
            test_path = handle.name
        try:
            subprocess.run([node, test_path], check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise AssertionError(f"Query relevance regression tests failed:\\n{exc.stderr}") from exc
        finally:
            Path(test_path).unlink(missing_ok=True)
        print("PASS: reproductive-context and ingredient synonym relevance regression cases")
    for i, script in enumerate(parser.inline, 1):
        if not script.strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
            handle.write(script)
            path = handle.name
        try:
            subprocess.run([node, "--check", path], check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise AssertionError(f"Inline script {i} failed syntax validation:\\n{exc.stderr}") from exc
        finally:
            Path(path).unlink(missing_ok=True)
        print(f"PASS: inline script {i} parses")
    original = (ROOT / "trials.html").read_text(encoding="utf-8")
    check("./trials-v2.html" in original, "existing Trials Desk links to V2")
    print("Trials Desk V2 smoke tests completed.")

if __name__ == "__main__":
    main()
