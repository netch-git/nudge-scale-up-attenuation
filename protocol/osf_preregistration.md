# OSF Pre-Registration Protocol (Generalized Systematic Review / Meta-Analysis)

**Title**: Choice Architecture Effectiveness and Scale-Up Attenuation: A Publication-Bias-Adjusted Multilevel Meta-Analysis Integrated with Household Energy Consumption Panels

**Author**: Koichi Yamane (Independent Researcher, Japan; ORCID: 0009-0007-8227-5727)  
**Registration Date**: Before executing the 2022–2026 extension screening and macro-panel integration (target freeze: 2026-12)  
**Repository**: `https://github.com/netch-git/nudge-scale-up-attenuation`  
**Base Protocol**: PRISMA 2020 (Page et al., 2021)

---

## 1. Research Questions and Hypotheses

- **RQ1 (Intervention Taxonomy and Publication Bias)**: After simultaneously accounting for multilevel effect-size dependency and publication selection bias, which intervention categories (*Information*, *Assistance*, *Structure*) retain positive residual effectiveness?
  - **H1**: After bias adjustment (PET-PEESE, Vevea–Hedges selection model, and RoBMA), *Information* nudges converge toward zero, whereas *Structure* interventions (e.g., green defaults) retain a small-to-moderate positive effect.
- **RQ2 (Scale-Up Attenuation / Voltage Drop)**: To what extent do sample size ($\log N$) and implementation context (`academic_pilot` vs. `large_scale_government_or_utility`) attenuate standardized behavioral effect sizes?
  - **H2**: Larger samples and large-scale government/utility trials exhibit significantly smaller standardized effects than smaller academic pilot studies.
- **RQ3 (Macro Household Energy Context)**: Are national household energy consumption structures (Eurostat `nrg_d_hhq`, DOI: `10.2908/nrg_d_hhq`) and macro energy/income indicators (World Bank WDI API v2) associated with heterogeneity in environmental nudge effectiveness?
  - **H3**: The marginal effectiveness of environmental and energy-conservation nudges varies with country-year household fossil-fuel share, heating end-use share, and energy intensity (with an exploratory indicator for post-2022 energy-crisis years).

---

## 2. Data Sources and Search Strategy

1. **Benchmark Replication Dataset (Pre-2022)**:
   - Corrected dataset from Mertens et al. (2022) (`https://osf.io/ubt9a/`, `mhhb_nma_data_corrected.csv`) and reanalysis materials from Maier et al. (2022) (`https://osf.io/svz6e/`).
   - Used strictly for baseline replication and harmonized cross-wave pooling.
2. **PRISMA 2020 Extension Search (2022–2026)**:
   - Primary automated database: **OpenAlex API** (`filter=` + minimal `select=`, never broad `search=`, `publication_year:2022-2026`, `type:article|preprint`, `is_retracted:false`).
   - Structured Boolean clause (maintained externally in `config/search_config.yaml`):
     `("nudge" OR "choice architecture" OR "default option" OR "social norm" OR "behavioral intervention") AND ("energy conservation" OR "electricity" OR "pro-environmental" OR "carbon" OR "recycling") AND ("field experiment" OR "RCT" OR "randomized controlled trial" OR "scale")`
   - Complementary manual discovery (zero-cost): Semantic Scholar, PubMed/PMC, Crossref, arXiv/SocArXiv/PsyArXiv, and backwards/forwards citation chasing.
   - Paid databases (Scopus / Web of Science) are not accessed; this constraint is reported explicitly under Limitations.
3. **Public Macro Energy Panels**:
   - **Eurostat `nrg_d_hhq`** (`https://doi.org/10.2908/nrg_d_hhq`, REST Dissemination API, JSON-stat 2.0, unit `TJ`, 2008–2024+).
   - **World Bank WDI API v2**: `NY.GDP.PCAP.PP.KD`, `EG.USE.ELEC.KH.PC`, `EG.USE.COMM.FO.ZS`, `EG.FEC.RNEW.ZS`, `EG.EGY.PRIM.PP.KD`.

---

## 3. Eligibility Criteria (PICOS)

- **Included**:
  1. Field experiments, randomized controlled trials (RCTs), or large-scale administrative/utility trials published 2022–2026 (extension wave) or present in the corrected benchmark dataset.
  2. Observed behavioral outcomes (e.g., kWh reduction, green-tariff uptake, emissions, recycling weight/rate, water use).
  3. Sufficient statistical reporting to compute standardized mean difference (Hedges' *g*), sampling variance, and sample size *N*.
  4. Verified non-retracted DOI (checked via Crossref `update-to` and OpenAlex `is_retracted`).
- **Excluded**:
  1. Hypothetical choices, stated-preference vignettes, or self-reported environmental intentions without observed behavior.
  2. Duplicate reports of the same experimental cohort (retaining the most complete peer-reviewed report).
  3. Non-convertible statistics or missing sample size *N*.
  4. Retracted publications.

---

## 4. Single-Author Extraction and Reliability Protocol

Because this study is conducted by a solo researcher:
1. Screening candidates from OpenAlex are screened using rule-based/AI-assisted pre-triage followed by full human inspection of every included record.
2. Each extracted statistic in `literature/extension_coded_studies.csv` must include a verbatim `source_quote_and_locator` (page, table, column) conforming to `protocol/coding_schema.csv`. Missing data are coded `NA`, never imputed.
3. After a minimum 14-day washout period, a random subset (minimum 25%, or 100% if $k_{\text{ext}} \le 40$) is independently re-coded with `coding_pass = pass2_recheck` to compute intra-rater Cohen's $\kappa$ (target $\ge 0.80$) for categorical moderators (`intervention_type`, `trial_context`, `domain`) and ICC / Pearson *r* for effect sizes and *N*.

---

## 5. Statistical Analysis Plan

All scripts execute deterministically with `seed = 20261223`.

1. **Effect Size Harmonization**:
   - All effects are converted to **Hedges' *g*** using exact bias correction $J(df) = 1 - 3 / (4\,df - 1)$ and oriented so positive values denote pro-environmental / policy-target behavior change.
   - Binary choice shares use the Hasselblad–Hedges / Chinn (2000) log-odds conversion $d = (\sqrt{3}/\pi) \ln(\text{OR})$ with 0.5 continuity correction when cell counts equal zero.
2. **Primary Three-Level Model (RQ1)**:
   - `metafor::rma.mv(hedges_g, vi_g, random = ~ 1 | study_id / effect_id, method = "REML")` with `clubSandwich::coef_test(vcov = "CR2")`.
   - Report $Q$, $\tau^2_{\text{level3}}$, $\tau^2_{\text{level2}}$, multilevel $I^2$, and 95% prediction intervals.
3. **Publication Bias Adjustments (RQ1)**:
   - Contour-enhanced funnel plots ($p < .01, .05, .10$).
   - Multilevel Egger / PET-PEESE meta-regression with CR2 SEs.
   - Vevea–Hedges (1995) step-function selection model (`metafor::selmodel`, steps `0.025, 0.05, 0.50, 1.00`).
   - **RoBMA** (Maier et al., 2023) fitted to the single most-precise estimate per study (replicating Maier et al., 2022) to obtain model-averaged posterior effect sizes and Bayes factors ($\text{BF}_{10}$, $\text{BF}_{01}$, $\text{BF}_{\text{pb}}$).
4. **Scale-Up Attenuation (RQ2)**:
   - CR2 multilevel meta-regressions with $\log(N)$, `trial_context`, and `intervention_type × log(N)`.
   - Sensitivity checks: `Environment`-only subset, outlier-trimmed ($|g| \le 3$), and study-level leave-one-out analysis.
5. **Macro Panel Moderation (RQ3)**:
   - Merge study `(iso3_country_code, data_collection_year)` to Eurostat `nrg_d_hhq` and World Bank WDI v2 with lag fallback `0, -1, -2` years.
   - Test moderators separately and jointly with study-level CR2 SEs and country-clustered sensitivity SEs.

---

## 6. Inference Criteria and Deviations

- Exploratory analyses (e.g., post-2022 energy crisis dummy interactions) and any deviations from this pre-registration will be labeled transparently in the final manuscript.
- Generative AI use (code drafting, triage assistance, prose copy-audit) will be disclosed in the journal's dedicated Generative AI Declaration statement.
