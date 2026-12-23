# Deep Research & Hands-On Extraction Prompt Playbook

本ファイルは、Antigravity の使用量（USAGE）を節約しつつ、**2022–2026年の環境・省エネ分野フィールドRCTの網羅的探索と厳密なコーディング（ハルシネーションゼロ）**を、ユーザー自身の **Deep Research（Gemini / ChatGPT / Perplexity 等）＋ Google AI Studio / NotebookLM** で進めるためのコピペ用プロンプト集です。

---

## 全体ワークフロー（最短ルート）

1. **OSF事前登録**（任意だが推奨）：`protocol/osf_preregistration.md` を OSF に登録し、登録URLを控える。
2. **Colab ステップ 4 を実行**：OpenAlex から `literature/prisma_screening_candidates.csv` を自動取得・ダウンロード。
3. **本ファイルの Prompt 1（Deep Research）** で、OpenAlex の取りこぼし（政府ナッジユニット報告書、行政・電力会社の大規模RCT、2022–2026年プレプリント・査読論文）を補完探索する。
4. **本ファイルの Prompt 2（全文PDF → CSV抽出）** を使い、採択候補のOA PDFまたは全文テキストから `protocol/coding_schema.csv` 準拠の CSV 行を生成し、**原文引用・ページ/表番号（`source_quote_and_locator`）を必ず本人が目視照合**したうえで `literature/extension_coded_studies.csv` に保存する。
5. **2週間後、Prompt 3（再コーディング一致率監査）** で `coding_pass = pass2_recheck` 行を作成・追記する。
6. **Colab ステップ 6〜9** で CSV をアップロードし、DOI実在/撤回監査 → 統合データ作成 → R多層メタ分析（`metafor` + `clubSandwich` + `RoBMA`）→ 図表・原稿の自動更新＆匿名/プレプリント両ビルドを実行する。

---

## Prompt 1: 2022–2026年 環境・省エネ「フィールドRCT」網羅探索（Deep Research 用）

> **推奨ツール**: Gemini Deep Research / ChatGPT Deep Research / Perplexity Pro Research  
> **目的**: 2022年1月〜2026年12月に公開された、**実測行動指標**を持つ選択アーキテクチャ（ナッジ）のフィールド実験・行政/公益事業者の大規模RCTを発見し、**実在確認できるDOI付きリスト**を作成する。

```text
You are conducting a PRISMA 2020-compliant literature discovery for an academic meta-analysis titled:
"Choice Architecture Effectiveness and Scale-Up Attenuation: A Publication-Bias-Adjusted Multilevel Meta-Analysis Integrated with Household Energy Consumption Panels."

Task:
Find peer-reviewed journal articles and serious working papers (NBER, SSRN, SocArXiv, PsyArXiv, arXiv, Behavioural Insights Team / Office of Evaluation Sciences reports) published between January 2022 and December 2026 that report NEW randomized controlled trials (RCTs) or field experiments testing choice architecture / nudge interventions on observed environmental or household energy behaviors.

Strict Inclusion Criteria:
1. Intervention type must map to Mertens et al. (2022):
   - Information (social norm home energy reports, eco-feedback, smart-meter messaging, carbon labels, framing)
   - Assistance (commitment devices, implementation intentions, reminders, goal setting, simplified choice aids)
   - Structure (green-electricity opt-out defaults, thermostat defaults, physical choice redesign, automated settings)
2. Outcome MUST be an OBSERVED behavioral outcome (e.g., kWh/gas/water consumption, green tariff uptake %, carbon footprint of real purchases, verified recycling weight/rate).
3. Exclude hypothetical choice surveys, stated-preference vignettes, online-only intention questionnaires, review papers without new RCT estimates, and pre-2022 studies already in Mertens et al. (2022).
4. Include BOTH small/medium academic field pilots (N < 1,000) AND large-scale government, municipal, or electric utility RCTs (N >= 1,000 to N > 100,000), especially from Europe (for Eurostat nrg_d_hhq linkage), North America, Japan, and other OECD countries.

Zero-Hallucination Rules (MANDATORY):
- Provide ONLY studies whose existence you can verify with an exact live URL or DOI (e.g., https://doi.org/...).
- If you cannot verify a DOI, mark it as `NO_DOI_VERIFY_URL` and include the exact publisher/repository URL.
- NEVER fabricate author names, years, sample sizes, or effect sizes. If a statistic is not explicitly visible in your retrieved source, write `NA`.

Output Format:
Return a single Markdown table with these exact columns:
| study_id | first_author | pub_year | doi_or_url | journal_or_source | country_iso3 | data_collection_year | intervention_type | nudge_mechanism | trial_context | observed_outcome | sample_size_n | reported_effect_snippet | source_check_note |

After the table, list:
1. Any government nudge unit or utility mega-trials (2022-2026) that specifically report null or attenuated effects (to reduce publication bias!).
2. Exact search terms and databases you checked.
```

> **重要ポイント**：上記プロンプトで得た候補は、そのまま信じず必ず Colab の `src/02_audit_dois_and_retractions.py`（Crossref + OpenAlex API 照合）に通してください。

---

## Prompt 2: 採択論文 PDF → `extension_coded_studies.csv` 厳密抽出（全文検証用）

> **推奨ツール**: Google AI Studio（PDF添付） / NotebookLM / Gemini（1〜3本ずつ丁寧に投入）  
> **目的**: 採択した1本（または少数本）のフルテキストPDFから、推測を一切排除して `protocol/coding_schema.csv` の31列を厳密に抽出する。

```text
You are a meticulous meta-analysis data extractor. Extract ONLY explicitly reported empirical statistics from the attached paper PDF(s) into a single valid CSV row per independent treatment-vs-control contrast (matching the exact 31-column header below).

CSV Header (exact order):
study_id,doi,first_author,pub_year,data_collection_year,iso3_country_code,domain,intervention_type,nudge_mechanism,trial_context,implementer_type,outcome_description,outcome_metric,sample_size_n,n_treatment,n_control,m_treatment,sd_treatment,m_control,sd_control,prop_treatment,prop_control,alt_stat_type,alt_stat_value,direction_positive_beneficial,cluster_randomized,design_effect_icc,source_quote_and_locator,retraction_status,coding_pass,notes

Coding Rules:
1. `study_id`: lowercase surname + year + suffix if multiple contrasts (e.g., `schmidt_2024_a`, `schmidt_2024_b`).
2. `doi`: normalized DOI without `https://doi.org/` prefix.
3. `data_collection_year`: exact integer year the field experiment ran (if multi-year, enter the midpoint year and record full range in `notes`).
4. `iso3_country_code`: 3-letter ISO code (`DEU`, `GBR`, `FRA`, `NLD`, `USA`, `JPN`, etc.). Multi-country pooled sample -> `MULTI`.
5. `domain`: usually `Environment` (allowed: `Environment`, `Health`, `Food`, `Finance`, `Prosocial`, `Other`).
6. `intervention_type`: strictly one of `Information`, `Assistance`, or `Structure` (Mertens et al., 2022 taxonomy).
7. `trial_context`: `academic_pilot` (small/medium researcher-run trial) or `large_scale_government_or_utility` (field RCT run with government agency, municipality, nudge unit, or utility/firm at scale).
8. `outcome_metric`: one of `continuous_kwh`, `continuous_other`, `binary_choice`, `rate_proportion`, `emissions_co2`, `recycling_weight`.
9. Extract RAW statistics whenever available:
   - Continuous outcomes -> `n_treatment,n_control,m_treatment,sd_treatment,m_control,sd_control`.
   - Binary/proportion outcomes -> `n_treatment,n_control,prop_treatment,prop_control` (as decimals 0 to 1, NOT percentages).
   - If only regression/test stats are reported -> put `NA` for missing raw columns and populate `alt_stat_type` (`t`, `F`, `d`, `g`, `log_or`, `odds_ratio`, or `r`) and `alt_stat_value`.
   - NEVER guess SD from range/IQR silently; if converting SE to SD (`SD = SE * sqrt(n)`), explicitly document the exact formula in `notes`.
10. `direction_positive_beneficial`: `1` if higher numeric value = desirable pro-environmental change (e.g., kWh saved, recycling %, green tariff chosen); `-1` if higher numeric value = worse outcome (e.g., raw kWh consumed where treatment lowers consumption).
11. `cluster_randomized`: `1` if randomized at neighborhood/building/municipality/school level; `0` if individual/household level. Put ICC in `design_effect_icc` (else `NA`).
12. `source_quote_and_locator`: MANDATORY verbatim quote + exact locator (e.g., `"Table 2, p. 9, Col. (3): ITT = -1.82 kWh/day (SE = 0.41), N = 12,450"`).
13. `retraction_status`: set `clean` initially (verified automatically by script later).
14. `coding_pass`: `pass1`.
15. Quote any field containing commas inside double quotes `"..."`.

Output:
1. First output the raw CSV block (NO markdown formatting errors, exact 31 columns).
2. Below the CSV, list a 3-bullet "Verification Checklist for Human Auditor" highlighting which table/page numbers I should visually double-check first, plus any ambiguities (e.g., attrition, baseline adjustment, multiple arms sharing a control group).
```

---

## Prompt 3: 単著 2週間後再コーディング一致率監査（`pass2_recheck` ブラインド用）

> **目的**: 個人単著の査読対策（`protocol/proposal.md` §6）として、初回コーディング（`pass1`）から14日以上空けて、**効果量と分類を隠した状態で再コーディング**し、`src/04_prepare_integrated_dataset.py` に自動投入して Cohen's $\kappa$・ICC を算出する。

```text
Prepare a blind intra-rater reliability worksheet (pass2_recheck) for the following list of included study DOIs / PDFs.
Do NOT show or reference any previous pass1 coding values.

For each study attached below, independently code these columns strictly from the original PDF using protocol/coding_schema.csv rules:
study_id,doi,first_author,pub_year,data_collection_year,iso3_country_code,domain,intervention_type,nudge_mechanism,trial_context,implementer_type,outcome_description,outcome_metric,sample_size_n,n_treatment,n_control,m_treatment,sd_treatment,m_control,sd_control,prop_treatment,prop_control,alt_stat_type,alt_stat_value,direction_positive_beneficial,cluster_randomized,design_effect_icc,source_quote_and_locator,retraction_status,coding_pass,notes

Set `coding_pass` to `pass2_recheck` for every row. Keep `study_id` identical to the list below so the Python script can pair pass1 and pass2_recheck automatically. Mark any uncertain cell as `NA` rather than guessing.
```

> **使い方**: 生成された `pass2_recheck` 行を（`pass1` 行を削除せず）`literature/extension_coded_studies.csv` の末尾に追記します。`src/04_prepare_integrated_dataset.py` は自動で `pass1` と `pass2_recheck` を突合し、`audited_outputs/tables/coding_reliability.csv` を出力し、メタ分析本体には `pass1` のみを使って重複投入を防ぎます。

---

## Prompt 4: 投稿直前 ジャーナル最新規定チェック（Deep Research 用）

> **目的**: 投稿直前に *Energy Policy* / *Journal of Environmental Psychology* / *JBEE* の最新 Author Guidelines を確認し、APC 0円オプション・AI開示文・語数上限のズレがないかを最終確認する。

```text
Check the CURRENT official Elsevier Guide for Authors pages (2026) for:
1. Energy Policy
2. Journal of Environmental Psychology
3. Journal of Behavioral and Experimental Economics

Verify and summarize in a comparison table with official source URLs:
- Subscription (Zero-APC hybrid) option availability and exact submission step label
- Word limit (main text, abstract)
- Highlights requirement (number of bullets, max characters per bullet including spaces)
- Peer review model (double-anonymized requirements, separate title page rules)
- Reference style (Harvard/APA 7th/Numbered)
- Exact required wording/placement for "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process"
- Data availability statement requirements

Flag any discrepancy against our current submission settings (Abstract <= 250 words, 4 Highlights <= 85 chars each, APA 7th author-date, double-anonymous).
```
