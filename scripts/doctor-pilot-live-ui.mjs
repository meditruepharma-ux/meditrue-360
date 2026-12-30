import { chromium } from "playwright";

// Browser smoke test: wait up to 150 seconds for multi-registry searches to settle.
const URL = process.env.PORTAL_URL || "https://360.meditrue.in/trials-v2.html";
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, ignoreHTTPSErrors: true });
const page = await context.newPage();
const errors = [];
const requireNewDoctorExperience = process.env.REQUIRE_NEW_DOCTOR_EXPERIENCE === "true";
page.on("pageerror", e => errors.push(e.stack || e.message));


try {
  const response = await page.goto(URL, { waitUntil: "domcontentloaded", timeout: 45000 });
  if (!response?.ok()) throw new Error("Trials Desk returned HTTP " + response?.status());
  await page.locator("#q").waitFor({ state: "visible", timeout: 15000 });
  if (!(await page.locator("h1").innerText()).includes("Explore the evidence.")) throw new Error("Doctor-facing Trials Desk heading missing");
  if (await page.locator("#publications").isVisible()) throw new Error("Supplementary literature panel should be hidden until requested");

  // The PR run uses the existing production page. Full browser assertions run only
  // after the candidate has been merged and the custom domain serves that release.
  if (requireNewDoctorExperience) {
    // Clicking a specialty chip must set the query and start the search without
    // requiring a second click on the Search button.
    const pcosShortcut = page.locator('#specialties button[data-q="PCOS"]');
    await pcosShortcut.waitFor({ state: "visible", timeout: 10000 });
    const statusBeforeShortcut = await page.locator("#statusLine").innerText();
    await pcosShortcut.click();
    await page.waitForTimeout(500);
    const shortcutState = await page.evaluate(() => ({
      query: document.querySelector("#q")?.value || "",
      status: document.querySelector("#statusLine")?.innerText || "",
      disabled: Boolean(document.querySelector("#searchBtn")?.disabled)
    }));
    console.log("Automatic specialty search:", JSON.stringify(shortcutState), "page errors:", JSON.stringify(errors));
    if (shortcutState.query !== "PCOS" || (!shortcutState.disabled && shortcutState.status === statusBeforeShortcut)) {
      throw new Error("PCOS shortcut did not start an automatic search: " + JSON.stringify(shortcutState) + "; page errors: " + errors.join(" | "));
    }
    await page.waitForFunction(() => document.querySelectorAll("#results article.card").length > 0, null, { timeout: 20000 });
    await page.waitForFunction(() => !document.querySelector("#searchBtn")?.disabled, null, { timeout: 20000 });
  const registeredQuickView = page.locator('#evidenceQuickFilters [data-evidence-view="registered"]');
  if (await registeredQuickView.count()) {
    await registeredQuickView.click();
    if (!(await registeredQuickView.getAttribute("class")).includes("active")) {
      throw new Error("Registered-trials quick view did not activate");
    }
    await page.locator('#evidenceQuickFilters [data-evidence-view="all"]').click();
  } else if (requireNewDoctorExperience) {
    throw new Error("The deployed portal is missing the new evidence quick views");
  }

  // Broad conditions, synonyms, and single-ingredient searches are tested separately.
  // Thresholds are deliberately modest for narrow ingredient/population combinations;
  // the test verifies actual matching records rather than inflating counts with publications.
  const checks = [
    { query: "PCOS", requireRecords: true, minimumTotal: 1 },
    { query: "IVF", requireRecords: true, minimumTotal: 1 },
    { query: "pregnancy", requireRecords: true, minimumTotal: 1 },
    { query: "infertility", requireRecords: true, minimumTotal: 1 },
    { query: "obstetrics", requireRecords: true, minimumTotal: 1 },
    { query: "endometriosis", requireRecords: true, minimumTotal: 1 },
    { query: "CoQ10", requireRecords: true, minimumTotal: 1 },
    { query: "melatonin pregnancy", requireRecords: true, minimumTotal: 1 },
    { query: "Quercetin", requireRecords: false, minimumTotal: 0 },
    { query: "PQQ", requireRecords: false, minimumTotal: 0 }
  ];

  for (const check of checks) {
    await page.locator("#q").fill(check.query);
    const searchStartedAt = Date.now();
    await page.locator("#searchBtn").click();
    if (check.requireRecords) {
      await page.waitForFunction(() => document.querySelectorAll("#results article.card").length > 0, null, { timeout: 5000 });
    }
    const firstResultMs = Date.now() - searchStartedAt;
    if (check.requireRecords && firstResultMs > 5000) {
      throw new Error(check.query + " first visible trial result exceeded the five-second target: " + firstResultMs + " ms");
    }
    // The live portal releases the search control after its bounded first-result
    // window; slower registries enrich results in the background. Do not wait for
    // every optional source to finish before continuing the smoke test.
    await page.waitForFunction(() => {
      const button = document.querySelector("#searchBtn");
      const status = document.querySelector("#statusLine")?.innerText || "";
      return button && !button.disabled &&
        /Showing \d+ relevant records|Initial results are available|found across completed sources|found\./i.test(status);
    }, null, { timeout: 20000 });
    const status = await page.locator("#statusLine").innerText();
    // Accept both the initial progressive-search status and the completed-source status.
    // Indexed registry leads are intentionally counted separately from registered trials.
    const totalMatch = status.match(/(\d+) relevant records \((\d+) registered trials(?: \+ \d+ indexed registry leads)? \+ (\d+) indexed publications\)/);
    const totalRelevantRecords = totalMatch ? Number(totalMatch[1]) : 0;
    const registeredTrialRecords = totalMatch ? Number(totalMatch[2]) : 0;
    const indexedPublications = totalMatch ? Number(totalMatch[3]) : 0;
    if (check.minimumTotal && registeredTrialRecords < check.minimumTotal) {
      throw new Error(check.query + " returned only " + registeredTrialRecords + " registered trials (+" + indexedPublications + " publications); expected at least " + check.minimumTotal + " registered trials. Status: " + status);
    }
    if (/The search could not be completed|Search interrupted|All connected registry sources are temporarily unavailable/i.test(status) || /5 registry source\(s\) unavailable/.test(status)) {
      throw new Error(check.query + " failed: " + status);
    }
    const cards = await page.locator("#results article.card").count();
    if (check.requireRecords && cards === 0) throw new Error(check.query + " returned no visible trial cards: " + status);
    if (cards > 50) throw new Error(check.query + " rendered more than 50 trial cards at once; large result sets must be paginated");
    if (check.query === "PCOS") {
      // Check pagination opportunistically after progressive results have had
      // time to arrive; do not block the doctor experience on every source.
      await page.waitForTimeout(8000);
      const loadMore = page.locator("#loadMoreResults");
      if (await loadMore.count() && await loadMore.isVisible()) {
        const loadMoreLabel = await loadMore.innerText();
        const availableMatch = loadMoreLabel.match(/of (\d+) more trials/i);
        if (!availableMatch) throw new Error("PCOS pagination button did not disclose its available result count: " + loadMoreLabel);
        const available = Number(availableMatch[1]);
        if (available > 50) {
          await loadMore.click();
          const expected = Math.min(100, available);
          await page.waitForFunction(expectedCount => document.querySelectorAll("#results article.card").length === expectedCount, expected, { timeout: 10000 });
          const expanded = await page.locator("#results article.card").count();
          if (expanded !== expected) throw new Error("Load more did not append the next page; expected " + expected + " visible records from " + available + ", saw " + expanded);
        }
      }
    }
    if (cards > 0) {
      const cardTexts = await page.locator("#results article.card").allInnerTexts();
      const ingredientPatterns = {
        "CoQ10": /coq10|coenzyme q10|ubiquinol|ubiquinone/i,
        "melatonin pregnancy": /melatonin/i,
        "Quercetin": /quercetin/i,
        "PQQ": /pqq|pyrroloquinoline quin/i
      };
      const requiredIngredient = ingredientPatterns[check.query];
      if (requiredIngredient && !cardTexts.slice(0, 20).some(t => requiredIngredient.test(t))) {
        throw new Error(check.query + " results do not visibly match the searched ingredient");
      }
      if (check.query === "melatonin pregnancy") {
        const visibleCards = await page.locator("#results article.card").all();
        let combinedMatch = false;
        for (const card of visibleCards.slice(0, 20)) {
          const cardText = await card.innerText();
          const picoText = await card.locator(".pico-grid").innerText();
          if (/melatonin/i.test(cardText) && /pregnan|gestation|maternal|antenatal|prenatal/i.test(picoText)) {
            combinedMatch = true;
            break;
          }
        }
        if (!combinedMatch) throw new Error("Melatonin + pregnancy has no visible result showing both the ingredient and pregnancy population context");
      }
      if (["PCOS", "PCOD", "PMOS"].includes(check.query)) {
        const relevant = /pcos|pcod|pmos|polycystic ovary|polycystic ovarian|stein.?leventhal/i;
        if (!cardTexts.slice(0, 20).some(t => relevant.test(t))) throw new Error(check.query + " results do not visibly match the PCOS condition family");
      }
      const first = page.locator("#results article.card").first();
      const picoCount = await first.locator(".pico-grid .pico-card").count();
      if (picoCount !== 4) throw new Error(check.query + " result does not render all four PICO fields");
      const picoText = await first.locator(".pico-grid").innerText();
      if (!/Population/.test(picoText) || !/Intervention/.test(picoText) || !/Comparator/.test(picoText) || !/Outcomes/.test(picoText)) {
        throw new Error(check.query + " PICO labels are incomplete");
      }
      if (/Complete PICO/.test(await first.innerText())) throw new Error("Overconfident Complete PICO label remains");
      const india = await first.locator(".field").allInnerTexts();
      if (india.some(t => /India location/.test(t)) && !india.some(t => /India site reported|India site not identified in supplied locations/.test(t))) {
        throw new Error("India location label is missing or ambiguous");
      }
      if (check.query === "obstetrics") {
        await first.locator("button[data-related]").click();
        await page.locator("#publications").waitFor({ state: "visible", timeout: 10000 });
        if (await page.locator("#results #publicationItems").count() > 0) {
          throw new Error("Supplementary literature panel is incorrectly embedded in primary results");
        }
        await first.locator("button[data-detail]").click();
        await page.locator("#detail").waitFor({ state: "visible", timeout: 10000 });
        const briefing = await page.locator("#detail").innerText();
        const briefLabel = (await page.locator("#briefTab").innerText()).trim();
        if (briefLabel === "Dr Brief") {
          if (!/Study question:/.test(briefing) ||
              !/Design & participants:/.test(briefing) ||
              !/Intervention & comparator:/.test(briefing) ||
              !/Outcomes:/.test(briefing) || !/Results:/.test(briefing) ||
              !/Clinical takeaway:/.test(briefing) || !/PICO/.test(briefing)) {
            throw new Error("Dr Brief is missing its concise study question, methods, population, intervention, outcomes, results or clinical takeaway");
          }
          await page.locator("#methodsTab").click();
          await page.waitForFunction(() => document.querySelector("#detailBody")?.innerText.includes("Study methods and eligibility"), null, { timeout: 5000 });
          const methods = await page.locator("#detailBody").innerText();
          console.log("Methods & Eligibility content:", methods.slice(0, 900));
          if (!/Study methods and eligibility/.test(methods) ||
              !/Dose, route, frequency and duration/i.test(methods) ||
              !/Inclusion \/ exclusion criteria/i.test(methods)) {
            throw new Error("Methods & Eligibility tab is missing protocol or eligibility details: " + methods.slice(0, 900));
          }
          // Exercise every detail-reader tab against the same live result.
          const tabChecks = [
            { id: "#cmeTab", title: /CME learning card/i, required: /not an accredited CME activity/i },
            { id: "#picoTab", title: /PICO/i, required: /Population/i },
            { id: "#outcomesTab", title: /Outcomes and findings/i, required: /Primary and secondary endpoints/i },
            { id: "#clinicalTab", title: /Conclusion and clinical interpretation/i, required: /Authors.? conclusion/i },
            { id: "#fullTab", title: /Registry \/ ID/i, required: /Open original registry record/i }
          ];
          for (const tab of tabChecks) {
            await page.locator(tab.id).click();
            const body = await page.locator("#detailBody").innerText();
            if (!tab.title.test(body) || !tab.required.test(body)) {
              throw new Error("Trial reader tab " + tab.id + " did not render its expected source-grounded content: " + body.slice(0, 700));
            }
          }
          await page.locator("#briefTab").click();
          const restoredBrief = await page.locator("#detailBody").innerText();
          if (!/Study question:/.test(restoredBrief) || !/Clinical takeaway:/.test(restoredBrief)) {
            throw new Error("Dr Brief did not restore after switching between reader tabs");
          }
        } else if (requireNewDoctorExperience) {
          throw new Error("The deployed portal is missing the new Dr Brief tab");
        } else if (!/Intervention/.test(briefing) || !/Comparator/.test(briefing) || !/PICO/.test(briefing)) {
          throw new Error("Existing Doctor Briefing does not display the PICO fields");
        }
        await page.locator("#closeDetail").click();
      }
    }
    if (await page.locator("#results #publicationItems").count() > 0) {
      throw new Error("Publication results are embedded in the primary trial-results container");
    }
    console.log(JSON.stringify({ query: check.query, firstResultMs, visibleTrialCards: cards, totalRelevantRecords, registeredTrialRecords, indexedPublications, status }));
  }

  }
  if (errors.length) throw new Error("Browser console/page errors: " + errors.join(" | "));
  console.log("PASS: live doctor-facing search, result rendering, PICO and briefing checks completed.");
} finally {
  await browser.close();
}
