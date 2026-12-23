export type TrialSourceMode = "live-api" | "live-indexed" | "bulk-sync";

export interface TrialRecord {
  id: string;
  registryName: string;
  sourceMode: TrialSourceMode;
  externalId: string;
  secondaryIds: string[];
  title: string;
  briefSummary: string;
  detailedText: string;
  status: string;
  phase: string;
  studyType: string;
  evidenceLevel: string;
  enrollment: string | number | null;
  interventions: string[];
  conditions: string[];
  countries: string[];
  sponsor: string;
  journal: string;
  startDate: string | null;
  lastUpdated: string | null;
  hasResults: boolean;
  primaryOutcomes: string[];
  exclusionText: string;
  matchedTerms: string[];
  matchedFields: string[];
  sourceUrl: string;
  relatedPaperUrl: string | null;
  pmid?: string;
  doi?: string;
  sourceLinks?: Array<{ registry: string; url: string }>;
}

const asText = (value: unknown): string => value == null ? "" : String(value).trim();
const asList = (value: unknown): string[] => {
  if (Array.isArray(value)) return value.map(asText).filter(Boolean);
  return asText(value).split(/[;\n|]/).map(v => v.trim()).filter(Boolean);
};

export function normalizeTrialRecord(input: Record<string, unknown>): TrialRecord {
  const registryName = asText(input.registryName || input.registry) || "Unknown source";
  const externalId = asText(input.externalId || input.registryId || input.id);
  const sourceMode = (["live-api", "live-indexed", "bulk-sync"].includes(asText(input.sourceMode))
    ? asText(input.sourceMode) : "live-indexed") as TrialSourceMode;
  const title = asText(input.title) || "Title not supplied by source";
  const status = asText(input.status) || "UNKNOWN";
  const studyType = asText(input.studyType);
  const hasResults = input.hasResults === true || input.results === true;
  const evidenceLevel = asText(input.evidenceLevel) ||
    (/preprint/i.test(registryName) ? "Preprints" :
      (/cochrane|systematic review|meta.analysis/i.test(registryName + " " + studyType) ? "Systematic Reviews & Meta-Analyses" :
        (/observational|cohort/i.test(studyType) ? "Observational / Cohort" :
          (hasResults && status === "COMPLETED" ? "Completed RCTs with Results" : "Registered Trial"))));
  return {
    id: asText(input.id) || (registryName + ":" + (externalId || title)),
    registryName,
    sourceMode,
    externalId,
    secondaryIds: asList(input.secondaryIds),
    title,
    briefSummary: asText(input.briefSummary || input.summary),
    detailedText: asText(input.detailedText || input.detailed),
    status,
    phase: asText(input.phase || input.phases),
    studyType,
    evidenceLevel,
    enrollment: (typeof input.enrollment === "number" || typeof input.enrollment === "string") ? input.enrollment : null,
    interventions: asList(input.interventions),
    conditions: asList(input.conditions),
    countries: asList(input.countries),
    sponsor: asText(input.sponsor),
    journal: asText(input.journal),
    startDate: asText(input.startDate) || null,
    lastUpdated: asText(input.lastUpdated || input.lastUpdate) || null,
    hasResults,
    primaryOutcomes: asList(input.primaryOutcomes || input.outcomes),
    exclusionText: asText(input.exclusionText),
    matchedTerms: asList(input.matchedTerms),
    matchedFields: asList(input.matchedFields),
    sourceUrl: asText(input.sourceUrl || input.url),
    relatedPaperUrl: asText(input.relatedPaperUrl) || null,
    pmid: asText(input.pmid),
    doi: asText(input.doi),
    sourceLinks: Array.isArray(input.sourceLinks) ? input.sourceLinks.filter((v): v is { registry: string; url: string } => Boolean(v && typeof v === "object" && asText((v as Record<string, unknown>).registry) && asText((v as Record<string, unknown>).url))).map(v => ({ registry: asText(v.registry), url: asText(v.url) })) : []
  };
}

export function deduplicateTrialRecords(records: TrialRecord[]): TrialRecord[] {
  const byId = new Map<string, TrialRecord>();
  const aliases = new Map<string, string>();
  const titleKey = (r: TrialRecord) => r.title.toLowerCase().normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  for (const record of records) {
    const keys = [record.id, record.registryName + ":" + record.externalId, record.externalId, ...record.secondaryIds]
      .filter(Boolean).map(v => v.toLowerCase());
    let existingKey = keys.map(k => aliases.get(k)).find(Boolean);
    if (!existingKey) {
      const title = titleKey(record);
      if (record.externalId && title) {
        const candidate = [...byId.entries()].find(([, v]) => titleKey(v) === title &&
          (!record.sponsor || !v.sponsor || record.sponsor.toLowerCase() === v.sponsor.toLowerCase()));
        existingKey = candidate?.[0];
      }
    }
    if (!existingKey) {
      existingKey = record.id;
      byId.set(existingKey, record);
    } else {
      const previous = byId.get(existingKey)!;
      byId.set(existingKey, {
        ...previous,
        ...Object.fromEntries(Object.entries(record).filter(([, value]) => value !== "" && value !== null && value !== undefined)),
        secondaryIds: [...new Set([...previous.secondaryIds, record.externalId, ...record.secondaryIds].filter(Boolean))],
        pmid: record.pmid || previous.pmid || "",\n        doi: record.doi || previous.doi || "",\n        sourceLinks: [...new Map([...(previous.sourceLinks || []), ...(record.sourceLinks || [])].filter(v => v.url).map(v => [v.registry + "|" + v.url, v])).values()],
        interventions: [...new Set([...previous.interventions, ...record.interventions])],
        conditions: [...new Set([...previous.conditions, ...record.conditions])],
        countries: [...new Set([...previous.countries, ...record.countries])],
        primaryOutcomes: [...new Set([...previous.primaryOutcomes, ...record.primaryOutcomes])]
      } as TrialRecord);
    }
    for (const key of keys) aliases.set(key, existingKey);
  }
  return [...byId.values()];
}
