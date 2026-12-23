import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const source=fs.readFileSync(new URL('../trials-v2.html',import.meta.url),'utf8');
const start=source.indexOf('const aliases=[');
assert.notEqual(start,-1,'Trials Desk V2 alias groups must exist');
const arrayStart=source.indexOf('[',start);
const arrayEnd=source.indexOf('\n  ];',arrayStart);
assert.notEqual(arrayEnd,-1,'Alias array must close');
const groups=vm.runInNewContext(source.slice(arrayStart,arrayEnd+4));
assert.ok(Array.isArray(groups)&&groups.length>=60,'Expected at least 60 ingredient/medicine alias groups');
for(const [i,g] of groups.entries()) assert.ok(Array.isArray(g)&&g.length>0&&g.every(x=>typeof x==='string'&&x.trim()),'Invalid alias group '+i);
const norm=s=>String(s).toLowerCase().replace(/[^a-z0-9]+/g,' ').trim().replace(/\s+/g,' ');
const probes=[
 ['PQQ','pyrroloquinoline quinone'],['methoxatin','pqq'],['ubiquinol','coq10'],
 ['5-MTHF','quatrefolic'],['levomefolate','folate'],['melatonin','melatonin'],
 ['letrozole','letrozol'],['anastrozole','arimidex'],['tamoxifen','nolvadex'],
 ['dydrogesterone','progesterone'],['NAC','n acetylcysteine'],['levothyroxine','thyroxine']
];
for(const [query,expected] of probes){
 const q=norm(query);
 const found=groups.filter(g=>g.some(term=>norm(term)===q||(' '+norm(term)+' ').includes(' '+q+' ')));
 assert.ok(found.length>0,'No alias group matched '+query);
 assert.ok(found.some(g=>g.some(term=>norm(term).includes(norm(expected))||norm(expected).includes(norm(term)))),
  'Alias group for '+query+' does not include '+expected);
}
for(const token of ['function queryVariants(q)','function filterItems(items)','resolveV2IngredientGroups','isIngredientSearchQuery']){
 assert.ok(source.includes(token),'Missing search/relevance pathway: '+token);
}
console.log(JSON.stringify({status:'PASS',aliasGroups:groups.length,probeCases:probes.length},null,2));
