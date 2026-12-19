# [Paper Title in English]

Replication package and submission archive for: **Koichi Yamane** (Independent Researcher, Japan; ORCID: 0009-0007-8227-5727). *[Paper Title in English]* (2026).

## Overview

This repository provides a reproducible research pipeline combining:

1. **PRISMA 2020 Systematic Review & Three-Level Meta-Analysis**: Structured literature retrieval via OpenAlex (`filter` + `select` only), screening logs, effect-size extraction, cluster-robust variance estimation (CR2), heterogeneity diagnostics, publication-bias tests, and leave-one-study-out sensitivity checks.
2. **Public Macro Open-Data Integration & Panel Validation**: Cross-level merging of study-level estimates with UN E-Government Knowledgebase (EKAP) indicators (2003–2026) and Worldwide Governance Indicators (WGI 2026 Update, covering 1996–2025), alongside two-way fixed-effects panel checks.
3. **Single-Source Multi-Format Manuscript Build**: Quarto (`manuscript/manuscript.qmd`) dynamically reads audited tables and figures from `audited_outputs/` to generate journal-specific LaTeX (`.tex`), Word (`.docx`), and preprint PDF outputs.

## Folder Layout

- Root files hold `GEMINI.md`, `.gitignore`, `CITATION.cff`, `LICENSE`, and Python/R dependency locks (`requirements.txt`, `renv.lock`).
- `config/` keeps YAML search rules, date bounds, pilot flags, and PICOS screening criteria outside code.
- `protocol/` and `literature/` store preregistration drafts, screening records, and extracted effect sizes while excluding copyrighted PDFs from Git.
- `data/` separates raw downloads (`data/raw/`) from processed analytic tables (`data/processed/`), ignored in Git and shared as frozen release snapshots.
- `src/`, `scripts/`, and `tests/` house numbered Python/R steps, metadata toggles, AI-style checks, and unit tests.
- `audited_outputs/` stores final 300 DPI figures and summary CSV tables read by `manuscript/` Quarto builds.

## Setup and Run Steps

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
Rscript -e "renv::restore()"
export OPENALEX_API_KEY="your_token"
python3 src/01_fetch_literature_macro.py && Rscript src/02_run_3level_meta.R
python3 -m unittest discover -s tests -v && quarto render manuscript/manuscript.qmd
```

## Public Sources and Archiving

- **UN E-Government Survey / EKAP**: Digital-government indicators (EGDI, OSI, TII, HCI, EPI) across 193 UN Member States (2003–2026) retrieved from `https://ekap.desa.un.org/`.
- **Worldwide Governance Indicators (WGI)**: Six composite governance dimensions (standard statistical units and 0–100 scores, 1996–2025) from *Worldwide Governance Indicators, 2026 Update, World Bank (`https://www.govindicators.org`)*.
- **Frozen Snapshot Reproduction**: Because live APIs update continuously, attach frozen processed Parquet/CSV files to a tagged GitHub Release or Zenodo archive for exact numerical reproduction.
- **Double-Blind Anonymization**: Keep double-blind submission builds free of author identifiers by running `python3 scripts/apply_submission_metadata.py` before rendering submission files.
