#!/usr/bin/env python3
"""Build a dated reproductive-health literature digest and monitor official guideline index pages.

The script stores bibliographic metadata and short abstract excerpts only. It does not
re-host full text, infer clinical recommendations, or label an index-page change as a
guideline change. Any monitored-page change is a manual-review signal.
"""
import hashlib
import html
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DIGEST_PATH = ROOT / "daily-research.json"
WATCH_PATH = ROOT / "guideline-watch.json"
API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
USER_AGENT = "Meditrue360ResearchBrief/1.0 (public research discovery; contact: meditruepharma@gmail.com)"
TOPICS = {
    "Pregnancy & maternal health": 'pregnancy OR pregnant OR maternal OR obstetric OR antenatal OR prenatal',
    "Gestational diabetes": '"gestational diabetes" OR GDM',
    "Hypertension & preeclampsia": 'preeclampsia OR eclampsia OR "gestational hypertension" OR HELLP',
    "Preterm birth & fetal growth": 'preterm OR "fetal growth restriction" OR IUGR OR placenta',
    "Maternal nutrition": '"maternal nutrition" OR "pregnancy nutrition" OR "iron deficiency" OR folate OR micronutrient',
    "Pregnancy loss": '"pregnancy loss" OR miscarriage OR stillbirth OR "recurrent pregnancy loss"',
    "PCOS & ovulation": 'PCOS OR PCOD OR PMOS OR "polycystic ovary syndrome" OR ovulation induction',
    "Infertility & ovarian reserve": 'infertility OR subfertility OR "diminished ovarian reserve" OR AMH OR ovarian reserve',
    "IVF & assisted reproduction": 'IVF OR ICSI OR IUI OR "assisted reproductive technology" OR embryo transfer OR oocyte',
    "Gynaecology & menstrual health": 'endometriosis OR adenomyosis OR fibroid OR "abnormal uterine bleeding" OR dysmenorrhea OR menstrual',
    "Male factor infertility": '"male infertility" OR sperm OR semen OR azoospermia OR oligospermia OR varicocele',
    "Fetal medicine & prenatal diagnosis": '"fetal anomaly" OR "prenatal diagnosis" OR "fetal echocardiography" OR "fetal medicine" OR IUGR'
}

# Topic-keyword hits alone are not enough: require a real reproductive-health
# context in the article title, abstract or indexed keywords. This blocks general
# plant/animal nutrition and other incidental "iron/folate" hits.
REPRODUCTIVE_CONTEXT = re.compile(
    r'\b(pregnan\w*|gestation\w*|maternal|obstetric\w*|antenatal|prenatal|perinatal|fetal|foetal|placent\w*|preterm(?:\s+(?:birth|labor|labour|delivery|infants?))?|preeclampsia|eclampsia|gestational|fertilit\w*|infertilit\w*|subfertil\w*|reproductive\s+(?:medicine|health|outcomes|endocrinology)|gynecol\w*|gynaecol\w*|pcos|pcod|pmos|polycystic|ovarian|ovul\w*|endometriosis|adenomyosis|fibroid\w*|uterine|uterus|endometrial|abnormal\s+uterine\s+bleeding|dysmenorr\w*|embryo\w*|oocyte\w*|ivf|icsi|iui|menstrual|menopaus\w*|sperm\w*|semen|spermat\w*|azoospermia|oligospermia|varicocele|androlog\w*|lactat\w*|breastfeed\w*|neonat\w*|newborn|miscarriage|stillbirth)\b',
    re.I
)

PREGNANCY_FETAL_CONTEXT = re.compile(
    r'\b(pregnan\w*|gestation\w*|obstetric\w*|antenatal|prenatal|perinatal|fetal|foetal|preeclampsia|eclampsia|gestational|neonat\w*|newborn|breastfeed\w*|lactat\w*)\b',
    re.I
)
PLANT_RESEARCH_CONTEXT = re.compile(
    r'\b(plant|crop|maize|corn|arabidopsis|striga|weed|seed|grain|haploid|agricultur\w*|botanical|photosynth\w*|seedling|haustoria|haustorium)\b',
    re.I
)

PRETERM_OBSTETRIC_CONTEXT = re.compile(
    r'\b(pregnan\w*|gestation\w*|obstetric\w*|antenatal|prenatal|perinatal|fetal|foetal|preeclampsia|eclampsia|gestational|preterm\s+(?:birth|labor|labour|delivery)|breastfeed\w*|lactat\w*)\b',
    re.I
)
MAMMAL_REPRODUCTIVE_CONTEXT = re.compile(
    r'\b(pregnan\w*|gestation\w*|infertilit\w*|pcos|pcod|pmos|polycystic|women|woman|men|patients?|sperm|semen|spermat\w*|testicular|androlog\w*|endometriosis|adenomyosis|uterine|uterus|endometrial|menstrual|dysmenorr\w*|oocyte|mice|mouse|rats?|sows?|pigs?|porcine|bovine|sheep|goats?|rabbits?|hamsters?|primates?)\b',
    re.I
)
PARASITE_RESEARCH_CONTEXT = re.compile(
    r'\b(ascaris|helminth|parasite|parasitic\s+worm|schistosoma|tapeworm|hookworm)\b',
    re.I
)

def is_reproductive_research(title, abstract, keywords=""):
    text = " ".join(str(value or "") for value in (title, abstract, keywords))
    if not REPRODUCTIVE_CONTEXT.search(text):
        return False
    # Botanical use of "maternal", "ovulation" or "reproductive" is not a
    # human/animal reproductive-health publication.
    if PLANT_RESEARCH_CONTEXT.search(text) and not MAMMAL_REPRODUCTIVE_CONTEXT.search(text):
        return False
    # Placenta-derived wound products and generic preterm infant drug studies
    # are not maternal-fetal evidence unless pregnancy/obstetric context is present.
    if re.search(r'\bplacent\w*\b', text, re.I) and not PREGNANCY_FETAL_CONTEXT.search(text):
        return False
    if re.search(r'\bpreterm\b', text, re.I) and not PRETERM_OBSTETRIC_CONTEXT.search(text):
        return False
    if re.search(r'\bmaternal\b', text, re.I) and not PREGNANCY_FETAL_CONTEXT.search(text) and not MAMMAL_REPRODUCTIVE_CONTEXT.search(text):
        return False
    if PARASITE_RESEARCH_CONTEXT.search(text) and not re.search(r'\b(pregnan\w*|gestation\w*|women|woman|patients?|infertilit\w*|pcos|pcod|pmos|ivf|icsi|iui|oocyte|ovarian\s+reserve|endometriosis)\b', text, re.I):
        return False
    return True
GUIDELINE_SOURCES = [
    {
        "id": "who-anc",
        "name": "WHO recommendations on antenatal care for a positive pregnancy experience",
        "url": "https://www.who.int/publications/i/item/9789241549912",
        "publisher": "World Health Organization"
    },
    {
        "id": "who-preeclampsia",
        "name": "WHO recommendations for prevention and treatment of pre-eclampsia and eclampsia",
        "url": "https://www.who.int/publications/i/item/9789241548335",
        "publisher": "World Health Organization"
    },
    {
        "id": "who-intrapartum",
        "name": "WHO recommendations: intrapartum care for a positive childbirth experience",
        "url": "https://www.who.int/publications/i/item/9789241550215",
        "publisher": "World Health Organization"
    },
    {
        "id": "who-maternal-perinatal",
        "name": "WHO maternal and perinatal health guidelines on MAGICapp",
        "url": "https://app.magicapp.org/",
        "publisher": "World Health Organization"
    },
]
CURATED_GUIDELINES = [
    {
        "title": "WHO recommendations on antenatal care for a positive pregnancy experience",
        "publisher": "WHO",
        "publicationDate": "2016-11-28",
        "scope": "Evidence-based antenatal care recommendations for a positive pregnancy experience",
        "url": "https://www.who.int/publications/i/item/9789241549912",
        "recordType": "Guideline"
    },
    {
        "title": "WHO recommendations for prevention and treatment of pre-eclampsia and eclampsia",
        "publisher": "WHO",
        "publicationDate": "2011",
        "scope": "Prevention, detection and management recommendations for hypertensive disorders of pregnancy",
        "url": "https://www.who.int/publications/i/item/9789241548335",
        "recordType": "Guideline"
    },
    {
        "title": "WHO recommendations: intrapartum care for a positive childbirth experience",
        "publisher": "WHO",
        "publicationDate": "2018-02-07",
        "scope": "Evidence-based recommendations for care during labour and childbirth",
        "url": "https://www.who.int/publications/i/item/9789241550215",
        "recordType": "Guideline"
    },
    {
        "title": "ICMR–NIN Dietary Guidelines for Indians 2024",
        "publisher": "ICMR–National Institute of Nutrition",
        "publicationDate": "2024-06-24",
        "scope": "Indian food-based dietary guidance including normal pregnancy reference quantities",
        "url": "https://www.nin.res.in/dietaryguidelines/pdfjs/locale/DGI24thJune2024fin.pdf",
        "recordType": "Guideline"
    },
    {
        "title": "WHO maternal and perinatal health guidelines on MAGICapp",
        "publisher": "WHO",
        "scope": "Living recommendations and evidence supporting maternal and perinatal care",
        "url": "https://app.magicapp.org/",
        "recordType": "Living guideline platform"
    }
]

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.hidden += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.hidden:
            self.hidden -= 1
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def get_json(url, timeout=30):
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError("HTTP " + str(response.status))
        return json.loads(response.read().decode("utf-8"))

def clean(value, limit=900):
    value = html.unescape(re.sub(r"<[^>]+>", " ", str(value or "")))
    return re.sub(r"\s+", " ", value).strip()[:limit]

def article_url(record):
    if record.get("pmid"):
        return "https://pubmed.ncbi.nlm.nih.gov/" + str(record["pmid"]) + "/"
    if record.get("doi"):
        return "https://doi.org/" + str(record["doi"])
    return "https://europepmc.org/article/" + str(record.get("source", "MED")) + "/" + str(record.get("id", ""))

def build_digest(now):
    end_date = now.date()
    start_date = end_date - timedelta(days=7)
    start, end = start_date.isoformat(), end_date.isoformat()
    found = {}
    topic_search_failures = []
    # Query each specialty separately so high-volume pregnancy terms cannot crowd
    # out IVF, PCOS, male infertility, gynaecology or fetal-medicine literature.
    for topic, expression in TOPICS.items():
        query = "(" + expression + ") AND FIRST_PDATE:[" + start + " TO " + end + "] sort_date:y"
        params = urlencode({"query": query, "format": "json", "pageSize": 20, "resultType": "core"})
        try:
            payload = get_json(API + "?" + params)
        except (HTTPError, URLError, TimeoutError, RuntimeError, ValueError) as exc:
            topic_search_failures.append({"topic": topic, "error": str(exc)[:240]})
            time.sleep(0.4)
            continue
        records = payload.get("resultList", {}).get("result", [])
        for record in records:
            title = clean(record.get("title"), 600)
            if not title:
                continue
            abstract = clean(record.get("abstractText"), 1800)
            keywords = " ".join((record.get("keywordList") or {}).get("keyword") or [])
            search_text = (title + " " + abstract + " " + keywords).lower()
            if not is_reproductive_research(title, abstract, keywords):
                continue
            topic_tags = []
            for candidate_topic, candidate_expression in TOPICS.items():
                terms = re.findall(r'"([^"]+)"|([A-Za-z][A-Za-z0-9-]+)', re.sub(r"\bOR\b", " ", candidate_expression, flags=re.I))
                if any((phrase and phrase.lower() in search_text) or (word and re.search(r"\b" + re.escape(word.lower()) + r"\b", search_text)) for phrase, word in terms):
                    topic_tags.append(candidate_topic)
            if not topic_tags:
                topic_tags = [topic]
            journal_info = record.get("journalInfo") or {}
            journal = journal_info.get("journal") or {}
            key = str(record.get("pmid") or record.get("doi") or (record.get("source", "") + ":" + str(record.get("id", ""))))
            pub_types = ((record.get("pubTypeList") or {}).get("pubType") or [])[:4]
            item = {
                "key": key,
                "topic": "; ".join(topic_tags),
                "title": title,
                "authors": clean(record.get("authorString"), 240),
                "journal": clean(record.get("journalTitle") or journal.get("title"), 180),
                "publicationDate": record.get("firstPublicationDate") or record.get("firstIndexDate") or (str(record.get("pubYear", "")) if record.get("pubYear") else ""),
                "year": record.get("pubYear"),
                "doi": clean(record.get("doi"), 160),
                "pmid": clean(record.get("pmid"), 30),
                "pmcid": clean(record.get("pmcid"), 30),
                "publicationTypes": [clean(x, 80) for x in pub_types],
                "abstractExcerpt": abstract[:420],
                "source": "Europe PMC",
                "url": article_url(record)
            }
            existing = found.get(key)
            if existing:
                merged = sorted(set(existing["topic"].split("; ") + topic_tags))
                existing["topic"] = "; ".join(merged)
            else:
                found[key] = item
        time.sleep(0.4)
    items = sorted(found.values(), key=lambda x: (x.get("publicationDate", ""), x.get("title", "")), reverse=True)[:40]
    return {
        "schemaVersion": 1,
        "generatedAt": now.isoformat(timespec="seconds"),
        "windowStart": start,
        "windowEnd": end,
        "windowLabel": "First publication date within the last 7 days",
        "source": "Europe PMC REST API",
        "sourceUrl": "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        "count": len(items),
        "items": items,
        "topicSearchFailures": topic_search_failures,
        "limitations": [
            "This is a discovery digest, not a systematic review or clinical recommendation.",
            "Publication dates and indexing may be delayed or corrected by the source.",
            "Preprints and different publication types must be appraised separately.",
            "Absence from this digest does not mean no relevant research exists."
        ]
    }

def build_guideline_watch(now):
    previous = {}
    if WATCH_PATH.exists():
        try:
            previous = json.loads(WATCH_PATH.read_text(encoding="utf-8"))
        except Exception:
            previous = {}
    previous_sources = {x.get("id"): x for x in previous.get("sources", [])}
    sources = []
    for source in GUIDELINE_SOURCES:
        old = previous_sources.get(source["id"], {})
        item = dict(source)
        try:
            req = Request(source["url"], headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
            with urlopen(req, timeout=30) as response:
                raw = response.read(3_000_000).decode("utf-8", errors="replace")
                status = response.status
            parser = VisibleText()
            parser.feed(raw)
            visible = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
            digest = hashlib.sha256(visible.encode("utf-8")).hexdigest()
            changed = bool(old.get("contentHash") and old.get("contentHash") != digest)
            item.update({
                "httpStatus": status,
                "contentHash": digest,
                "lastCheckedAt": now.isoformat(timespec="seconds"),
                "monitorStatus": "changed_review_required" if changed or old.get("reviewRequired") else ("baseline_established" if not old.get("contentHash") else "no_page_change_detected"),
                "reviewRequired": bool(changed or old.get("reviewRequired")),
                "lastChangedAt": now.isoformat(timespec="seconds") if changed else old.get("lastChangedAt")
            })
        except (HTTPError, URLError, TimeoutError, RuntimeError, UnicodeError) as exc:
            item.update({
                "lastCheckedAt": now.isoformat(timespec="seconds"),
                "monitorStatus": "check_failed",
                "reviewRequired": bool(old.get("reviewRequired")),
                "lastChangedAt": old.get("lastChangedAt"),
                "error": str(exc)[:240]
            })
            if old.get("contentHash"):
                item["contentHash"] = old["contentHash"]
        sources.append(item)
        time.sleep(0.2)
    return {
        "schemaVersion": 1,
        "generatedAt": now.isoformat(timespec="seconds"),
        "monitorMeaning": "A changed source page is a human-review signal only. It is not proof that a clinical recommendation or guideline version changed.",
        "curatedListMeaning": "Selected official reference documents, not an exhaustive guideline catalogue. Confirm the live source before clinical use.",
        "curatedGuidelines": CURATED_GUIDELINES,
        "sources": sources
    }

def write_json(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def main():
    now = datetime.now(timezone.utc)
    digest = build_digest(now)
    watch = build_guideline_watch(now)
    write_json(DIGEST_PATH, digest)
    write_json(WATCH_PATH, watch)
    print("Daily digest:", digest["count"], "publications", digest["windowStart"], "to", digest["windowEnd"])
    print("Topic search failures:", len(digest["topicSearchFailures"]))
    print("Guideline source pages:", len(watch["sources"]))
    print("Pages requiring human review:", sum(1 for x in watch["sources"] if x.get("reviewRequired")))
    print("Guideline monitor errors:", sum(1 for x in watch["sources"] if x.get("monitorStatus") == "check_failed"))

if __name__ == "__main__":
    main()
