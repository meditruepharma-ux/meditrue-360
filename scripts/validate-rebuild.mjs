import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const html=fs.readFileSync('rebuild/index.html','utf8');
const inlineScripts=[...html.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)];
assert.ok(inlineScripts.length>=2,'Google integration and application inline scripts exist');
for(let i=0;i<inlineScripts.length;i++)new vm.Script(inlineScripts[i][1],{filename:'index.html:inline-script-'+i});

for(const [label,needle] of [
 ['single primary search','id="q"'],
 ['pregnancy specialty shortcut','Pregnancy & Maternal Health'],
 ['IVF and ART shortcut','IVF & ART'],
 ['female infertility shortcut','Female Infertility'],
 ['male infertility and andrology shortcut','Male Infertility & Andrology'],
 ['urology and male reproductive shortcut','Urology & Male Reproductive Health'],
 ['PCOS shortcut','data-query="PCOS and polycystic ovary syndrome"'],
 ['fetal medicine shortcut','Fetal Medicine'],
 ['gynecology shortcut','Gynecology'],
 ['ingredient synonym resolver','ingredient_aliases'],
 ['ingredient synonym cache','__meditrueAliasCache'],
 ['specialty query expansion','const SPECIALTY='],
 ['ClinicalTrials.gov retrieval','ctgov_search'],
 ['EU CTIS retrieval','ctis_search'],
 ['DRKS snapshot integration','DRKS snapshot'],
 ['manual pagination','loadMore'],
 ['trial snapshot reader','Trial Snapshot'],
 ['dedicated full trial tab','data-view="full"'],
 ['intervention dose and regimen detail','Intervention details, dose and regimen'],
 ['last updated date ordering','newest updates first'],
 ['clinical interpretation reader','Clinical Interpretation'],
 ['outcomes and results reader','Outcomes &amp; Results'],
 ['female infertility search expansion','diminished ovarian reserve'],
 ['batched specialty retrieval','queryGroups.map(group=>relay("ctgov_search"'],
 ['study comparison','Compare selected trials'],
 ['personal research library','My Research'],
 ['local evidence watchlist','Evidence Updates'],
 ['saved trial action','data-save='],
 ['compare trial action','data-compare='],
 ['cancellable search','AbortController'],
 ['stale response guard','id!==seq'],
 ['reproductive scope filter','function relevant('],
 ['male reproductive scope','azoospermia'],
 ['PICO details','PICO completeness:'],
 ['study arms','armGroups'],
 ['posted registry results','postedResults'],
 ['global evidence search architecture','Global Evidence Search'],
 ['single doctor search architecture','One doctor search'],
 ['regional registry coverage','CTRI'],
 ['publication stream separation','Publications are counted separately'],
 ['four-box reader architecture','Four-box clinician reader']
]) assert.ok(html.includes(needle),label+' is present');

assert.equal((html.match(/\["(?:ClinicalTrials\.gov|EU CTIS|DRKS snapshot|ISRCTN)"/g)||[]).length,4,'only four lightweight trial sources are queried per search');
assert.ok(html.includes('pageSize:100'),'each ClinicalTrials.gov query is bounded to 100 trials');
assert.ok(html.includes('unique relevant trials'),'cross-registry unique trial count is displayed');
assert.ok(html.includes('sourceIds'),'duplicate registry identifiers are retained when trial records merge');
assert.ok(html.includes('slice(0,12)'),'specialty query expansion has an explicit request budget');
assert.ok(html.includes('const specialtyTerms=SPECIALTY[norm(q)]||null;'),'specialty searches use the full clinical query map');
assert.ok(html.includes('queryGroups.map(group=>relay("ctgov_search"'),'specialty synonyms are grouped into bounded ClinicalTrials.gov requests');
assert.ok(html.includes('searchTerms.slice(i*3,i*3+3)'),'ClinicalTrials.gov specialty requests are grouped in batches of three');
assert.ok(html.includes('pageCount=Math.min(5'),'EU CTIS search retrieves up to five result pages');
assert.ok(html.includes('const canReveal=visible.length<rows.length,canFetch=Boolean(nextCtToken)'),'loaded results and additional ClinicalTrials.gov pages stay reachable');
assert.ok(html.includes("AND '+DOMAIN"),'ClinicalTrials.gov query is restricted to reproductive and maternal-health topics');
assert.ok(html.includes('id="m360-google-tab"'),'separate Google research tab is present');
assert.ok(html.includes('id="m360-google-search"'),'Google research results panel is present');
assert.ok(html.includes('https://cse.google.com/cse.js?cx=a418a908ec0ea4cb2'),'Google Programmable Search Engine is embedded with the configured engine ID');
assert.ok(html.includes('function runM360GoogleSearch(q)'),'Google results can be triggered from the doctor search keyword');
assert.ok(html.includes('el.execute(window.__m360GoogleQuery)'),'current doctor keyword is sent to Google search');
assert.ok(html.includes('not verified registry records'),'Google web results are clearly separated from registered trials');
assert.ok(!html.includes('otherRegistries'),'no external registry link panel is displayed');
assert.ok(!html.includes('Open original registry record'),'no external registry links are displayed in trial cards');
assert.ok(!html.includes('Automatic keyword search'),'no technical auto-search wording is shown');
assert.ok(!html.includes('data-query="CoQ10"'),'ingredient chips are replaced by clinician topic shortcuts');
assert.ok(html.includes('AbortSignal.timeout(4000)'),'slow synonym resolution has a bounded timeout');
assert.ok(html.includes('Promise.all'),'bounded trial-source tasks are awaited concurrently');
assert.ok(html.includes('["isrctn",async()=>{const d=await relay("isrctn_search"'),'ISRCTN registry search is integrated');
assert.ok(html.includes('values.publictitle||values.scientifictitle||values.title'),'ISRCTN public trial titles are parsed from the registry response');
assert.ok(html.includes('setTimeout(()=>controller.abort(),12000)'),'search timeout only cancels its own request');

console.log('Meditrue 360 doctor-first search validation passed.');
