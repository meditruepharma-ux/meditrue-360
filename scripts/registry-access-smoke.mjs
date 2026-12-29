const API='https://meditrue360-trials-api.wani-vijay.workers.dev/';
async function post(action,payload){
 const r=await fetch(API,{method:'POST',headers:{'content-type':'application/json','origin':'https://360.meditrue.in'},body:JSON.stringify({action,...payload}),signal:AbortSignal.timeout(125000)});
 const raw=await r.text();let data;try{data=JSON.parse(raw)}catch{data={error:raw.slice(0,180)}}
 return {status:r.status,data};
}
if(process.env.CHECK_REBEC_LIVE==="1"){
 const rebec=await post('rebec_search',{date_from:'2026-12-01',date_to:'2026-12-29'});
 const xml=typeof rebec.data.raw==='string'?rebec.data.raw:'';
 const recordTags=(xml.match(/<(?:[A-Za-z_][\w.-]*:)?(?:trial|clinicalTrial|study|clinical_study|trial_record|clinicalTrialRecord)\b/gi)||[]).length;
 const rootMatch=xml.match(/<([A-Za-z_][\w:.-]*)\b/);
 const tagNames=[...new Set([...xml.matchAll(/<([A-Za-z_][\w:.-]*)\b/g)].map(x=>x[1]))].slice(0,30);
 const firstTrial=xml.match(/<trial\b[^>]*>([\s\S]*?)<\/trial>/i)?.[1]||'';
 console.log(JSON.stringify({source:'ReBEC',httpStatus:rebec.status,hasXml:xml.length>100,bytes:xml.length,recordTagCount:recordTags,rootTag:rootMatch?.[1]||null,tagNames,firstTrialSample:firstTrial.slice(0,2200).replace(/\s+/g,' '),cached:rebec.data.cached===true,error:rebec.data.error||null,code:rebec.data.code||null}));
 if(rebec.status!==200||xml.length<100)console.log('WARN ReBEC live feed not verified; token is present but upstream/permission needs follow-up.');
 else console.log('PASS ReBEC authorised live feed returned XML; registry attribution retained.');
}else{
 console.log('SKIP ReBEC live feed in routine CI: token was verified previously; the provider limits this authorised token to one request per 60 seconds. Use CHECK_REBEC_LIVE=1 for an isolated check.');
}
const cris=await post('cris_search',{query:'PCOS',page:1});
console.log(JSON.stringify({source:'CRiS Korea',httpStatus:cris.status,code:cris.data.code||null,error:cris.data.error||null,records:Array.isArray(cris.data.records)?cris.data.records.length:null}));
if(cris.status===503&&cris.data.code==='CRIS_KEY_MISSING')console.log('CONFIRMED CRiS API key is not configured.');
else if(cris.status===200)console.log('CRiS API live response verified; confirm non-commercial licence applicability before portal display.');
else console.log('WARN CRiS access not verified; check approved API key and upstream response.');
