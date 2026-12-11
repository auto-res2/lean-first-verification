"""命令の入口。実験リポジトリの一番上で動かす。

  python -m lean_first_verification run full|sanity      宣言（Declarations.lean の declaredCommit）が指定する commit を取り出し、その中身だけで実験を実行する
  python -m lean_first_verification execute full|sanity  データを用意し、実験を実行し、観測したものを run-output/ に集める
  python -m lean_first_verification lean                 辞書と仕様のテンプレートを、formal/lean に写す（宣言のファイルが import する）
"""
import sys

from .observation.run import execute, run
from .schema.declarations import write_mechanism_files

if __name__ == "__main__":
    command, arguments = sys.argv[1], sys.argv[2:]
    {"run": run, "execute": execute, "lean": write_mechanism_files}[command](*arguments)
