import MlReliabilityConditions
open MlReliabilityConditions

-- SciGym ver4 の宣言。値は、決まるまで opaque

-- SciGym small の、問題と正解のデータセット
opaque scigymSmall : DeclaredDataset
-- LLM のモデル
opaque model : DeclaredModel
-- 提案のひな形で、プロンプトを作る関数
opaque proposed : DeclaredPromptCreation
-- ベースラインのひな形で、プロンプトを作る関数
opaque baseline : DeclaredPromptCreation
-- 提案の枝で、問題ごとに STE を計算する関数
opaque steP : DeclaredEvaluate
-- ベースラインの枝で、問題ごとに STE を計算する関数
opaque steB : DeclaredEvaluate
-- 提案の枝の、単純平均の関数
opaque meanP : DeclaredAggregate
-- ベースラインの枝の、単純平均の関数
opaque meanB : DeclaredAggregate
-- SciGym の読み込みの関数
opaque loadScigym : DeclaredLoad
-- 計算環境
opaque env : DeclaredHardwareAndOs
-- コードと依存ライブラリ
opaque code : DeclaredCode
-- 推論サーバー
opaque server : DeclaredInferenceServer
-- 提案の枝で、LLM を呼ぶ関数
opaque llmP : DeclaredLlmCall
-- ベースラインの枝で、LLM を呼ぶ関数
opaque llmB : DeclaredLlmCall
-- リクエストに書くモデルの名前
opaque servedModel : String
-- LLM の設定値
opaque settings : DeclaredLlmSettings
-- 提案の枝で、応答から出力を取り出す関数
opaque extractP : DeclaredExtract
-- ベースラインの枝で、応答から出力を取り出す関数
opaque extractB : DeclaredExtract
