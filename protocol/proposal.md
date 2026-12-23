# 研究テーマ提案シート：選択アーキテクチャ（ナッジ）の実効性と「スケールアップ時の効果減衰」

* **ID**: `007`
* **作成日**: 2026年12月23日
* **ステータス**: `spun-out`（個別リポジトリ移行完了）
* **スピンアウト先リポジトリ**: [`netch-git/nudge-scale-up-attenuation`](https://github.com/netch-git/nudge-scale-up-attenuation)
* **前提条件**: **追加アンケート・独自実験・有料DBは一切不要**（0円運用可能な出版バイアス補正付き多層メタ分析＋家庭エネルギー消費パネル統合検証）
* **基本ルール**: [`netch-git/paper-template`](https://github.com/netch-git/paper-template) 準拠

---

## 1. 仮タイトルと投稿候補ジャーナル（個人単著・追加費用0円前提）

* **仮タイトル（日本語）**：選択アーキテクチャ（ナッジ）の実効性と「スケールアップ時の効果減衰」：出版バイアス補正付き多層メタ分析と家庭エネルギー消費パネルの統合検証
* **仮タイトル（英語）**：*Choice Architecture Effectiveness and Scale-Up Attenuation: A Publication-Bias-Adjusted Multilevel Meta-Analysis Integrated with Household Energy Consumption Panels*

| ジャーナル名（出版社） | 方法論・スコープ適合性 | 出版形態・APC目安 |
| :--- | :--- | :--- |
| **Journal of Environmental Psychology** / **Energy Policy**（Elsevier） | 省エネ・環境配慮行動に対する情報提供・デフォルト設定・社会的規範介入の実効性と政策設計を評価する研究と適合する。 | **ハイブリッド**（購読型は **APC 0円**） |
| **Journal of Behavioral and Experimental Economics**（Elsevier） | ナッジの出版バイアス議論（Mertens et al., 2022 vs. Maier et al., 2022）および大規模実装時の効果減衰（DellaVigna & Linos, 2022）を扱う再現・再検証論文が掲載されやすい誌面。 | **ハイブリッド**（購読型は **APC 0円**） |
| **Journal of Public Policy**（Cambridge University Press） | 行動公共政策の実装スケールと行政コスト対効果を検証する研究に適している。 | **ハイブリッド**（購読型は **APC 0円**） |

（※APCや最新のOA規定・AI利用開示ポリシーは投稿前に各誌の公式Author Guidelinesで確認すること。）

---

## 2. 新規性・リサーチギャップ、RQと仮説モデル

### リサーチギャップと新規性
1. **「出版バイアス補正」と「実装規模（Scale-up）」の分離不足**：Mertens et al. (2022) は選択アーキテクチャの全体効果を $d = 0.43$ と推定した一方、Maier et al. (2022) はロバスト・ベイズ・メタ分析（RoBMA）で出版バイアスを補正すると全体効果の証拠が消失すると反論した。さらに政府ナッジユニットの大規模RCTを分析した DellaVigna & Linos (2022) は、学術論文サンプル（平均8.7パーセントポイント）に対し行政の大規模試験では平均1.4パーセントポイントへ減衰することを示している。
2. **マクロ環境変化（エネルギー価格・省エネ圧力）との未統合**：既存の再分析は介入研究内部の統計補正に留まっており、2022年以降のエネルギー危機・家庭エネルギー消費水準の変化（Eurostat `nrg_d_hhq` や World Bank WDI）と突合して「どのようなマクロ文脈で環境・省エネナッジが維持または消失するか」を検証する視点が抜けている。

### リサーチクエスチョン（RQ）
* **RQ1（介入類型とバイアス補正）**：出版バイアスと多層依存性を同時調整した場合、情報提供（Information）・支援（Assistance）・構造変更/デフォルト（Structure）の3類型のうち、どの介入に正の残存効果が認められるか。
* **RQ2（規模による効果減衰）**：標本サイズ $N$ および実装主体（研究室・小規模フィールド vs. 行政ナッジユニット等の大規模RCT）は、環境・省エネ・公共分野の効果量をどの程度減衰させるか。
* **RQ3（エネルギー文脈との交互作用）**：各研究実施国の家庭最終エネルギー消費構造（Eurostat `nrg_d_hhq`）および経済・インフラ指標（World Bank WDI）は、環境ナッジの効果量異質性と関連するか。

### 主要仮説
* **H1**：出版バイアス補正後、情報提供型ナッジの効果はほぼゼロへ収束する一方、デフォルト設定など構造変更型（Structure）は小〜中程度の正の効果を維持する。
* **H2**：標本規模が大きい大規模行政RCTほど、小規模学術RCTと比較して効果量が有意に小さくなる（電圧降下 / voltage drop）。
* **H3**：家庭エネルギー消費のコスト・化石燃料依存が高い国・年では、エネルギー節約を促す情報介入の限界効果が変化する。

---

## 3. オープンデータ × メタ分析のデータ設計

### オープンデータ（すべて無料公開・API/CSV取得可）

※URL実在確認日：`2026-12-23`（個別リポジトリ移行後の本解析時に最新版の取得日を記録）

| データセット名（提供機関） | 識別子 / 公式参照 | 観測単位・収録期間・主要変数 |
| :--- | :--- | :--- |
| **Eurostat: Households energy consumption – quantities (`nrg_d_hhq`)** | [Eurostat Data Browser – `nrg_d_hhq`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_d_hhq)（DOI: [`10.2908/nrg_d_hhq`](https://doi.org/10.2908/nrg_d_hhq)） | 欧州各国の年次家庭エネルギー消費量（2010–2024年、2026年9月更新）。用途別（暖房・給湯・調理・家電）および燃料別（ガス・電力・再エネ等）の消費量。 |
| **World Bank: World Development Indicators（WDI API v2）** | [World Bank Indicators API Documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) / [World Bank Open Data](https://data.worldbank.org/) | 世界各国の年次マクロ指標（API v2 経由で認証不要・直接JSON取得可）。環境・エネルギー・所得水準のベースライン統制変数として利用。 |
| **OSF 公開済みメタ分析データ（ベンチマーク）** | Maier et al. (2022) 再解析データ・コード：[osf.io/svz6e/](https://osf.io/svz6e/) ／ Mertens et al. (2022) 元データ：[osf.io/ubt9a/](https://osf.io/ubt9a/) | 既存選択アーキテクチャ・メタ分析の公開データセットと再現コード。ベンチマーク再現後、2022–2026年の環境・省エネRCTを追加拡張。 |

### メタ分析設計（PRISMA 2020準拠・0円運用）
* **検索データベース**：OpenAlex API（`filter=` と `select=` の構造化クエリおよび環境変数 `OPENALEX_API_KEY` を前提）、Semantic Scholar、PubMed/PMC、Crossref、arXiv/SocArXiv/PsyArXiv（有料DB非アクセスによる制約は Limitations に明記）。
* **英語検索クエリ例**：
  ```text
  ("nudge" OR "choice architecture" OR "default option" OR "social norm" OR "behavioral intervention")
  AND
  ("energy conservation" OR "electricity" OR "pro-environmental" OR "carbon" OR "recycling")
  AND
  ("field experiment" OR "RCT" OR "randomized controlled trial" OR "scale")
  ```
* **組み入れ基準**：(1) 2010–2026年公表のフィールド実験・RCT・大規模行政トライアル、(2) 実測行動指標（kWh削減量、選択率、排出量等）を測定、(3) 効果量（Cohen's $d$ / Hedges' $g$ / パーセントポイント差）と標本サイズ $N$ が報告されていること。
* **除外基準**：仮想選択・意図のみの調査、自己報告の環境意識アンケートのみ、効果量変換不可の文献、同一試験の重複報告。

---

## 4. 統計解析プロトコル（Python / R 再現設計・Colab CPU対応）

1. **ベンチマーク再現と拡張統合（R `metafor` + `clubSandwich` + `RoBMA`）**
   * まず Maier et al. (2022) の公開データ（OSF）で多層モデルと出版バイアス補正を再現確認し、そのうえで2022–2026年の新規フィールドRCTを追加して再推定する。
   * 効果量を Hedges' $g$ に統一し、介入類型（`Information` / `Structure` / `Assistance`）と領域（特に Environment）別に REML 推定＋CR2 クラスタ頑健分散推定（RVE）を実施。
   * 異質性指標として $Q$ 検定、水準別 $I^2$、95%予測区間を報告し、Leave-one-out 感度分析を行う。
2. **出版バイアス・規模減衰の同時検定**
   * Contour-enhanced Funnel Plot、多層 Egger 検定、Selection Model（Vevea-Hedges）、および RoBMA（モデル平均によるバイアス・異質性・効果の同時ベイズ推論）を適用。
   * $\log(N)$ および `trial_context`（学術パイロット vs. 大規模行政・事業者実装）をメタ回帰に投入し、スケールアップ時の効果減衰曲線を推定（クラスター標準誤差および頑健性チェックを併記）。
3. **マクロ環境指標との結合**
   * 欧州研究は Eurostat `nrg_d_hhq` の該当国・年データ、その他地域は World Bank WDI の対応指標と結合し、国レベルのエネルギー消費構造と効果量の関係を検証（クラスター標準誤差および感度・頑健性チェックを併記）。

---

## 5. 裏取り済みの主要先行研究（APA第7版準拠）

1. DellaVigna, S., & Linos, E. (2022). RCTs to scale: Comprehensive evidence from two nudge units. *Econometrica*, *90*(1), 81–116. https://doi.org/10.3982/ECTA18709
2. Maier, M., Bartoš, F., Stanley, T. D., Shanks, D. R., Harris, A. J. L., & Wagenmakers, E.-J. (2022). No evidence for nudging after adjusting for publication bias. *Proceedings of the National Academy of Sciences*, *119*(31), e2200300119. https://doi.org/10.1073/pnas.2200300119
3. Mertens, S., Herberz, M., Hahnel, U. J. J., & Brosch, T. (2022). The effectiveness of nudging: A meta-analysis of choice architecture interventions across behavioral domains. *Proceedings of the National Academy of Sciences*, *119*(1), e2107346118. https://doi.org/10.1073/pnas.2107346118（※2022年5月4日付の Correction あり：https://doi.org/10.1073/pnas.2204059119）

---

## 6. 想定される査読者の指摘と事前対策

* **「Mertens et al. (2022) と Maier et al. (2022) の論争の単なる焼き直しではないか？」**
  → 既存データセットは再現ベンチマークに限定し、①2022–2026年の新規環境・省エネRCTの追加、②実装規模（$\log N$・行政 vs. 学術）による減衰検定、③Eurostat/WDIマクロ指標との結合の3点を明確な新規貢献として立てる。
* **「多層構造と出版バイアス補正を同時に扱う統計的難度（RoBMAの計算制約）」**
  → Maier et al. (2022) の方針と同様に、①研究ごとに最も精度の高い代表効果量1件を抽出した RoBMA と、②全効果量を用いた3水準クラスタ頑健 Selection Model / PET-PEESE の両方を併記して結論の頑健性を確認する。
* **「個人単著での追加文献スクリーニングの信頼性」**
  → OSFで追加検索式とコーディング基準を事前登録し、AI補助の一次判定＋著者本人の全件目視確認＋2週間間隔の再コーディング一致率（Intra-rater reliability）を報告する。AI利用範囲は投稿誌のポリシーに沿って簡潔に開示する。

---

## 7. 最初の一歩（今週着手できる3ステップ）

- [ ] **OSF公開データの疎通確認**：`osf.io/svz6e/` と Eurostat `nrg_d_hhq`・World Bank API v2 をダウンロードし、国×年コードでの結合構造を確認する。
- [ ] **新規RCTの試験抽出（15–20本）**：OpenAlex APIで上記クエリ（2022–2026年・環境/省エネ分野）を回し、実測行動指標を持つRCTが何件確保できるかを見積もる。
- [ ] **バイアス補正・減衰グラフの試作**：既存データに対して $\log(N)$ と効果量の関係（Funnel/Meta-regressionプロット）を1枚描画し、研究仮説の方向性を事前確認する。
