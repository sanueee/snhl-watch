#!/usr/bin/env python3
"""Build the statements in knowledge/ from data/claims.json and check them against their sources.

  verify_knowledge.py            download every source again and check
  verify_knowledge.py --cached   use the copies in cache/ (quick, misses new retractions)
  verify_knowledge.py --write    also rewrite the generated parts of the pages

Errors (exit code 1): the quote is not in the source or is too short; the author, year, DOI or
kind of evidence does not match PubMed; no certainty rating, or one below the threshold; the source
was retracted, replaced by a newer version, has an expression of concern or an unread correction;
a page differs from data/claims.json; text is not in English.
Warnings: a number in a statement does not occur in the source text.

A script cannot tell whether a statement follows from its source. That is the Reviewer's job.
"""
import datetime as dt
import json, re, sys, unicodedata
import xml.etree.ElementTree as ET

import collect
from verify import norm

ATOM = "{http://www.w3.org/2005/Atom}"
# Scripts other than Latin and Greek. Other languages in Latin letters are not detected.
NOT_ENGLISH = re.compile("[\u0400-\u1cff\u3040-\ufaff]")
EVIDENCE = {"systematic review", "review", "guideline", "randomized trial", "observational", "early human trial",
            "laboratory test", "interviews", "animals or cells", "software test", "regulator document"}
BASIS = ("abstract", "abstract and figure captions", "full text", "registry", "regulator document")
PUBLISHED = ("high", "moderate", "low")  # "very low" is below the threshold
NOTICE = ("> Written by AI from published research, not checked by a doctor. **Not medical advice.** "
          "[How to read the labels](README.md#how-to-read-the-labels). Sources last checked: {}.")
NOTICES = {"RetractionIn": "retracted", "ExpressionOfConcernIn": "has an expression of concern",
           "UpdateIn": "replaced by a newer version", "ErratumIn": "corrected"}


def registry_text(nct):
    study = json.loads(collect.request(f"{collect.CTGOV}/{nct}", {}))
    protocol = study["protocolSection"]
    parts = [protocol["identificationModule"]["briefTitle"], protocol["descriptionModule"]["briefSummary"],
             f"Status: {protocol['statusModule']['overallStatus']} {protocol['statusModule'].get('whyStopped', '')}",
             f"Enrollment: {protocol['designModule'].get('enrollmentInfo', {}).get('count')}"]
    for m in study.get("resultsSection", {}).get("outcomeMeasuresModule", {}).get("outcomeMeasures", []):
        names = {g["id"]: g["title"] for g in m.get("groups", [])}
        for cat in (c for cl in m.get("classes", []) for c in cl["categories"]):
            values = " | ".join(f"{names[v['groupId']]}: {v.get('value')}" for v in cat.get("measurements", []))
            parts.append(f"{m['type']} | {m['title']} | {m.get('description', '')} | {values}")
        parts += [f"Analysis: p = {a['pValue']}" for a in m.get("analyses", []) if a.get("pValue")]
    return "\n".join(parts)


def label_text(brand):
    """Text of a US product label."""
    found = json.loads(collect.request("https://api.fda.gov/drug/label.json",
                                       {"search": f"openfda.brand_name:{brand}", "limit": 1}))["results"][0]
    return "\n".join(" ".join(v) for v in found.values() if isinstance(v, list))


def save(key, record):
    folder = collect.CACHE / "knowledge"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{key.replace(':', '_')}.json").write_text(json.dumps(record, ensure_ascii=False), "utf-8")


def download(ids):
    pmids = [i for i in ids if i.isdigit()]
    for n in range(0, len(pmids), 40):
        xml = collect.eutils("efetch.fcgi", db="pubmed", retmode="xml", id=",".join(pmids[n:n + 40]))
        texts = {pmid: (pub, text) for pmid, pub, text in collect.parse_articles(xml)}
        for art in ET.fromstring(xml).iter("PubmedArticle"):
            pmid = art.findtext("MedlineCitation/PMID")
            pub, text = texts[pmid]
            issue = art.find("MedlineCitation/Article/Journal/JournalIssue/PubDate")
            first = art.find("MedlineCitation/Article/AuthorList/Author")
            save(pmid, {"text": text, "doi": pub["doi"], "types": pub["types"],
                        "author": first.findtext("LastName") or first.findtext("CollectiveName") or "",
                        "year": issue.findtext("Year") or (issue.findtext("MedlineDate") or "")[:4],
                        "notices": sorted({c.get("RefType") for c in art.iter("CommentsCorrections")} & NOTICES.keys())})
    for i in ids:
        if i.startswith("NCT"):
            save(i, {"text": registry_text(i)})
        elif i.startswith("FDA:"):
            save(i, {"text": label_text(i.removeprefix("FDA:"))})
    if arxiv := [i.removeprefix("arXiv:") for i in ids if i.startswith("arXiv:")]:
        feed = ET.fromstring(collect.request("https://export.arxiv.org/api/query", {"id_list": ",".join(arxiv)}))
        for e in feed.iter(ATOM + "entry"):
            key = re.search(r"abs/([\d.]+?)(v\d+)?$", e.findtext(ATOM + "id"))[1]
            save("arXiv:" + key, {"text": e.findtext(ATOM + "title") + "\n\n" + e.findtext(ATOM + "summary")})


def letters(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if c.isalpha()).lower()


def numbers(s):
    return set(re.findall(r"(?<![A-Za-z\d])\d+(?:\.\d+)?(?![A-Za-z\d])", s.replace(",", "").replace("\u00b7", ".")))


def check(c, src):
    """Return (errors, warnings) for one claim."""
    if not src:
        return ["source could not be downloaded"], []
    errors, warnings = [], []
    if len(c["quote"].split()) < 5:
        errors.append("quote is shorter than 5 words")
    if norm(c["quote"]) not in norm(src["text"]):
        errors.append(f"quote not found: {c['quote'][:70]}")
    if c["evidence"] not in EVIDENCE:
        errors.append(f"unknown kind of evidence: {c['evidence']}")
    if c.get("certainty") not in PUBLISHED:
        errors.append(f"certainty is '{c.get('certainty')}', below the threshold or missing")
    if not c.get("reason") or c.get("basis") not in BASIS:
        errors.append("no reason for the rating, or no note of what was read")
    if c["source"].isdigit():
        author, _, year = c["cite"].rpartition(" ")
        if letters(author) != letters(src["author"]) or year != src["year"]:
            errors.append(f"cited as {c['cite']}, PubMed says {src['author']} {src['year']}")
        if c["url"].lower() != f"https://doi.org/{src['doi']}":
            errors.append(f"link does not match the DOI in PubMed: {src['doi']}")
        kinds = " ".join(src["types"])
        if c["evidence"] == "randomized trial" and "Randomized" not in kinds:
            errors.append("PubMed does not list it as a randomized trial")
        if c["evidence"] == "systematic review" and not re.search("Systematic|Meta-Analysis", kinds) \
                and not re.search("systematic|meta-analy|umbrella", src["text"], re.I):
            errors.append("neither PubMed nor the abstract calls it a systematic review")
        for n in src["notices"]:
            if n != "ErratumIn":
                errors.append(f"source {NOTICES[n]}")
            elif not c.get("correction"):
                errors.append("source was corrected; read the correction and describe it in 'correction'")
    elif c["source"].startswith("NCT") and c["url"] != f"https://clinicaltrials.gov/study/{c['source']}":
        errors.append("link does not match the registry number")
    if missing := numbers(c["claim"]) - numbers(src["text"]):
        warnings.append(f"not in the source text as digits: {', '.join(sorted(missing))}")
    return errors, warnings


def render(page, claims, date):
    """The page text with the notice and the statements generated from the claims."""
    title, _, rest = page.partition("\n")
    rest = re.sub(r"\A\n> Written by AI.*\n", "", rest)
    head, _, tail = rest.partition("\n## What is known\n")
    tail = tail.partition("\n## What is not known\n")[2]
    lines = []
    for c in claims:
        lines += [f"- {c['claim']} [{c['cite']}]({c['url']})",
                  f"  - `{c['certainty']} certainty` `{c['evidence']}` {c['reason']}"
                  + (" Newer studies have not been searched yet." if c["newer_evidence"] == "not checked" else "")]
    return (f"{title}\n\n{NOTICE.format(date)}\n{head}\n## What is known\n\n" + "\n".join(lines)
            + f"\n\n## What is not known\n{tail}")


def main():
    claims = json.loads((collect.DATA / "claims.json").read_text("utf-8"))
    path = lambda i: collect.CACHE / "knowledge" / f"{i.replace(':', '_')}.json"
    ids = sorted({c["source"] for c in claims})
    download([i for i in ids if not path(i).exists()] if "--cached" in sys.argv else ids)
    source = lambda i: json.loads(path(i).read_text("utf-8")) if path(i).exists() else None
    errors, warnings = [], []
    for c in claims:
        e, w = check(c, source(c["source"]))
        errors += [f"{c['page']} / {c['source']}: {x}" for x in e]
        warnings += [f"{c['page']} / {c['source']}: {x}" for x in w]
    pages = {p.stem: p for p in (collect.ROOT / "knowledge").glob("*.md") if p.stem != "README"}
    errors += [f"no such page: {p}" for p in {c["page"] for c in claims} - pages.keys()]
    for name, p in sorted(pages.items()):
        old = p.read_text("utf-8")
        date = re.search(r"Sources last checked: ([\d-]+)", old)
        mine = [c for c in claims if c["page"] == name]
        if "--write" in sys.argv and not errors:
            p.write_text(render(old, mine, dt.date.today()), "utf-8")
        elif old != render(old, mine, date[1] if date else ""):
            errors.append(f"{name}: page differs from data/claims.json, run with --write")
    for p in sorted(collect.ROOT.rglob("*")):
        if p.suffix in (".md", ".json", ".py", ".yml") and not {"cache", ".git"} & {*p.relative_to(collect.ROOT).parts}:
            if m := NOT_ENGLISH.search(p.read_text("utf-8")):
                errors.append(f"{p.relative_to(collect.ROOT)}: text is not in English near {m.start()}")
    print("\n".join([f"warning: {w}" for w in warnings] + errors))
    print(f"pages {len(pages)}, claims {len(claims)}, sources {len(ids)}, warnings {len(warnings)}, errors {len(errors)}")
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
