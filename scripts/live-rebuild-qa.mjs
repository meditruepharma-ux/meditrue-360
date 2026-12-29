import assert from 'node:assert/strict';

const API='https://meditrue360-trials-api.wani-vijay.workers.dev/';
const ORIGIN='https://360.meditrue.in';
const DOMAIN='(pregnancy OR maternal OR obstetric OR fetal OR gynecology OR reproductive OR fertility OR infertility OR IVF OR ICSI OR PCOS OR endometriosis OR ovarian OR miscarriage OR andrology OR semen OR postpartum)';
async function post(action,payload={},timeout=18000){
 let lastError;
 const maxAttempts=(action==='openalex_search'||action==='isrctn_search')?1:4;
 for(let attempt=0;attempt<maxAttempts;attempt++){
  const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),timeout);
  try{
   const r=await fetch(API,{method:'POST',headers:{'content-type':'application/json','origin':ORIGIN},body:JSON.stringify({action,...payload}),signal:controller.signal});
   const raw=await r.text();let data;try{data=JSON.parse(raw)}catch{data={error:raw.slice(0,200)}}
   if(r.status===200)return data;
   const err=new Error(action+' HTTP '+r.status+': '+(data.error||raw.slice(0,200)));
   if(![429,500,502,503,504].includes(r.status)){err.retryable=false;throw err;}
   if(attempt===maxAttempts-1)throw err;
   lastError=err;
  }catch(e){if(e.retryable===false||attempt===maxAttempts-1)throw e;lastError=e;}
  finally{clearTimeout(timer)}
  await new Promise(resolve=>setTimeout(resolve,1200*(attempt+1)));
 }
 throw lastError||new Error(action+" failed after retries");
}
const health=await fetch(API+'health',{signal:AbortSignal.timeout(10000)});
assert.equal(health.status,200,'Worker health endpoint');
const healthData=await health.json();assert.equal(healthData.status,'alive','Worker reports alive');
console.log('PASS Worker health:',healthData.status);

const alias=await post('ingredient_aliases',{query:'CoQ10'},12000);
assert.ok(Array.isArray(alias.aliases)&&alias.aliases.length>0,'CoQ10 synonym resolver returns aliases');
console.log('PASS CoQ10 aliases:',alias.aliases.slice(0,10).join(' | '));

const domainTerms=['"coenzyme Q10"','"CoQ10"','"ubiquinone"','"ubiquinol"'];
const query='('+domainTerms.join(' OR ')+')';
const ct=await post('ctgov_search',{query,searchParam:'query.term',pageSize:100},15000);
assert.ok(Array.isArray(ct.studies),'ClinicalTrials.gov response has studies array');
assert.ok(Number.isFinite(Number(ct.totalCount)),'ClinicalTrials.gov reports indexed total');
const records=ct.studies.map(x=>JSON.stringify(x.protocolSection||{}));
const ingredient=/coenzyme\s*q\s*10|coq\s*10|ubiquinone|ubiquinol/i;
const scope=/pregnan|maternal|obstetric|fetal|gynecol|gynaecol|reproduct|fertil|infertil|ivf|icsi|pcos|polycystic|endometri|ovarian|ovulation|implantation|miscarriage|androlog|semen|preconception|postpartum|lactat/i;
const relevant=records.filter(x=>ingredient.test(x)&&scope.test(x));
console.log('ClinicalTrials.gov CoQ10: page records='+records.length+', query total='+ct.totalCount+', reproductive+ingredient matches='+relevant.length+', next page='+(ct.nextPageToken?'yes':'no'));
assert.ok(records.length>0||Number(ct.totalCount)===0,'CoQ10 registry query returned records or a true zero total');
if(ct.nextPageToken){
 const second=await post('ctgov_search',{query,searchParam:'query.term',pageSize:100,pageToken:ct.nextPageToken},15000);
 const firstIds=new Set((ct.studies||[]).map(x=>x.protocolSection?.identificationModule?.nctId).filter(Boolean));
 const secondIds=(second.studies||[]).map(x=>x.protocolSection?.identificationModule?.nctId).filter(Boolean);
 const overlap=secondIds.filter(x=>firstIds.has(x));
 assert.ok(secondIds.length>0,'ClinicalTrials.gov second page is populated');
 assert.equal(overlap.length,0,'ClinicalTrials.gov pagination does not repeat first-page trial IDs');
 console.log('PASS CoQ10 pagination: second page='+secondIds.length+', duplicate IDs='+overlap.length+', further page='+(second.nextPageToken?'yes':'no'));
}

try {
 const ep=await post('europepmc_search',{query:'("Coenzyme Q10" OR CoQ10 OR ubiquinol OR ubiquinone) AND (infertility OR fertility OR IVF OR reproductive)',pageSize:10,resultType:'core'},18000);
 const papers=ep.data?.resultList?.result||[];
 assert.ok(Array.isArray(papers),'Europe PMC result list is present');
 console.log('PASS Europe PMC CoQ10 reproductive publications: hitCount='+ep.data?.hitCount+', first-page='+papers.length);
} catch(e) { console.log('WARN Europe PMC temporarily unavailable; independent registry QA continues: '+e.message); }

for(const [q,rx] of [['PCOS',/pcos|polycystic/i],['IVF',/ivf|in vitro fertil|embryo transfer|icsi/i],['male infertility',/male infertility|semen|sperm|androlog/i]]){
 await new Promise(resolve=>setTimeout(resolve,1500));
 const d=await post('ctgov_search',{query:q,searchParam:'query.term',pageSize:100},15000);
 const rows=d.studies||[];const hits=rows.filter(x=>rx.test(JSON.stringify(x.protocolSection||{})));
 console.log('ClinicalTrials.gov '+q+': page='+rows.length+', total='+d.totalCount+', matching first-page='+hits.length);
 assert.ok(rows.length>0,'Expected public registry records for '+q);
 assert.ok(hits.length>0,'No query-relevant first-page records for '+q);
}
for(const [name,action,payload,check] of [
 ["EU CTIS","ctis_search",{query:"PCOS",page:1},d=>Array.isArray(d.data?.data)&&Boolean(d.data?.pagination)],
 ["ISRCTN","isrctn_search",{query:"PCOS",limit:10},d=>typeof d.raw==="string"&&d.raw.length>20],
 ["PubMed","pubmed_search",{query:'("Coenzyme Q10" OR CoQ10) AND (infertility OR IVF)',limit:10},d=>typeof d.xml==="string"&&Array.isArray(d.ids)],
 ["OpenAlex","openalex_search",{query:"CoQ10 female infertility",page:1,pageSize:10},d=>Array.isArray(d.data?.results)],
 ["Crossref","crossref_search",{query:"CoQ10 female infertility",limit:10},d=>Array.isArray(d.data?.message?.items)]
]){
 await new Promise(resolve=>setTimeout(resolve,1200));
 try{const d=await post(action,payload,22000);assert.ok(check(d),name+" response schema");console.log("PASS "+name+" live source adapter");if(name==="EU CTIS"&&d.data.data[0]){console.log("CTIS pagination fields:",Object.keys(d.data.pagination||{}).join(", "),"pagination:",JSON.stringify(d.data.pagination));console.log("CTIS sample fields:",Object.keys(d.data.data[0]).join(", "),"sample:",JSON.stringify(d.data.data[0]).slice(0,1800));}}
 catch(e){console.log("WARN "+name+" not verified in this run: "+e.message);}
}
console.log('LIVE REBUILD QA COMPLETED; source-specific WARN lines above require follow-up and are not counted as passing integrations.');
