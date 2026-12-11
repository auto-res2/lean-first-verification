"""命令の入口。実験リポジトリの一番上で動かす。

  python -m lean_first_verification run full|sanity      宣言（Declarations.lean の declaredCommit）が指定する commit を取り出し、その中身だけで実験を実行する
  python -m lean_first_verification execute full|sanity  データを用意し、実験を実行し、観測したものを run-output/ に集める
  python -m lean_first_verification lean                 辞書と仕様のテンプレートと判定のコマンドを、formal/lean に写す（宣言のファイルが import する）
  python -m lean_first_verification verify full|sanity <リポジトリ> <根の T> <LLM as a judge の LLM> <工程をつなぐファイル>
      実験の run の artifact と各検証器から記録を組み、formal/lean/Values.lean に書き、根の T の木を判定して formal/judgement.json に書く
"""
import json
import sys

from .observation.run import execute, run
from .schema.declarations import FORMAL, write_mechanism_files


def verify(mode: str, repository: str, root: str, judge_model: str, connecting_path: str) -> None:
    from .verifiers import record

    write_mechanism_files()
    builder = record.Builder(repository, mode)
    values = builder.build(judge_model, connecting_path)
    record.write(values, builder.errors)
    judged = record.judge(root)
    (FORMAL / "judgement.json").write_text(json.dumps(judged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{root}: {judged['verdict']}")


if __name__ == "__main__":
    command, arguments = sys.argv[1], sys.argv[2:]
    {"run": run, "execute": execute, "lean": write_mechanism_files, "verify": verify}[command](*arguments)
