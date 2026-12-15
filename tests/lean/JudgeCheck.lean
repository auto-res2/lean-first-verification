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
