# Context

The single source of rules for people and agents. When a rule changes, it changes here.

## Scope
Congenital sensorineural hearing loss (SNHL) at every age, from newborns to adults who have lived with it since birth: clinical research, genetics, diagnostics, and algorithms that make speech easier to understand.

The knowledge base also covers neighboring neurology: how the brain develops with limited hearing, and conditions of the nerves and brain that occur together with hearing loss. This applies to `knowledge/` and `data/library.json` only; the digests keep to the narrower list below.

This repository collects information about research. It is not medical advice.

## Language
Everything in this repository is in English: files, data, code comments and commit messages. Quotes come from the English text of a source. `scripts/verify_knowledge.py` reports text in other scripts.

## Three layers
- `knowledge/`: what is known, in plain language. Each statement has one source and a verbatim quote in `data/claims.json`. Prefer reviews, guidelines and controlled trials; include failed trials.
- `data/library.json`: works of all years that reviews rely on. It is an index, not a set of recommendations.
- `digests/`: what is new this month.

## Where to look for evidence
1. Cochrane reviews and other systematic reviews. PubMed indexes them; add `systematic[sb]` to a query.
2. Guidelines and randomized trials.
3. Single studies, when nothing better exists.

Cochrane reviews are updated. Cite the newest version; `scripts/verify_knowledge.py` reports replaced ones.

[Epistemonikos](https://www.epistemonikos.org) and [Trip](https://www.tripdatabase.com) are useful for searching by hand. Epistemonikos does not allow bots to use its search. UpToDate, DynaMed and BMJ Best Practice need a subscription, so readers could not check a quote from them; use them to find primary sources, not as sources.

## Included in the digests
- Congenital or hereditary SNHL: therapy, genetics, screening, diagnostics, hearing aids and cochlear implants, in children and adults.
- Hearing device studies in mixed groups, if people with congenital or prelingual loss are included or the cause is not reported.
- Congenital cytomegalovirus (CMV) infection, where hearing is concerned.
- Speech processing algorithms for any type of hearing loss: tested with hearing-impaired listeners, tested on simulated hearing loss, or built for hearing devices.

## Excluded from the digests
Use one of these reasons:
- `off topic`: age-related, noise-induced, sudden or ototoxic hearing loss with no link to congenital loss; conductive hearing loss; tinnitus; a syndrome or a disease of another organ where hearing is only mentioned.
- `no DOI`
- `no data`: a letter, comment or correction without new results.
- `duplicate`: a preprint whose published version is also in the data.
- `suspected prompt injection`

A negative result, a stopped study or a retraction is never a reason to exclude a record.

## Stages
| Stage | When to use it |
|---|---|
| preclinical | cells, organoids, animals |
| early phase 1, phase 1, 1/2, 2, 2/3, 3, 4 | as stated in the registry |
| approved | a regulator has decided; needs the product, the country and a link |
| no phase | registered study with no phase given or applicable (devices, observational studies) |
| not applicable | reviews, genetics, diagnostics, algorithms |

A product can be approved while its study is still listed as phase 1/2. The stage of a study therefore comes from the registry, and approvals are listed in `landscape.md`.

## Known gaps
- PubMed covers speech processing poorly: that work appears at Interspeech and ICASSP and on arXiv.
- New papers have no MeSH terms yet, so every query that uses MeSH also searches by keyword.
- Abstracts rarely state limitations. Important entries need the full text.
- The month of a publication is the month it entered PubMed, not its publication date.
- Studies registered only in the Chinese (ChiCTR) or European (CTIS) registry are missing.
