"""C ごとに並列に判定して木にはめた結果が、1 本の Lean で木全体を判定した結果と同じかを確かめる。CI の lean のジョブが、例の研究の一番上で動かす。"""
import tempfile
from pathlib import Path

from lean_first_verification.schema import declarations
from lean_first_verification.verifiers import record

# 小さな記録。やりとりの 2 番目が切り詰められていて、偽の R に反例が付く
VALUES = """import Declarations
open MlReliabilityConditions

deriving instance Inhabited for Record

namespace Values

def record : Record :=
  { (default : Record) with
    exchanges := [{ (default : Exchange) with status := 200 }, { (default : Exchange) with status := 200, truncated := true }],
    calls := [{ (default : Call) with function := "f", process := 2, order := 0 }, { (default : Call) with function := "f", process := 3, order := 1 }] }

end Values
"""

lean = declarations.LEAN
(lean / "Values.lean").write_text(VALUES, encoding="utf-8")
with (lean / "lakefile.toml").open("a", encoding="utf-8") as lakefile:
    lakefile.write('\n[[lean_lib]]\nname = "Values"\n')
parallel = record.judge("T0")
with tempfile.TemporaryDirectory() as folder:
    whole = record._lean_judge(lean, Path(folder) / "Whole.lean", "#judge T0 Values.record", "TargetClaims")


def without_seconds(node: dict) -> dict:
    return {key: value for key, value in node.items() if key != "seconds"} | {"children": [without_seconds(child) for child in node["children"]]}


assert without_seconds(parallel) == whole, (parallel, whole)
nodes = list(record._nodes(parallel))
claims = [node for node in nodes if node["kind"] == "C"]
assert claims and all("seconds" in node for node in claims)
print(f"同じ: {whole['verdict']}、C {len(claims)} 個、反例のある節 {sum(bool(node['counterexamples']) for node in nodes)} 個")
