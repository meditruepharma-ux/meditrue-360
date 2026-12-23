import fs from "node:fs";

const SOURCE = "https://drks.de/search/de/download/all-json";
const OUT = process.env.DRKS_OUTPUT || "data/drks-reproductive.json";
const TERMS = /pregnan|gestation|maternal|antenatal|prenatal|obstetric|perinatal|birth|delivery|ivf|in vitro fertil|icsi|assisted reproduct|infertil|subfertil|fertility|reproduct|pcos|polycystic ovary|ovulat|oocyte|ovarian reserve|endometri|adenomy|miscarriage|pregnancy loss|implantation|preconception|menstrual|uter|ovari|fallopian|tubal|placent|preeclamp|eclamp|gestational diabetes|preterm|intrauterine growth|sperm|semen|androlog|testicular|prostate/i;

const normKey = s => String(s).toLowerCase().replace(/[^a-z0-9]/g, "");
const asText = v => {
  if (v == null) return "";
  if (Array.isArray(v)) return v.map(asText).filter(Boolean).join("; ");
  if (typeof v === "object") {
    if (typeof v.text === "string") return v.text;
    if (typeof v.value === "string") return v.value;
    if (typeof v.name === "string") return v.name;
    return "";
  }
  return String(v).trim();
};
function findLeaves(obj, out = {}) {
  if (!obj || typeof obj !== "object") return out;
  if (Array.isArray(obj)) { for (const x of obj) findLeaves(x, out); return out; }
  for (const [k,v] of Object.entries(obj)) {
    const nk = normKey(k);
    if (v == null) continue;
    if (Array.isArray(v)) {
      const txt = asText(v);
      if (txt && !out[nk]) out[nk] = txt;
      for (const x of v) findLeaves(x, out);
    } else if (typeof v === "object") {
      const txt = asText(v);
      if (txt && !out[nk]) out[nk] = txt;
      findLeaves(v, out);
    } else if (!out[nk]) out[nk] = asText(v);
  }
  return out;
}
const pick = (f, ...keys) => keys.map(k => f[normKey(k)]).find(Boolean) || "";
function walk(value, out = []) {
  if (!value || typeof value !== "object") return out;
  if (Array.isArray(value)) { for (const x of value) walk(x, out); return out; }
  const f = findLeaves(value);
  const id = pick(f,"drksId","drksID","registrationNumber","trialId","studyId","id");
  const title = pick(f,"publicTitle","studyTitle","title","scientificTitle");
  if (/^DRKS\\d{8,}$/i.test(id) && title) out.push({raw:value,fields:f,id,title});
  else for (const v of Object.values(value)) if (v && typeof v === "object") walk(v,out);
  return out;
}
function cleanRecord(row, downloadedAt) {
  const f = row.fields;
  const conditions = pick(f,"condition","conditions","healthCondition","healthProblem","healthProblems","disease");
  const intervention = pick(f,"intervention","interventions","treatment","studyIntervention");
  const title = row.title;
  const searchable = [title,conditions,intervention].join(" ");
  if (!TERMS.test(searchable)) return null;
  const status = pick(f,"recruitmentStatus","recruitmentStatusLabel","status");
  const studyType = pick(f,"studyType","typeOfStudy","studyDesign","design");
  const registrationDate = pick(f,"registrationDate","dateOfRegistration","dateRegistered");
  const lastUpdate = pick(f,"lastUpdate","lastUpdated","dateLastUpdated","lastUpdateDate","dateOfLastUpdate");
  const startDate = pick(f,"studyStart","studyStartDate","startDate","plannedStartDate");
  const location = pick(f,"recruitmentCountries","recruitmentCountry","country","recruitmentSites","recruitmentSite");
  const url = pick(f,"url","publicUrl","studyUrl") || `https://drks.de/search/de/trial/${row.id}/details`;
  return {
    registry:"DRKS", registryId:row.id, title, status,
    conditions, interventions:intervention, studyType,
    locations:location, startDate, registrationDate, lastUpdate,
    url, source:"BfArM – German Clinical Trials Register (DRKS)",
    downloadedAt, factualMetadataOnly:true
  };
}
const response = await fetch(SOURCE, {headers:{accept:"application/json","user-agent":"Meditrue360-DRKS-Weekly-Index/1.0"}});
if (!response.ok) throw new Error(`DRKS export failed: HTTP ${response.status}`);
const raw = await response.text();
if (!raw || raw.length < 100 || raw.length > 250_000_000) throw new Error("DRKS export was empty or outside the expected size bounds.");
let parsed;
try { parsed = JSON.parse(raw); } catch { throw new Error("DRKS export was not valid JSON; no output was published."); }
const downloadedAt = new Date().toISOString();
const candidates = walk(parsed);
const unique = new Map();
for (const c of candidates) {
  const record = cleanRecord(c, downloadedAt);
  if (record) unique.set(record.registryId,record);
}
if (candidates.length < 1000) throw new Error(`Unexpectedly small DRKS export: only ${candidates.length} trial-like records detected. Refusing to publish.`);
const records = [...unique.values()].sort((a,b)=>a.registryId.localeCompare(b.registryId));
fs.mkdirSync("data",{recursive:true});
fs.writeFileSync(OUT, JSON.stringify({registry:"DRKS",source:SOURCE,downloadedAt,totalTrialLikeRecords:candidates.length,reproductiveRecords:records.length,attribution:"Source: BfArM – German Clinical Trials Register (DRKS). Download date: "+downloadedAt.slice(0,10)+". Factual metadata only; original record linked.",records},null,2)+"\\n");
console.log(`DRKS: detected ${candidates.length} records; published ${records.length} reproductive-health factual metadata records.`);
