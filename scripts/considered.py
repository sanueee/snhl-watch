#!/usr/bin/env python3
"""List evidence in the project's own data that nobody has dealt with.

Trials, meta-analyses and systematic reviews in data/library.json, and registered treatment studies
that have results or were stopped, must be cited in data/claims.json or have a reason for leaving
them out in data/considered.json. The rest is printed by topic. Nothing is written.

  considered.py ["congenital CMV"]   all topics, or one
"""
import json, sys
from collections import defaultdict

import collect

KINDS = '("randomized controlled trial"[pt] OR "meta-analysis"[pt] OR "systematic review"[pt])'
TREATMENT = {"ct-gene-therapy", "ct-cmv"}


def main():
    lib, trials, claims, done = (collect.load(f"{n}.json", d) for n, d in
                                 (("library", {}), ("trials", {}), ("claims", []), ("considered", {})))
    cited = {c["source"] for c in claims}
    if both := cited & done.keys():
        sys.exit(f"both cited and left out: {', '.join(sorted(both))}")
    ids, found = sorted(lib), []
    for i in range(0, len(ids), 250):
        res = json.loads(collect.eutils("esearch.fcgi", db="pubmed", retmode="json", retmax=400,
                                        term=f"({' OR '.join(f'{p}[uid]' for p in ids[i:i + 250])}) AND {KINDS}"))
        found += res["esearchresult"]["idlist"]
    open_ = defaultdict(list)
    for p in found:
        if p not in cited | done.keys():
            open_[lib[p]["topics"][0]].append(f"{p} {lib[p]['year']} {lib[p]['title'][:110]}")
    for nct, t in trials.items():
        if TREATMENT & set(t["queries"]) and (t["has_results"] or t["why_stopped"]) and nct not in cited | done.keys():
            open_["registry"].append(f"{nct} {t['status']} {t['title'][:90]}")
    for topic in sorted(open_):
        if len(sys.argv) < 2 or topic == sys.argv[1]:
            print(f"\n{topic}: {len(open_[topic])}\n  " + "\n  ".join(sorted(open_[topic])))
    print(f"\ncited {len(cited)}, left out with a reason {len(done)}, not dealt with {sum(map(len, open_.values()))}")


if __name__ == "__main__":
    main()
