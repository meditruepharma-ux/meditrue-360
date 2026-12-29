import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const html=fs.readFileSync('rebuild/index.html','utf8');
const start=html.indexOf('<script>');
assert.notEqual(start,-1,'rebuild application script exists');
const from=start+'<script>'.length;
const end=html.indexOf('</script>',from);
assert.ok(end>from,'rebuild application script closes');
const js=html.slice(from,end);
new vm.Script(js,{filename:'index.html:inline-script'});
for(const [label,needle] of [
 ['single main search','id="q"'],
 ['Google CSE engine ID','a418a908ec0ea4cb2'],
 ['separate Google web discovery panel','googleDiscoveryResults'],
 ['Google discovery uses main query','runGoogleDiscovery(q);'],
 ['automatic keyword chips','data-query='],
 ['automatic chip search','search(chip.dataset.query)'],
 ['ingredient synonym resolver','ingredient_aliases'],
 ['registered trial retrieval','ctgov_search'],
 ['EU CTIS registry retrieval','ctis_search'],
 ['DRKS snapshot integration','DRKS snapshot'],
 ['DRKS record normalization','function drksObj('],
 ['PubMed literature retrieval','pubmed_search'],
 ['Crossref literature retrieval','crossref_search'],
 ['Crossref metadata normalization','function crossrefRows('],
 ['CTIS pagination','totalPages'],
 ['PubMed XML parsing','function parsePubMed('],
 ['CTIS record normalization','function ctisObj('],
 ['cursor/pagination support','nextPageToken'],
 ['manual continuation control','loadMore'],
 ['separate publication results','id="papers"'],
 ['clinician briefing','Dr Briefing'],
 ['full registry record','Read Full Trial'],
 ['cancellable searches','AbortController'],
 ['stale response guard','id!==seq'],
 ['reproductive scope filter','function relevant('],
 ['reported study arms','armGroups'],
 ['PICO completeness indicator','PICO completeness:'],
 ['posted registry results','postedResults'],
 ['progressive source rendering','Results are appearing as each source responds'],
 ['bounded synonym query','queryLength+extra>285']
]) assert.ok(html.includes(needle),label+' is present');
assert.ok(html.includes('pageSize:100'),'registry page size is 100');
for(const aliasKey of ['"l carnitine"','"myo inositol"','"n acetylcysteine"','"nac"','"pqq"'])assert.ok(html.includes(aliasKey),'normalized common alias key '+aliasKey+' is present');
assert.ok(html.includes('Promise.all'),'source requests are awaited without blocking progressive rendering');
assert.ok(!html.includes('Promise.allSettled'),'source panels are not held until the slowest source finishes');
console.log('Meditrue 360 clean-rebuild static validation passed.');
