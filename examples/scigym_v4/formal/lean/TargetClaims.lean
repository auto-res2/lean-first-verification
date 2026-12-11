import Declarations
open MlReliabilityConditions

-- データセット X をダウンロードし、ファイル Z を得て、Z を関数 loadScigym で読み込み、データセット D を得る
def T1 (record : Record) (X : DeclaredDataset) (Z : ObservedDatasetFile) (D : List ObservedValue) : Prop :=
  DownloadsDataset record X Z ∧ LoadsDataset record Z loadScigym D

-- 計算環境 env、コードと依存ライブラリ code を使い、モデル M をダウンロードしてファイル ZM を得て、推論サーバー server で ZM のモデルを動かし、
-- データセット D から、関数 P でプロンプト Pr を作り、Pr を関数 L で LLM に送ってレスポンス A を受け取り、A から関数 Ex で出力 O を取り出す
def T2_1 (record : Record) (M : DeclaredModel) (ZM : ObservedFile) (P : DeclaredPromptCreation)
    (L : DeclaredLlmCall) (Ex : DeclaredExtract) (D Pr A O : List ObservedValue) : Prop :=
  UsesEnvironment record env ∧ UsesCode record code
  ∧ DownloadsModel record M ZM ∧ RunsInferenceServer record server ZM
  ∧ CreatesPrompts record D P Pr ∧ CallsLlm record Pr L servedModel settings A
  ∧ ExtractsOutputs record A Ex O

-- 予測値 O と正解 D から、関数 E で評価指標を計算して値 V を得て、V を関数 G で集計し、集計値 g を得る
def T2_2 (record : Record) (O D : List ObservedValue) (E : DeclaredEvaluate) (G : DeclaredAggregate)
    (V : List ObservedValue) (g : ObservedValue) : Prop :=
  ComputesMetric record O D E V ∧ Aggregates record V G g

-- T2_1 と T2_2
def T2 (record : Record) (M : DeclaredModel) (ZM : ObservedFile) (P : DeclaredPromptCreation)
    (L : DeclaredLlmCall) (Ex : DeclaredExtract) (E : DeclaredEvaluate) (G : DeclaredAggregate)
    (D Pr A O V : List ObservedValue) (g : ObservedValue) : Prop :=
  T2_1 record M ZM P L Ex D Pr A O ∧ T2_2 record O D E G V g

-- 集計値 a の数は、集計値 b の数より小さい
def T3 (a b : ObservedValue) : Prop :=
  ∃ x y : ℚ, a.number = some x ∧ b.number = some y ∧ x < y

-- SciGym small の問題で、提案のひな形の STE の単純平均は、ベースラインのひな形の STE の単純平均より小さい
def T0 (record : Record)
    (Z : ObservedDatasetFile)                             -- ダウンロードしたデータセットのファイル
    (D : List ObservedValue)                              -- 読み込んだデータセット
    (ZM : ObservedFile)                                   -- ダウンロードしたモデルのファイル
    (PrP AP OP VP PrB AB OB VB : List ObservedValue)      -- プロンプト、レスポンス、出力、STE（提案、ベースライン）
    (gP gB : ObservedValue) : Prop :=                     -- STE の集計値（提案、ベースライン）
  T1 record scigymSmall Z D
  ∧ T2 record model ZM proposed llmP extractP steP meanP D PrP AP OP VP gP
  ∧ T2 record model ZM baseline llmB extractB steB meanB D PrB AB OB VB gB
  ∧ T3 gP gB
