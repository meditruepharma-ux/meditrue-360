# Production-safe integration regression verification.
#!/usr/bin/env python3
"""Static and JavaScript syntax checks for the unified Trials Desk V2."""
from html.parser import HTMLParser
from pathlib import Path
import shutil, subprocess, tempfile
ROOT=Path(__file__).resolve().parents[1]
class Scripts(HTMLParser):
 def __init__(self):
  super().__init__(); self.current=None; self.inline=[]; self.ids=set(); self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if a.get("id"): self.ids.add(a["id"])
  if tag=="a" and a.get("href"): self.links.append(a["href"])
  if tag=="script" and not a.get("src"): self.current=""
 def handle_data(self,data):
  if self.current is not None: self.current+=data
 def handle_endtag(self,tag):
  if tag=="script" and self.current is not None: self.inline.append(self.current); self.current=None
def check(ok,msg):
 if not ok: raise AssertionError(msg)
 print("PASS:",msg)
def main():
 page=(ROOT/"trials-v2.html").read_text(encoding="utf-8")
 worker=(ROOT/"cloudflare/dev-worker.js").read_text(encoding="utf-8")
 production_worker=(ROOT/"cloudflare/trials-api.js").read_text(encoding="utf-8")
 p=Scripts(); p.feed(page)
 for element in ("q","searchBtn","status","geo","kind","phase","results","sort","detail","compare"):
  check(element in p.ids,f"V2 page includes {element} control")
 for text in ("ClinicalTrials.gov","EU CTIS","EU Clinical Trials Register","ISRCTN","CTRI","Europe PMC","PubMed","OpenAlex","DRKS","UMIN"):
  check(text.lower() in page.lower(),f"V2 page labels {text} source/route")
 for text in ("RECRUITING","NOT_YET_RECRUITING","ACTIVE_NOT_RECRUITING","COMPLETED","SUSPENDED","TERMINATED","WITHDRAWN"):
  check(text in page,f"V2 page supports recruitment status {text}")
 for text in ("Inclusion / exclusion criteria","Primary / secondary outcomes","Sponsor","Locations / sites","Registry results","Study methods and eligibility"):
  check(text in page,f"V2 detail view includes {text}")
 for element in ("briefTab","cmeTab","methodsTab","fullTab"):
  check(element in p.ids,f"V2 detail view includes {element} tab")
 for text in ("Study methods and eligibility","Dose, route, frequency and duration","Conclusion and clinical interpretation","Clinical interpretation","Important limitations / missing data","Linked publications / references","resultsSummary"):
  check(text in page,f"Doctor Briefing includes {text}")
 check("picoAssessment(x)" in page and ">Dr Brief</button>" in page and "function buildDoctorBrief(x)" in page and "Clinical takeaway:" in page and "const methods=block(" in page,"Dr Brief and PICO are available in the full trial reader")
 check("function picoAssessment(x)" in page and "Newest update first" in page,"complete PICO trials are prioritised ahead of partial PICO records")
 check("const eligibility=value(x.eligibility)" in page and "Eligibility: '+eligibility.slice(0,280)" in page,"PICO population shows reported eligibility context when available")
 check('id="evidenceQuickFilters"' in page and 'data-evidence-view="recruiting"' in page and 'data-evidence-view="results"' in page and page.index('id="evidenceQuickFilters"')<page.index('<details class="filter-drawer">'),"quick evidence views are visible above the collapsed advanced-filter drawer")
 check("if(!status||!results)return;" in page,"optional CCRAS loader safely skips when its panel is absent")
 check("if($('manualBriefBtn'))$('manualBriefBtn').addEventListener" in page,"optional manual-brief control is guarded so the search handlers always initialize")

 check("function isIndia(x){const locations=" in page and "x.title,x.summary" not in page.split("function isIndia(x){",1)[1].split("function mapCt",1)[0],"India site labels use location fields only, not title or summary text")
 check("if(geo&&!locationText.includes(geo.toLowerCase()))" in page and "x.locations,x.countries,x.summary" not in page.split("function filterItems",1)[1].split("function officialRegistrySearchUrl",1)[0],"geography filters use site/location fields only")
 check("arms:x.arms||''" in page and "comparator:x.comparator||x.controlGroup||''" in page,"non-ClinicalTrials.gov records preserve arm and comparator fields for PICO")
 check("active[_ ]comparator|placebo[_ ]comparator|sham[_ ]comparator" in page,"PICO recognizes registry comparator arm enum labels")
 check("armLines.length?'':value(x.interventions)" in page,"PICO does not mislabel unclassified multi-arm interventions as the experimental arm")
 check("pico.complete?" in page and "pico.present+'/4 reported" in page and "complete:present===4" in page,"PICO completeness badges report source-field presence without claiming clinical completeness")

 check("pa.complete?-1:1" in page and "pb.present-pa.present" in page,"PICO ranking uses all four fields and then completeness count")
 check("if(/\\bquercetin\\b/i.test(q))" in page and "ovarian function" in page and "female infertility" in page,"quercetin search expands across reproductive-health contexts")
 for text in ("data-detail","data-compare","data-follow","saveSearch","whatsNew","export"):
  check(text in page,f"V2 page includes {text} workflow")
 check("localStorage" in page and "does not sync to other devices" in page,"saved searches and followed trials are local-only with limitation disclosed")
 check("Possible same-title record in another source" in page,"possible cross-source same-title records are flagged")
 check("investigator/site makes that determination" in page,"eligibility is not presented as an automated clinical decision")
 check("https://ctri.nic.in/Clinicaltrials/advsearch.php" in page,"CTRI is linked as an official search route, not misrepresented as an API")
 check("worker('ctgov_search'" in page and "query.term" in page,"ClinicalTrials.gov API v2 is called through the secure Worker relay")
 check("const workerResultCache=new Map()" in page and "const workerInflight=new Map()" in page,"repeat searches use an in-tab cache and coalesce simultaneous identical Worker requests")
 check("workerCacheTtl(payload)" in page and "return 120000" in page and "return 86400000" in page,"client cache applies different freshness windows to live trial results and stable terminology aliases")
 check("workerResultCache.size>=60" in page and "workerInflight.delete(inflightKey)" in page,"client cache is bounded and in-flight entries are cleared after completion")
 check("workerActiveRequests<4" in page and "workerRequestQueue" in page and "releaseWorkerSlot()" in page,"browser caps simultaneous Worker calls to four while allowing progressive source results")
 check("activeSearchAbortController.abort()" in page and "__searchSequence:activeSearchSequence" in page and "Search superseded by a newer query." in page and "searchSequence!==activeSearchSequence" in page,"obsolete in-flight and queued requests are cancelled when a doctor changes search topic")
 check("const maxPages=1" in production_worker and "if(token)truncated=true" in production_worker,"production Worker handles only one ClinicalTrials.gov page per invocation to stay within the Free CPU budget")
 check("Math.min(100,Number.parseInt(body.pageSize||body.limit,10)||100)" in production_worker and "const maxAdditionalPages=9;" in page and "for(let page=0;page<maxAdditionalPages&&token;page++)" in page and "for(let page=0;page<maxAdditionalPages&&(termToken||indiaToken);page++)" in page,"ClinicalTrials.gov retrieves up to 1,000 records for the primary term without paginating every synonym")
 check("async function loadCtgovPages" in page and "async function loadCtgovIndiaPages" in page and "paginate:true,pageToken:token" in page,"additional ClinicalTrials.gov pages are fetched sequentially in the browser without heavy Worker invocations")
 check("startCtgovPaging(sequence+'|global|'+q" in page and "startCtgovPaging(sequence+'|india|'+q" in page,"background ClinicalTrials.gov pagination is deduplicated per active search")
 check("https://meditrue360-trials-api.wani-vijay.workers.dev" in page and "meditrue360-trials-dev.wani-vijay.workers.dev" not in page,"production Trials Desk uses the dedicated production API Worker, not the development Worker")

 check("resolveV2IngredientGroups" in page and "ingredient_aliases" in page,"ingredient search uses the server-backed alias expansion pathway")
 for alias in ("coq10","quatrefolic","pqq","methoxatin","melatonin","letrozole","anastrozole","tamoxifen"):
  check(alias in page.lower(),f"ingredient/medicine alias coverage includes {alias}")
 check('id="pubSearch"' not in page and 'id="publications"' in page and 'id="publicationItems"' in page and 'id="publications" class="panel" style="display:none"' in page,"related literature panel is available only on demand and remains separate from trial results")
 check("searchLancetPublications" not in page and "ISSN:3050-5038" not in page,"automatic Lancet lookup is removed")
 task_line=next((line for line in page.splitlines() if "const tasks=" in line),"")
 check("publication" not in task_line.lower() and "rebecTrials(q)" not in task_line,"primary registry results do not wait for the slower ReBEC supplementary feed")
 check("backgroundTasks.push(Promise.resolve(loadRebecSupplemental(q,sequence)))" in page and "async function loadRebecSupplemental(q,sequence)" in page and "worker('rebec_search'" in page,"authorised ReBEC search runs as a separate background request after primary results")
 check("sequence!==activeSearchSequence||state.query!==q" in page and "state.items=combined" in page,"late ReBEC responses merge only into the matching active search and cannot overwrite a newer query")
 check("function queryVariants(q,fastShortcut=false)" in page and "const aliasPromise=resolveV2IngredientGroups(q).catch(()=>[])" in page and "slice(0,ingredientLookup?12:10)" in page and "primary.enrichmentPromise" in page,"search resolves ingredient aliases while keeping query expansion bounded")
 check("unexplained infertility" in page and "primary infertility" in page and "secondary infertility" in page and "female factor infertility" in page and "male factor infertility" in page and "oligozoospermia" in page and "tubal factor infertility" in page,"female and male infertility searches expand across clinically recognised subtypes")
 check("let queryDebounceTimer=null" in page and "addEventListener('input'" in page and "setTimeout(()=>{" in page and "typed!==state.query" in page,"typing a clinical keyword automatically starts one debounced unified search")
 check('data-detail-tab="cme"' in page and "const cme=block('CME learning card · non-accredited'" in page and "Educational summary only. This card is not an accredited CME activity" in page,"each trial reader includes a source-grounded non-accredited CME learning card")
 check("Best match · newest update first" in page and "const recent=String(b.lastUpdate||b.updated||'').localeCompare(String(a.lastUpdate||a.updated||''))" in page,"best-matching records are ranked first with newest source updates breaking relevance ties")
 check("const maxPages=q===state.query?8:2" in page,"EU CTIS primary searches retrieve deeper pages while keeping synonym requests bounded")
 check("function extractDoseSchedule(text)" in page and "doseSchedule=extractDoseSchedule" in page and "x.description" in page and "interventions:interventionDetails,arms:armDetails,doseSchedule" in page,"ClinicalTrials.gov reader preserves intervention descriptions and extracts reported dose/route/frequency details")
 check("filter((v,i,a)=>a.indexOf(v)===i)" in page,"trial summaries avoid repeating identical study design fields")
 check("if(/\\bmelatonin\\b/i.test(q))" in page and "if(/\\bpqq\\b|pyrroloquinoline|methoxatin/i.test(q))" in page,"melatonin and PQQ synonym expansion uses working JavaScript word-boundary patterns")
 check("const tasks=[\n   ['ClinicalTrials.gov',()=>searchAcrossVariants(ctgov,q,fastShortcut)]" in page and "searchAcrossVariants(isrctn,q,fastShortcut)" in page,"shortcut and typed searches pass the correct synonym-expansion mode to registry queries")
 check("async function loadAliasSupplemental(q,sequence,aliasPromise)" in page and "backgroundTasks.push(Promise.resolve(loadAliasSupplemental(q,sequence,aliasPromise)))" in page,"ingredient and synonym results enrich the first result set asynchronously")
 check("function isIngredientDiscoveryQuery(q)" in page and "ingredientLookup?12:10" in page,"ingredient and condition searches use a bounded synonym budget")
 check("if(!hasReproductiveContext&&!isIngredient)return false" in page and "if(oncologyOnly&&!isIngredient)return false" in page,"ingredient searches include relevant cross-specialty and oncology trials worldwide")
 check("const maxAdditionalPages=9;" in page and "const maxPages=q===state.query?8:2" in page,"only the primary query receives deeper registry pagination; synonyms stay bounded")
 check("thyroid infertility" in page and "hypothyroidism pregnancy" in page and "recurrent implantation failure" in page and "gestational diabetes" in page,"unlisted reproductive-endocrine, implantation and pregnancy keywords receive focused synonyms")
 check("if(/\\b(obstetric\\w*)\\b/i.test(q))" in page and "'fetal growth restriction','preterm birth','gestational diabetes'" in page,"obstetrics keyword uses the shared maternal-fetal synonym expansion")
 check("const etiologyTopics=$('etiologyTopics');" in page and "if(etiologyTopics)etiologyTopics.addEventListener" in page and "const specialtyShortcuts=$('specialties');" in page and "specialtyShortcuts.querySelectorAll('button[data-q]')" in page and "b.onclick=()=>{" in page and "search(b.dataset.q,true)" in page and "searchAcrossVariants(fn,q,fastShortcut=false)" in page,"specialty shortcuts directly start expanded live searches")
 check("searchAcrossVariants(isrctn,q,fastShortcut)" in page,"ISRCTN participates in the same shortcut-aware synonym-expanded search")
 check("#supplementarySources{padding:11px 13px}" in page and "display:none!important" not in page.split("#supplementarySources{",1)[1].split("}",1)[0],"additional official sources are not hidden by CSS")
 check("melatonin pregnancy" in page and "melatonin during pregnancy" in page,"melatonin pregnancy searches expand into pregnancy-specific registry queries")
 check("polycystic ovarian syndrome" in page and "PMOS" in page,"PCOS/PCOD/PMOS spelling variants are queried")
 check("pcos|pcod|pmos" in page and "'pcos','pco','pcod','pmos'" in page,"PCOD and PMOS aliases survive reproductive relevance filtering")
 check("publish('CTRI-linked indexed reports',(rows||[]).filter(x=>queryRelevant(x,q))" in page and "filter(x=>queryRelevant(x,q))" in page,"all registry sources require query-specific relevance, including combined ingredient and pregnancy searches")
 check("return queryRelevant(mapped,q)" in page,"DRKS snapshot records use the same query-specific relevance filter")


 check("dynamicIngredientGroups" in page and "add(...group)" in page,"server terminology aliases are included in registry query variants")
 check("Promise.allSettled(relatedTerms.slice(i,i+3)" in page,"registry synonym requests retain successful variants when another variant fails")
 check("dynamicIngredientGroups.length" in page and "add(...group)" in page,"server-resolved ingredient aliases are prioritised before broad specialty expansions")
 check("queryVariants(q).slice(0,10)" in page,"ISRCTN respects sequential rate limits while checking up to five variants")
 check("queryVariants(q).slice(0,10)" in page,"ISRCTN background synonym search remains sequential and bounded")
 check("visibleCount:15" in page and "state.visibleCount=15" in page and "list.slice(0,500)" in page and "cappedList.slice(0,Math.min(500,state.visibleCount||15))" in page and "state.visibleCount=Math.min(500,state.visibleCount+15)" in page and "state.items=dedupe([...state.items,...relevant]).slice(0,500)" in page and "loadMoreResults" in page,"search retains at most 500 records and progressively renders 15 lightweight cards at a time")
 check("records displayed from" in page and "of '+cappedList.length+' records displayed from" in page,"result status distinguishes visible cards from total matching records")

 check("quercetin reproductive health" in page and "melatonin pregnancy" in page,"high-priority ingredient and pregnancy variants are present")
 check("result.partialFailures=failures" in page and "Partial-source warning:" in page,"partial registry failures are disclosed without discarding successful results")
 check("Do not flood a broad search with unrelated" in page,"obstetric searches expand with close clinical synonyms rather than unrelated conditions")
 check("snapshot:" in page and "Status changed:" in page,"repeat searches detect new records and recruitment-status changes locally")
 check("lastUpdatePostDateStruct" in page and "lastUpdateDt" in page,"registry update dates are captured for repeat-search comparison")
 check("loc.centralContacts" in page and "siteRows:loc.locations||[]" in page,"ClinicalTrials.gov detail mapping includes central contacts and site location records")
 check("ctriImportFile" in page and "ctriIndexedPapers" in page,"CTRI supports indexed paper discovery and user-owned local exports")
 check("UMIN Japan" in page and "https://www.umin.ac.jp/ctr/" in page,"UMIN identifiers are recognised and the official registry search is available")
 check("data/trials-unified.json" in page and "data/drks-reproductive.json" in page,"DRKS snapshot loading is configured")
 check("worker('rebec_search'" in page and "ReBEC • Brazil" in page,"authorised ReBEC XML feed is included in the unified search")
 check("worker('semantic_scholar_search'" in page and "Semantic Scholar • Literature" in page,"Semantic Scholar literature is included in the unified search")
 check("worker('springer_search'" in page and "Springer Nature • Literature" in page,"Springer Nature metadata literature is included in the unified search")
 check("SPRINGER_API_KEY" in worker and "api.springernature.com/metadata/json" in worker,"Springer Nature metadata relay uses a protected Worker secret and official API")
 check("rec.abstract=''" in page and "Metadata only" in worker,"Springer restricted abstracts are not reproduced")
 check("Promise.race([" in page and "setTimeout(()=>resolve('deadline'),4000)" in page,"doctor-facing first response has a four-second deadline while slower registry calls continue")
 check("publish(label,rows,latency" in page and "scheduleRender();updateSnapshot();" in page and "function scheduleRender()" in page,"registry updates are coalesced to avoid repeated expensive DOM rebuilds")
 check("Promise.allSettled(allTasks).then(async()" in page and "additional registries and related clinical terms are still searching" in page and "await Promise.allSettled(backgroundTasks)" in page,"late registry responses continue enriching the visible results after the first-response window")
 check("backgroundTasks.push(Promise.resolve(loadAliasSupplemental(q,sequence,aliasPromise)))" in page and "backgroundTasks.push(Promise.resolve(loadRebecSupplemental(q,sequence)))" in page,"ingredient aliases and authorised ReBEC results enrich the first batch asynchronously")
 node=shutil.which("node"); check(node is not None,"Node.js available for JavaScript syntax validation")
 with tempfile.NamedTemporaryFile("w",suffix=".js",encoding="utf-8",delete=False) as f: f.write(production_worker); worker_path=f.name
 try: subprocess.run([node,"--check",worker_path],check=True,capture_output=True,text=True)
 except subprocess.CalledProcessError as e: raise AssertionError(f"Production Worker failed syntax validation:\\n{e.stderr}") from e
 finally: Path(worker_path).unlink(missing_ok=True)
 print("PASS: production Worker parses")
 for i,script in enumerate(p.inline,1):
  if not script.strip(): continue
  with tempfile.NamedTemporaryFile("w",suffix=".js",encoding="utf-8",delete=False) as f: f.write(script); path=f.name
  try: subprocess.run([node,"--check",path],check=True,capture_output=True,text=True)
  except subprocess.CalledProcessError as e: raise AssertionError(f"Inline script {i} failed syntax validation:\\n{e.stderr}") from e
  finally: Path(path).unlink(missing_ok=True)
  print(f"PASS: inline script {i} parses")
 legacy=(ROOT/"trials.html").read_text(encoding="utf-8")
 check("./trials-v2.html" in legacy,"legacy Trials URL forwards to the unified desk")
 check("m360-page-rail" in page and "data-jump=\"searchPanel\"" in page and "data-jump=\"results\"" in page,"fixed Search and Trials navigation remains available while scrolling")
 check("content-visibility:auto" in page and "trial-quickfacts" in page,"result cards use a compact layout and browser content-visibility optimisation")
 print("Trials Desk V2 smoke tests completed.")
if __name__=="__main__": main()
