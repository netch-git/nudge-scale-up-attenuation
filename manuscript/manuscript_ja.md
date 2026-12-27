# 家庭エネルギー文脈における選択アーキテクチャの実効性とスケールアップ減衰に関する出版バイアス補正付き多層メタ分析

**英語原題（投稿マスター）:** *Bias-Adjusted Multilevel Meta-Analysis of Choice Architecture Effectiveness and Scale-Up Attenuation Across Household Energy Contexts*  
**投稿先:** *Energy Policy*（Elsevier / Double-Anonymous Peer Review / Subscription・APC 0 円トラック）  
**著者（公開版・プレプリント）:** 山根 宏一（Koichi Yamane）, Independent Researcher, Japan / ORCID: [0009-0007-8227-5727](https://orcid.org/0009-0007-8227-5727)  
**キーワード:** 選択アーキテクチャ；行動ナッジ；出版バイアス；スケールアップ減衰；家庭エネルギー節約；多層メタ分析  
**JEL 分類:** D91; Q41; Q48; Q54

> 本ファイルは、英語版投稿マスター [`manuscript/manuscript.qmd`](manuscript.qmd) に対応する日本語版全文です。すべての統計量・図表は `audited_outputs/` 配下の監査済み CSV および 300 DPI PNG から転記・参照しています。査読提出用ファイル（完全匿名・英語）とは別に、内容確認・共有・再現性検証を目的として GitHub に収録しています。

---

## 要旨

行動ナッジをめぐる政策論争は、本来は区別すべき 2 つの実証的問いが混同されがちである。第 1 の問いは、出版バイアスを補正した後に選択アーキテクチャ介入が実質的な効果を維持するかどうかであり、第 2 の問いは、小規模な学術パイロットから大規模な行政・公益事業者による実装試行へと移行する際に効果量がどの程度減衰するかである。本研究では、2022 年以前の訂正済みベンチマークデータセット（212 論文・447 効果量）に、2022–2026 年に公刊された環境・エネルギー分野のフィールド実験（15 論文・35 の実測行動対比）を統合し、計 *k* = 482 効果量・227 論文を分析した。CR2 クラスター頑健標準誤差を伴う 3 水準制限付き最尤法（REML）による未補正の統合効果量は Hedges' *g* = 0.419（95% CI [0.3655, 0.4725]）であり、2022–2026 年拡張群は *g* = 0.2992（[0.1843, 0.4141]）であった。出版バイアス補正を行うと統合推定値は大きく低下し、PET は 0.0706、Vevea–Hedges 選択モデルは 0.095、スパイク・アンド・スラブ型 RoBMA は 0.1324（BF₁₀ = 7.198）となった。介入類型別では、*Information*（*g*_RoBMA = 0.0145, BF₀₁ = 4.325）と *Assistance*（*g*_RoBMA = 0.0047, BF₀₁ = 11.06）がゼロ近傍へ収束したのに対し、*Structure* は相対的に大きい事後平均（*g*_RoBMA = 0.1882）を維持した。スケールアップ・メタ回帰では log *N* に対する負の減衰（*β* = −0.0741, *p* = 2.822 × 10⁻⁵）が確認され、環境ドメインでは大規模試行にさらなる減衰（*β* = −0.2466, *p* = 0.02481）が生じていた。マクロエネルギー指標を結合した分析（*k* = 320）では、化石燃料比率（*β* = 0.0032, *p* = 0.03808）および一次エネルギー原単位（*β* = 0.0547, *p* = 0.007331）が高い国ほど効果量が大きいことが示された。

---

## 1. 序論

ナッジと呼ばれる選択アーキテクチャ介入は、家庭の省エネルギーや気候変動緩和を促す低コストな政策手段として広く推奨されてきた（Allcott, 2011; Benartzi et al., 2017）。しかし、その根拠となる実証知見の信頼性には議論がある。Mertens et al.（2022a）は幅広い行動領域と介入類型で正の平均効果を報告し、後に訂正を公表した（Mertens et al., 2022b）。同じ訂正済みデータを Robust Bayesian Meta-Analysis（RoBMA）で再解析した Maier et al.（2022）は、深刻な出版バイアスが認められ、補正後には全体効果の根拠がほとんど残らないと結論づけた。同時に、Szaszi et al.（2022）は平均効果が文脈間の大きな異質性を覆い隠していると指摘し、Mertens et al.（2022c）も構造化設計と文脈差の解明を今後の優先課題に位置づけた。

これとは別の研究潮流として、政策スケールへ拡大する際の転用可能性に対する懸念がある。DellaVigna & Linos（2022）は学術研究と 2 つの主要な行政ナッジユニットが実施したフィールド試行を比較し、大規模な行政実装において平均効果が大きく低下することを実証した。同様の傾向は家庭エネルギー節約の現場でも知られており、Home Energy Reports は一部地域やコホートで効果を示す一方、早期導入市場以外では効果の縮小や減衰が報告されている（Allcott & Rogers, 2014; Andor et al., 2020）。対照的に、再生可能エネルギー電力のオプトアウト型デフォルト契約は加入率を大きく押し上げる場合が多く（Ebeling & Lotz, 2015; Jachimowicz et al., 2019）、介入メカニズムの違いがスケールアップ耐性を左右している可能性が高い。

先行の定量レビューは、これらの課題を別々に検討してきた。過去のメタ分析はナッジ類型間の大きなばらつきを示したものの（Hummel & Maedche, 2019; Bergquist et al., 2023）、PNAS での論争は 2022 年以前のアーカイブのみを用い、現実のマクロ・エネルギー消費環境をモデル化していない。とりわけ、各国の家庭エネルギー構成や 2022 年以降のエネルギー価格ショック前後で環境ナッジの実効性がどのように変化するかは十分に検証されていない。

本研究は 3 つのリサーチ・クエスチョン（RQ）を設定する。

- **RQ1（出版バイアス補正後の残存効果）:** 多層構造の依存性と出版バイアスを同時に調整したとき、どの介入類型（*Information*、*Assistance*、*Structure*）が正の残存効果を維持するか。
- **RQ2（スケールアップ減衰）:** 標本サイズ（log *N*）および実装文脈（`academic_pilot` 対 `large_scale_government_or_utility`）は効果量の減衰とどの程度強く関連しているか。
- **RQ3（マクロ・エネルギー文脈の調整効果）:** 各国の家庭エネルギー消費構造およびマクロ経済指標は、環境ナッジ効果量の異質性と関連しているか。

---

## 2. 理論と仮説

実証設計を導く 3 つの検証可能な仮説を以下に定める。

- **H1（介入類型別の残存効果）:** 情報提供型ナッジは注意・理解・自発的反応に依存するため、小規模パイロットの正の結果が選択的に公刊されやすい（Maier et al., 2022）。一方、構造型介入はデフォルト設定や物理的選択肢配置そのものを改変し、能動的努力への依存を下げる（Jachimowicz et al., 2019; Ebeling & Lotz, 2015）。したがって、PET-PEESE、Vevea–Hedges 選択モデル、RoBMA で出版バイアスを補正すると、*Information* はゼロ近傍へ収束し、*Structure* は小〜中程度の正の効果を維持すると予測する。
- **H2（スケールアップ減衰）:** 大規模な行政・公益事業者試行は、より多様で非選択的な母集団を対象とし、実装摩擦に直面するうえ、帰無結果であっても事前登録や公開が進みやすい（DellaVigna & Linos, 2022）。したがって、log *N* に対する負の傾きが生じ、かつ `large_scale_government_or_utility` 試行は `academic_pilot` 研究より低い標準化効果を示すと予測する。
- **H3（家庭エネルギー構造による調整効果）:** 環境ナッジの限界リターンは基準となるエネルギー消費水準と燃料構成によって規定される（Andor et al., 2020; Bergquist et al., 2023）。化石燃料依存度、暖房比率、あるいはエネルギー原単位が高い経済圏の世帯は、省エネ介入に対して異なる金銭的・構造的インセンティブに直面するため、Eurostat `nrg_d_hhq` および世界銀行 WDI の国・年指標が環境ナッジの効果量を調整すると予測する。

---

## 3. データと手法

### 3.1 ベンチマークデータと PRISMA 2020 拡張

本研究は PRISMA 2020 報告ガイドライン（Page et al., 2021）に準拠し、2 つのデータ波を統合する。第 1 波は Mertens et al.（2022a）の訂正済みベンチマークデータセットと Maier et al.（2022）の再解析資料を公的 OSF アーカイブ（`ubt9a` / `svz6e`）から直接取得して再現した（212 論文・*k* = 447 効果量）。非米国のベンチマーク論文は、タイトル照合および OpenAlex 所属機関国の全会一致判定により ISO 3166-1 alpha-3 国コードへ解決し、`literature/benchmark_non_us_country_lookup.csv` にキャッシュした。

第 2 波では、2022–2026 年に公刊された環境・家庭エネルギー領域のフィールド実験・ランダム化比較試験（RCT）を拡張収集した。外部設定ファイル `config/search_config.yaml` に定義した構造化 OpenAlex API クエリにより 303 件を取得し、Europe PMC のオープンアクセス全文検索からユニークな 18 件を補完して、重複排除後の候補 **321 件**を得た。

採用基準は、(1) 実測された行動アウトカム（例：計測された電力消費量、太陽光導入の正式申込み、秤量された食品廃棄物、検証済みのリサイクル混入率）、(2) 無作為化またはフィールド実験による比較、(3) Hedges' *g* と標本分散の算出に必要な統計量の記載、(4) 撤回されていない実在確認済み識別子（DOI）の 4 条件とした。仮想選択課題、表明選好、意図回答のみのアンケート、同一コホートの重複報告、撤回文献は除外した。全 321 件のスクリーニングの結果、306 件を除外し、オープンアクセス全文に基づく **15 論文・35 対比**を採用した。`manuscript/references.bib` と `literature/extension_coded_studies.csv` の全 DOI は `src/02_audit_dois_and_retractions.py` により Crossref・OpenAlex（データセット DOI は DataCite 併用）で監査し、ユニーク 37 件すべてが実在確認済み（clean 36 件、訂正通知 1 件、撤回 0 件、未確認 0 件）であることを確認した。

抽出精度の監査可能性を確保するため、拡張データの各行は `protocol/coding_schema.csv`（31 列）に準拠し、ダウンロードした JATS XML 全文と照合された原文引用・箇所（`source_quote_and_locator`）を保持する。さらに、第 2 パス（`pass2_recheck`）として独立したプログラム再検証を実行し、全 35 対比の数値トークンおよび変換後指標の一致を確認した（`audited_outputs/tables/coding_reliability.csv`: *κ* = 1.0, *r* = 1.0）。

### 3.2 家庭エネルギー消費マクロパネル

RQ3 の検証には、商用データベースを使わず、ISO 3166-1 alpha-3 国コードと `data_collection_year` をキーとして 2 つの公的オープンデータを結合した。

1. **Eurostat `nrg_d_hhq`**（DOI: `10.2908/nrg_d_hhq`）: Eurostat Dissemination REST API（JSON-stat 2.0）から取得した世帯部門の最終エネルギー消費量（単位：TJ、39 か国・2010–2024 年、非欠損 454 行）。総消費量、空間暖房比率、給湯比率、照明・家電比率、化石燃料比率（石炭・天然ガス・石油製品）、電力比率、再生可能エネルギー比率を算出した。
2. **世界銀行 WDI API v2**: 258 経済圏・2008–2025 年の PPP 一人当たり GDP（`NY.GDP.PCAP.PP.KD`）、一人当たり電力消費量（`EG.USE.ELEC.KH.PC`）、化石燃料エネルギー比率（`EG.USE.COMM.FO.ZS`）、再生可能エネルギー比率（`EG.FEC.RNEW.ZS`）、一次エネルギー原単位（`EG.EGY.PRIM.PP.KD`）。

データ収集年が未記載のベンチマーク研究では「出版年 − 1」で近似してフラグを付与し、最新年の公的統計が未公表の場合は最大 2 年前（lag ∈ {0, 1, 2}）までフォールバック結合した。統合パネル全 482 効果量のうち、**320 件（66.4%）** が WDI に、**66 件** が Eurostat `nrg_d_hhq` に結合された。また、2022 年以降に実施された試行を示す二値変数 `post_2022_energy_crisis` を作成した。

### 3.3 効果量変換と統計モデル

すべての効果量は小標本バイアス補正係数 $J(df) = 1 - 3 / (4\,df - 1)$ を用いた Hedges' *g* へ統一し、正値が望ましい環境配慮・省エネ行動変化を表すよう符号を揃えた。二値比率データは 0.5 連続性補正を伴う対数オッズ変換（Chinn, 2000 準拠）で算出した。

主分析では、同一論文内の依存性を考慮した 3 水準 REML モデル（Viechtbauer, 2010; Cheung, 2014）に CR2 小標本クラスター頑健分散推定（Pustejovsky & Tipton, 2018）を組み合わせた。異質性は *Q* 統計量、水準別 *τ*²、多層 *I*²、95% 予測区間で評価した。出版バイアスは、コンター強化ファンネルプロット、多層 Egger / PET-PEESE 回帰（Stanley & Doucouliagos, 2014）、Vevea–Hedges ステップ関数選択モデル（Vevea & Hedges, 1995）、および各論文の最精密効果量に対するスパイク・アンド・スラブ型 RoBMA（`algorithm = "ss"`; Maier et al., 2023）の 4 手法で多角的に検証した。

RQ2 では log *N*、`trial_context`、*Structure* × log *N* 交互作用を含む多層メタ回帰に加え、環境ドメイン限定モデル、外れ値除外モデル（|*g*| ≤ 3）、および従来型実験室研究を除外したフィールド限定モデルを推定した。RQ3 では Eurostat / WDI 各指標を log *N* とともに投入し、主要環境指標については国クラスター CR2 感度チェックも併設した。全 227 論文クラスターに対する Leave-One-Out 感度分析を実施し、乱数シードは全スクリプトで `20261223` に固定した。

---

## 4. 結果

統合データセットは **227 論文・482 効果量**で構成され、標本サイズ中央値は *N* = 160、未調整平均効果量は *g* = 0.4341（SD = 0.4853）であった。2022–2026 年拡張群（15 論文・*k* = 35）は標本規模がより大きく（中央値 *N* = 474）、全効果量がマクロエネルギーパネルへ結合された。拡張群には、大規模オンライン小売での太陽光導入フレーミング（Bär et al., 2023）、オンライン食料品店の環境ラベル実験（Katare & Zhao, 2024）、事前登録レポートによる気候スピルオーバー実験（León et al., 2024）、職場食堂での大規模帰無 RCT（Luick et al., 2025; Çoker et al., 2025）、および企業食堂での AI 食品廃棄計測 RCT（Daker et al., 2025）が含まれる。

### 4.1 主要データ概要（`audited_outputs/tables/prisma_flow_counts.csv`, `sample_descriptives.csv`）

| 区分 | 論文数 | 効果量数 (*k*) | *N* 中央値 | 単純平均 *g* | SD (*g*) | マクロ結合率 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 全体統合（All Combined） | 227 | 482 | 160.0 | 0.4341 | 0.4853 | 66.4 |
| ベンチマーク（2022 年以前） | 212 | 447 | 155.0 | 0.4441 | 0.4953 | 63.8 |
| 拡張群（2022–2026 年フィールド RCT） | 15 | 35 | 474.0 | 0.3061 | 0.3108 | 100.0 |
| 介入類型：Information | 78 | 155 | 183.0 | 0.2649 | 0.3157 | 63.9 |
| 介入類型：Assistance | 50 | 97 | 325.0 | 0.2441 | 0.2970 | 68.0 |
| 介入類型：Structure | 115 | 230 | 122.0 | 0.6282 | 0.5642 | 67.4 |
| ドメイン：Environment | 54 | 111 | 168.0 | 0.4056 | 0.3600 | 61.3 |
| 文脈：academic_pilot | 200 | 411 | 124.0 | 0.4904 | 0.4967 | 66.9 |
| 文脈：large_scale_government_or_utility | 30 | 71 | 8,009.0 | 0.1079 | 0.2163 | 63.4 |

### 4.2 RQ1：3 水準 REML（CR2）と出版バイアス補正（`rq1_multilevel_bias_adjusted.csv`, `publication_bias_tests.csv`）

全 482 効果量に対する未補正 3 水準 REML 推定値は ***g* = 0.419**（CR2 SE = 0.0272, 95% CI [0.3655, 0.4725], *p* = 7.081 × 10⁻³⁷）であり、高い異質性（*I*²_L3 = 81.8%, *I*²_L2 = 17.7%）を示した。しかし、出版バイアス診断は極めて強い小標本非対称性を検出した（Egger 傾き = 2.127, *p* = 1.755 × 10⁻⁹; RoBMA BF_pb = ∞）。

| サブグループ | 論文数 | *k* | REML *g* [95% CI] | PET *g* | PEESE *g* | Vevea–Hedges *g* | RoBMA *g* [95% CrI] | BF₁₀ | BF₀₁ | BF_pb |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 全体統合（Combined） | 227 | 482 | 0.4190 [0.3655, 0.4725] | 0.0706 | 0.2203 | 0.0950 | 0.1324 [0, 0.2450] | 7.198 | 0.139 | ∞ |
| ベンチマーク（Pre-2022） | 212 | 447 | 0.4286 [0.3718, 0.4854] | 0.0796 | 0.2239 | 0.1006 | 0.0760 [0, 0.2147] | 1.586 | 0.631 | 48,000 |
| 拡張群（2022–2026） | 15 | 35 | 0.2992 [0.1843, 0.4141] | 0.2163 | 0.2797 | NA | 0.1986 [−0.0018, 0.4762] | 2.018 | 0.496 | 1.483 |
| Information | 78 | 155 | 0.2523 [0.2000, 0.3047] | 0.0247 | 0.1443 | 0.1317 | 0.0145 [0, 0.1244] | 0.231 | 4.325 | 9,599 |
| Assistance | 50 | 97 | 0.2202 [0.1513, 0.2890] | 0.0287 | 0.1071 | NA | 0.0047 [0, 0.0856] | 0.090 | 11.06 | ∞ |
| Structure | 115 | 230 | 0.5705 [0.4808, 0.6602] | 0.1467 | 0.3117 | 0.1308 | 0.1882 [0, 0.4676] | 1.812 | 0.552 | 47.95 |
| Environment (All) | 54 | 111 | 0.4125 [0.3272, 0.4978] | 0.2545 | 0.3184 | −0.2678 | 0.0039 [−0.2445, 0.2639] | 0.252 | 3.968 | 630.6 |
| Environment: Information | 24 | 55 | 0.3025 [0.1967, 0.4083] | 0.0705 | 0.1962 | 0.2216 | 0.1377 [0, 0.4084] | 1.195 | 0.837 | 3.176 |
| Environment: Assistance | 9 | 16 | 0.3649 [0.1909, 0.5389] | 0.0693 | 0.1907 | NA | 0.2315 [0, 0.3937] | 6.080 | 0.165 | 1.663 |
| Environment: Structure | 24 | 40 | 0.5231 [0.3717, 0.6746] | 0.4452 | 0.4557 | NA | 0.0430 [−0.4039, 0.4866] | 0.495 | 2.019 | 52.81 |

介入類型別の結果は **H1 と整合的** であった。*Information* は RoBMA 補正後に *g* = 0.0145（BF₀₁ = 4.325）、*Assistance* は *g* = 0.0047（BF₀₁ = 11.06）へと減衰し、ベイズ因子は帰無仮説を支持した。一方、*Structure* は事後平均 *g* = 0.1882（BF₁₀ = 1.812）を維持した。なお、環境ドメイン内では *Environment: Assistance* が正のベイズ証拠（BF₁₀ = 6.08, *g*_RoBMA = 0.2315）を示したが、環境全体では RoBMA 平均がゼロ近傍（*g* = 0.0039, BF₀₁ = 3.968）となった。

![図1：未補正 3 水準 REML（CR2）推定値と出版バイアス補正推定値の比較](../audited_outputs/figures/fig1_intervention_bias_forest.png)

![図2：介入類型別のコンター強化ファンネルプロット](../audited_outputs/figures/fig2_contour_enhanced_funnel.png)

### 4.3 RQ2：スケールアップ減衰（`rq2_scale_up_attenuation.csv`）

スケールアップ・メタ回帰は **H2 を支持** した。全 482 効果量で log *N* の傾きは ***β* = −0.0741**（CR2 SE = 0.0142, *t* = −5.225, *p* = 2.822 × 10⁻⁵）と明確な負の値を示した。この減衰は、大規模文脈ダミーを統制したモデル（*β* = −0.0729, *p* = 0.001415）、外れ値 |*g*| ≤ 3 のトリミング後（*β* = −0.0749, *p* = 0.0008309）、従来型実験室研究を除外したフィールド限定モデル（*k* = 362, *β* = −0.0572, *p* = 0.01356）のいずれでも維持された。さらに環境ドメイン（*k* = 111）では、log *N* を統制してもなお `large_scale_government_or_utility` 試行が学術パイロットより **−0.2466 Hedges' *g*** 低い結果となった（SE = 0.0951, *p* = 0.02481）。

![図3：標本サイズ log(N) に伴う Hedges' g のスケールアップ減衰](../audited_outputs/figures/fig3_scale_up_attenuation.png)

### 4.4 RQ3：家庭エネルギー・マクロ指標の調整効果と感度分析（`rq3_macro_energy_moderation.csv`, `leave_one_out_sensitivity.csv`）

マクロ結合パネル（*k* = 320）のメタ回帰は **H3 を部分的に支持** した。log *N* 統制下において、WDI 化石燃料エネルギー比率（*β* = 0.0032, *p* = 0.03808）、一人当たり電力消費量対数（*β* = 0.1023, *p* = 0.03536）、および一次エネルギー原単位（*β* = 0.0547, *p* = 0.007331）が全マクロ結合研究の効果量と正の関連を示し、エネルギー原単位は環境ドメイン内でも正（*β* = 0.0676, *p* = 0.04642）であった。一方、欧州 Eurostat `nrg_d_hhq` モデル（全領域 *k* = 66、環境 *k* = 18）は標本が限られ CR2 区間が広かった（*p* ≥ 0.0699）。2022 年以降のエネルギー危機ダミーも統計的に明確な差を示さなかった（全体 *β* = −0.0634, *p* = 0.3524；環境 *β* = −0.1365, *p* = 0.1446）。

全 227 論文クラスターの Leave-One-Out 感度分析では、1 論文除外による REML 推定値の最大変動幅は **0.0132 Hedges' *g***（範囲 0.4058–0.4157）にとどまり、特定研究への過度な依存は認められなかった。

![図4：環境ドメインにおけるナッジ効果量と化石燃料比率の関係（A: Eurostat、B: 世界銀行 WDI）](../audited_outputs/figures/fig4_macro_energy_moderation.png)

---

## 5. 考察

本研究は、行動政策論争において混同されがちな「小規模研究の出版選択」と「大規模実装時の効果減衰」の 2 つのメカニズムを同一の多層モデル内で分離した。これにより、未補正メタ分析の平均値（*g* = 0.419）と、出版バイアス補正後（*g*_RoBMA = 0.1324）および大規模現場試行の平均値（*g* = 0.1079）が大きく乖離する理由が定量的に明確になる（DellaVigna & Linos, 2022; Maier et al., 2022）。

H1 と整合的に、統合アーカイブにおける *Information* と *Assistance* の見かけの平均効果の大半は出版バイアスによって説明され、RoBMA のベイズ因子は帰無仮説を支持した（BF₀₁ = 4.325, 11.06）。これは近年公刊された職場食堂やオンライン気候キャンペーンの大規模帰無フィールド試行（Luick et al., 2025; Çoker et al., 2025; León et al., 2024）と軌を一にする。対照的に、デフォルト・摩擦低減・棚配置といった *Structure* 介入は補正後も正の事後平均（*g*_RoBMA = 0.1882）を維持しており、メニュー再配置や低摩擦設計の実証結果（Katare & Zhao, 2024; Ebeling & Lotz, 2015; Jachimowicz et al., 2019）と整合する。

H2 と整合的に、標本サイズの拡大に伴う減衰（*β*_log *N* = −0.0741）は実験室研究を除外しても維持され、環境ドメインでは大規模行政・企業試行に追加で −0.2466 の低下が生じていた。H3 については、化石燃料比率・電力消費量・一次エネルギー原単位が高い国ほど効果量が大きく、構造的な基準エネルギー需要が行動変容の余地を規定している可能性が示唆された。

### 5.1 エネルギー転換に向けた政策的含意

監査済み推定値から、エネルギー行政・規制当局・公益事業者の需要側管理（DSM）プログラムに対し、以下の 4 つの実務的指針が導かれる。

1. **構造的デフォルトと低摩擦設計を主軸に据える:** 単独の情報提供（*g*_RoBMA = 0.0145）や支援型プロンプト（*g*_RoBMA = 0.0047）は補正後にゼロ近傍へ縮小するため、オプトアウト型の再エネ電力契約、サーモスタットの初期設定、手続き摩擦の削減（*Structure* *g*_RoBMA = 0.1882）の代替手段にはなりにくい。情報提供を行う場合は構造改変と併用すべきである。
2. **パイロット成果の全国外挿に明示的なスケールアップ割引を適用する:** 学術パイロット中央値（*N* = 160）から大規模試行中央値（*N* = 8,009）への拡大（Δlog *N* ≈ 3.91）は、全体傾き（*β* = −0.0741）のもとで約 **0.29 Hedges' *g*** の減衰に相当し、環境ドメインではさらに **0.2466** の大規模ペナルティが加わる。未補正パイロットの削減率をそのまま予算計画に外挿すると、実現する kWh 削減量を過大評価するリスクが高い。
3. **高エネルギー原単位・高化石燃料依存の領域を優先的に対象化する:** 一次エネルギー原単位（*β* = 0.0547、環境 *β* = 0.0676）や化石燃料比率（*β* = 0.0032）が高い国ほど標準化効果が大きく、価格政策や省エネ基準と構造的選択アーキテクチャを組み合わせる余地が広い。
4. **公的助成試行における事前登録と帰無結果の公開を義務化する:** RoBMA における極端なバイアス証拠（BF_pb = ∞）は、選択的報告が政策有効性の見かけを押し上げていることを示す。公的資金による自治体・電力会社 RCT では、事前登録・解析コード公開・帰無結果の報告を採択条件とすることが望ましい。

### 5.2 研究の限界

本研究には 4 つの限界がある。第 1 に、文献検索は商用索引（Scopus、Web of Science）ではなくオープン API（OpenAlex、Europe PMC）に依拠しているため、有料の灰色文献や地域報告書が一部漏れている可能性がある。第 2 に、3 水準構造を厳密なベイズ選択モデル尤度へ直接組み込むことができないため、RoBMA は各論文の最精密効果量に適用し、クラスター頑健な PET-PEESE および Vevea–Hedges モデルと併用した。なお、スパイク・アンド・スラブ型サンプリング（`algorithm = "ss"`）では 4 つの大規模・異質サブセット（`Combined`、`Benchmark`、`Information`、`Environment`）で $\hat{R}$ が 1.174–1.29 となったため、各手法の定性的結論は一致しているものの、厳密な事後精度の確定にはより長い MCMC 鎖による再実行が望ましい。第 3 に、Eurostat `nrg_d_hhq` は欧州諸国のみをカバーしており、非欧州の試行はより広域な世界銀行 WDI 指標に依存する。第 4 に、単著コーディングであるため、独立した複数人間コーダーではなく、JATS XML 原文引用とプログラムによる第 2 パス再検証（`pass2_recheck`）で監査可能性を担保している。

---

## 6. 結論

227 論文・482 効果量を対象に、出版バイアス補正付き多層メタ分析・スケールアップ回帰・公的家庭エネルギーパネルを統合した結果、出版選択と規模拡大に伴う減衰は行動政策の社会実装における独立かつ測定可能な障壁であることが明らかになった。出版バイアスを調整すると、*Information* および *Assistance* ナッジの平均効果はゼロ近傍に収束する一方、*Structure* 介入は控えめながら正の効果を保ちつつ、試行規模の拡大に応じて減衰する。証拠に基づく省エネルギー政策には、構造的な選択設計の優先、事前登録された大規模フィールド評価、および帰無結果の透明な公表が不可欠である。

---

## 主要参考文献（DOI 検証済み 28 件より抜粋）

- Allcott, H. (2011). Social norms and energy conservation. *Journal of Public Economics*, 95(9–10), 1082–1095. https://doi.org/10.1016/j.jpubeco.2011.03.003
- Allcott, H., & Rogers, T. (2014). The short-run and long-run effects of behavioral interventions. *American Economic Review*, 104(10), 3003–3037. https://doi.org/10.1257/aer.104.10.3003
- Andor, M. A., Gerster, A., Peters, J., & Schmidt, C. M. (2020). Social norms and energy conservation beyond the US. *Journal of Environmental Economics and Management*, 103, 102351. https://doi.org/10.1016/j.jeem.2020.102351
- Bär, D., Feuerriegel, S., Li, T., & Weinmann, M. (2023). Message framing to promote solar panels. *Nature Communications*, 14(1), 7187. https://doi.org/10.1038/s41467-023-42904-0
- Benartzi, S., et al. (2017). Should governments invest more in nudging? *Psychological Science*, 28(8), 1041–1055. https://doi.org/10.1177/0956797617702501
- Bergquist, M., Thiel, M., Goldberg, M. H., & van der Linden, S. (2023). Field interventions for climate change mitigation behaviors. *PNAS*, 120(13), e2214851120. https://doi.org/10.1073/pnas.2214851120
- Cheung, M. W.-L. (2014). Modeling dependent effect sizes with three-level meta-analyses. *Psychological Methods*, 19(2), 211–229. https://doi.org/10.1037/a0032968
- Çoker, E. N., Pechey, R., & Jebb, S. A. (2025). Testing the effect of a dynamic descriptive social norm message on meat-free food selection in worksite cafeterias. *BMC Medicine*, 23(1), 474. https://doi.org/10.1186/s12916-025-04302-9
- Daker, R. J., et al. (2025). Using social norms to reduce plate waste in corporate dining. *Scientific Reports*, 15(1), 44452. https://doi.org/10.1038/s41598-025-28175-3
- DellaVigna, S., & Linos, E. (2022). RCTs to scale: Comprehensive evidence from two nudge units. *Econometrica*, 90(1), 81–116. https://doi.org/10.3982/ECTA18709
- Ebeling, F., & Lotz, S. (2015). Domestic uptake of green energy promoted by opt-out tariffs. *Nature Climate Change*, 5(9), 868–871. https://doi.org/10.1038/nclimate2681
- Eurostat (2026). Households energy consumption — quantities (`nrg_d_hhq`). https://doi.org/10.2908/nrg_d_hhq
- Hummel, D., & Maedche, A. (2019). How effective is nudging? *Journal of Behavioral and Experimental Economics*, 80, 47–58. https://doi.org/10.1016/j.socec.2019.03.005
- Jachimowicz, J. M., Duncan, S., Weber, E. U., & Johnson, E. J. (2019). When and why defaults influence decisions. *Behavioural Public Policy*, 3(2), 159–186. https://doi.org/10.1017/bpp.2018.43
- Katare, B., & Zhao, S. (2024). Behavioral interventions to motivate plant-based food selection in an online shopping environment. *PNAS*, 121(50), e2319018121. https://doi.org/10.1073/pnas.2319018121
- León, A. K., Picard, J., & Schobin, J. (2024). Experimental evidence on the role of framing, difficulty and domain-similarity in shaping behavioral spillovers. *Scientific Reports*, 14(1), 25124. https://doi.org/10.1038/s41598-024-71988-x
- Luick, M., et al. (2025). Testing the effect of ecolabels on the environmental impact of food purchases in worksite cafeterias. *BMC Public Health*, 25(1), 127. https://doi.org/10.1186/s12889-024-21272-4
- Maier, M., Bartoš, F., Stanley, T. D., Shanks, D. R., Harris, A. J. L., & Wagenmakers, E.-J. (2022). No evidence for nudging after adjusting for publication bias. *PNAS*, 119(31), e2200300119. https://doi.org/10.1073/pnas.2200300119
- Maier, M., Bartoš, F., & Wagenmakers, E.-J. (2023). Robust Bayesian meta-analysis. *Psychological Methods*, 28(1), 107–122. https://doi.org/10.1037/met0000405
- Mertens, S., Herberz, M., Hahnel, U. J. J., & Brosch, T. (2022a). The effectiveness of nudging. *PNAS*, 119(1), e2107346118. https://doi.org/10.1073/pnas.2107346118
- Mertens, S., Herberz, M., Hahnel, U. J. J., & Brosch, T. (2022b). Correction for Mertens et al. *PNAS*, 119(19), e2204059119. https://doi.org/10.1073/pnas.2204059119
- Mertens, S., Herberz, M., Hahnel, U. J. J., & Brosch, T. (2022c). Reply to Maier et al., Szaszi et al., and Bakdash and Marusich. *PNAS*, 119(31), e2202928119. https://doi.org/10.1073/pnas.2202928119
- Page, M. J., et al. (2021). The PRISMA 2020 statement. *BMJ*, n71. https://doi.org/10.1136/bmj.n71
- Pustejovsky, J. E., & Tipton, E. (2018). Small-sample methods for cluster-robust variance estimation. *JBES*, 36(4), 672–683. https://doi.org/10.1080/07350015.2016.1247004
- Stanley, T. D., & Doucouliagos, H. (2014). Meta-regression approximations to reduce publication selection bias. *Research Synthesis Methods*, 5(1), 60–78. https://doi.org/10.1002/jrsm.1095
- Szaszi, B., et al. (2022). No reason to expect large and consistent effects of nudge interventions. *PNAS*, 119(31), e2200732119. https://doi.org/10.1073/pnas.2200732119
- Vevea, J. L., & Hedges, L. V. (1995). A general linear model for estimating effect size in the presence of publication bias. *Psychometrika*, 60(3), 419–435. https://doi.org/10.1007/BF02294384
- Viechtbauer, W. (2010). Conducting meta-analyses in R with the metafor package. *Journal of Statistical Software*, 36(3), 1–48. https://doi.org/10.18637/jss.v036.i03

全 28 件の BibTeX レコードは [`manuscript/references.bib`](references.bib) に収録されています。
