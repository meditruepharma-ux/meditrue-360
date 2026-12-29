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
 ['single primary search','id="q"'],
 ['pregnancy specialty shortcut','Pregnancy & Maternal Health'],
 ['IVF and ART shortcut','IVF & ART'],
 ['female infertility shortcut','Female Infertility'],
 ['male infertility and andrology shortcut','Male Infertility & Andrology'],
 ['urology and male reproductive shortcut','Urology & Male Reproductive Health'],
 ['PCOS shortcut','data-query="PCOS and polycystic ovary syndrome"'],
 ['fetal medicine shortcut','Fetal Medicine'],
 ['ingredient synonym resolver','ingredient_aliases'],
 ['ingredient synonym cache','__meditrueAliasCache'],
 ['specialty query expansion','const SPECIALTY='],
 ['ClinicalTrials.gov retrieval','ctgov_search'],
 ['EU CTIS retrieval','ctis_search'],
 ['DRKS snapshot integration','DRKS snapshot'],
 ['manual pagination','loadMore'],
 ['doctor briefing','Dr Briefing'],
 ['full trial view','Read Full Trial'],
 ['cancellable search','AbortController'],
 ['stale response guard','id!==seq'],
 ['reproductive scope filter','function relevant('],
 ['male reproductive scope','azoospermia'],
 ['PICO details','PICO completeness:'],
 ['study arms','armGroups'],
 ['posted registry results','postedResults']
]) assert.ok(html.includes(needle),label+' is present');

assert.equal((html.match(/\["(?:ClinicalTrials\.gov|EU CTIS|DRKS snapshot)"/g)||[]).length,3,'only three lightweight trial sources are queried per search');
assert.ok(html.includes('pageSize:50'),'first-page search is bounded to 50 trials');
assert.ok(html.includes('const ctQuery=\'('+ "'+quoted+') AND '+DOMAIN" + '\';'),'ClinicalTrials.gov query is restricted to reproductive and maternal-health topics');
assert.ok(!html.includes('runGoogleDiscovery'),'no Google overlay search is launched');
assert.ok(!html.includes('googleDiscoveryPanel'),'no unrelated Google discovery panel');
assert.ok(!html.includes('otherRegistries'),'no external registry link panel is displayed');
assert.ok(!html.includes('Open original registry record'),'no external registry links are displayed in trial cards');
assert.ok(!html.includes('Automatic keyword search'),'no technical auto-search wording is shown');
assert.ok(!html.includes('data-query="CoQ10"'),'ingredient chips are replaced by clinician topic shortcuts');
assert.ok(html.includes('AbortSignal.timeout(6000)'),'slow synonym resolution has a bounded timeout');
assert.ok(html.includes('Promise.all'),'only the three bounded trial-source tasks are awaited concurrently');

console.log('Meditrue 360 doctor-first search validation passed.');
