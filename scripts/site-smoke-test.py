#!/usr/bin/env python3
"""Offline source, scope, homepage and syntax checks for the Meditrue 360 development branch."""
from html.parser import HTMLParser
from pathlib import Path
import json
import importlib.util
import base64
import gzip
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FAILURES = 0

def check(ok, message):
    global FAILURES
    if ok:
        print("PASS:", message)
    else:
        FAILURES += 1
        print("FAIL:", message)

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.inline_scripts = []
        self.current_script = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script" and not attrs.get("src"):
            script_type = (attrs.get("type") or "").lower()
            if script_type not in ("application/ld+json", "application/json"):
                self.current_script = ""
    def handle_data(self, data):
        if self.current_script is not None:
            self.current_script += data
    def handle_endtag(self, tag):
        if tag == "script" and self.current_script is not None:
            self.inline_scripts.append(self.current_script)
            self.current_script = None

def load_text(path):
    return (ROOT / path).read_text(encoding="utf-8")

def parse_page(path):
    source = load_text(path)
    parser = PageParser()
    parser.feed(source)
    return source, parser

def node_check(node, source, label, module=False):
    args = [node, "--input-type=module", "--check"] if module else [node, "--check"]
    result = subprocess.run(args, input=source, text=True, capture_output=True)
    check(result.returncode == 0, label + " JavaScript syntax")
    if result.returncode:
        print(result.stderr[-2000:])

def main():
    node = shutil.which("node")
    check(node is not None, "Node.js is available for syntax checks")
    if not node:
        raise SystemExit(1)

    index, home = parse_page("index.html")
    check("<title>Meditrue 360 | Clinical Evidence Workspace</title>" in index, "premium homepage title is current")
    check("Evidence at your fingertips." in index and "Judgement in your hands." in index, "homepage communicates the doctor-first principle")
    check(index.count('<section class="workspace"') == 1, "homepage has exactly one active research workspace")
    check('href="./trials.html"' in index, "the only primary CTA opens the Trials and AI workspace")
    check(index.count('<article class="soon-card">') == 3, "homepage has three secondary Coming Soon cards")
    for label in ("NutriCare 360", "OB/GYN Calculators", "Guideline &amp; Evidence Watch"):
        check(label in index, "Coming Soon roadmap includes " + label)
    check("You make the clinical call" in index and "never to replace your clinical expertise" in index, "doctor retains clinical authority")
    check(not any(link in home.links for link in ("./disease.html", "./molecule.html", "./connections.html", "./pico.html", "./clinic.html")), "future modules are not promoted as separate homepage workspaces")

    daily_spec = importlib.util.spec_from_file_location("daily_research_builder", ROOT / "scripts/build-daily-research.py")
    daily_builder = importlib.util.module_from_spec(daily_spec)
    daily_spec.loader.exec_module(daily_builder)
    check(not daily_builder.is_reproductive_research("Iron transporter IRT1 protects plant growth", "Iron is essential for Arabidopsis growth and iron deficiency responses."), "daily literature digest excludes unrelated plant iron research")
    check(daily_builder.is_reproductive_research("Iron deficiency anaemia in pregnancy", "Pregnant women with maternal iron deficiency were studied."), "daily literature digest retains pregnancy and maternal nutrition research")
    check(daily_builder.is_reproductive_research("Ovarian reserve in women with PCOS", "A reproductive endocrinology study of polycystic ovary syndrome."), "daily literature digest retains reproductive medicine research")
    check(not daily_builder.is_reproductive_research("Development of lateral haustoria in Striga", "The plant's maternal ovulation and seed development are described in maize crops."), "daily literature digest excludes botanical use of reproductive terms")
    check(not daily_builder.is_reproductive_research("CRISPR-derived haploid inducer lines in Fast-Flowering Mini-Maize", "Maternal haploid induction and female plant fertility were studied in maize crops."), "daily literature digest excludes botanical maternal/fertility terminology")
    check(daily_builder.is_reproductive_research("The placenta-newborn axis", "Maternal exposures, fetal adaptation and newborn health across pregnancy."), "daily literature digest retains maternal-fetal and perinatal research")
    check(daily_builder.is_reproductive_research("Breastfeeding assessment in preterm infants", "Clinical application of a breastfeeding assessment tool in preterm infants."), "daily literature digest retains breastfeeding and preterm-neonatal research")
    check(not daily_builder.is_reproductive_research("Placenta-derived dressing for diabetic foot ulcers", "Human placenta-derived mesenchymal cells were used in a diabetic foot wound cohort."), "daily literature digest excludes non-obstetric placenta-derived wound research")
    check(not daily_builder.is_reproductive_research("Tedizolid in preterm infants", "A phase 1 antibiotic pharmacokinetic study in preterm paediatric inpatients."), "daily literature digest excludes generic preterm-infant drug studies")
    check(daily_builder.is_reproductive_research("PQQ improves ovarian reserve in mice", "Pyrroloquinoline quinone improved follicular development and fertility in a mouse model."), "daily literature digest retains preclinical reproductive studies")
    check(not daily_builder.is_reproductive_research("Mass spectrometry profiling of Ascaris lumbricoides", "Lipidomics of a parasitic worm to identify drug targets for its reproductive system."), "daily literature digest excludes parasite-only reproductive biology")
    check(not daily_builder.is_reproductive_research("Drivers of systemic male-female allele frequency divergence in humans", "Population genetics analysis of sex-specific allele frequency patterns."), "daily literature digest excludes generic sex-difference genetics")
    check(daily_builder.is_reproductive_research("Electro-acupuncture for primary dysmenorrhea", "A randomized trial protocol in women with primary dysmenorrhea."), "daily literature digest retains clinical gynaecology and menstrual health")
    check(daily_builder.is_reproductive_research("Endometrial biopsy in abnormal uterine bleeding", "Clinical assessment of endometrial pathology in women with chronic abnormal uterine bleeding."), "daily literature digest retains abnormal uterine bleeding research")

    trials, trial_page = parse_page("trials.html")
    for element in ("qInput", "reprolens-workspace", "evidenceQuestion", "resultsList", "compareTray"):
        check(element in trial_page.ids, "main Trials page includes " + element)
    check("Global Reproductive Health Clinical Evidence Desk" in trials, "main search workspace is reproductive-health focused")
    check("filters = { obgyn: true, allMedical: false" in trials, "ingredient searches default to reproductive-only scope")
    for term in ("pregnan", "fetal", "foetal", "infertil", "ivf", "pcos", "endometri", "sperm", "androlog"):
        check(term in trials.lower(), "reproductive search vocabulary includes " + term)
    check("function isReproductiveScopeMatch(item)" in trials and "function isIngredientSearchQuery(rawQuery)" in trials, "relevance filter and unknown-ingredient detection are present")
    check("COMPOUND_ALIASES" in trials and "pyrroloquinoline" in trials.lower() and "methoxatin" in trials.lower(), "ingredient aliases include PQQ synonyms")
    check("coenzyme\\s*q" in trials.lower() and "ubiquinol" in trials.lower(), "CoQ10 and ubiquinol synonyms are present")
    check("resolveDynamicInterventionAliases" in trials and "fetchTrialRelay('ingredient_aliases'" in trials and "pubchem.ncbi.nlm.nih.gov" in load_text("cloudflare/worker.js") and "rxnav.nlm.nih.gov" in load_text("cloudflare/worker.js"), "dynamic ingredient expansion uses server-side public chemistry/drug vocabularies")
    check("const runAnzctr = false" in trials and "const runCris = false" in trials, "ANZCTR and CRiS automated retrieval remain disabled")
    check("ReBEC • authenticated API" in trials or "Authenticated ReBEC API" in trials, "ReBEC public-display status reflects written permission and API integration")
    check("window.TRIALS_RELAY_API_URL = 'https://meditrue360-trials-dev.wani-vijay.workers.dev'" in trials, "trial registry relays use the development Worker")
    check("fetchTrialRelay('europepmc_search'" in trials and "fetchTrialRelay('openalex_search'" in trials and "fetchTrialRelay('ctgov_search'" in trials, "main Trials page routes Europe PMC, OpenAlex and ClinicalTrials.gov through the backend Worker")
    check("fetch(`https://www.ebi.ac.uk/europepmc" not in trials and "fetch(`https://api.openalex.org" not in trials and "fetch(`https://clinicaltrials.gov/api" not in trials, "main Trials page contains no direct browser-to-registry API requests")
    check("window.REPROLENS_API_URL = 'https://meditrue360-trials-dev.wani-vijay.workers.dev'" in trials and "action:'reprolens_ai'" in trials, "ReproLens AI uses the development Worker proxy")
    check("includeResults" not in trials, "main ClinicalTrials.gov API v2 requests use supported parameters only")
    check(r"isIndia: /\bindia\b|\bindian\b/i.test(`${titleClean} ${fullAbs}`)" in trials, "India cohort tagging for indexed papers does not rely on author affiliation alone")
    check(r"isIndia: /\bindia\b/i.test(rec.locations || '')" in trials, "DRKS India cohort tagging uses registered study locations rather than abstract mentions")
    check(r"if (target === 'ct' && /\bOR\b/i.test(q)) return q;" in trials, "prebuilt boolean ClinicalTrials feed is not synonym-expanded twice")
    check(r"!/[\[\]{}]/.test(term)" in trials, "dynamic chemical aliases cannot inject unsupported bracket syntax into ClinicalTrials.gov")
    check("fertilityQualifier" in trials and "hasPcosConcept" in trials and "hasAssistedReproduction" in trials, "PCOS/IVF searches do not require an extra literal infertility token")
    check("buildCompoundInterventionQuery" in trials and "'query.intr'" in trials, "ingredient searches supplement whole-record matching with the CT.gov intervention field")
    check(all(nct in trials for nct in ("NCT00213148", "NCT03011684", "NCT02355600")), "known anastrozole/tamoxifen reproductive trials remain discovery anchors")
    check("sanitizeClinicalTrialsQuery(q)" in trials, "ClinicalTrials.gov query aliases are sanitized before API requests")
    check("q.replace(entry.rx, entry.ep)" in trials, "ClinicalTrials.gov clinical synonyms are grouped with OR rather than AND")
    check("const SUITE_URL = new URL('./', location.href).href;" in trials, "development snapshot and static assets resolve from the current deployment")
    check("askMeditrueEvidence()" in trials and "id=\"evidenceQuestion\"" in trials, "source-linked AI research assistant remains available inside the Trials workspace")
    check("./data/drks-reproductive.json" in trials and "DRKS Reproductive Health Trials" in trials, "licensed DRKS snapshot is merged into the single universal Trials search")
    check("function isReproductiveScopeMatch(item)" in trials and "stripNonTargetSentences" in trials and "item.eligibility" not in trials[trials.index("function isReproductiveScopeMatch(item)"):trials.index("function isPregnancyIngredientContextMatch", trials.index("function isReproductiveScopeMatch(item)"))], "reproductive relevance excludes pregnancy-only eligibility/exclusion mentions")
    check("return isReproductiveScopeMatch(it) && matchesIngredientSearch(it, plainBase)" in trials and "INGREDIENT_REPRODUCTIVE_CONTEXT_REGEX" not in trials, "cached and live ingredient results share the same strict reproductive-scope gate")
    reprolens_start = trials.index("async function searchReproLensEvidence(question)")
    reprolens_end = trials.index("async function askMeditrueEvidence()", reprolens_start)
    reprolens_search = trials[reprolens_start:reprolens_end]
    check("const rawBase = question.replace" in reprolens_search and "stopWords" in reprolens_search, "ReproLens strips conversational filler before sending natural-language queries to APIs")
    check(all(term in reprolens_search for term in ("gynecology", "infertility", "IVF", "male factor", "fetal")), "ReproLens AI retrieval spans gynecology, IVF, infertility, male fertility and fetal medicine")
    check(reprolens_search.count("records.filter(item => isReproductiveScopeMatch(item))") >= 2, "every initial and fallback ReproLens source result passes the reproductive-health relevance gate")
    check("gynecol\\w*" in trials and "gynaecol\\w*" in trials, "general gynecology/gynaecology studies are included in reproductive scope")
    check("if (!matchesTypedSearchWording(item)) return false;" in trials, "visible results must match the clinician's typed clinical concepts, not just any reproductive topic")
    check("ovulation induction" in trials and "fertility outcomes" in trials, "infertility searches include clinically relevant ovulation and conception synonyms")
    check("function splitPicoTerms(value)" in trials and "const aTerms = splitPicoTerms(a)" in trials and "const bTerms = splitPicoTerms(b)" in trials, "PICO builder accepts multiple intervention and comparator alternatives")
    check("const outcomeGroups = outcomeTerms.map" in trials and "const ctInterventions = [...aTerms, ...bTerms].join(' OR ')" in trials and "const ctPopulation = expandClinicalSynonyms(cond, 'ct')" in trials, "PICO searches OR-combine alternatives without quoting nested compound alias groups")
    if node:
        typed_start = trials.index("const TYPED_QUERY_CONCEPT_GROUPS = [")
        typed_end = trials.index("\n\n  // Classify retrieved records", typed_start)
        typed_source = trials[typed_start:typed_end]
        compound_start = trials.index("const COMPOUND_ALIASES = [")
        compound_end = trials.index("\n  ];", compound_start) + 5
        compound_source = trials[compound_start:compound_end]
        typed_tests = r"""
const dynamicInterventionAliases = new Map();
let activeTopicObj = null;
let lastQueryState = {plain:"",pub:"",label:"Search"};
function stripNonTargetSentences(value) { return String(value || ""); }
""" + compound_source + "\n" + typed_source + r"""
function expect(query, item, expected) {
  lastQueryState = {plain:query,pub:query,label:"Search"};
  const actual = matchesTypedSearchWording(item);
  if (actual !== expected) throw new Error(query + " / " + item.title + ": expected " + expected + ", got " + actual);
}
const femaleIvf = {title:"Gonadotropin dose in young IVF population with low AMH",condition:"female infertility; diminished ovarian reserve",topic:"women undergoing IVF/ICSI",interventions:"gonadotropin",outcomes:"live birth",fullAbstract:"Male factor infertility was an exclusion criterion."};
const maleFactor = {title:"Male factor infertility and semen quality",condition:"male infertility",topic:"andrology",interventions:"sperm motility assessment"};
const pcos = {title:"PCOS and infertility in women undergoing ovulation induction",condition:"polycystic ovary syndrome",topic:"anovulatory infertility"};
const pcosOnly = {title:"PCOS and metabolic outcomes",condition:"polycystic ovary syndrome",topic:"metabolic health"};
const coqIvf = {title:"Coenzyme Q10 pretreatment in women undergoing IVF",condition:"diminished ovarian reserve",interventions:"CoQ10"};
const coqPreg = {title:"Coenzyme Q10 supplementation during pregnancy",condition:"pregnancy",interventions:"CoQ10"};
const melatoninArt = {title:"Effects of melatonin in women with PCOS undergoing ART",condition:"PCOS",topic:"IVF and assisted reproduction",outcomes:"pregnancy outcomes"};
const melatoninPreg = {title:"Melatonin supplementation in pregnant women",condition:"pregnancy",topic:"maternal health",interventions:"melatonin"};
const pqqPreg = {title:"PQQ supplementation in pregnancy",condition:"pregnancy",interventions:"pyrroloquinoline quinone"};
const pqqFertility = {title:"PQQ supplementation in women with infertility",condition:"female infertility",interventions:"pyrroloquinoline quinone"};
const fgr = {title:"Maternal-fetal medicine and intrauterine growth restriction",condition:"IUGR",topic:"fetal growth restriction"};
const endometriosis = {title:"Endometriosis management in gynecology",condition:"endometriosis"};
const nonPmosControl = {title:"In-vitro Maturation With Fresh Embryo Transfer Versus Frozen Embryo Transfer in Women With NON-PMOS",condition:"female infertility",interventions:"in-vitro maturation"};
const ambiguousPmos = {title:"PMOS in OSA Pilot Study",condition:"obstructive sleep apnea"};
const truePmos = {title:"Polyendocrine Metabolic Ovarian Syndrome (PMOS) and reproductive outcomes",condition:"female infertility"};
expect("male infertility", femaleIvf, false);
expect("male infertility", maleFactor, true);
expect("PCOS infertility", pcos, true);
expect("PCOS infertility", pcosOnly, false);
expect("CoQ10 IVF", coqIvf, true);
expect("CoQ10 IVF", coqPreg, false);
expect("melatonin pregnancy", melatoninArt, false);
expect("melatonin pregnancy", melatoninPreg, true);
expect("PQQ pregnancy", pqqPreg, true);
expect("PQQ pregnancy", pqqFertility, false);
expect("fetal growth restriction", fgr, true);
expect("gynecology", endometriosis, true);
expect("PMOS", nonPmosControl, false);
expect("PCOS", nonPmosControl, false);
expect("PMOS", ambiguousPmos, false);
expect("PMOS", truePmos, true);
console.log("PASS: typed-query concept relevance regression cases");
"""
        node_check(node, typed_tests, "typed-query concept relevance regression cases")
        pico_start = trials.index("function splitPicoTerms(value)")
        pico_end = trials.index("\n  async function runPicoSearch", pico_start)
        pico_source = trials[pico_start:pico_end]
        pico_tests = pico_source + r"""
const actual = splitPicoTerms("Oral iron; ferric maltol, liposomal iron | IV iron, oral iron");
const expected = ["Oral iron","ferric maltol","liposomal iron","IV iron","oral iron"];
if (JSON.stringify(actual)!==JSON.stringify(expected)) throw new Error("PICO alternatives were not split correctly: "+JSON.stringify(actual));
console.log("PASS: multi-option PICO term parsing");
"""
        node_check(node, pico_tests, "multi-option PICO term parsing")
        domain_start = trials.index("function reproductiveEvidenceDomain(item)")
        domain_end = trials.index("\n\n  // Evidence overview", domain_start)
        domain_source = trials[domain_start:domain_end]
        domain_tests = r"""
function stripNonTargetSentences(value) { return String(value || ""); }
""" + domain_source + r"""
const fgrStudy = {title:"Hamburg phenotyping in preeclampsia and gestational diabetes",condition:"preeclampsia; gestational diabetes",outcomes:"fetal growth restriction"};
const pcosArtReview = {title:"Effects of melatonin in women with PCOS undergoing ART",condition:"PCOS",interventions:"melatonin",fullAbstract:"IVF studies and pregnancy outcomes were discussed."};
const ivfStudy = {title:"Coenzyme Q10 pretreatment in women undergoing IVF",condition:"infertility",interventions:"CoQ10"};
const maleStudy = {title:"Male factor infertility and semen quality",condition:"male infertility",interventions:"sperm analysis"};
if (reproductiveEvidenceDomain(fgrStudy)!=="Pregnancy & maternal health") throw new Error("Fetal/preeclampsia study mislabelled");
if (reproductiveEvidenceDomain(pcosArtReview)!=="Female fertility & gynaecology") throw new Error("PCOS ART review mislabelled from incidental abstract IVF mention");
if (reproductiveEvidenceDomain(ivfStudy)!=="IVF & assisted reproduction") throw new Error("IVF study domain not recognised");
if (reproductiveEvidenceDomain(maleStudy)!=="Male fertility") throw new Error("Male fertility study domain not recognised");
console.log("PASS: reproductive evidence-domain classification regression cases");
"""
        node_check(node, domain_tests, "reproductive evidence-domain classification regression cases")
        evidence_start = trials.index("function classifyEvidence(title, abs, sourceKey, phaseStr)")
        evidence_end = trials.index("\n\n  // Separate evidence by study population/model", evidence_start)
        evidence_source = trials[evidence_start:evidence_end]
        research_start = trials.index("function classifyResearchType(item)")
        research_end = trials.index("\n\n  function extractAppraisal", research_start)
        research_source = trials[research_start:research_end]
        type_tests = r"""
const GUIDELINE_REGEX = /guideline|consensus/i;
""" + evidence_source + "\n" + research_source + r"""
const review = classifyEvidence("Melatonin in Pregnancy-Related Disorders: A Review", "", "pubmed", "");
if (review.label !== "Evidence Synthesis • Review") throw new Error("Review was labelled as a clinical study");
if (classifyResearchType({title:"Melatonin in Pregnancy-Related Disorders: A Review",sourceKey:"pubmed"}) !== "Reviews & meta-analyses") throw new Error("Review model not labelled correctly");
if (classifyResearchType({title:"DRKS cohort in fetal medicine",sourceKey:"drks",studyType:"OBSERVATIONAL"}) !== "Registered observational study") throw new Error("DRKS observational record not labelled as registered observational study");
const drksObsEvidence = classifyEvidence("DRKS cohort in fetal medicine", "observational", "drks", "OBSERVATIONAL");
if (drksObsEvidence.label !== "Registered Study • Observational") throw new Error("DRKS observational record was labelled as a trial");
if (classifyResearchType({title:"DRKS interventional pregnancy study",sourceKey:"drks",studyType:"INTERVENTIONAL"}) !== "Registered human trial") throw new Error("DRKS interventional record not labelled as registered trial");
console.log("PASS: evidence type and registry study classification regression cases");
"""
        node_check(node, type_tests, "evidence type and registry study classification regression cases")
        ingredient_start = trials.index("function matchesIngredientSearch(item, rawQuery)")
        ingredient_end = trials.index("\n  function passesLocalFilters(item)", ingredient_start)
        ingredient_source = trials[ingredient_start:ingredient_end]
        ingredient_tests = r"""
const dynamicInterventionAliases = new Map();
function stripNonTargetSentences(value) { return String(value || ""); }
""" + compound_source + "\n" + ingredient_source + r"""
function expect(query, item, expected) {
  const actual = matchesIngredientSearch(item, query);
  if (actual !== expected) throw new Error(query + " / " + item.title + ": expected " + expected + ", got " + actual);
}
const sleepPaper = {title:"Transgenerational effects of sleep deprivation",fullAbstract:"Melatonin is a pineal hormone involved in circadian rhythm regulation."};
const melatoninReview = {title:"Melatonin in pregnancy-related disorders: a review"};
const coqBackground = {title:"MySyndrome rare disease patient registry",fullAbstract:"CoQ10 deficiency was mentioned as a metabolic cofactor in the background."};
const coqTrial = {title:"Coenzyme Q10 pretreatment in women undergoing IVF",interventions:"CoQ10"};
const pqqPregnancy = {title:"PQQ supplementation in pregnancy",condition:"pregnancy",interventions:"Pyrroloquinoline quinone (PQQ)"};
const pqqBackground = {title:"Maternal health and sleep",fullAbstract:"PQQ is a molecule involved in mitochondrial biology."};
expect("melatonin", sleepPaper, false);
expect("melatonin", melatoninReview, true);
expect("CoQ10 IVF", coqBackground, false);
expect("CoQ10 IVF", coqTrial, true);
expect("PQQ pregnancy", pqqPregnancy, true);
expect("PQQ pregnancy", pqqBackground, false);
console.log("PASS: direct/intervention-context ingredient relevance regression cases");
"""
        node_check(node, ingredient_tests, "direct/intervention-context ingredient relevance regression cases")
        synonyms_start = trials.index("const CLINICAL_SYNONYMS = [")
        synonyms_end = trials.index("\n  ];", synonyms_start) + 5
        synonyms_source = trials[synonyms_start:synonyms_end]
        expand_start = trials.index("function expandClinicalSynonyms(rawQuery, target)")
        expand_end = trials.index("\n\n  function sanitizeClinicalTrialsQuery", expand_start)
        expand_source = trials[expand_start:expand_end]
        sanitize_start = trials.index("function sanitizeClinicalTrialsQuery(rawQuery)")
        sanitize_end = trials.index("\n\n  const TOPICS", sanitize_start)
        sanitize_source = trials[sanitize_start:sanitize_end]
        query_tests = synonyms_source + "\n" + expand_source + "\n" + sanitize_source + r"""
const pcos = expandClinicalSynonyms("PCOS infertility", "ct");
if (!pcos.includes('(PCOS OR "polycystic ovary syndrome")') || !pcos.includes("infertility")) throw new Error("PCOS synonyms were not OR-grouped");
if (!pcos.includes('"ovulation induction"') || !pcos.includes('"live birth"')) throw new Error("Infertility registry query omitted ovulation and pregnancy outcome synonyms");
const pmos = expandClinicalSynonyms("PMOS infertility", "ct");
if (!pmos.includes("PCOS OR PCOD OR PMOS") || !pmos.includes("infertility")) throw new Error("PMOS typo was not mapped to PCOS synonyms");
const ivf = expandClinicalSynonyms("IVF infertility", "ct");
if (!ivf.includes('(IVF OR "in vitro fertilization" OR ICSI OR ART)')) throw new Error("IVF synonyms were not OR-grouped");
const raw = '(PQQ OR "P.Q.Q." OR "pyrroloquinoline quinone" OR "4,5-dihydro-4,5-dioxo-1H-pyrrolo[2,3-f]quinoline-2,7,9-tricarboxylic acid") pregnancy';
const safe = sanitizeClinicalTrialsQuery(raw);
if (safe.includes("[") || safe.includes("]") || /OR\s+OR/i.test(safe)) throw new Error("CT.gov bracketed chemical alias was not sanitized");
if (!safe.includes("PQQ") || !safe.includes('"pyrroloquinoline quinone"') || !safe.includes("pregnancy")) throw new Error("CT.gov sanitizer removed usable query terms");
console.log("PASS: ClinicalTrials.gov synonym grouping and query sanitization");
"""
        node_check(node, query_tests, "ClinicalTrials.gov synonym grouping and query sanitization")


    v2, v2_page = parse_page("trials-v2.html")
    check("Doctor Briefing" in v2 and "Full Registry Details" in v2, "Doctor Briefing and full registry details are preserved")
    check("searchIsrctnSequential" in v2 and "isrctnClientLastRequestAt" in v2, "ISRCTN calls are sequenced client-side")
    check("for(let page=1;page<=5;page++)" in v2, "EU CTIS retrieval paginates up to five pages")
    check("DRKS snapshot is empty" in v2, "empty DRKS snapshot is reported as pending")
    check("automated retrieval disabled pending written permission" in v2 and "anzctr_search" not in v2, "ANZCTR is link-out only in V2")
    check("async function rebec(q)" in v2 and "searchAcrossVariants(rebec,q)" in v2 and "rebec_search" in load_text("cloudflare/worker.js"), "ReBEC direct registry index is part of the universal search")
    check("investigator/site makes that determination" in v2, "eligibility is not presented as an automated clinical decision")

    worker = load_text("cloudflare/worker.js")
    check("AbortSignal.timeout(9000)" in worker and "AbortSignal.timeout(15000)" not in worker and "AbortSignal.timeout(12000)" not in worker, "upstream Worker requests use bounded nine-second timeouts")
    check("env.NCBI_API_KEY" in worker and "env.OPENALEX_MAILTO" in worker and "env.SEMANTIC_SCHOLAR_API_KEY" in worker and "env.CROSSREF_MAILTO" in worker and "env.DATA_GOV_IN_API_KEY" in worker and "env.CRIS_SERVICE_KEY" in worker, "optional API credentials are read only from Worker environment secrets")
    check("sk_live_" not in worker and "sk-" not in worker and "ghp_" not in worker and "AIza" not in worker and "Bearer ey" not in worker, "no hardcoded API keys or bearer credentials in Worker source")
    check("fetchTrialRelay('ingredient_aliases'" in trials and "pubchem.ncbi.nlm.nih.gov" not in trials and "rxnav.nlm.nih.gov" not in trials, "browser ingredient synonym lookups are backend-only")
    check('if(body.action==="reprolens_ai")' in worker and 'env.AI.run("@cf/zai-org/glm-4.7-flash"' in worker, "development Worker runs ReproLens on Cloudflare Workers AI")
    check("GROQ_API_KEY" not in worker and "api.groq.com" not in worker, "development Worker has no obsolete Groq fallback or credential dependency")
    check("ctis_search" in worker and "isrctn_search" in worker, "development Worker retains approved CTIS and ISRCTN relay routes")
    check("anzctr_search" not in worker and "rebec_search" in worker and "/api/ictrp/xml/range" in worker, "development Worker exposes the approved ReBEC indexed search, not a public raw XML relay")
    node_check(node, worker, "development Worker", module=True)

    trial_db = json.loads(load_text("trials-db.json"))
    check(isinstance(trial_db.get("items"), list) and len(trial_db["items"]) > 0, "development evidence snapshot contains source records")
    check(not any(str(x.get("sourceKey", "")).lower() == "rebec" for x in trial_db["items"]), "ReBEC records are served from the protected D1 index, not duplicated into the static trial snapshot")
    check(trial_db.get("count") == len(trial_db["items"]), "development snapshot count matches actual records")
    check(all(str(x.get("url", "")).startswith("https://") for x in trial_db["items"]), "snapshot records retain HTTPS source links")

    drks = json.loads(load_text("data/drks-reproductive.json"))
    check(isinstance(drks.get("records"), list), "DRKS snapshot has a valid records array")
    drks_loaded = bool(drks.get("downloadedAt") and drks.get("records"))
    compressed_drks = base64.b64decode(load_text("data/drks-reproductive.json.gz.b64").strip())
    check(gzip.decompress(compressed_drks) == Path("data/drks-reproductive.json").read_bytes(), "compressed DRKS Pages asset exactly matches canonical snapshot")
    drks_meta = json.loads(load_text("data/drks-reproductive.json.gz.meta.json"))
    check(drks_meta.get("gzipSha256") and drks_meta.get("reproductiveRecords") == len(drks["records"]) and drks_meta.get("reproductiveRecords", 0) > 0, "compressed DRKS asset metadata matches the populated reproductive record count and checksum")
    check((drks_loaded and drks.get("reproductiveRecords") == len(drks["records"]) and all(x.get("registryId") and x.get("url") for x in drks["records"])) or (not drks_loaded and len(drks["records"]) == 0), "DRKS snapshot is either empty-and-pending or populated with attributed source-linked records")
    ccras = json.loads(load_text("data/ccras-clinical-research.json"))
    check(str(ccras.get("sourceType", "")).startswith("Government clinical-research project listing"), "CCRAS is labelled as a project listing, not a trial registry")
    check(len(ccras.get("records", [])) >= 15, "CCRAS curated project snapshot is present")
    check(all(x.get("projectCode") and x.get("title") and x.get("sourceUrl") for x in ccras["records"]), "CCRAS project identifiers and official links are retained")

    register = json.loads(load_text("registry-access-register.json"))
    ids = [x.get("id") for x in register.get("registries", [])]
    check(len(ids) == len(set(ids)), "registry access register contains unique registry IDs")
    rebec = next(x for x in register["registries"] if x["id"] == "rebec")
    anzctr = next(x for x in register["registries"] if x["id"] == "anzctr")
    drks_reg = next(x for x in register["registries"] if x["id"] == "drks")
    check(rebec.get("publicDisplayStatus") == "authorized" and rebec.get("apiAccessStatus") == "authorized", "ReBEC public display and caching permission are recorded from the written approval")
    check(anzctr.get("status") == "restricted", "ANZCTR automated access remains restricted")
    check(drks_reg.get("status") == ("connected" if drks_loaded else "configured_not_verified"), "DRKS status matches whether the first verified public import has completed")
    check(drks_reg.get("reproductiveRecords") == len(drks.get("records", [])) and drks_reg.get("totalTrialRecords") == drks.get("totalTrialRecords"), "DRKS access register counts match the exact published snapshot")
    check(any(x.get("id") == "ccras-projects" for x in register["nonRegistrySources"]), "CCRAS is classified outside the trial-registry list")
    check(any(x.get("id") == "icmr-research" for x in register["nonRegistrySources"]), "ICMR institutional publication discovery is not mislabelled as a registry")

    collector = load_text("update_trials.py")
    check("fetch_rebec_trials" not in collector and "fetch_drks_cc_by_trials" not in collector, "daily collector no longer downloads ReBEC or DRKS bulk data")
    workflow = load_text(".github/workflows/update-trials.yml")
    check("hybrid-platform-v1" in workflow and "origin main" not in workflow, "daily trial collector writes only to development branch")
    check("REBEC_API_TOKEN" not in workflow, "daily trial collector does not request or expose ReBEC credentials")
    drks_builder = load_text("scripts/build_drks_snapshot.py")
    check("maternal(?:[- ]fetal)?" in drks_builder and "foetal" in drks_builder and "is_reproductive_record" in drks_builder, "DRKS filter includes fetal, maternal-fetal and reproductive scope")
    check("coded studied conditions" in drks_builder and "exclusion criterion" in drks_builder and "title" in drks_builder and "conditions" in drks_builder, "DRKS relevance filter avoids pregnancy mentions in exclusions and unrelated outcomes")
    drks_workflow = load_text(".github/workflows/drks-weekly-refresh.yml")
    check("hybrid-platform-v1" in drks_workflow, "DRKS bulk refresh is isolated to the development branch")

    rebec_builder = load_text("scripts/build_rebec_snapshot.py")
    check("private-data/rebec-reproductive.json" in rebec_builder and "REBEC_API_TOKEN" in rebec_builder, "ReBEC importer requires a protected token and writes to private output")
    check("private-data/" in load_text(".gitignore"), "private registry processing output is git-ignored")
    reg_smoke = load_text("scripts/registry-smoke-test.py")
    check("/health/rebec" not in reg_smoke and "/api/ictrp/status" in reg_smoke, "ReBEC smoke test checks the direct status endpoint without downloading XML")

    for path in ("daily-research.json", "guideline-watch.json"):
        try:
            json.loads(load_text(path))
            check(True, path + " is valid JSON")
        except Exception as error:
            check(False, path + " JSON parse: " + str(error))

    py_files = [
        "update_trials.py", "scripts/build_drks_snapshot.py", "scripts/build_rebec_snapshot.py",
        "scripts/build-daily-research.py", "scripts/live-registry-smoke-test.py",
        "scripts/registry-smoke-test.py", "scripts/site-smoke-test.py",
        "scripts/trials-v2-smoke-test.py", "scripts/check-clinic-migration.py"
    ]
    for relative in py_files:
        result = subprocess.run([sys.executable, "-m", "py_compile", str(ROOT / relative)], capture_output=True, text=True)
        check(result.returncode == 0, relative + " Python syntax")
        if result.returncode:
            print(result.stderr[-1500:])

    for relative in ("index.html", "trials.html", "trials-v2.html", "clinic.html", "connections.html", "disease.html", "molecule.html", "pico.html"):
        source, parser = parse_page(relative)
        for number, script in enumerate(parser.inline_scripts, 1):
            if not script.strip():
                continue
            node_check(node, script, relative + " inline script " + str(number))
    node_check(node, load_text("sw.js"), "service worker")
    node_check(node, load_text("e2e/site-smoke.cjs"), "browser E2E script")
    node_check(node, load_text("scripts/test-ingredient-aliases.mjs"), "ingredient alias regression test", module=True)

    if FAILURES:
        print(f"SMOKE RESULT: {FAILURES} failure(s)")
        raise SystemExit(1)
    print("SMOKE RESULT: PASS")

if __name__ == "__main__":
    main()
