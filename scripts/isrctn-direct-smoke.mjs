import assert from 'node:assert/strict';

const base='https://www.isrctn.com/api/query/format/';
const query='PCOS';
const formats=['default','who'];
let passed=null;
for(const format of formats){
  const url=base+format+'?'+new URLSearchParams({q:query,limit:'5'});
  try{
    const response=await fetch(url,{headers:{accept:'application/xml,text/xml'},signal:AbortSignal.timeout(20000)});
    const body=await response.text();
    const xmlLike=/<(?:[A-Za-z_][\\w.-]*:)?(?:allTrials|trial|fullTrial)\\b/i.test(body);
    const trialCount=(body.match(/<(?:[A-Za-z_][\\w.-]*:)?(?:trial|fullTrial)\\b/gi)||[]).length;
    console.log(JSON.stringify({format,status:response.status,bytes:body.length,xmlLike,trialCount,preview:body.slice(0,180).replace(/\\s+/g,' ')}));
    if(response.ok&&xmlLike){passed={format,status:response.status,trialCount};break;}
  }catch(error){console.log(JSON.stringify({format,error:String(error).slice(0,220)}));}
}
if(!passed){
  console.log('WARN: neither documented ISRCTN XML format returned a valid XML trial response; leave source disabled pending upstream diagnosis.');
  process.exit(0);
}
console.log('PASS: ISRCTN live API returned valid XML using '+passed.format+' format.');
