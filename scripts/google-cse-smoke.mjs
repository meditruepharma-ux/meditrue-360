import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium } from "playwright";

const html=fs.readFileSync("rebuild/index.html","utf8");
for(const required of ["a418a908ec0ea4cb2","function runGoogleDiscovery","runGoogleDiscovery(q);",'id="googleDiscoveryResults"']){
 if(!html.includes(required))throw new Error("Google CSE integration missing: "+required);
}
const browser=await chromium.launch({headless:true});
const context=await browser.newContext({viewport:{width:1440,height:1000},ignoreHTTPSErrors:true});
const page=await context.newPage();
const errors=[];
page.on("pageerror",e=>errors.push(e.message));
try{
 await page.route("**/*",async route=>{
  const url=route.request().url();
  if(url==="https://360.meditrue.in/rebuild/index.html"){
   await route.fulfill({status:200,contentType:"text/html; charset=utf-8",body:html});return;
  }
  if(url.includes("meditrue360-trials-api.wani-vijay.workers.dev")){
   const req=route.request();
   const cors={"access-control-allow-origin":"https://360.meditrue.in","access-control-allow-methods":"POST, OPTIONS","access-control-allow-headers":"Content-Type","content-type":"application/json"};
   if(req.method()==="OPTIONS"){await route.fulfill({status:204,headers:cors,body:""});return;}
   const body=req.postDataJSON();let data={};
   if(body.action==="ingredient_aliases")data={aliases:["PCOS"]};
   else if(body.action==="ctgov_search")data={totalCount:0,studies:[]};
   else if(body.action==="ctis_search")data={page:1,data:{pagination:{totalRecords:0,totalPages:1},data:[]}};
   else if(body.action==="europepmc_trials")data={data:{hitCount:0,resultList:{result:[]}}};
   else if(body.action==="pubmed_search")data={count:0,ids:[],xml:"<PubmedArticleSet/>"};
   else if(body.action==="crossref_search")data={data:{message:{totalResults:0,items:[]}}};
   try{await route.fulfill({status:200,headers:cors,body:JSON.stringify(data)});}catch{}
   return;
  }
  await route.continue();
 });
 await page.goto("https://360.meditrue.in/rebuild/index.html",{waitUntil:"domcontentloaded",timeout:45000});
 await page.locator("#q").fill("PCOS clinical trial");
 await page.locator("#go").click();
 await page.locator("#googleDiscoveryPanel").waitFor({state:"visible",timeout:10000});
 await page.waitForFunction(()=>document.querySelectorAll("#googleDiscoveryResults .gsc-webResult, #googleDiscoveryResults .gsc-result").length>0,null,{timeout:45000});
 const resultCount=await page.locator("#googleDiscoveryResults .gsc-webResult, #googleDiscoveryResults .gsc-result").count();
 const panelText=await page.locator("#googleDiscoveryPanel").innerText();
 assert.match(panelText,/Google web discoveries/);
 assert.equal(await page.locator("#q").count(),1,"one main search box only");
 assert.equal(await page.locator(".gcse-searchbox-only").count(),0,"no separate Google search box");
 assert.deepEqual(errors,[],"no browser runtime errors");
 console.log(JSON.stringify({status:"PASS",query:"PCOS clinical trial",googleResultElements:resultCount,singleMainSearchBox:true,noSeparateGoogleSearchBox:true}));
}finally{await browser.close();}
