#!/usr/bin/env python3
"""Collect metadata from ClinicalTrials.gov and PubMed. Standard library only.

  collect.py                    previous and current month
  collect.py --month 2026-12    one month
  collect.py --week 1           only queries with week <= 1
  collect.py --fulltext PMID    full text from PMC, if openly available

data/ holds metadata and is committed. cache/ holds abstracts and texts and is not.
Nothing is written unless every request succeeds.
"""
import argparse, calendar, http.client, json, os, re, sys, time
import datetime as dt
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, CACHE = ROOT / "data", ROOT / "cache"
CTGOV = "https://clinicaltrials.gov/api/v2/studies"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
CT_FIELDS = ("NCTId,BriefTitle,BriefSummary,OverallStatus,WhyStopped,LastUpdatePostDate,"
             "Phase,StudyType,LeadSponsorName,InterventionName,HasResults")
TRIES = 6
TRACKED = ("status", "stage", "why_stopped", "has_results")
STAGES = {"EARLY_PHASE1": "early phase 1", "PHASE1": "phase 1", "PHASE1/PHASE2": "phase 1/2",
          "PHASE2": "phase 2", "PHASE2/PHASE3": "phase 2/3", "PHASE3": "phase 3", "PHASE4": "phase 4"}


def request(url, params, post=False):
    query = urllib.parse.urlencode(params)
    req = urllib.request.Request(url if post else f"{url}?{query}", data=query.encode() if post else None,
                                 headers={"User-Agent": "snhl-watch/0.1"})
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read()
            if not body.lstrip()[:15].lower().startswith((b"<html", b"<!doctype html")):
                return body
            problem = "an error page instead of data"
        except urllib.error.HTTPError as e:
            problem = f"HTTP {e.code}: {e.read(300).decode(errors='replace').strip()}"
            if e.code not in (400, 429) and e.code < 500:  # NCBI sometimes sends a false 400
                raise SystemExit(f"{url}: {problem}")
        except (OSError, http.client.IncompleteRead) as e:  # includes a connection that stalls mid-answer
            problem = str(e)
        print(f"  attempt {attempt + 1}, {url}: {problem}", file=sys.stderr)
        time.sleep(2 ** attempt)
    raise SystemExit(f"{url}: failed {TRIES} times, last problem: {problem}")


def eutils(name, **params):
    params["tool"] = "snhl-watch"
    for key, env in (("api_key", "NCBI_API_KEY"), ("email", "NCBI_EMAIL")):
        if os.environ.get(env):
            params[key] = os.environ[env]
    time.sleep(0.4)  # NCBI allows 3 requests per second without a key
    return request(EUTILS + name, params, post=True)


def load(name, default):
    path = DATA / name
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def dump(name, obj):
    DATA.mkdir(exist_ok=True)
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")


# --- ClinicalTrials.gov

def parse_trial(study):
    p = study["protocolSection"]
    status, design = p.get("statusModule", {}), p.get("designModule", {})
    arms = p.get("armsInterventionsModule", {}).get("interventions", [])
    trial = {
        "title": p["identificationModule"].get("briefTitle", ""),
        "status": status.get("overallStatus", "UNKNOWN"),
        "why_stopped": status.get("whyStopped", ""),
        "updated": status.get("lastUpdatePostDateStruct", {}).get("date", ""),
        "stage": STAGES.get("/".join(design.get("phases", [])), "no phase"),
        "type": design.get("studyType", ""),
        "sponsor": p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name", ""),
        "interventions": sorted({a["name"] for a in arms if a.get("name")}),
        "has_results": bool(study.get("hasResults")),
        "in_results": True,
    }
    summary = p.get("descriptionModule", {}).get("briefSummary", "")
    return p["identificationModule"]["nctId"], trial, summary


def fetch_trials(queries):
    trials, texts = {}, {}
    for q in queries:
        params = {**q["params"], "fields": CT_FIELDS, "pageSize": 200, "countTotal": "true"}
        found, total = 0, None
        while True:
            page = json.loads(request(CTGOV, params))
            total = page.get("totalCount", total)
            for study in page.get("studies", []):
                nct, trial, summary = parse_trial(study)
                queries_hit = trials.get(nct, {}).get("queries", [])
                trials[nct] = {**trial, "queries": sorted({*queries_hit, q["id"]})}
                texts[nct] = f"{trial['title']}\n\n{summary}"
                found += 1
            if not page.get("nextPageToken"):
                break
            params["pageToken"] = page["nextPageToken"]
        if total is not None and found != total:
            raise SystemExit(f"{q['id']}: got {found} of {total}, result set is incomplete")
        print(f"{q['id']}: {found}")
    return trials, texts


def diff_trials(old, new, active, today):
    """Changes since the last snapshot. The first run of each query is its baseline."""
    merged, changes = dict(old), []
    known = {q for t in old.values() for q in t["queries"]}
    for nct, trial in new.items():
        prev = old.get(nct)
        if prev:
            kept = [q for q in prev["queries"] if q not in active]
            trial["queries"] = sorted({*kept, *trial["queries"]})
            changes += [{"date": today, "id": nct, "field": f, "old": prev.get(f), "new": trial[f]}
                        for f in TRACKED if prev.get(f) != trial[f]]
        elif known & set(trial["queries"]):
            changes.append({"date": today, "id": nct, "field": "new", "old": None, "new": trial["status"]})
        merged[nct] = trial
    for nct, prev in old.items():
        # Report a study as gone only if every query that used to find it was run.
        if nct not in new and prev["in_results"] and set(prev["queries"]) <= active:
            merged[nct] = {**prev, "in_results": False}
            changes.append({"date": today, "id": nct, "field": "in_results", "old": True, "new": False})
    return merged, changes


# --- PubMed

def text_of(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def parse_articles(xml):
    for art in ET.fromstring(xml).iter("PubmedArticle"):
        cit, a = art.find("MedlineCitation"), art.find("MedlineCitation/Article")
        ids = {i.get("IdType"): (i.text or "").strip() for i in art.findall("PubmedData/ArticleIdList/ArticleId")}
        types = [text_of(t) for t in a.findall("PublicationTypeList/PublicationType")]
        notices = {c.get("RefType") for c in cit.findall("CommentsCorrectionsList/CommentsCorrections")}
        flag = ("retracted" if "Retracted Publication" in types or "RetractionIn" in notices
                else "expression of concern" if "ExpressionOfConcernIn" in notices
                else "superseded" if "UpdateIn" in notices else "")
        abstract = "\n".join(f"{t.get('Label')}: {text_of(t)}" if t.get("Label") else text_of(t)
                             for t in a.findall("Abstract/AbstractText"))
        title = text_of(a.find("ArticleTitle"))
        yield cit.findtext("PMID"), {
            "title": title, "journal": text_of(a.find("Journal/Title")), "doi": ids.get("doi", "").lower(),
            "pmcid": ids.get("pmc", ""), "types": types, "flag": flag,
        }, f"{title}\n\n{abstract}"


def fetch_articles(pmids):
    pubs, texts, pmids = {}, {}, sorted(pmids)
    for i in range(0, len(pmids), 50):  # larger answers tend to stall
        for pmid, pub, text in parse_articles(eutils("efetch.fcgi", db="pubmed", retmode="xml",
                                                     id=",".join(pmids[i:i + 50]))):
            pubs[pmid], texts[pmid] = pub, text
    return pubs, texts


def search_month(queries, month):
    y, m = map(int, month.split("-"))
    hits = {}
    for q in queries:
        res = json.loads(eutils("esearch.fcgi", db="pubmed", retmode="json", retmax=9999, term=q["term"],
                                datetype="edat", mindate=f"{y}/{m:02}/01",
                                maxdate=f"{y}/{m:02}/{calendar.monthrange(y, m)[1]}"))["esearchresult"]
        if "ERROR" in res or int(res["count"]) != len(res["idlist"]):
            raise SystemExit(f"{q['id']}: error or incomplete result set: {res.get('ERROR', res.get('count'))}")
        if res.get("errorlist") or res.get("warninglist"):
            print(f"  PubMed warning: {res.get('errorlist')} {res.get('warninglist')}", file=sys.stderr)
        print(f"{q['id']} {month}: {res['count']}")
        for pmid in res["idlist"]:
            hits.setdefault(pmid, set()).add(q["id"])
    return hits


def cited_pmids(pubs):
    digests = "\n".join(p.read_text("utf-8").lower() for p in (ROOT / "digests").glob("[0-9]*.md"))
    return {pmid for pmid, p in pubs.items() if p["doi"] and p["doi"] in digests}


def fulltext(pmid):
    pub = load("pubs.json", {}).get(pmid)
    if not pub or not pub["pmcid"]:
        raise SystemExit(f"{pmid}: no collected record with a PMCID")
    root = ET.fromstring(eutils("efetch.fcgi", db="pmc", retmode="xml", id=pub["pmcid"].removeprefix("PMC")))
    blocks = [text_of(n) for body in root.iter("body") for n in body.iter() if n.tag in ("title", "p")]
    if not blocks:
        raise SystemExit(f"{pmid}: full text is not available through the API")
    CACHE.mkdir(exist_ok=True)
    (CACHE / f"{pmid}.full.txt").write_text("\n\n".join(blocks), "utf-8")
    print(f"cache/{pmid}.full.txt: {len(blocks)} paragraphs")


# --- trials_tracker.md

SECTIONS = ("Congenital, genetic and childhood hearing loss: under way or with results",
            "Congenital, genetic and childhood hearing loss: other",
            "Hearing aids, cochlear implants and signal processing", "Other studies found by the queries")
CORE = re.compile(r"congenital|child|pa?ediatric|infant|newborn|neonat|toddler|genetic|gene |hereditary|usher"
                  r"|prelingual|otoferlin|OTOF|GJB2|CABP2|cytomegalovirus|CMV", re.I)
DEVICE = re.compile(r"cochlear|implant|hearing aid|amplif|processor|microphone|bone conduction", re.I)


def section(t):
    if {"ct-gene-therapy", "ct-congenital", "ct-cmv"} & set(t["queries"]) or CORE.search(t["title"]):
        return SECTIONS[not (t["has_results"] or t["status"] in ("RECRUITING", "NOT_YET_RECRUITING",
                             "ENROLLING_BY_INVITATION", "ACTIVE_NOT_RECRUITING"))]
    device = {"ct-cochlear-implant", "ct-dsp-ml"} & set(t["queries"]) or DEVICE.search(t["title"])
    return SECTIONS[2 if device else 3]


def render_tracker(trials, log, today):
    # Titles are written by third parties: no links, HTML or comment markers may pass through.
    cell = lambda s: re.sub(r"([|\[\]])", r"\\\1", re.sub(r"\s+", " ", str(s)).replace("<", "&lt;"))
    link = lambda i: (f"[{i}](https://clinicaltrials.gov/study/{i})" if i.startswith("NCT")
                      else f"[PMID {i}](https://pubmed.ncbi.nlm.nih.gov/{i}/)")
    out = [f"Updated: {today}. Studies: {len(trials)}.", "", "### Recent changes", ""]
    out += [f"- {c['date']} {link(c['id'])}: `{c['field']}`: {cell(c['old'])} -> {cell(c['new'])}"
            for c in log[-30:][::-1]] or ["No changes yet."]
    groups = {name: [] for name in SECTIONS}
    for nct, t in sorted(trials.items(), key=lambda kv: (kv[1]["updated"], kv[0]), reverse=True):
        groups[section(t)].append(f"| {link(nct)} | {cell(t['title'])} | {t['stage']} | {t['status']} "
                                  f"| {cell(t['sponsor'])} | {t['updated']} |")
    for name, rows in groups.items():
        out += ["", f"### {name} ({len(rows)})", "", "| NCT | Title | Stage | Status | Sponsor | Updated |",
                "|---|---|---|---|---|---|", *rows]
    path = ROOT / "trials_tracker.md"
    head, rest = path.read_text("utf-8").split("<!-- auto:begin -->")
    tail = rest.split("<!-- auto:end -->")[1]
    body = "\n".join(out)
    path.write_text(f"{head}<!-- auto:begin -->\n{body}\n<!-- auto:end -->{tail}", "utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--month", help="YYYY-MM")
    ap.add_argument("--week", type=int, default=99, help="run queries whose week number is at most this")
    ap.add_argument("--fulltext", metavar="PMID")
    args = ap.parse_args()
    if args.fulltext:
        return fulltext(args.fulltext)

    today = dt.date.today()
    prev = today.replace(day=1) - dt.timedelta(days=1)
    months = [args.month] if args.month else [f"{prev:%Y-%m}", f"{today:%Y-%m}"]
    conf = json.loads((ROOT / "queries.json").read_text("utf-8"))
    ct, pm = ([q for q in conf[k] if q["week"] <= args.week] for k in ("ctgov", "pubmed"))

    new_trials, texts = fetch_trials(ct)
    trials, changes = diff_trials(load("trials.json", {}), new_trials, {q["id"] for q in ct}, str(today))

    pubs = load("pubs.json", {})
    hits = {}
    for month in months:
        for pmid, qids in search_month(pm, month).items():
            hits[pmid] = (month, qids)
    # Fetch cited papers again on every run: they may have been retracted.
    fetched, pub_texts = fetch_articles(hits.keys() | cited_pmids(pubs))
    texts |= pub_texts
    if lost := hits.keys() - fetched.keys():
        print(f"no metadata (books etc.): {', '.join(sorted(lost))}", file=sys.stderr)
    for pmid, pub in fetched.items():
        old = pubs.get(pmid, {})
        month, qids = hits.get(pmid, (None, set()))
        pubs[pmid] = {**pub, "month": old.get("month") or month,
                      "queries": sorted({*old.get("queries", []), *qids})}
        if old and old["flag"] != pub["flag"]:
            changes.append({"date": str(today), "id": pmid, "field": "flag", "old": old["flag"], "new": pub["flag"]})

    log = load("changes.json", []) + changes
    CACHE.mkdir(exist_ok=True)
    for key, text in texts.items():
        (CACHE / f"{key}.txt").write_text(text, "utf-8")
    dump("trials.json", trials)
    dump("pubs.json", pubs)
    dump("changes.json", log)
    render_tracker(trials, log, today)
    print(f"studies {len(trials)}, publications {len(pubs)}, new changes {len(changes)}")


if __name__ == "__main__":
    main()
