# Landscape

Reference information that changes slowly. Monthly news is in `digests/`. The approved product was checked against the FDA label on 2026-12-30; the other entries on 2026-12-25 against search results only.

## Approved products
| Product | Indication | Regulator | Evidence |
|---|---|---|---|
| Otarmeni (lunsotogene parvec-cwha, formerly DB-OTO) | Children and adults with severe-to-profound or profound hearing loss (any frequency above 90 dB HL) caused by two faulty copies of the *OTOF* gene, whose outer hair cells still work, and **who have no cochlear implant in the same ear** | FDA, accelerated approval, 2026-04-23: [announcement](https://www.fda.gov/news-events/press-announcements/fda-approves-first-ever-gene-therapy-treatment-genetic-hearing-loss-under-national-priority-voucher), [label](https://www.fda.gov/media/192098/download) | CHORD, [NCT05788536](https://clinicaltrials.gov/study/NCT05788536), phase 1/2, no control group. Approval rests on hearing tests at week 24 and may depend on a further trial confirming the benefit. Of 20 people assessed, 5 already had an implant in the other ear |

## Technology
| Project | What it is | License | Source |
|---|---|---|---|
| [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | Real-time noise suppression | MIT or Apache-2.0 | [10.1109/icassp43922.2022.9747055](https://doi.org/10.1109/icassp43922.2022.9747055) |
| Deep filtering for hearing aids | Low-latency variant, tested with listeners | no code found | [10.1109/TASLP.2022.3198548](https://doi.org/10.1109/TASLP.2022.3198548) |
| [Clarity](https://github.com/claritychallenge/clarity) | Data, baseline systems and the HASPI metric for hearing aids | MIT | DOI not found yet |

When comparing models, record latency, computational cost, the metric (HASPI takes the audiogram into account, PESQ and STOI do not) and whether hearing-impaired listeners took part.

## Genetics and diagnostics
| Document | Used for | Source |
|---|---|---|
| Oza et al., 2018 | ACMG/AMP rules for variants in hearing loss genes | [10.1002/humu.23630](https://doi.org/10.1002/humu.23630) |
| ClinGen GN005 v2.0 | Rules for CDH23, COCH, GJB2, KCNQ4, MYO6, MYO7A, SLC26A4, TECTA, USH2A | [10.5281/zenodo.21421460](https://doi.org/10.5281/zenodo.21421460) |
| ClinGen GN023 v1.0 | Rules for OTOF and MYO15A | [10.5281/zenodo.21421608](https://doi.org/10.5281/zenodo.21421608) |
| JCIH, 2019 | Early detection of hearing loss in newborns | [10.15142/fptk-b748](https://doi.org/10.15142/fptk-b748) |
