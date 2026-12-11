import Declarations
/-! ターゲット主張。T0 がメインの主張。どの T も、引数は記録（record）だけで、観測した値は記録から取る。
ツリーは、T を「かつ」で分け、最後は ML研究の信頼性条件の小分類の定義（C）にたどり着く。 -/
open MlReliabilityConditions

/-! ## 記録から観測した値を取る -/

-- 関数 f の呼び出しの戻り値（並びは要素に分けたもの）を、呼び出しの順に並べたもの
def returnedOf (record : Record) (f : String) : List ObservedValue := (record.callsOf f).flatMap (·.returned)

-- 関数 f の呼び出しの、戻り値の最初の要素を、呼び出しの順に並べたもの
def firstReturnedOf (record : Record) (f : String) : List ObservedValue := (record.callsOf f).filterMap (·.returned.head?)

-- 関数 f が書いたファイルを、呼び出しの順に並べたもの
def writtenOf (record : Record) (f : String) : List ObservedValue := (record.callsOf f).flatMap (·.writes)

-- 場所 l からダウンロードしたデータセットのファイル
def datasetFileOf (record : Record) (l : String) : ObservedDatasetFile := (record.datasetDownloads.find? (·.location == l)).getD default

-- 場所 l からダウンロードしたモデルのファイル
def modelFileOf (record : Record) (l : String) : ObservedFile := (record.modelDownloads.find? (·.location == l)).getD default

-- 関数 f の集計値（最初の呼び出しの戻り値の最初の要素）
def aggregateOf (record : Record) (f : String) : ObservedValue := (firstReturnedOf record f).headD default

-- 読み込んだデータセット（読み込みの関数の戻り値の行）
def dataset (record : Record) : List ObservedValue := returnedOf record loadScigym.function.name

/-! ## ターゲット主張 -/

-- データセット scigymSmall をダウンロードしてファイルを得て、そのファイルを関数 loadScigym で読み込み、データセットを得る
def T1 (record : Record) : Prop :=
  DownloadsDataset record scigymSmall (datasetFileOf record scigymSmall.location)
  ∧ LoadsDataset record (datasetFileOf record scigymSmall.location) loadScigym (dataset record)

-- 計算環境 env と、コードと依存ライブラリ code を使い、モデル model をダウンロードしてファイルを得て、推論サーバー server でそのモデルを動かす
def T2 (record : Record) : Prop :=
  UsesEnvironment record env ∧ UsesCode record code
  ∧ DownloadsModel record model (modelFileOf record model.location)
  ∧ RunsInferenceServer record server (modelFileOf record model.location)

-- データセットの各問題から、関数 P でプロンプトを作り、プロンプトを関数 L で LLM（モデル servedModel、設定値 settings）に送ってレスポンスを受け取り、
-- レスポンスから関数 Ex で出力を取り出し、出力と問題の正解から関数 E で STE を計算し、STE を関数 G で単純平均する
def TBranch (record : Record) (P : DeclaredPromptCreation) (L : DeclaredLlmCall) (Ex : DeclaredExtract) (E : DeclaredEvaluate)
    (G : DeclaredAggregate) : Prop :=
  CreatesPrompts record (dataset record) P (writtenOf record P.function.name)
  ∧ CallsLlm record (writtenOf record P.function.name) L servedModel settings (writtenOf record L.function.name)
  ∧ ExtractsOutputs record (writtenOf record L.function.name) Ex (writtenOf record Ex.function.name)
  ∧ ComputesMetric record (writtenOf record Ex.function.name) (dataset record) E (firstReturnedOf record E.function.name)
  ∧ Aggregates record (firstReturnedOf record E.function.name) G (aggregateOf record G.function.name)

-- 提案のひな形で、TBranch の手順を行う
def T3 (record : Record) : Prop := TBranch record proposed llmP extractP steP meanP

-- ベースラインのひな形で、TBranch の手順を行う
def T4 (record : Record) : Prop := TBranch record baseline llmB extractB steB meanB

-- 文献 scigymPaper を取得し、その記載 steDefinition（STE の定義）と scigymSmallDefinition（SciGym-small の定義）を参照する
def T5 (record : Record) : Prop :=
  RetrievesLiterature record scigymPaper ∧ RefersToEntry record scigymPaper steDefinition
  ∧ RefersToEntry record scigymPaper scigymSmallDefinition

-- 提案のひな形の STE の単純平均は、ベースラインのひな形の STE の単純平均より小さい
def T6 (record : Record) : Prop :=
  ∃ x ∈ (aggregateOf record meanP.function.name).number.toList, ∃ y ∈ (aggregateOf record meanB.function.name).number.toList, x < y

-- SciGym-small の問題で、提案のひな形の STE の単純平均は、ベースラインのひな形の STE の単純平均より小さい
def T0 (record : Record) : Prop := T1 record ∧ T2 record ∧ T3 record ∧ T4 record ∧ T5 record ∧ T6 record
