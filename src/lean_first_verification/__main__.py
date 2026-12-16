"""命令の入口。実験リポジトリの一番上で動かす。

  python -m lean_first_verification run full|sanity      宣言（Declarations.lean の declaredCommit）が指定する commit を取り出し、その中身だけで実験を実行する
  python -m lean_first_verification execute full|sanity  データを用意し、実験を実行し、観測したものを run-output/ に集める
  python -m lean_first_verification lean                 辞書と仕様のテンプレートと判定のコマンドを、formal/lean に写す（宣言のファイルが import する）
  python -m lean_first_verification verify full|sanity <リポジトリ> <根の T> <LLM as a judge の LLM> <工程をつなぐファイル>
      記録の組み立て（実験の run の artifact と artifact の外の事実を集め、formal/lean/Observations.lean に書く）→
      Lean 以外の検証（Checks.lean に書く）とビルドを同時に → Lean の検証（Values.lean で 1 つの記録にまとめ、根の T の木を判定して formal/judgement.json に書く）。
      宣言の値（論文の \\decl{鍵} が引く）を formal/declared.json に書く
  python -m lean_first_verification paper_build <原稿>  論文の埋め込みの定義、埋め込んだ値、開発用の版を、原稿の隣に書く
  python -m lean_first_verification paper_verify <リポジトリ> <原稿> <LLM as a judge の LLM> <根の T>
      論文のビルドの run と判定の結果から PaperCheck を作り、記録に足して、PaperClaims.lean の根の T の木を判定する
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from .observation.run import execute, run
from .schema.declarations import FORMAL, write_mechanism_files


def verify(mode: str, repository: str, root: str, judge_model: str, connecting_path: str) -> None:
    from .verifiers import record

    write_mechanism_files()
    # 工程: 準備（workflow）→ 記録の組み立て → Lean 以外の検証＋ビルド → Lean の検証 → アップロード（workflow）
    started = time.monotonic()
    builder = record.Builder(repository, mode)
    observations = builder.build()
    shared = record.write_observations(observations)
    record.report_time("記録の組み立て", started)

    # Lean 以外の検証とビルドは、互いを使わないので同時に動かす。
    # 宣言は先にビルドしておき、同時に動く 2 つの lake が、同じものをビルドしないようにする（Lean 以外の検証も、宣言を Lean に問い合わせる）
    started = time.monotonic()
    record.lake_build("Declarations")
    with ThreadPoolExecutor(max_workers=1) as pool:
        built = pool.submit(record.lake_build, "Observations", "TargetClaims", "Judge")
        values = record.merged(observations, record.check(builder, observations, judge_model, connecting_path))
        built.result()
    record.write(values, builder.errors, shared)
    record.report_time("Lean 以外の検証＋ビルド", started)

    started = time.monotonic()
    judged = record.judge(root)
    (FORMAL / "judgement.json").write_text(json.dumps(judged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (FORMAL / "declared.json").write_text(json.dumps(record.declared(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    record.report_time("Lean の検証", started)
    print(f"{root}: {judged['verdict']}")


def paper_build(source: str) -> None:
    from .verifiers import paper

    paper.build(source)


def paper_verify(repository: str, source: str, judge_model: str, root: str) -> None:
    from .verifiers import paper, record

    write_mechanism_files()
    check, judgements = paper.paper_check(repository, source, judge_model)
    values = json.loads(paper.VALUES.read_text(encoding="utf-8")) | {"paperCheck": check, "paperJudgements": judgements}
    record.write_lean(values, record.write_observations(values))
    (FORMAL / "paper_check.json").write_text(json.dumps({"paperCheck": check, "paperJudgements": judgements}, ensure_ascii=False, indent=1) + "\n",
                                             encoding="utf-8")
    judged = record.judge(root, "PaperClaims")
    (FORMAL / "paper_judgement.json").write_text(json.dumps(judged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{root}: {judged['verdict']}")


if __name__ == "__main__":
    command, arguments = sys.argv[1], sys.argv[2:]
    {"run": run, "execute": execute, "lean": write_mechanism_files, "verify": verify, "paper_build": paper_build,
     "paper_verify": paper_verify}[command](*arguments)
