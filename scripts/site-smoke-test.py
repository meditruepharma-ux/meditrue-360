#!/usr/bin/env python3
"""Static smoke tests for the doctor-facing Meditrue 360 experience."""
import json
import re
import shutil
import sys
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.scripts = []
        self._script = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script":
            self._script = {"src": attrs.get("src"), "type": attrs.get("type"), "text": ""}
    def handle_data(self, data):
        if self._script is not None:
            self._script["text"] += data
    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            self.scripts.append(self._script)
            self._script = None

def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("PASS:", message)

def main():
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    trials = (ROOT / "trials.html").read_text(encoding="utf-8")
    molecule = (ROOT / "molecule.html").read_text(encoding="utf-8")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    db = json.loads((ROOT / "trials-db.json").read_text(encoding="utf-8"))
    digest = json.loads((ROOT / "daily-research.json").read_text(encoding="utf-8"))
    guideline_watch = json.loads((ROOT / "guideline-watch.json").read_text(encoding="utf-8"))
    research_builder = (ROOT / "scripts" / "build-daily-research.py").read_text(encoding="utf-8")

    p = PageParser()
    p.feed(index)
    for required in ("dailyDeskTitle", "dailyTopics", "dailyQuestion", "dailyAskBtn", "dailyResults", "dailyLitResults", "dailyLitStatus"):
        check(required in p.ids, f"home page contains {required}")
    check(any(link.startswith("./trials.html") for link in p.links) and "./disease.html" not in p.links, "daily desk links to the active pregnancy evidence module while future modules remain gated")
    check("Clinical Trials &amp; Reproductive Health Evidence" in index and "Recruitment status &amp; study sites" in index and "Eligibility &amp; outcome fields" in index, "homepage describes the active trial-search fields without generic feature claims")
    check("2 • Diet &amp; Patient Care" in index and "Diet &amp; NutriCare 360" in index, "Module 2 remains clearly identified as Diet & Patient Care")

    check("Find studies relevant to the question in front of you" in index, "homepage uses a specific reproductive-medicine research headline")
    check("Make the next clinical question" in index and "an evidence-led decision." in index, "homepage leads with a specialist clinical-intelligence proposition")
    check('class="hero-primary-cta" href="./trials-v2.html"' in index and '<a class="module-card m1" href="./trials-v2.html">' in index, "hero and featured clinical-trials card open Trials Discovery Desk V2")
    check(".module-card.m1{grid-column:1/-1" in index and ".hero-audience" in index and ".hero-proofline" in index, "homepage gives the active trials module visual priority and uses a distinct research-led hero")
    check("@media(max-width:680px)" in index and "@media(max-width:370px)" in index, "premium homepage layout includes dedicated narrow-phone breakpoints")
    check("ClinicalTrials.gov" in index and "Europe PMC" in index and "OpenAlex" in index, "homepage names the research sources used by the platform")
    check("Coverage differs by source" in index and "not automatically equivalent" in index, "homepage explains registry and publication coverage without overstating linkage")
    check("Zero Buffering" not in index and "Works in Basement OPDs" not in index and "Data Stays on Device" not in index, "homepage excludes unsupported speed, offline and privacy claims")
    check("@media(max-width:560px)" in index and ".source-list{grid-template-columns:1fr" in index, "source panel is single-column on phones")
    check("@media(min-width:561px) and (max-width:759px)" in index and ".modules-grid{grid-template-columns:1fr}" in index, "tablet-width cards avoid cramped two-column text")
    check("Your practice profile" in index and "Edit practice" in index, "doctor profile strip uses clear practice-specific wording")
    check("outline: 3px solid #0f766e" in index and "min-height: 40px" in index and "@media (max-width: 360px)" in index, "homepage includes visible keyboard focus and larger mobile touch targets")

    for required in ("intelTitle", "digestItems", "guidelineItems", "citationIdentifier", "verifyCitationBtn", "citationResult"):
        check(required in p.ids, f"home page contains {required}")
    check("daily-research.json?refresh=" in index and "guideline-watch.json?refresh=" in index, "home page fetches generated research and guideline data without stale cache")
    check("EXT_ID:" in index and "PMCID:" in index and "DOI:" in index, "citation checker supports PMID, PMCID and DOI identifiers")
    check("trials-db.json?daily=" in index and "cache:'no-store'" in index, "daily snapshot request bypasses stale browser cache")
    check("m360_daily_topics_v1" in index, "topic watchlist is stored locally on the device")
    daily_topic_block = index.split('<div class="daily-topics" id="dailyTopics">', 1)[1].split("</div>", 1)[0]
    check("PCOS" not in daily_topic_block and "IVF" not in daily_topic_block and "gestational diabetes" in daily_topic_block and "preeclampsia" in daily_topic_block, "home daily evidence watchlist is restricted to pregnancy topics")
    check("europepmc/webservices/rest/search" in index and "sort_date:y" in index, "daily literature feed queries Europe PMC by publication date")
    builder_topics = research_builder.split("TOPICS = {", 1)[1].split("\n}", 1)[0]
    check("PCOS" not in builder_topics and "IVF" not in builder_topics and "Pregnancy & maternal health" in builder_topics, "scheduled research digest is restricted to pregnancy topics")

    t = PageParser()
    t.feed(trials)
    check("Clinical Trials &amp; Reproductive Health Evidence" in index and "Global Reproductive Health Clinical Evidence Desk" in trials, "home page and Module 1 accurately describe broad reproductive-health evidence")
    topic_block = trials.split("const TOPICS = [", 1)[1].split("];", 1)[0]
    check("PCOS & Ovulation" in topic_block and "IVF, ICSI & Assisted Reproduction" in topic_block and "Male Factor & Sperm Health" in topic_block and "Pregnancy & Maternal Complications" in topic_block, "Module 1 topic shortcuts cover female, male, assisted reproduction and pregnancy")
    check(r"const REPRODUCTIVE_SCOPE_REGEX = /\b(pregnan" in trials and "sperm" in trials and "androlog" in trials and "PCOS" in trials, "Module 1 applies a broad reproductive-health record relevance gate")
    check("function getPregnancyScopeMessage" in trials and "return '';" in trials, "standard, PICO and ReproLens searches are not blocked by a pregnancy-only gate")
    check("COMPOUND_ALIASES" in trials and "isIngredientSearchQuery" in trials, "ingredient names and scientific aliases are accepted across reproductive-health searches")
    check("function isPregnancyIngredientContextMatch(item)" in trials and "return isReproductiveScopeMatch(item);" in trials, "legacy reproductive relevance helper remains available")
    check("allMedical: false" in trials and "Reproductive Only • Ingredients</button>" in trials and "All Clinical Evidence • Ingredients" in trials, "ingredient and drug searches default to reproductive-only evidence with an explicit all-specialties toggle")
    check("const reproductiveMatch = !ingredientSearch || !filters.allMedical" in trials and "if (ingredientSearch && !matchesIngredientSearch(item, lastQueryState.pub)) return false;" in trials, "reproductive-only mode is the default for ingredient searches and still requires a true ingredient-name match")
    check("return INGREDIENT_REPRODUCTIVE_CONTEXT_REGEX.test(recordText) && matchesIngredientSearch(it, plainBase);" in trials, "curated reproductive ingredient records use the same synonym and context filter as live results")
    for alias in ("alpha-lipoic acid", "Quatrefolic", "5-MTHF", "quercetin", "L-carnitine", "N-acetylcysteine", "L-arginine", "L-citrulline", "melatonin", "probiotic", "metformin", "letrozole", "progesterone", "levothyroxine"):
        check(alias.lower() in trials.lower(), f"ingredient/drug alias coverage includes {alias}")
    check("pyrroloquinoline quinone" in trials and "INGREDIENT_REPRODUCTIVE_CONTEXT_REGEX" in trials, "PQQ alias and reproductive-context ingredient matching are present")
    check("function classifyResearchType(item)" in trials, "ingredient evidence has a dedicated study-model classifier")
    for label in ("Registered human trial", "Published human research", "Animal / preclinical", "Laboratory / mechanistic", "Reviews & meta-analyses"):
        check(label in trials, f"ingredient evidence taxonomy includes {label}")
    check("Evidence by study type" in trials and "classifyResearchType(it)" in trials, "ingredient searches display evidence counts and per-record evidence-type badges")
    check('"CoQ-10"' in trials and '"Q 10"' in trials and '"coenzyme Q-10"' in trials, "Q10 and CoQ10 spelling variants share one ingredient alias group")
    check('"pyrroloquinoline quinone disodium salt"' in trials and "methoxatin" in trials, "PQQ chemical-name and salt variants are searched")
    check('"quercetin dihydrate"' in trials and "isoquercetin" in trials, "quercetin forms and synonym are searched")
    check('"5-methyltetrahydrofolate"' in trials and "levomefolate glucosamine" in trials, "5-MTHF, methylfolate and Quatrefolic variants are searched")
    check("const spaced = term.replace(/([a-z])([0-9])/gi, '$1 $2')" in trials, "ingredient relevance matching tolerates joined and separated letter-number spellings")
    check("resolveDynamicInterventionAliases" in trials and "pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/" in trials, "unlisted compounds are dynamically resolved through PubChem synonyms")
    check("rxnav.nlm.nih.gov/REST/approximateTerm.json" in trials and "/allrelated.json" in trials, "generic and brand drug names are dynamically resolved through RxNorm")
    check("dynamicInterventionAliases" in trials and "dynamicAliasInFlight" in trials, "dynamic synonym lookups are cached and duplicate in-flight lookups are shared")
    check("await resolveDynamicInterventionAliases(typed)" in trials and "isIngredientSearchQuery(typed)" in trials, "manual ingredient and medicine searches resolve synonyms before source queries")
    check("async function runPicoSearch()" in trials and "map(term => resolveDynamicInterventionAliases(term))" in trials, "PICO interventions and comparators also resolve dynamic medicine and compound synonyms")
    check("dynamicInterventionAliases.forEach((terms, key)" in trials and "candidates.push({ start, end: start + match[2].length" in trials, "resolved aliases are applied inside multi-part PICO and compound queries")
    check("dynamicInterventionAliases.forEach((terms, key)" in trials and "join(' OR ')" in trials, "dynamic synonyms broaden matching intervention terms with OR instead of narrowing them")
    check("No AI synthesis will be generated without relevant source records." in trials, "ReproLens does not generate an ungrounded answer when no reproductive-health records are found")
    check("const runAnzctr = false" in trials and "const runCris = false" in trials and "anzctrHasMore: false" in trials and "crisHasMore: false" in trials, "unapproved registries remain disabled without phantom pagination")
    check("isrctnRequestInFlight" in trials and "2000-(Date.now()-isrctnLastRequestAt)" in trials, "ISRCTN requests are throttled and kept sequential")
    check("./disease.html" not in p.links, "upcoming disease module is not linked from the active daily desk")
    for module in ("m3", "m4", "m5", "m6"):
        card = re.search(r'class="module-card ' + module + r'"[\s\S]{0,120}aria-disabled="true"', index)
        check(card is not None, f"module {module[1:]} remains marked Coming Soon")
    check("evidenceQuestion" in t.ids, "ReproLens question field exists")
    check("incomingQuestion" in trials and "askMeditrueEvidence()" in trials, "one-tap daily questions are handed to ReproLens")
    check("Evidence disagreement review" in trials and "not an automated contradiction verdict" in trials, "study comparison includes a cautious disagreement-review checklist")
    check(isinstance(db.get("items"), list) and bool(db.get("updatedAt")), "trial snapshot has records and a retrieval timestamp")
    check(all(not row.get("url") or str(row["url"]).startswith("https://") for row in db["items"]), "snapshot source links use HTTPS")
    check(digest.get("schemaVersion") == 1 and isinstance(digest.get("items"), list), "daily research digest has a valid schema")
    check(all(row.get("title") and row.get("url", "").startswith("https://") for row in digest["items"]), "daily digest records have titles and HTTPS source links")
    check(guideline_watch.get("schemaVersion") == 1 and guideline_watch.get("curatedGuidelines"), "guideline watch contains curated official references")
    check(all(row.get("url", "").startswith("https://") for row in guideline_watch["curatedGuidelines"] + guideline_watch["sources"]), "guideline references and monitored pages use HTTPS")
    check("not proof that a clinical recommendation" in guideline_watch.get("monitorMeaning", ""), "guideline monitor distinguishes page changes from guideline changes")
    subprocess.run([sys.executable, "-m", "py_compile", str(ROOT / "scripts" / "build-daily-research.py")], check=True)

    node = shutil.which("node")
    check(node is not None, "Node.js is available for inline JavaScript syntax checks")
    for filename, parser in (("index.html", p), ("trials.html", t)):
        for i, script in enumerate(parser.scripts, 1):
            if script["src"] or (script["type"] and script["type"] not in ("text/javascript", "application/javascript", "module")):
                continue
            if not script["text"].strip():
                continue
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as temp:
                temp.write(script["text"])
                temp_path = temp.name
            try:
                subprocess.run([node, "--check", temp_path], check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as exc:
                raise AssertionError(f"{filename} inline script {i} failed syntax check:\\n{exc.stderr}") from exc
            finally:
                Path(temp_path).unlink(missing_ok=True)
            print(f"PASS: {filename} inline script {i} parses")
    check("addEventListener('fetch'" not in sw and "Deliberately no fetch handler" in sw, "service worker never intercepts requests or serves stale cached responses")
    check("caches.keys()" in sw and "caches.delete(key)" in sw and "clients.claim()" in sw, "service worker removes old caches and activates the network-only policy")
    check("q10:[" in molecule and "coenzyme q10" in molecule and "ubiquinol" in molecule, "molecular search expands Q10, CoQ10 and ubiquinol synonyms")
    m = PageParser()
    m.feed(molecule)
    for i, script in enumerate(m.scripts, 1):
        if script["src"] or (script["type"] and script["type"] not in ("text/javascript", "application/javascript", "module")):
            continue
        if not script["text"].strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as temp:
            temp.write(script["text"])
            temp_path = temp.name
        try:
            subprocess.run([node, "--check", temp_path], check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise AssertionError(f"molecule.html inline script {i} failed syntax check:\\n{exc.stderr}") from exc
        finally:
            Path(temp_path).unlink(missing_ok=True)
        print(f"PASS: molecule.html inline script {i} parses")
    print(f"PASS: parsed {len(db['items'])} registry records (snapshot: {db['updatedAt']})")

if __name__ == "__main__":
    main()
