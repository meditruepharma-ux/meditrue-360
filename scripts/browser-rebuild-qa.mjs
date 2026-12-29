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
let coq10RequestCount=0,resolveSecondCoq10;
const secondCoq10Started=new Promise(resolve=>{resolveSecondCoq10=resolve;});
page.on("pageerror",e=>errors.push(e.message));
page.on("console",m=>{if(m.type()==="error")errors.push(m.text());});
page.on("requestfailed",r=>{const reason=r.failure()?.errorText||"";if(!reason.includes("ERR_ABORTED"))errors.push("request failed: "+r.url()+" "+reason);});
await page.route("**/*",async route=>{
 const req=route.request();
 if(!req.url().includes("meditrue360-trials-api.wani-vijay.workers.dev")){await route.continue();return;}
 const cors={"access-control-allow-origin":"http://127.0.0.1:4173","access-control-allow-methods":"POST, OPTIONS","access-control-allow-headers":"Content-Type","content-type":"application/json"};
 if(req.method()==="OPTIONS"){await route.fulfill({status:204,headers:cors,body:""});return;}
 const body=req.postDataJSON();
 if(body.action==="ctgov_search"&&/coq10/i.test(body.query)){coq10RequestCount++;if(coq10RequestCount===2){resolveSecondCoq10();await new Promise(resolve=>setTimeout(resolve,700));}}
 let data={};
 if(body.action==="ingredient_aliases")data={aliases:[body.query,"Coenzyme Q10","ubiquinol"]};
 else if(body.action==="ctgov_search"){
  const isPcos=/pcos/i.test(body.query);
  const id=isPcos?"NCT00000002":"NCT00000001";
  data={totalCount:1,studies:[{protocolSection:{
   identificationModule:{nctId:id,briefTitle:isPcos?"PCOS reproductive health study":"CoQ10 in female infertility study"},
   statusModule:{overallStatus:"COMPLETED",startDateStruct:{date:"2022-01"},studyFirstPostDateStruct:{date:"2024-01"}},
   designModule:{studyType:"INTERVENTIONAL",phases:["PHASE2"],enrollmentInfo:{count:80}},
   descriptionModule:{briefSummary:"A reproductive health clinical study."},
   conditionsModule:{conditions:[isPcos?"Polycystic Ovary Syndrome":"Female Infertility"]},
   armsInterventionsModule:{interventions:[{name:isPcos?"Lifestyle intervention":"Coenzyme Q10"}],armGroups:[{label:"Experimental",type:"EXPERIMENTAL",description:"Active intervention group",interventionNames:["Coenzyme Q10"]},{label:"Placebo Comparator",type:"PLACEBO_COMPARATOR",description:"Placebo group",interventionNames:["Placebo"]}]},
   outcomesModule:{primaryOutcomes:[{measure:"Clinical pregnancy rate",timeFrame:"12 months"}]},
   eligibilityModule:{sex:"FEMALE",minimumAge:"18 Years",maximumAge:"40 Years",healthyVolunteers:"No",eligibilityCriteria:"Women with infertility."}
  },resultsSection:{outcomeMeasuresModule:{outcomeMeasures:[{title:"Clinical pregnancy",description:"Number of pregnancies",timeFrame:"12 months",groups:[{title:"Experimental",values:[{value:"18"}]},{title:"Placebo Comparator",values:[{value:"9"}]}]}]}}}]};
 }
 else if(body.action==="ctis_search")data={page:1,data:{pagination:{totalElements:1,totalPages:1},data:[{ctNumber:"2024-000001-11-00",ctTitle:"EU CTIS CoQ10 female infertility study",ctStatus:4,conditions:"Female infertility",product:"Coenzyme Q10",trialPhase:"Phase II",totalNumberEnrolled:60,gender:"Female",ageGroup:"Adults"}]}};
 else if(body.action==="europepmc_trials")data={data:{hitCount:1,resultList:{result:[{title:"CoQ10 and reproductive outcomes",abstractText:"Study abstract on female infertility",pmid:"123456",pubYear:"2024",journalTitle:"Fertility Research"}]}}};
 else if(body.action==="pubmed_search")data={count:1,ids:["987654"],xml:'<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>987654</PMID><Article><ArticleTitle>CoQ10 in female infertility</ArticleTitle><Abstract><AbstractText>Study of coenzyme Q10 in reproductive medicine and female infertility.</AbstractText></Abstract><Journal><Title>Reproductive Research</Title><JournalIssue><PubDate><Year>2025</Year></PubDate></JournalIssue></Journal></Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1000/example</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>'};
 else if(body.action==="crossref_search")data={data:{message:{totalResults:1,items:[{title:["CoQ10 in female infertility"],DOI:"10.1000/crossref",published:{"date-parts":[[2025]]},"container-title":["Fertility and Sterility"],URL:"https://doi.org/10.1000/crossref"}]}}};
 try{await route.fulfill({status:200,headers:cors,body:JSON.stringify(data)});}catch{}
});
try{
 await page.goto("http://127.0.0.1:4173");
 await page.getByRole("button",{name:"CoQ10",exact:true}).click();
 await page.getByText("CoQ10 in female infertility study").waitFor({timeout:10000}).catch(async e=>{throw new Error(e.message+" | status="+await page.locator("#status").textContent()+" | errors="+errors.join(" || "));});
 await page.getByRole("button",{name:"Dr Briefing"}).first().click();
 const brief=await page.locator("#detail-0").textContent();
 assert.match(brief,/PICO completeness: 4\/4/);
 assert.match(brief,/Placebo Comparator/);
 assert.match(brief,/Clinical pregnancy/);
 assert.equal(await page.locator("#registryQuery").textContent(),"CoQ10","official registry link-out panel reflects the active search term");
 const officialLinks=await page.locator("#otherRegistries a").evaluateAll(els=>els.map(x=>x.href));
 for(const href of ["https://trialsearch.who.int/Default.aspx","https://anzctr.org.au/TrialSearch.aspx","https://ctri.nic.in/Clinicaltrials/advancesearchmain.php","https://center6.umin.ac.jp/cgi-open-bin/ctr_e/index.cgi?function=02","https://www.isrctn.com/","https://ensaiosclinicos.gov.br/","https://cris.nih.go.kr/"])assert.ok(officialLinks.includes(href),"official registry link exists: "+href);
 await page.getByRole("button",{name:"Read Full Trial"}).first().click();
 const full=await page.locator("#detail-0").textContent();
 assert.match(full,/Eligibility: Women with infertility/);
 assert.match(full,/Posted results: Clinical pregnancy/);
 await page.getByText("EU CTIS CoQ10 female infertility study").waitFor({timeout:5000});
 await page.locator("#papers").getByText("CoQ10 in female infertility").first().waitFor({timeout:5000});
 await page.locator("#papers").getByText("Crossref").first().waitFor({timeout:5000});
 assert.ok(await page.locator("#papers").getByText("Crossref").count()>0,"Crossref source label is shown");
 assert.ok(await page.locator("#papers").getByText("PubMed").count()>0,"PubMed source label is shown");
 await page.setViewportSize({width:360,height:800});
 const dimensions=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth}));
 assert.ok(dimensions.scroll<=dimensions.client+2,"mobile layout must not overflow horizontally");
 await page.getByRole("button",{name:"CoQ10",exact:true}).click();
 await Promise.race([secondCoq10Started,new Promise((_,reject)=>setTimeout(()=>reject(new Error("second CoQ10 request did not start")),5000))]);
 await page.getByRole("button",{name:"PCOS",exact:true}).click();
 await page.getByText("PCOS reproductive health study").waitFor({timeout:10000});
 assert.equal(await page.locator("#results").getByText("CoQ10 in female infertility study").count(),0,"stale CoQ10 results must not overwrite the newer PCOS search");
 await page.getByRole("button",{name:"Male infertility",exact:true}).click();
 await page.getByText("Project B4: Infertility and inflammatory urogenital diseases").waitFor({timeout:10000});
 assert.ok(await page.locator("#results").getByText("DRKS").count()>0,"DRKS snapshot records are displayed as registered trials");
 assert.deepEqual(errors,[],"browser console and runtime errors");
 console.log("PASS browser QA: keyword chips, progressive sources, PICO/arms/results, full record, CTIS, PubMed, Crossref, rapid-search stale-response guard, DRKS snapshot, mobile layout; no runtime errors.");
}finally{
 await browser.close();
 await new Promise(resolve=>server.close(resolve));
}
