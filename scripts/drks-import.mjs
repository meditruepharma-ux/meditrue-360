import fs from "node:fs";

const SOURCE = "https://drks.de/search/en/download/all-json";
const OUT = process.env.DRKS_OUTPUT || "data/drks-reproductive.json";
const MAX_BYTES = 250_000_000;
const REPRODUCTIVE = /pregnan|gestation|maternal|antenatal|prenatal|obstetric|perinatal|birth|delivery|ivf|in vitro fertil|icsi|assisted reproduct|infertil|subfertil|fertility|reproduct|pcos|polycystic ovary|ovulat|oocyte|ovarian reserve|endometri|adenomy|miscarriage|pregnancy loss|implantation|preconception|menstrual|uter|ovari|fallopian|tubal|placent|preeclamp|eclamp|gestational diabetes|preterm|intrauterine growth|sperm|semen|androlog|testicular|prostate/i;

const text = value => typeof value === "string" ? value.trim() : "";
const listText = values => (Array.isArray(values) ? values : []).map(text).filter(Boolean);
const english = values => (Array.isArray(values) ? values : []).filter(x => !x?.idLocale?.locale || x.idLocale.locale === "en");
const trials = [];
function collect(value) {
  if (Array.isArray(value)) { for (const item of value) collect(item); return; }
  if (!value || typeof value !== "object") return;
  if (typeof value.drksId === "string" && /^DRKS\d{8,}$/i.test(value.drksId)) {
    trials.push(value);
    return;
  }
  for (const child of Object.values(value)) {
    if (child && typeof child === "object") collect(child);
  }
}
function recordFrom(t, downloadedAt) {
  const descriptions = english(t.trialDescriptions);
  const title = text(descriptions.find(x => text(x.title))?.title);
  const conditions = (Array.isArray(t.studiedHealthConditions) ? t.studiedHealthConditions : [])
    .flatMap(x => english(x.studiedHealthConditionDescriptions).map(d => text(d.comment)))
    .filter(Boolean);
  // The registry schema stores intervention/observational arms as group comments.
  // Only these concise arm fields are retained; contacts and personal data are never read.
  const interventions = (Array.isArray(t.observationalGroups) ? t.observationalGroups : [])
    .flatMap(x => english([x]).map(g => text(g.comment)))
    .filter(Boolean);
  const searchable = [title, ...conditions, ...interventions].join(" ");
  if (!title || !REPRODUCTIVE.test(searchable)) return null;

  const recruitment = t.recruitment || {};
  const design = t.studyCharacteristic || {};
  const locations = [
    ...listText((Array.isArray(recruitment.countries) ? recruitment.countries : []).map(x => x?.idCountry?.code)),
    ...listText((Array.isArray(recruitment.institutes) ? recruitment.institutes : []).map(x => x?.city))
  ];
  const id = t.drksId;
  return {
    registry: "DRKS",
    registryId: id,
    title,
    status: text(recruitment.status),
    conditions: conditions.join("; "),
    interventions: interventions.join("; "),
    studyType: [text(design.type), text(design.phase)].filter(Boolean).join(" / "),
    purpose: text(design.purpose),
    locations: [...new Set(locations)].join("; "),
    startDate: text(recruitment.actualStartDate) || text(recruitment.scheduledStartDate),
    registrationDate: text(t.registrationDrks),
    lastUpdate: text(t.lastUpdate),
    url: text(t.url) || `https://drks.de/search/en/trial/${id}`,
    source: "BfArM – German Clinical Trials Register (DRKS)",
    downloadedAt,
    factualMetadataOnly: true
  };
}

const response = await fetch(SOURCE, {
  headers: { accept: "application/json", "user-agent": "Meditrue360-DRKS-Weekly-Index/1.0" },
  signal: AbortSignal.timeout(90000)
});
if (!response.ok) throw new Error(`DRKS export failed: HTTP ${response.status}`);
const raw = (await response.text()).replace(/^\\uFEFF/, "");
if (!raw || raw.length < 100 || raw.length > MAX_BYTES) {
  throw new Error("DRKS export was empty or outside the expected size bounds.");
}
let parsed;
try { parsed = JSON.parse(raw); }
catch {
  const preview = raw.slice(0, 180).replace(/[\\r\\n\\t]+/g, " ").replace(/[^\\x20-\\x7E]/g, "?");
  throw new Error(`DRKS export was not valid JSON (content-type: ${response.headers.get("content-type") || "unknown"}; preview: ${preview}); no output was published.`);
}

const downloadedAt = new Date().toISOString();
collect(parsed);
const unique = new Map();
for (const trial of trials) {
  const row = recordFrom(trial, downloadedAt);
  if (row) unique.set(row.registryId, row);
}
if (trials.length < 1000) {
  throw new Error(`Unexpectedly small DRKS export: only ${trials.length} trial records detected. Refusing to publish.`);
}
const records = [...unique.values()].sort((a,b) => a.registryId.localeCompare(b.registryId));
if (!records.length) {
  throw new Error("No reproductive-health records recognised; refusing to overwrite the existing snapshot.");
}
fs.mkdirSync("data", { recursive: true });
fs.writeFileSync(OUT, JSON.stringify({
  registry: "DRKS",
  source: SOURCE,
  downloadedAt,
  totalTrialLikeRecords: trials.length,
  reproductiveRecords: records.length,
  attribution: `Source: BfArM – German Clinical Trials Register (DRKS). Data downloaded: ${downloadedAt.slice(0,10)}. Factual metadata only; original record linked.`,
  licenceNote: "Factual metadata only. No contact details, investigator names, personal data, summaries, uploaded documents or results narrative are republished.",
  records
}, null, 2) + "\n");
console.log(`DRKS: detected ${trials.length} trial records; published ${records.length} reproductive-health factual metadata records.`);
