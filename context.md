# Context

The single source of rules for people and agents. When a rule changes, it changes here.

## Scope
Congenital sensorineural hearing loss (SNHL) at every age, from newborns to adults who have lived with it since birth: clinical research, genetics, diagnostics, and algorithms that make speech easier to understand.

The knowledge base also covers neighboring neurology: how the brain develops with limited hearing, and conditions of the nerves and brain that occur together with hearing loss. This applies to `knowledge/` and `data/library.json` only; the digests keep to the narrower list below.

This repository collects information about research. It is not medical advice.

## Language
Everything in this repository is in English: files, data, code comments and commit messages. Quotes come from the English text of a source. `scripts/verify_knowledge.py` reports text in other scripts.

## Three layers
- `knowledge/`: what is known, in plain language. Each statement under "What is known" has a source, a verbatim quote and a certainty rating in `data/claims.json`; the pages are generated from that file. Failed trials are included.
- `data/library.json`: works of all years that reviews rely on. It is an index, not a set of recommendations.
- `digests/`: what is new this month.

## Where to look for evidence
1. Cochrane reviews and other systematic reviews. PubMed indexes them; add `systematic[sb]` to a query.
2. Guidelines and randomized trials.
3. Single studies, when nothing better exists.

## How certain is a statement?
Every statement is rated before it is published. The rating follows the logic of [GRADE](https://www.gradeworkinggroup.org) and applies to the statement as worded, not to the fame of the journal.

| Rating | Meaning |
|---|---|
| high | further research is unlikely to change it |
| moderate | probably right, but the size of the effect may change |
| low | the best evidence available, but it may well turn out differently |
| very low | **not published** |

- Trials with random assignment and reviews of them start high; studies that only observe start low. Counts, definitions and causes proven by genetics are judged by how large, representative and consistent the data are.
- Lower the rating for likely bias, few participants, conflicting results, a different population, or a company's stake in the result. Raise it for very large effects or independent repetition.
- If the authors of a systematic review rated the outcome themselves, use their rating.
- **Small studies.** If the group a statement rests on has fewer than about 20 people, it is published only when all three hold: the result could not plausibly have happened without the treatment, it was measured objectively in each person, and the statement describes only those people. Averages compared between such groups, statistical links and "no difference" results are very low.
- **One rule for comfort and for alarm.** A finding that reassures and a finding that worries need the same evidence.
- Say so when several papers report the same trial.
- State it when the maker of a product paid for the study or employs its authors, and what was read: the abstract or the full text.
- Every page about a treatment states its main harms, or says that they are not known. An operation that cannot be undone needs this most.
- When evidence conflicts, name both sides or say that the question is open. Never cite only one.

## Do not only judge what was picked
A rating cannot reveal a study that was never considered. Before a statement about treatment, prevention or screening is published:
1. search PubMed and the registry for trials and systematic reviews on that question, and look in `data/library.json` and `data/trials.json`;
2. cite each one, or record in `data/considered.json` why it is left out;
3. check whether a review's search date is older than the trials it should cover.

`scripts/considered.py` lists trials and systematic reviews in the project's own data that are neither cited nor recorded.

## Newest versions and corrections
Cochrane reviews are updated. Cite the newest version; `scripts/verify_knowledge.py` reports replaced, retracted and corrected sources. A correction must be read: PubMed may still show the uncorrected abstract.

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
