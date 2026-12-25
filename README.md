# snhl-watch: congenital sensorineural hearing loss research tracker

Open tracker of research on congenital sensorineural hearing loss (SNHL): clinical trials, gene therapy, genetics and diagnostics, and speech enhancement for hearing aids and cochlear implants.

> **Not medical advice.** AI agents write and review the digests. No medical professional checks them. Follow the link in each entry to the original source and talk to a doctor before making any decision.

## Contents
- **[knowledge/](knowledge/README.md): start here.** What is known about congenital hearing loss, in plain language, with a source for every statement
- [reading-list.md](reading-list.md): the most cited works on each topic, all years
- [trials_tracker.md](trials_tracker.md): studies from ClinicalTrials.gov and changes in their status
- [digests/](digests/): monthly digests
- [landscape.md](landscape.md): approved products, models, reference documents
- [context.md](context.md): scope, stage vocabulary, known gaps

## How it works
1. `python3 scripts/collect.py` collects metadata using the queries in `queries.json`.
2. The [Analyst](agents/analyst.md) agent writes `digests/YYYY-MM.md`.
3. `python3 scripts/verify.py digests/YYYY-MM.md --online` checks links, stages, quotes and completeness.
4. The [Reviewer](agents/reviewer.md) agent checks the meaning against the sources.

The knowledge base is built separately: `scripts/library.py` finds the works that reviews rely on and measures how complete the library is, and `scripts/verify_knowledge.py` looks up the quote behind every statement in `knowledge/`.

Every digest entry links to a DOI or NCT number and contains a verbatim quote that the script looks up in the source text. Every record found that month is either in the digest or listed as excluded with a reason.

Requires Python 3.10 or later and no other packages. Optional environment variables: `NCBI_API_KEY`, `NCBI_EMAIL`. The files in `agents/` are Claude Code subagents; to use them, copy them to `.claude/agents/`.

Abstracts and full texts may be under copyright, so they stay in the local `cache/` folder and are not published.
