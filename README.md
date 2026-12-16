# lean-first-verification

Lean を正本にした、形式化ファーストの研究の検証機構。実験リポジトリの宣言は `formal/lean/Declarations.lean`、主張は `formal/lean/TargetClaims.lean` に置く。claims.json は使わない。

元は [formal-first-verification](https://github.com/auto-res2/formal-first-verification)。そこから要るものを写し、claims.json を読んでいた所を、Lean のファイルに向け直した。

## 中身

| 置き場 | 役目 |
|---|---|
| `src/lean_first_verification/schema/` | 辞書（`MlReliabilityConditions.lean`）、仕様 S のテンプレート、宣言のファイルの読み取り |
| `src/lean_first_verification/verifiers/` | 各検証器。GitHub、仕様 S の検査、コードの場所、型、値の範囲、構成、振る舞い、LLM as a judge（実験コード）、書き込み、通信、文献、Agent のログ |
| `src/lean_first_verification/observation/` | 観測機構。実行の入口、OS の観測、LLM の API との通信の中継、Agent のログの hook |
| `examples/scigym_v4/formal/lean/` | 例の研究（SciGym ver4）の宣言と主張。workflow `lean` がビルドする |

説明は [docs/](docs/)。宣言のファイルの約束は [docs/declarations.md](docs/declarations.md)。

## 使い方

実験リポジトリの一番上で動かす。

```sh
python -m lean_first_verification run full|sanity      # 宣言（Declarations.lean の declaredCommit）が指定する commit を取り出し、その中身だけで実験を実行する
python -m lean_first_verification execute full|sanity  # データを用意し、実験を実行し、観測したものを run-output/ に集める
python -m lean_first_verification lean                 # 辞書と仕様のテンプレートと判定のコマンドを、formal/lean に写す
python -m lean_first_verification verify full|sanity <リポジトリ> <根の T> <LLM as a judge の LLM> <工程をつなぐファイル>
                                                       # 記録を組み（Observations.lean）、検証器を回し（Checks.lean）、Values.lean にまとめ、根の T の木を判定して formal/judgement.json に書く
                                                       # 宣言の値（論文の \decl{鍵} が引く）を formal/declared.json に書く
```

## まだ移していないもの

| もの | 理由 |
|---|---|
| 論文（`paper.py`、論文の LLM の判定）、引用する研究との照合（`cited.py`） | 判定の後 |

AIRAS と airas-template に移すときのメモは [docs/airas_port.md](docs/airas_port.md)。
