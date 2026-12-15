import Judge
open MlReliabilityConditions

/-! `#judge` の反例の確かめ。CI の lean のジョブが、例の研究の formal/lean で動かし、出力に反例があるかを見る。 -/

deriving instance Inhabited for Record

def call (f : String) (process order : ℕ) : Call := { (default : Call) with function := f, process, order }

-- やりとりの 2 番目が切り詰められている。系列は 2 つ（子のプロセス 2 と 3）で、2 番目の系列が f を 2 回呼ぶ
def checkRecord : Record :=
  { (default : Record) with
    exchanges := [{ (default : Exchange) with status := 200 }, { (default : Exchange) with status := 200, truncated := true }],
    calls := [call "f" 2 0, call "f" 3 1, call "f" 3 2],
    processes := [{ process := 1, parent := none, started := 0, ended := 3 }, { process := 2, parent := some 1, started := 0, ended := 1 },
                  { process := 3, parent := some 1, started := 1, ended := 3 }] }

#judge RunsInferenceServer.noTruncation checkRecord
#judge CallsWithinSeriesLimit checkRecord "f" (some 1)
#judge RunsInferenceServer.noCachedTokens checkRecord
#judge RunsInferenceServer.noTruncation checkRecord ∧ RunsInferenceServer.noCachedTokens checkRecord

-- 内側の条件が、変数によらない式（系列の長さの並び [1, 2]）を使う。補助の定数にして 1 回だけ計算しても、順が 0 の呼び出しだけが偽
#judge ∀ c ∈ checkRecord.calls, c.order ∈ checkRecord.series.map List.length

-- その式は補助の定数に置き換わり、計算に渡す式の中に、系列（Record.series）が残らない
open Lean Elab Term Meta in
#eval show TermElabM Unit from do
  let e ← instantiateMVars (← elabTermAndSynthesize (← `(fun (c : Call) => decide (c.order ∈ checkRecord.series.map List.length))) none)
  let used := (← Judge.hoist e).getUsedConstants
  IO.println (Json.mkObj [("name", Json.str "hoist"), ("hoisted", toJson (used.filter (`Judge.hoisted).isPrefixOf).size),
                          ("seriesLeft", toJson (used.contains ``Record.series))]).compress
