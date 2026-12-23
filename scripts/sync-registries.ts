import { readFile, writeFile } from "node:fs/promises";
import { normalizeTrialRecord, deduplicateTrialRecords } from "./trial-record.ts";

// Only the current DRKS snapshot is imported here because its eligible records carry a documented redistribution licence.\n// WHO ICTRP, CTRI, ANZCTR, UMIN, ChiCTR and ReBEC are not bulk-imported without source-specific permission.\nconst inputPath = "data/drks-reproductive.json";
const outputPath = "data/trials-unified.json";

async function main() {
  const raw = JSON.parse(await readFile(inputPath, "utf8"));
  if (!Array.isArray(raw.records)) throw new Error("DRKS snapshot does not contain a records array.");
  const records = raw.records.map((item: Record<string, unknown>) => normalizeTrialRecord({
    registryName: "DRKS",
    sourceMode: "bulk-sync",
    externalId: item.registryId,
    title: item.title,
    briefSummary: item.summary,
    detailedText: item.summary,
    status: item.status,
    phase: item.phase,
    studyType: item.studyType,
    enrollment: item.enrollment,
    interventions: item.interventions,
    conditions: item.conditions,
    countries: item.countries || item.locations,
    sponsor: item.sponsor,
    startDate: item.startDate,
    lastUpdated: item.lastUpdate,
    hasResults: item.hasResults,
    primaryOutcomes: item.outcomes,
    exclusionText: item.exclusionText,
    sourceUrl: item.url
  }));
  const deduplicated = deduplicateTrialRecords(records);
  const output = {
    generatedAt: new Date().toISOString(),
    sourceModes: ["bulk-sync"],
    sourceCounts: { DRKS: deduplicated.length },
    sourceDates: { DRKS: raw.downloadedAt || null },
    records: deduplicated
  };
  await writeFile(outputPath, JSON.stringify(output), "utf8");
  console.log("Unified trial index written:", deduplicated.length, "DRKS records. No additional registry feeds were downloaded.");
}

main().catch(error => { console.error(error); process.exitCode = 1; });
