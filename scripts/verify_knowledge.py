#!/usr/bin/env python3
"""Check knowledge/ against its sources.

Every claim in data/claims.json has a verbatim quote. The script downloads the abstract or
registry record (once, into cache/), looks the quote up, and checks that the pages and the
claims match. It also reports sources that were retracted or replaced by a newer version, and
text that is not in English. Exit code 1 if there is any error.
"""
import json, re, sys
import xml.etree.ElementTree as ET

import collect
from verify import norm

ATOM = "{http://www.w3.org/2005/Atom}"
# Cyrillic, Hebrew, Arabic, Indic, East Asian scripts. Everything published here is in English.
NOT_ENGLISH = re.compile("[\\u0400-\\u1cff\\u3040-\\ufaff]")


def registry_text(nct):
    study = json.loads(collect.request(f"{collect.CTGOV}/{nct}", {}))
    protocol = study["protocolSection"]
    parts = [protocol["descriptionModule"]["briefSummary"],
             f"Enrollment: {protocol['designModule'].get('enrollmentInfo', {}).get('count')}"]
    for m in study.get("resultsSection", {}).get("outcomeMeasuresModule", {}).get("outcomeMeasures", []):
        names = {g["id"]: g["title"] for g in m.get("groups", [])}
        for cat in (c for cl in m.get("classes", []) for c in cl["categories"]):
            values = " | ".join(f"{names[v['groupId']]}: {v.get('value')}" for v in cat["measurements"])
            parts.append(f"{m['type']} | {m['title']} | {m.get('description', '')} | {values}")
        parts += [f"Analysis: p = {a['pValue']}" for a in m.get("analyses", []) if a.get("pValue")]
    return "\n".join(parts)


def save(texts):
    folder = collect.CACHE / "knowledge"
    folder.mkdir(parents=True, exist_ok=True)
    for key, text in texts.items():
        (folder / f"{key.replace(':', '_')}.txt").write_text(text, "utf-8")


def download(ids):
    pmids = [i for i in ids if i.isdigit()]
    texts = {}
    if pmids:
        pubs, texts = collect.fetch_articles(pmids)
        for pmid, pub in pubs.items():
            if pub["flag"] in ("retracted", "superseded"):
                texts[pmid] = f"{pub['flag'].upper()}\n{texts[pmid]}"
        save(texts)
    for i in ids:
        if i.startswith("NCT"):
            save({i: registry_text(i)})
    arxiv = [i.removeprefix("arXiv:") for i in ids if i.startswith("arXiv:")]
    if arxiv:
        feed = ET.fromstring(collect.request("https://export.arxiv.org/api/query", {"id_list": ",".join(arxiv)}))
        for e in feed.iter(ATOM + "entry"):
            key = re.search(r"abs/([\d.]+?)(v\d+)?$", e.findtext(ATOM + "id"))[1]
            save({"arXiv:" + key: e.findtext(ATOM + "title") + "\n\n" + e.findtext(ATOM + "summary")})


def main():
    claims = json.loads((collect.DATA / "claims.json").read_text("utf-8"))
    path = lambda i: collect.CACHE / "knowledge" / f"{i.replace(':', '_')}.txt"
    if missing := sorted({c["source"] for c in claims if not path(c["source"]).exists()}):
        download(missing)
    pages = {p.stem: p.read_text("utf-8") for p in (collect.ROOT / "knowledge").glob("*.md") if p.stem != "README"}
    errors = []
    for c in claims:
        where = f"{c['page']} / {c['source']}"
        text = path(c["source"]).read_text("utf-8") if path(c["source"]).exists() else ""
        if not text:
            errors.append(f"{where}: source could not be downloaded")
        elif text.startswith("RETRACTED"):
            errors.append(f"{where}: source was retracted")
        elif text.startswith("SUPERSEDED"):
            errors.append(f"{where}: a newer version of this source exists")
        elif norm(c["quote"]) not in norm(text):
            errors.append(f"{where}: quote not found: {c['quote'][:70]}")
        if f"- {c['claim']} [" not in pages.get(c["page"], "") or c["url"] not in pages.get(c["page"], ""):
            errors.append(f"{where}: claim or link is not on the page")
    for name, text in pages.items():
        listed = sum(c["page"] == name for c in claims)
        shown = len(re.findall(r"^- .*\]\(https://(?:doi\.org|clinicaltrials\.gov)/\S+\) `", text, re.M))
        if listed != shown:
            errors.append(f"{name}: {shown} sourced statements on the page, {listed} in claims.json")
    for p in sorted(collect.ROOT.rglob("*")):
        if p.suffix in (".md", ".json", ".py", ".yml") and not {"cache", ".git"} & {*p.relative_to(collect.ROOT).parts}:
            if m := NOT_ENGLISH.search(p.read_text("utf-8")):
                errors.append(f"{p.relative_to(collect.ROOT)}: text is not in English near {m.start()}")
    print("\n".join(errors + [f"pages {len(pages)}, claims {len(claims)}, "
                              f"sources {len({c['source'] for c in claims})}, errors {len(errors)}"]))
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
