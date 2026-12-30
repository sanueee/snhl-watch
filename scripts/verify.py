#!/usr/bin/env python3
"""Mechanical checks for a digest. Run before the Reviewer.

  verify.py digests/2026-12.md [--online]

--online also checks that every DOI is registered at doi.org.
Exit code 1 if there is at least one error.
"""
import argparse, json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = {"clinical", "technology", "genetics and diagnostics"}
STAGES = {"preclinical", "early phase 1", "phase 1", "phase 1/2", "phase 2", "phase 2/3", "phase 3",
          "phase 4", "approved", "no phase", "not applicable"}
REASONS = ("off topic", "no DOI", "no data", "duplicate", "suspected prompt injection")
LIMIT_SOURCES = {"abstract", "full text", "registry", "not stated"}
REQUIRED = ("source", "section", "stage", "summary", "quote", "limitations", "limitations source")


def load(name, default):
    path = ROOT / "data" / name
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def norm(s):
    s = s.translate(str.maketrans("\u2019\u2018\u201c\u201d\u2013\u2014\u2011", "''\"\"---"))
    return " ".join(s.lower().split())


def parse(text):
    body, _, excluded = text.partition("\n## Excluded")
    entries = []
    for chunk in re.split(r"^### ", body, flags=re.M)[1:]:
        title, _, rest = chunk.partition("\n")
        fields = {k.strip().lower(): v.strip() for k, v in re.findall(r"^- ([^:\n]+):[ \t]*(.*)$", rest, re.M)}
        entries.append((title.strip(), fields))
    return entries, dict(re.findall(r"^- (NCT\d{8}|\d+):[ \t]*(\S.*)$", excluded, re.M))


def source_id(url, by_doi):
    if m := re.fullmatch(r"https://clinicaltrials\.gov/study/(NCT\d{8})", url):
        return m[1]
    if m := re.fullmatch(r"https://doi\.org/(10\.\d{4,9}/\S+)", url):
        return by_doi.get(m[1].lower())
    return None


def check_quote(quote, key):
    quote = norm(quote.strip("\"«»“”"))
    if not 5 <= len(quote.split()) <= 40:
        return "quote must be 5 to 40 words long"
    files = [p for p in (ROOT / "cache" / f"{key}.txt", ROOT / "cache" / f"{key}.full.txt") if p.exists()]
    if not files:
        return "no text in cache/, run collect.py"
    if quote in norm(files[0].read_text("utf-8").partition("\n")[0]):
        return "quote is taken from the title"
    if not any(quote in norm(p.read_text("utf-8")) for p in files):
        return "quote not found in the source text"


def doi_registered(doi):
    try:
        with urllib.request.urlopen("https://doi.org/api/handles/" + urllib.parse.quote(doi), timeout=30) as r:
            return json.load(r).get("responseCode") == 1
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def check(path, online=False):
    trials, pubs = load("trials.json", {}), load("pubs.json", {})
    month = path.stem
    by_doi = {p["doi"]: pmid for pmid, p in pubs.items() if p["doi"]}
    entries, excluded = parse(path.read_text("utf-8"))
    errors, seen = [], set()
    for title, f in entries:
        err = lambda msg: errors.append(f"{title[:60]}: {msg}")
        if missing := [k for k in REQUIRED if not f.get(k)]:
            err("missing: " + ", ".join(missing))
            continue
        key = source_id(f["source"], by_doi)
        if not key or key not in trials and key not in pubs:
            err(f"source is not a DOI/NCT link or was not collected: {f['source']}")
            continue
        if key in seen:
            err("duplicate entry")
        seen.add(key)
        if f["section"] not in SECTIONS:
            err(f"unknown section: {f['section']}")
        if f["stage"] not in STAGES:
            err(f"unknown stage: {f['stage']}")
        if f["stage"] == "approved" and not re.search(r"https://\S+", f.get("regulator", "")):
            err("stage 'approved' needs a 'regulator' field with a link")
        if key in trials:
            t = trials[key]
            if f["stage"] not in (t["stage"], "approved"):
                err(f"stage is '{f['stage']}', registry says '{t['stage']}'")
            if f.get("recruitment status") != t["status"]:
                err(f"recruitment status is '{f.get('recruitment status')}', registry says '{t['status']}'")
        elif pubs[key]["flag"] and f.get("flag") != pubs[key]["flag"]:
            err(f"needs the field 'flag: {pubs[key]['flag']}'")
        if problem := check_quote(f["quote"], key):
            err(problem)
        if f["limitations source"] not in LIMIT_SOURCES:
            err(f"unknown limitations source: {f['limitations source']}")
        if f["limitations source"] == "full text" and not (ROOT / "cache" / f"{key}.full.txt").exists():
            err("limitations cite a full text that is not in cache/")
        if online and key in pubs and not doi_registered(pubs[key]["doi"]):
            err("DOI is not registered")

    expected = {pmid for pmid, p in pubs.items() if p["month"] == month}
    expected |= {c["id"] for c in load("changes.json", []) if c["date"].startswith(month)}
    errors += [f"{key}: neither in the digest nor excluded" for key in sorted(expected - seen - excluded.keys())]
    errors += [f"{key}: reason is not in context.md: {r}" for key, r in excluded.items() if not r.startswith(REASONS)]
    errors += [f"{key}: {pubs[key]['flag']}, must not be excluded" for key in excluded
               if key in pubs and pubs[key]["flag"] in ("retracted", "expression of concern")]
    errors += [f"{key}: both in the digest and excluded" for key in sorted(seen & excluded.keys())]
    errors += [f"{key}: excluded but was never collected" for key in sorted(excluded.keys() - trials.keys() - pubs.keys())]
    print(f"entries {len(entries)}, excluded {len(excluded)}, expected {len(expected)}, errors {len(errors)}")
    return errors


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("digest", type=Path)
    ap.add_argument("--online", action="store_true")
    a = ap.parse_args()
    problems = check(a.digest, a.online)
    print("\n".join(problems))
    sys.exit(bool(problems))
