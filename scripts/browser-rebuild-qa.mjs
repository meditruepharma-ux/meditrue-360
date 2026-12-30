import assert from "node:assert/strict";
import fs from "node:fs";
import http from "node:http";
import { chromium } from "playwright";

const html=fs.readFileSync("rebuild/index.html","utf8");
const drks=fs.readFileSync("data/drks-reproductive.json","utf8");
const server=http.createServer((req,res)=>{if(req.url==="/data/drks-reproductive.json"){res.writeHead(200,{"content-type":"application/json; charset=utf-8"});res.end(drks);return;}res.writeHead(200,{"content-type":"text/html; charset=utf-8"});res.end(html);});
await new Promise(resolve=>server.listen(4173,"127.0.0.1",resolve));
const browser=await chromium.launch({headless:true});
const page=await browser.newPage({viewport:{width:390,height:844}});
const errors=[];
const actions=[];
const ctisPages=[];
page.on("pageerror",e=>errors.push(e.message));
page.on("console",m=>{if(m.type()==="error")errors.push(m.text());});
page.on("requestfailed",r=>{const reason=r.failure()?.errorText||"";if(!reason.includes("ERR_ABORTED"))errors.push("request failed: "+r.url()+" "+reason);});
await page.route("**/*",async route=>{
 const req=route.request();
 if(!req.url().includes("meditrue360-trials-api.wani-vijay.workers.dev")){await route.continue();return;}
 const cors={"access-control-allow-origin":"http://127.0.0.1:4173","access-control-allow-methods":"POST, OPTIONS","access-control-allow-headers":"Content-Type","content-type":"application/json"};
 if(req.method()==="OPTIONS"){await route.fulfill({status:204,headers:cors,body:""});return;}
 const body=req.postDataJSON();actions.push(body.action);
 let data={};
 if(body.action==="ingredient_aliases")data={aliases:[body.query,"Coenzyme Q10","ubiquinol"]};
 else if(body.action==="ctgov_search"){
  const queryPart=String(body.query||"").split(" AND ")[0];
  const isPcos=/pcos|polycystic/i.test(queryPart);
  const isMale=/male infertility|andrology|azoospermia/i.test(queryPart);
  const id=isPcos?"NCT00000002":isMale?"NCT00000003":"NCT00000001";
  data={totalCount:1,studies:[{protocolSection:{
   identificationModule:{nctId:id,briefTitle:isPcos?"PCOS reproductive health study":isMale?"Male infertility and andrology study":"CoQ10 in female infertility study"},
   statusModule:{overallStatus:"COMPLETED",startDateStruct:{date:"2022-01"},studyFirstPostDateStruct:{date:"2024-01"}},
   designModule:{studyType:"INTERVENTIONAL",phases:["PHASE2"],enrollmentInfo:{count:80}},
   descriptionModule:{briefSummary:"A reproductive health clinical study."},
   conditionsModule:{conditions:[isPcos?"Polycystic Ovary Syndrome":isMale?"Male Infertility":"Female Infertility"]},
   armsInterventionsModule:{interventions:[{name:isPcos?"Lifestyle intervention":isMale?"Semen analysis":"Coenzyme Q10"}],armGroups:[{label:"Experimental",type:"EXPERIMENTAL",description:"Active intervention group",interventionNames:["Active intervention"]},{label:"Placebo Comparator",type:"PLACEBO_COMPARATOR",description:"Comparator group",interventionNames:["Placebo"]}]},
   outcomesModule:{primaryOutcomes:[{measure:"Clinical pregnancy rate",timeFrame:"12 months"}]},
   eligibilityModule:{sex:"FEMALE",minimumAge:"18 Years",maximumAge:"40 Years",healthyVolunteers:"No",eligibilityCriteria:"Participants with reproductive health concerns."}
  },resultsSection:{outcomeMeasuresModule:{outcomeMeasures:[{title:"Clinical pregnancy",description:"Number of pregnancies",timeFrame:"12 months",groups:[{title:"Experimental",values:[{value:"18"}]},{title:"Placebo Comparator",values:[{value:"9"}]}]}]}}}]};
 }
 else if(body.action==="ctis_search"){ctisPages.push(body.page);const offset=(Number(body.page||1)-1)*60;data={page:Number(body.page||1),data:{pagination:{totalRecords:120,totalPages:2},data:Array.from({length:60},(_,i)=>({ctNumber:"2024-"+String(offset+i+1).padStart(6,"0")+"-11-00",ctTitle:"EU CTIS reproductive medicine study "+(offset+i+1),ctStatus:4,conditions:"Female infertility",product:"Coenzyme Q10",trialPhase:"Phase II",totalNumberEnrolled:60,gender:"Female",ageGroup:"Adults"}))}};}
 else if(body.action==="isrctn_search")data={raw:'<?xml version="1.0"?><searchResults><trial><trialId>ISRCTN12345678</trialId><publicTitle>CoQ10 female infertility trial</publicTitle><condition>Female infertility</condition><intervention>Coenzyme Q10</intervention><plainEnglishSummary>A reproductive health trial.</plainEnglishSummary><recruitmentStatus>Completed</recruitmentStatus></trial></searchResults>'};
 try{await route.fulfill({status:200,headers:cors,body:JSON.stringify(data)});}catch{}
});
try{
 await page.goto("http://127.0.0.1:4173");
 assert.equal(await page.locator(".architecture").count(),1,"global evidence search architecture is visible");
 for(const label of ["One doctor search","Global registries","Regional registries","Research publications","Evidence discovery","Deduplicate → verify relevance → rank → display","Four-box clinician reader"]) assert.ok((await page.locator(".architecture").innerText()).includes(label),"architecture includes "+label);
 assert.match(await page.locator(".architecture").innerText(),/PubMed/);
 assert.match(await page.locator(".architecture").innerText(),/ReBEC.*integration pending/);
 assert.equal(await page.locator("#otherRegistries").count(),0,"external registry link panel is removed");
 assert.equal(await page.locator("#googleDiscoveryPanel").count(),0,"Google overlay discovery is removed");
 assert.equal(await page.getByText("Automatic keyword search").count(),0,"technical auto-search wording is absent");
 assert.equal(await page.locator(".chip").count(),13,"doctor-facing topic shortcuts are shown");
 assert.equal(await page.locator(".chip").filter({hasText:"CoQ10"}).count(),0,"ingredient keyword chips are not shown");
 assert.equal(await page.locator("#more").isVisible(),false,"pagination controls stay hidden until another page exists");
 await page.locator("#q").fill("CoQ10");
 await page.getByRole("button",{name:"Search trials"}).click();
 await page.getByText("CoQ10 in female infertility study").waitFor({timeout:10000});
 await page.waitForFunction(()=>window.currentTrials?.some(row=>row.id==="ISRCTN12345678"),null,{timeout:10000});
 const boxNames=["Trial Snapshot","PICO","Outcomes & Results","Clinical Interpretation","Full Trial"];
 for(const name of boxNames)assert.equal(await page.locator(".reader").first().getByRole("button",{name:new RegExp(name)}).count(),1,"reader exposes "+name+" box");
 const snapshot=await page.locator("#detail-0").textContent();
 assert.match(snapshot,/PICO completeness: 4\/4/);
 assert.match(snapshot,/Placebo Comparator/);
 assert.match(snapshot,/Eligibility criteria/);
 await page.getByRole("button",{name:/PICO/}).first().click();
 assert.match(await page.locator("#detail-0").textContent(),/Population \/ Problem/);
 await page.getByRole("button",{name:/Outcomes & Results/}).first().click();
 const outcomes=await page.locator("#detail-0").textContent();
 assert.match(outcomes,/Clinical pregnancy/);
 assert.match(outcomes,/18/);
 await page.getByRole("button",{name:/Clinical Interpretation/}).first().click();
 const interpretation=await page.locator("#detail-0").textContent();
 assert.match(interpretation,/evidence limits/i);
 assert.match(interpretation,/complete retrieved trial details/i);
 assert.match(interpretation,/Participants with reproductive health concerns/);
 await page.getByRole("button",{name:/Full Trial/}).first().click();
 const fullTrial=await page.locator("#detail-0").textContent();
 assert.match(fullTrial,/Full trial details/);
 assert.match(fullTrial,/Intervention details, dose and regimen/);
 assert.match(fullTrial,/Last updated/);
 assert.match(fullTrial,/First posted/);
 assert.equal(await page.locator("#results a[href]").count(),0,"trial cards contain no registry link-outs");
 assert.equal(await page.locator(".result").count(),50,"large result sets render one lightweight batch at a time");
 assert.match(await page.locator("#count").innerText(),/showing 50 of 1\d\d/);
 assert.ok(ctisPages.includes(2),"EU CTIS pagination retrieves the second result page");
 await page.locator("#loadMore").click();
 await page.waitForFunction(()=>document.querySelectorAll("#results .result").length===100,null,{timeout:10000});
 assert.match(await page.locator("#count").innerText(),/showing 100 of 1\d\d/);
 const aliasCalls=actions.filter(x=>x==="ingredient_aliases").length;
 assert.equal(aliasCalls,1,"ingredient synonym service is called for ingredient searches");
 await page.getByRole("button",{name:"PCOS",exact:true}).click();
 await page.getByText("PCOS reproductive health study").waitFor({timeout:10000});
 assert.equal(actions.filter(x=>x==="ingredient_aliases").length,1,"specialty searches skip chemical synonym lookups");
 await page.getByRole("button",{name:"Male Infertility & Andrology"}).click();
 await page.getByText("Male infertility and andrology study").waitFor({timeout:10000});
 await page.setViewportSize({width:360,height:800});
 const dimensions=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth}));
 assert.ok(dimensions.scroll<=dimensions.client+2,"mobile layout must not overflow horizontally");
 assert.deepEqual(errors,[],"browser console and runtime errors");
 console.log("PASS doctor-facing browser QA: specialty shortcuts, ingredient synonym expansion, paginated ClinicalTrials.gov/CTIS results, ISRCTN parsing, reproductive relevance, no registry links, four-box clinician reader, full retrieved record, responsive mobile layout.");
}finally{
 await browser.close();
 await new Promise(resolve=>server.close(resolve));
}
