# Hands-On Submission Runbook (`nudge-scale-up-attenuation`)

Antigravity の USAGE を温存しながら、**Deep Research（手動）＋ Google Colab（R/Python実行）＋ GitHub自動同期** で投稿直前まで完結させる手順書です。

---

## Step 1: Colab Secrets を事前登録（初回1回・約2分）
1. GitHub 上の [`notebooks/colab_full_pipeline.ipynb`](https://colab.research.google.com/github/netch-git/nudge-scale-up-attenuation/blob/main/notebooks/colab_full_pipeline.ipynb) を **Open in Colab** で開く。
2. 左メニューの **鍵アイコン（Secrets）** に以下を登録（ノートブックアクセス ON）：
   - `OPENALEX_API_KEY`（必須）
   - `CROSSREF_MAILTO`（任意・推奨：連絡先メールアドレス）
   - `GITHUB_TOKEN`（任意：Colabから結果をGitHubへ直接pushしたい場合のみ）

## Step 2: OSF 事前登録（任意・推奨・約10分）
- `protocol/osf_preregistration.md` の内容を OSF Registries（Generalized Systematic Review）に登録し、取得した登録URLを `manuscript/title_page.md` の Pre-registration 欄に記入する。

## Step 3: Colab 前半を実行（データ取得・候補出力・約5分）
- Cell 1〜5 を実行：
  - Google Drive 上へリポジトリをクローン/同期
  - `metafor` / `clubSandwich` / `RoBMA` を Drive キャッシュへ初回インストール（2回目以降は高速）
  - 単体テスト & 引用DOI撤回監査
  - OpenAlex `full` 検索 → `literature/prisma_screening_candidates.csv` 出力
  - OSF ベンチマーク（`ubt9a` / `svz6e`）・Eurostat `nrg_d_hhq`・World Bank WDI v2 取得

## Step 4: Deep Research & 厳密コーディング（ハンズオン）
- `protocol/deep_research_prompts.md` の **Prompt 1** で 2022–2026年の環境・省エネフィールドRCTを補完探索。
- 採択候補PDFに **Prompt 2** を適用し、`source_quote_and_locator` を本人が目視確認して `literature/extension_coded_studies.csv` に保存。
- （2週間後推奨）**Prompt 3** で `coding_pass = pass2_recheck` 行を追記し、単著再コーディング一致率（Cohen's $\kappa$ / ICC）を確定。

> ※ まず既存ベンチマーク（Mertens/Maier 2022）＋マクロパネルだけで先行テストしたい場合、`extension_coded_studies.csv` がヘッダーのみの状態でも Step 5 をそのまま最後まで実行できます。

## Step 5: Colab 後半を実行（全統計解析・図表・原稿自動生成）
- Cell 6 で `extension_coded_studies.csv` をアップロードし、DOI実在/撤回監査（`--fail-on-unverified`）を通す。
- Cell 7〜9 を実行：
  - 統合パネル構築 & `coding_reliability.csv` 算出
  - `src/05_run_multilevel_meta.R`（3水準REML + CR2 RVE + Vevea-Hedges + `RoBMA` + RQ2 + RQ3 + LOO + 300 DPI図4枚）
  - `scripts/populate_manuscript_tables.py` で `manuscript/manuscript.qmd` に監査済み表・図を自動挿入
  - `scripts/build_submission.py` で `Manuscript_Anonymized.{docx,tex}` と `Manuscript_Preprint.{docx,tex}` を出力
  - `ENABLE_GITHUB_PUSH = True` にして `audited_outputs/` と更新済み原稿を GitHub へ push（または `audited_outputs_submission_bundle.zip` をダウンロード）

## Step 6: 投稿直前最終チェック（約15分）
- `protocol/deep_research_prompts.md` の **Prompt 4** で投稿誌（*Energy Policy* / *Journal of Environmental Psychology*）の最新ガイドラインを再確認。
- Discussion・Highlights（4項目・各85文字以内）に Colab で確定した実測値を反映し、`python3 scripts/audit_manuscript.py --blind` が PASS することを確認。
- Elsevier Editorial Manager へアップロード：
  - **Title Page**（非匿名）：`manuscript/title_page.md`
  - **Cover Letter**：`manuscript/cover_letter.md`
  - **Highlights**：`manuscript/highlights.md`
  - **Anonymized Manuscript**：`manuscript/_output/Manuscript_Anonymized.docx`（または `.tex`）
  - **Figures**（300 DPI）：`audited_outputs/figures/fig1..fig4.png`
  - **APC選択**：購読型（Subscription / Traditional publishing = **0円**）を選択。
