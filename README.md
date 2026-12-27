# nudge-scale-up-attenuation

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/netch-git/nudge-scale-up-attenuation/blob/main/notebooks/colab_full_pipeline.ipynb)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25699856.svg)](https://doi.org/10.5281/zenodo.25699856)

**Bias-Adjusted Multilevel Meta-Analysis of Choice Architecture Effectiveness and Scale-Up Attenuation Across Household Energy Contexts**

選択アーキテクチャ（ナッジ）の実効性と「スケールアップ時の効果減衰」に関する出版バイアス補正付き多層メタ分析および家庭エネルギー消費パネル統合検証

* **Japanese Full Manuscript（日本語版原稿）**: [`manuscript/manuscript_ja.md`](manuscript/manuscript_ja.md)
* **English Submission Master（英語投稿原稿マスター）**: [`manuscript/manuscript.qmd`](manuscript/manuscript.qmd)
* **Zenodo Archive DOI**: [`https://doi.org/10.5281/zenodo.25699856`](https://doi.org/10.5281/zenodo.25699856)
* **Latest Release / Checklist**: [`v1.1.1`](https://github.com/netch-git/nudge-scale-up-attenuation/releases/tag/v1.1.1)
* **Origin Archive**: [`netch-git/paper-idea-archive`](https://github.com/netch-git/paper-idea-archive) (`007`)
* **Base Constitution**: [`netch-git/paper-template`](https://github.com/netch-git/paper-template)
* **Hands-On Guide**: [`docs/submission_runbook.md`](docs/submission_runbook.md)
* **Deep Research Prompts**: [`protocol/deep_research_prompts.md`](protocol/deep_research_prompts.md)

---

## Overview

This repository houses a reproducible, zero-survey / zero-experiment research pipeline combining:
1. **Benchmark Replication & PRISMA 2020 Extension** (`metafor` + `clubSandwich` CR2 RVE + `RoBMA`): Replicating Maier et al. (2022) / Mertens et al. (2022) OSF datasets and extending with 2022–2026 environmental and energy-conservation field RCTs, separating *Information*, *Assistance*, and *Structure/Default* interventions.
2. **Scale-Up Attenuation Modeling**: Testing voltage drop across $\log(N)$ and `trial_context` (academic pilot vs. large-scale government/utility nudge trials).
3. **Household Energy Consumption Panel Integration**: Merging study country × year keys with **Eurostat `nrg_d_hhq`** (DOI: [`10.2908/nrg_d_hhq`](https://doi.org/10.2908/nrg_d_hhq)) and **World Bank WDI API v2**.

## Target Journals (Subscription Hybrid / Zero-APC Track)

1. **Energy Policy** (Elsevier / Primary Target / Hybrid OA, $0 subscription track)
2. **Journal of Environmental Psychology** (Elsevier / Backup / Hybrid OA, $0 subscription track)
3. **Journal of Behavioral and Experimental Economics** (Elsevier / Hybrid OA, $0 subscription track)
4. **Journal of Public Policy** (Cambridge University Press / Hybrid OA, $0 subscription track)

## Hands-On Workflow (Deep Research + Google Colab)

1. **Open the Colab Notebook**: Click the **Open in Colab** badge above to run heavy OpenAlex retrieval, OSF/Eurostat/WDI data downloads, R multilevel meta-analysis (`RoBMA`), 300-DPI figure generation, and Pandoc DOCX/TEX builds outside Antigravity.
2. **Set Colab Secrets**: `OPENALEX_API_KEY` (required), `CROSSREF_MAILTO` (optional), `GITHUB_TOKEN` (optional, for pushing results directly from Colab).
3. **Run Deep Research Extraction**: Use [`protocol/deep_research_prompts.md`](protocol/deep_research_prompts.md) to discover and rigorously extract 2022–2026 environmental field RCTs into `literature/extension_coded_studies.csv` following `protocol/coding_schema.csv`.
4. **Follow Submission Checklist**: See [`docs/submission_runbook.md`](docs/submission_runbook.md).

## Repository Layout

```text
nudge-scale-up-attenuation/
├── GEMINI.md                              # Research & reproducibility constitution
├── .env.example                           # Environment variable template (no secrets)
├── CITATION.cff                           # Citation metadata
├── config/
│   ├── search_config.yaml                 # Externalized PRISMA query, Eurostat/WDI & journal rules
│   └── author_metadata.yaml               # Double-anonymous / preprint metadata toggle
├── docs/
│   ├── macro_data_linkage.md              # Eurostat nrg_d_hhq & WDI endpoint/lag specification
│   └── submission_runbook.md              # Step-by-step Colab + Deep Research + submission guide
├── protocol/
│   ├── proposal.md                        # Full research proposal
│   ├── osf_preregistration.md             # OSF pre-registration draft
│   ├── coding_schema.csv                  # 31-column extraction schema for 2022-2026 RCTs
│   └── deep_research_prompts.md           # Copy-paste Deep Research & extraction prompts
├── data/templates/
│   └── extension_coding_template.csv      # Header-only coding template
├── literature/
│   └── extension_coded_studies.csv        # Target CSV for Deep Research extracted RCTs
├── notebooks/
│   └── colab_full_pipeline.ipynb          # Turnkey Google Colab execution notebook
├── src/
│   ├── utils.py                           # Seeding, DOI verifiers, ISO3 map, Hedges' g converters
│   ├── 01_fetch_openalex.py               # Structured OpenAlex filter= + select= retrieval
│   ├── 02_audit_dois_and_retractions.py   # Crossref / OpenAlex / DataCite retraction audit
│   ├── 03_fetch_benchmark_and_macro.py    # OSF + Eurostat nrg_d_hhq + WDI v2 downloader
│   ├── 04_prepare_integrated_dataset.py   # Harmonization, intra-rater kappa & macro merge
│   ├── 05_run_multilevel_meta.R           # Primary R engine (metafor, clubSandwich, RoBMA)
│   └── 05_run_multilevel_meta.py          # Deterministic Python companion / CI test engine
├── scripts/
│   ├── verify_references.py               # BibTeX DOI verifier (offline / --online)
│   ├── apply_metadata.py                  # Blind / preprint frontmatter switcher
│   ├── audit_manuscript.py                # Yamane (2026) style, placeholder & leak gate
│   ├── populate_manuscript_tables.py      # Auto-inject audited CSV tables & PNG figures
│   └── build_submission.py                # Dual anonymized + preprint DOCX/TEX builder
├── audited_outputs/
│   ├── figures/                           # Publication-ready 300 DPI figures
│   └── tables/                            # Audited CSV tables
├── manuscript/
│   ├── _quarto.yml
│   ├── references.bib                     # 28 API-verified DOI references
│   ├── manuscript.qmd                     # Single-source English manuscript (blind default)
│   ├── manuscript_ja.md                   # Full Japanese manuscript translation
│   ├── highlights.md                      # 4 Elsevier highlights (<= 85 chars)
│   ├── title_page.md                      # Non-anonymous title page & disclosures
│   └── cover_letter.md                    # Submission cover letter
└── tests/
    ├── test_smoke.py                      # Repository layout & compliance smoke tests
    └── test_pipeline_and_gates.py         # Converters, synthetic E2E pipeline & gate tests
```

## Local Verification

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 scripts/verify_references.py --online
python3 scripts/audit_manuscript.py --blind --pre-colab
```
