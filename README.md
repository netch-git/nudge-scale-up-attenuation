# nudge-scale-up-attenuation

**Choice Architecture Effectiveness and Scale-Up Attenuation: A Publication-Bias-Adjusted Multilevel Meta-Analysis Integrated with Household Energy Consumption Panels**

選択アーキテクチャ（ナッジ）の実効性と「スケールアップ時の効果減衰」：出版バイアス補正付き多層メタ分析と家庭エネルギー消費パネルの統合検証

* **Origin Archive**: [`netch-git/paper-idea-archive`](https://github.com/netch-git/paper-idea-archive) (`007`)
* **Base Constitution**: [`netch-git/paper-template`](https://github.com/netch-git/paper-template)

---

## Overview

This repository houses a reproducible, zero-survey / zero-experiment research pipeline combining:
1. **Benchmark Replication & PRISMA 2020 Extension** (`metafor` + `clubSandwich` CR2 RVE + `RoBMA`): Replicating Maier et al. (2022) / Mertens et al. (2022) OSF datasets and extending with 2022–2026 environmental and energy-conservation field RCTs, separating *Information*, *Assistance*, and *Structure/Default* interventions.
2. **Scale-Up Attenuation Modeling**: Testing voltage drop across $\log(N)$ and `trial_context` (academic pilot vs. large-scale government/utility nudge trials).
3. **Household Energy Consumption Panel Integration**: Merging study country × year keys with **Eurostat `nrg_d_hhq`** (households energy consumption – quantities, DOI: [`10.2908/nrg_d_hhq`](https://doi.org/10.2908/nrg_d_hhq)) and **World Bank WDI API v2**.

## Target Journals (Subscription Hybrid / Zero-APC Track)

1. **Journal of Environmental Psychology / Energy Policy** (Elsevier / Hybrid OA, $0 subscription track)
2. **Journal of Behavioral and Experimental Economics** (Elsevier / Hybrid OA, $0 subscription track)
3. **Journal of Public Policy** (Cambridge University Press / Hybrid OA, $0 subscription track)

## Open Data Sources

* **Eurostat (`nrg_d_hhq`)**: [Eurostat Data Browser](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_d_hhq) / DOI [`10.2908/nrg_d_hhq`](https://doi.org/10.2908/nrg_d_hhq) (2010–2024 annual household energy consumption by end-use and fuel)
* **World Bank WDI API v2**: [API Documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) / [World Bank Open Data](https://data.worldbank.org/)
* **OSF Benchmark Datasets**: Maier et al. (2022) [`osf.io/svz6e/`](https://osf.io/svz6e/) & Mertens et al. (2022) [`osf.io/ubt9a/`](https://osf.io/ubt9a/)
* **OpenAlex API / Semantic Scholar / PubMed / Crossref / arXiv / SocArXiv / PsyArXiv** (zero-cost bibliographic retrieval)

## Repository Layout

```text
nudge-scale-up-attenuation/
├── GEMINI.md                  # Research & reproducibility constitution
├── CITATION.cff               # Software & citation metadata
├── config/
│   └── search_config.yaml     # Externalized PRISMA query, PICOS & open-data config
├── protocol/
│   └── proposal.md            # Full research proposal & OSF pre-registration draft
├── src/                       # Numbered reproducible pipeline scripts (01_*, 02_*, ...)
├── scripts/                   # Helper & metadata scripts
├── audited_outputs/
│   ├── figures/               # Publication-ready 300 DPI figures
│   └── tables/                # Audited CSV summary tables
├── manuscript/
│   ├── _quarto.yml
│   └── manuscript.qmd         # Single-source manuscript (docx / pdf / tex)
└── tests/
    └── test_smoke.py          # Repository & compliance smoke tests
```

## Setup & Verification

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```
