#!/usr/bin/env python3
"""Static smoke tests for the unified Meditrue 360 Trials Desk."""
import json, shutil, subprocess, tempfile
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Parser(HTMLParser):
 def __init__(self):
  super().__init__(); self.ids=set(); self.links=[]; self.scripts=[]; self.script=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if a.get("id"): self.ids.add(a["id"])
  if tag=="a" and a.get("href"): self.links.append(a["href"])
  if tag=="script": self.script={"src":a.get("src"),"type":a.get("type"),"text":""}
 def handle_data(self,data):
  if self.script is not None: self.script["text"]+=data
 def handle_endtag(self,tag):
  if tag=="script" and self.script is not None: self.scripts.append(self.script); self.script=None
def check(ok,msg):
 if not ok: raise AssertionError(msg)
 print("PASS:",msg)
def parse(name):
 p=Parser(); p.feed((ROOT/name).read_text(encoding="utf-8")); return p
def syntax(node,name,p):
 for i,s in enumerate(p.scripts,1):
  if s["src"] or (s["type"] and s["type"] not in ("text/javascript","application/javascript","module")) or not s["text"].strip(): continue
  with tempfile.NamedTemporaryFile("w",suffix=".js",encoding="utf-8",delete=False) as f: f.write(s["text"]); path=f.name
  try: subprocess.run([node,"--check",path],check=True,capture_output=True,text=True)
  except subprocess.CalledProcessError as e: raise AssertionError(f"{name} inline script {i}: {e.stderr}") from e
  finally: Path(path).unlink(missing_ok=True)
  print(f"PASS: {name} inline script {i} parses")
def main():
 index=(ROOT/"index.html").read_text(encoding="utf-8")
 v2=(ROOT/"trials-v2.html").read_text(encoding="utf-8")
 legacy=(ROOT/"trials.html").read_text(encoding="utf-8")
 sw=(ROOT/"sw.js").read_text(encoding="utf-8")
 data=json.loads((ROOT/"data/trials-unified.json").read_text(encoding="utf-8"))
 drks=json.loads((ROOT/"data/drks-reproductive.json").read_text(encoding="utf-8"))
 p=parse("index.html"); t=parse("trials-v2.html")
 check("<title>Meditrue 360 - Clinical Evidence Workspace</title>" in index and 'rel="canonical" href="https://360.meditrue.in/"' in index,"doctor portal has its production title and canonical URL")
 check('id="q"' in index and 'id="searchBtn"' in index and 'id="results"' in index and 'id="statusLine"' in index,"doctor portal has the live search form, results and status regions")
 check("Clinician shortcuts" in index and index.count('data-q=')>=7 and 'id="specialties"' in index,"doctor portal exposes tappable clinician keyword shortcuts")
 check('class="specialty-grid"' in index and all(x in index for x in ("Fertility &amp; ART","Gynecology","Pregnancy &amp; Fetal Medicine","Andrology &amp; Urology")),"doctor home presents four clear clinical entry pathways")
 check(index.count('data-q="')>=20 and all(x in index for x in ('data-q="ovarian reserve"','data-q="embryo transfer"','data-q="PCOS"','data-q="fetal growth restriction"','data-q="sperm DNA fragmentation"')),"four pathways expose a broad set of real specialty search shortcuts")
 check("specialtyShortcuts.querySelectorAll('button[data-q]')" in index and "search(b.dataset.q,true)" in index,"specialty shortcuts directly launch the expanded unified search")
 check(index[index.index('<div class="specialty-grid" id="specialties"'):index.index('\n </div>',index.index('<div class="specialty-grid" id="specialties"'))] == v2[v2.index('<div class="specialty-grid" id="specialties"'):v2.index('\n </div>',v2.index('<div class="specialty-grid" id="specialties"'))],"homepage and Trials V2 use identical specialty pathways")
 check("function relevanceScore(item,q)" in index and "relevanceScore(b,state.query)-relevanceScore(a,state.query)" in index,"relevance sorting ranks title and clinical-field matches before date/PICO tie-breaks")
 check("activeSearchAbortController.abort()" in index and "activeSearchAbortController=new AbortController()" in index and "__searchSequence:activeSearchSequence" in index,"starting a new topic cancels obsolete network requests instead of letting them block the next search")
 check("const date=String(b.lastUpdate||b.updated||'').localeCompare(String(a.lastUpdate||a.updated||''))" in index,"recently updated sorting prioritizes the newest source update")
 check('.detail-tabs' in index and all('id="'+tab+'"' in index for tab in ("briefTab","cmeTab","picoTab","methodsTab","outcomesTab","clinicalTab","fullTab")),"doctor portal retains seven working trial-detail tabs including CME")
 check("wa.me" in index and "WhatsApp" in index and 'property="og:title"' in index and 'property="og:image"' in index,"doctor portal retains WhatsApp sharing and social preview metadata")
 check('id="dataSourcesTools"' not in v2 and "Data sources &amp; specialist tools" not in v2,"technical source dashboard is removed from the doctor-facing workspace")
 check("picoAssessment(x)" in v2 and "function buildDoctorBrief(x)" in v2 and "const methods=block(" in v2 and "Primary:" in v2 and "Secondary:" in v2,"full trial reader retains structured PICO, source-classified intervention/comparator fields and outcomes")
 check('id="m360GoogleCse"' in index and 'class="m360-google-cse"' in index and "googleIndexedRegistryLeads(q,sequence)" in index and "cse.google.com/cse.js" in index,"Google-indexed registry leads are searched invisibly and merged into the main portal results")
 check("regionalIndexedTrials(q)" in index and "Regional registry-indexed reports" in index,"regional registry discovery enriches the same main search")
 check("isIndexedRegistryLead" in index and "indexed registry leads" in index and "registered trials +" in index,"registered trials, indexed registry leads and publications are counted separately")
 check("const totalSources=11" in index and "const maxAdditionalPages=9;" in index and "const maxPages=q===state.query?8:2" in index and "q===searchQuery" in index,"main search runs multi-source retrieval with bounded primary-query pagination")
 check("data-detail-tab" in index and "tabs.forEach(tab=>{tab.onclick=()=>activate(tab.dataset.detailTab);})" in index,"all seven trial-reader tabs are wired to their own content panels")
 check(">Dr Brief</button>" in index and "function buildDoctorBrief(x)" in index and "Study question:" in index and "Clinical takeaway:" in index and "Results:" in index,"trial reader opens with a concise source-grounded Dr Brief synopsis")
 check('id="evidenceQuickFilters"' in index and all(x in index for x in ('data-evidence-view="registered"','data-evidence-view="publications"','data-evidence-view="reviews"','data-evidence-view="results"','data-evidence-view="recruiting"')) and index.index('id="evidenceQuickFilters"')<index.index('<details class="filter-drawer">'),"doctor can use visible quick evidence views without opening advanced filters")
 check("if(!status||!results)return;" in index,"optional CCRAS panel cannot throw when its display is absent")
 check("let queryDebounceTimer=null" in index and "addEventListener('input'" in index and "typed!==state.query" in index,"typing a keyword automatically starts a debounced unified search")
 check('data-detail-tab="cme"' in index and "const cme=block('CME learning card · non-accredited'" in index,"each trial has a source-grounded non-accredited CME learning card")
 check("Best match · newest update first" in index and "const date=String(b.lastUpdate||b.updated||'').localeCompare(String(a.lastUpdate||a.updated||''))" in index,"relevance-first sorting uses newest update as the tie-break")
 check("searchAcrossVariants(ctgov,q,fastShortcut)" in index and "slice(0,ingredientLookup?12:10)" in index and "primary.enrichmentPromise" in index and "Exact-term first pass" in index,"exact-term results publish first while related clinical terms enrich the search in the background")
 check("if($('manualBriefBtn'))$('manualBriefBtn').addEventListener" in index,"optional manual-brief control cannot stop the rest of the search UI from initializing")

 check(".pico-grid" in v2 and "@media(max-width:700px)" in v2,"PICO reader and workspace are responsive on mobile")
 check("visibleCount:15" in v2 and "state.items=dedupe([...state.items,...relevant]).slice(0,500)" in v2 and "scheduleRender()" in v2,"search caps retained records at 500, displays 15 at a time and coalesces DOM updates")
 check("m360-page-rail" in index and "href=\"#searchPanel\"" in index and "href=\"#results\"" in index and "overflow-y:auto!important" in index,"native Search and Trials anchors remain available and page scrolling is explicitly enabled")
 check("No matching records have arrived yet" in v2 and "try a broader clinical term" in v2,"empty results explain current source coverage without implying no research exists")
 check('id="pubSearch"' not in v2 and 'id="publications"' in v2 and 'id="publicationItems"' in v2 and 'id="publications" class="panel" style="display:none"' in v2 and "Lancet journals" not in v2,"supplementary literature panel is hidden until requested and kept separate from primary trial results")
 check("topicConcepts" in v2 and "small for gestational age" in v2 and "placental insufficiency" in v2,"obstetric search supports clinical synonyms for preterm birth and fetal growth")
 check("meditrue360-trials-api.wani-vijay.workers.dev" in v2 and "meditrue360-trials-dev.wani-vijay.workers.dev" not in v2,"Trials Desk points to the dedicated production Cloudflare Worker, not development")
 check("function dedupe(items)" in v2 and "trialIdPattern" in v2,"cross-registry deduplication uses registry identifiers")
 check("function mapCt" in v2 and "function mapOther" in v2,"registry payloads map to a common trial-record shape")
 check("function filterItems(items)" in v2 and "classifySpecialty" in v2,"results support specialty and evidence filters")
 check("matchedAliasesRaw" in v2 and "matchedAliases" in v2,"ingredient searches use alias matching")
 for term in ("pqq","pyrroloquinoline quinone","methoxatin","melatonin","coq10","quatrefolic","letrozole","anastrozole","tamoxifen"):
  check(term in v2.lower(),f"ingredient/medicine aliases include {term}")
 for source in ("ClinicalTrials.gov","EU CTIS","ISRCTN","Europe PMC","PubMed","OpenAlex","DRKS","CTRI","UMIN"):
  check(source.lower() in v2.lower(),f"source discovery includes {source}")
 check("ctriIndexedPapers" in v2 and "ctriImportFile" in v2 and "ctri.nic.in" in v2,"CTRI includes indexed-paper discovery, local import and official verification")
 check("UMIN Japan" in v2 and "https://www.umin.ac.jp/ctr/" in v2,"UMIN identifiers are recognised and the official registry search is available")
 check("ctis_search" in v2 and "EU CTIS" in v2 and "euclinicaltrials.eu" in v2,"EU CTIS is integrated through the current search pathway")
 check("data/trials-unified.json" in v2 and "data/drks-reproductive.json" in v2,"DRKS snapshot loaders are configured")
 check(isinstance(data.get("records"),list) and data.get("sourceCounts",{}).get("DRKS",0)>=1,"unified DRKS snapshot contains trial records")
 check(drks.get("registry")=="DRKS" and drks.get("reproductiveRecords",0)>=1 and "CC BY 4.0" in drks.get("attribution",""),"DRKS data retains count and attribution")
 check("location.replace('./trials-v2.html'" in legacy,"legacy Trials URL redirects to the unified desk")
 check("network-only policy" in sw.lower() and "no fetch handler" in sw.lower() and "addEventListener('fetch'" not in sw,"service worker avoids stale HTML and trial data")
 check("rebec_search" in v2 and "ReBEC • Brazil" in v2,"authorised ReBEC relay is wired into the unified Trials Desk")
 check("sourceLinks" in v2 and "relatedPaperUrl" in v2,"merged trial records retain original registry and publication links")
 node=shutil.which("node"); check(node is not None,"Node.js available for syntax checks")
 syntax(node,"index.html",p); syntax(node,"trials-v2.html",t)
 prod_worker=ROOT/"cloudflare/trials-api.js"
 check(prod_worker.is_file(),"dedicated production Trials API Worker source exists")
 subprocess.run([node,"--check",str(prod_worker)],check=True,capture_output=True,text=True)
 print("PASS: dedicated production Trials API Worker JavaScript parses")
 print("PASS: unified Trials Desk smoke checks completed")
if __name__=="__main__": main()
