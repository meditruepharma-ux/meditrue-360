const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = process.env.BASE_URL || 'https://meditrue360-dev-preview.pages.dev';
const pages = [
  ['/', /Meditrue 360/i],
  ['/trials-v2.html', /Trials Desk V2/i],
  ['/trials.html', /Clinical Evidence Desk/i],
  ['/clinic.html', /OB\/GYN|Workstation/i],
  ['/connections.html', /Research Connection Map/i],
  ['/disease.html', /Disease Research Intelligence/i],
  ['/molecule.html', /Molecular Research Intelligence/i],
  ['/pico.html', /PICO Research Builder/i]
];
(async () => {
  const browser = await chromium.launch({headless:true});
  const failures = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1365, height: 900 } });
    page.setDefaultTimeout(12000);
    page.on('pageerror', e => failures.push('pageerror @ '+page.url()+': '+(e.stack||e.message)));
    page.on('response', r => { if (r.url().includes('meditrue360-trials-dev.wani-vijay.workers.dev')) console.log('WORKER RESPONSE '+r.request().method()+' '+r.status()+' '+r.url()+' ACAO='+String(r.headers()['access-control-allow-origin']||'')); });
    page.on('requestfailed', r => { const reason=r.failure()?.errorText||''; if (r.url().includes('meditrue360-trials-dev.wani-vijay.workers.dev') && reason!=='net::ERR_ABORTED') failures.push('worker request failed: '+r.method()+' '+r.url()+' '+reason+' headers='+JSON.stringify(r.headers())); });
    let ctgErrorLogs = 0;
    page.on('response', async r => {
      if (!r.url().includes('clinicaltrials.gov/api/v2/studies')) return;
      if (r.status() >= 400 && ctgErrorLogs < 6) {
        ctgErrorLogs++;
        let body = ''; try { body = await r.text(); } catch (_) {}
        console.log('CTG API ERROR '+r.status()+' '+r.url().slice(0,700)+' BODY '+body.slice(0,900));
        failures.push('ClinicalTrials.gov API request failed ('+r.status()+'): '+r.url().slice(0,260));
      } else if (r.status() === 200) {
        console.log('CTG API RESPONSE 200 '+r.url().slice(0,300));
      }
    });
    for (const [path, title] of pages) {
      const response = await page.goto(base+path, {waitUntil:'domcontentloaded'});
      assert(response && response.status()===200, path+' HTTP status '+(response&&response.status()));
      await page.locator('body').waitFor();
      assert(title.test(await page.title()), path+' unexpected title: '+await page.title());
      assert((await page.locator('body').innerText()).trim().length>80, path+' empty body');
      console.log('PASS page '+path);
    }
    await page.goto(base+'/trials-v2.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#q').count(), 'Trials Desk search input missing');
    assert(await page.locator('#searchBtn').count(), 'Trials Desk search button missing');
    await page.locator('#q').fill('PCOS');
    await page.locator('#searchBtn').click();
    await page.waitForTimeout(1500);
    console.log('PASS Trials Desk search interaction fired');
    for (const query of ['myo-inositol','coenzyme Q10 + melatonin','L-methylfolate preeclampsia','dienogest endometriosis']) {
      await page.locator('#q').fill(query);
      await page.locator('#searchBtn').click();
      await page.waitForFunction(() => { const b=document.querySelector('#searchBtn'); return b && !b.disabled; }, undefined, {timeout:60000});
      const result = await page.evaluate(() => ({
        count:document.querySelectorAll('#results .card').length,
        cards:Array.from(document.querySelectorAll('#results .card')).map(x=>x.innerText),
        status:document.querySelector('#statusLine')?.innerText||''
      }));
      if (result.cards.some(text => !/Matched:/.test(text))) failures.push('Exact ingredient result lacks matched-term/field disclosure for '+query);
      if (query.includes('+') && result.cards.some(text => !/myo.?inositol/i.test(text) || !/melatonin/i.test(text))) failures.push('Combination search returned a record without both requested compounds: '+query);
      console.log('PASS V2 live exact search '+query+' — '+result.count+' exact records; '+result.status.slice(0,180));
    }
    await page.goto(base+'/disease.html', {waitUntil:'domcontentloaded'});
    await page.locator('#query').fill('PCOS');
    await page.locator('#searchBtn').click();
    await page.waitForTimeout(500);
    console.log('PASS disease search interaction fired');
    await page.goto(base+'/molecule.html', {waitUntil:'domcontentloaded'});
    await page.locator('#query').fill('CoQ10');
    await page.locator('#searchBtn').click();
    await page.waitForTimeout(500);
    console.log('PASS molecule search interaction fired');
    await page.goto(base+'/clinic.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#hcg1').count(), 'Clinic hCG calculator input missing');
    assert(await page.locator('#semVol').count(), 'Clinic semen calculator input missing');
    await page.goto(base+'/pico.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#topic').count(), 'PICO topic input missing');

    // Verify the deployed, licensed DRKS reproductive snapshot is actually served
    // to clinicians, not merely present in the GitHub repository.
    await page.goto(base+'/trials.html', {waitUntil:'domcontentloaded'});
    const drks = await page.evaluate(async () => {
      async function read(url) {
        const response = await fetch(url);
        const contentType = response.headers.get('content-type') || '';
        const body = await response.text();
        try {
          const data = JSON.parse(body);
          return {status:response.status,contentType,count:data.records?.length||0,
            declared:data.reproductiveRecords,downloadedAt:data.downloadedAt,
            attribution:data.attribution,licenceNote:data.licenceNote,firstUrl:data.records?.[0]?.url||'',containsKnownNeonatalOnly:(data.records||[]).some(x=>/Health Services Research in care of very-low-birth-weight-infants|Advanced Wireless Sensors for Neonatal Care/i.test(x.title||''))};
        } catch (_) { return {status:response.status,contentType,preview:body.slice(0,180)}; }
      }
      const stable = await read('./data/drks-reproductive.json');
      const deployment = await read('https://514c1370.meditrue360-dev-preview.pages.dev/data/drks-reproductive.json');
      const metaResponse = await fetch('./data/drks-reproductive.json.gz.meta.json');
      const meta = metaResponse.ok ? await metaResponse.json() : {};
      return {stable,deployment,metaStatus:metaResponse.status,metaCount:meta.reproductiveRecords,metaSha:meta.gzipSha256};
    });
    assert.equal(drks.stable.status, 200, 'Stable DRKS asset response: '+JSON.stringify(drks.stable)+'; versioned deployment: '+JSON.stringify(drks.deployment));
    assert.ok(drks.stable.count > 0 && drks.stable.count === drks.stable.declared && drks.metaStatus === 200 && drks.stable.count === drks.metaCount && !!drks.metaSha,
      'Stable DRKS JSON and compressed-asset metadata do not match; stable='+JSON.stringify(drks.stable)+'; deployment='+JSON.stringify(drks.deployment));
    assert.ok(String(drks.stable.licenceNote||'').includes('CC BY 4.0') && String(drks.stable.attribution||'').includes('DRKS'), 'DRKS attribution/licence disclosure missing');
    assert.ok(!drks.stable.containsKnownNeonatalOnly, 'DRKS snapshot still includes known neonatal-only records outside fetal/obstetric scope');
    assert.ok(String(drks.stable.firstUrl||'').startsWith('https://drks.de/'), 'DRKS original-record link missing');
    console.log('PASS deployed DRKS reproductive snapshot '+drks.stable.count+' records');

    // Ensure the restored physician-facing briefing and registry-detail views remain present.
    await page.goto(base+'/trials-v2.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#briefTab').count(), 'Doctor Briefing tab missing');
    assert(await page.locator('#fullTab').count(), 'Full Registry Details tab missing');
    console.log('PASS Doctor Briefing and Full Registry Details tabs');

    // Check the configured ReproLens AI Worker from the allowed development-site origin.
    await page.goto(base+'/trials.html', {waitUntil:'domcontentloaded'});
    const ai = await page.evaluate(async () => {
      try {
        const response = await fetch('https://meditrue360-trials-dev.wani-vijay.workers.dev', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({action:'reprolens_ai',question:'In one short sentence, explain what a randomized controlled trial is.',evidence:[],history:[]})
        });
        const data = await response.json().catch(()=>({}));
        return {status:response.status,ok:response.ok,hasAnswer:typeof data.answer==='string'&&data.answer.trim().length>20,
          error:data.error||'',upstreamStatus:data.upstreamStatus||0,contentType:data.contentType||'',preview:data.preview||''};
      } catch (error) { return {status:0,ok:false,hasAnswer:false,error:String(error)}; }
    });
    assert.ok(ai.ok && ai.hasAnswer, 'ReproLens AI Worker failed: '+JSON.stringify(ai));
    console.log('PASS ReproLens AI Worker response');

    // Read-only live-search diagnostics for the specialties and ingredient cases
    // most important to Meditrue. These are logged for audit; upstream outages
    // are reported rather than converted into fabricated results.
    await page.goto(base+'/trials.html', {waitUntil:'domcontentloaded'});
    for (const query of ['PQQ','melatonin pregnancy','CoQ10 IVF','PCOS','PMOS','PCOS infertility','PMOS infertility','fetal growth restriction','male infertility','anastrozole','tamoxifen','letrozole']) {
      await page.locator('#qInput').fill(query);
      // The universal search runs on the debounced input; do not click again
      // and launch a duplicate request while the first source batch is active.
      await page.waitForTimeout(9000);
      const snapshot = await page.evaluate(() => ({
        status:document.getElementById('statusText')?.innerText||'',
        count:document.querySelectorAll('#resultsList .trial-card').length,
        titles:Array.from(document.querySelectorAll('#resultsList .trial-card .trial-title')).map(el=>el.innerText.trim()).slice(0,12),
        nctIds:Array.from(document.querySelectorAll('#resultsList .trial-card')).flatMap(el=>(el.innerText.match(/NCT\d{8}/g)||[])),
        melatoninReviewCard:Array.from(document.querySelectorAll('#resultsList .trial-card')).find(el=>/Melatonin in Pregnancy-Related Disorders/i.test(el.innerText))?.innerText.slice(0,500)||null,
        preview:(document.getElementById('resultsList')?.innerText||'').slice(0,1100)
      }));
      if (query==='PQQ' && !snapshot.nctIds.includes('NCT06245083')) failures.push('PQQ search did not surface the withdrawn ClinicalTrials.gov pregnancy study');
      if (query==='PCOS' && snapshot.count===0) failures.push('PCOS search returned no reproductive evidence');
      if (query==='PMOS' && snapshot.count===0) failures.push('PMOS typo/synonym search returned no reproductive evidence');
      if (query==='PMOS' && snapshot.titles.some(t=>/NON-PMOS/i.test(t))) failures.push('PMOS search included a negative-control NON-PMOS study');
      if (query==='anastrozole' && !snapshot.nctIds.includes('NCT00213148')) failures.push('Anastrozole search missed known infertility/ovulation study NCT00213148');
      if (query==='tamoxifen' && !snapshot.nctIds.some(id=>['NCT03011684','NCT02355600'].includes(id))) failures.push('Tamoxifen search missed known fertility-preservation studies');
      if (query==='letrozole' && snapshot.count===0) failures.push('Letrozole search returned no reproductive evidence');
      if (query==='PQQ' && snapshot.preview.startsWith('IVF & assisted reproduction')) failures.push('ovarian PQQ preclinical evidence was misclassified as IVF');
      if (query==='PCOS infertility' && snapshot.count<2) failures.push('PCOS infertility search returned fewer than two relevant records after synonym expansion');
      if (query==='PMOS infertility' && snapshot.count<2) failures.push('PMOS typo search did not map to PCOS infertility evidence');
      if (query==='male infertility' && snapshot.titles.some(t=>/Gonadotropin Dose in Young IVF Population/i.test(t))) failures.push('male infertility search included a female-only IVF study');
      if (query==='melatonin pregnancy' && snapshot.titles.some(t=>/Transgenerational effects of sleep deprivation/i.test(t))) failures.push('melatonin pregnancy search included a sleep-deprivation paper with only an incidental hormone mention');
      if (query==='melatonin pregnancy' && snapshot.melatoninReviewCard && !snapshot.melatoninReviewCard.includes('Evidence Synthesis • Review')) failures.push('melatonin review was labelled as an unclassified clinical study');
      if (query==='CoQ10 IVF' && snapshot.titles.some(t=>/MySyndrome - Rare Disease Patient Registry/i.test(t))) failures.push('CoQ10 IVF search included an unrelated rare-disease registry with incidental CoQ10 mention');
      if (query==='melatonin pregnancy' && snapshot.titles.some(t=>/Effects of Melatonin in Women with PCOS Undergoing ART/i.test(t))) failures.push('melatonin pregnancy search included an ART-only review with pregnancy outcomes but no pregnancy population');
      if (query==='fetal growth restriction' && snapshot.titles.some(t=>/Effects of Melatonin in Women with PCOS Undergoing ART/i.test(t))) failures.push('fetal growth restriction search included an unrelated PCOS/ART review');
      if (query==='fetal growth restriction' && snapshot.preview.startsWith('IVF & assisted reproduction')) failures.push('fetal/preeclampsia evidence was misclassified as IVF');
      console.log('LIVE SEARCH AUDIT '+JSON.stringify({query,...snapshot}));
    }

    // Exercise the integrated PICO builder with multiple A/B and outcome alternatives.
    await page.locator('#modePicoBtn').click();
    await page.locator('#picoCond').fill('women with PCOS');
    await page.locator('#picoA').fill('letrozole, clomiphene citrate');
    await page.locator('#picoB').fill('placebo; usual care');
    await page.locator('#picoO').fill('ovulation, live birth');
    await page.locator('#picoBox .pico-run').click();
    await page.waitForTimeout(9000);
    const picoSnapshot = await page.evaluate(() => ({
      status:document.getElementById('statusText')?.innerText||'',
      count:document.querySelectorAll('#resultsList .trial-card').length,
      titles:Array.from(document.querySelectorAll('#resultsList .trial-card .trial-title')).map(el=>el.innerText.trim()).slice(0,12)
    }));
    if (!picoSnapshot.status.includes('PICO • women with PCOS')) failures.push('PICO search did not submit its structured population/intervention/comparator/outcome question');
    if (picoSnapshot.count===0) failures.push('multi-option PICO search returned no connected evidence');
    console.log('PICO MULTI-OPTION AUDIT '+JSON.stringify(picoSnapshot));

    if (failures.length) throw new Error(failures.join('\n'));
    console.log('E2E RESULT: PASS');
  } finally { await browser.close(); }
})().catch(e => { console.error('E2E RESULT: FAIL',e); process.exit(1); });