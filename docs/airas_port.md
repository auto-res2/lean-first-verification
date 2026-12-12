# AIRAS に移すときのメモ

役目: AIRAS と airas-template に移すときに要ることを残す。ここに書いたものは、どれもまだ作っていない。試してもいない。

## 分け方

AIRAS は、1 つの Python パッケージと plugin になる。研究リポジトリから見ると、版を指定して呼ぶ道具。

| 中身 | 使う側 | 動く場所 |
|---|---|---|
| 辞書と仕様のテンプレート | 宣言と主張のビルド、検証 | Actions（版を指定して写す） |
| 検証機構（観測、各検証器、Lean の判定、論文の照合） | workflow | Actions だけ。agent からは呼ばない |
| skills（研究の手順と Lean の書き方） | agent | 利用者の手元 |
| MCP ツール | agent | 利用者の手元 |
| hook のコード（agent のログ） | agent | 利用者の手元 |

- MCP ツールは少数。文献の検索と取得は要る（検索をすべて記録する決まりがあるので、ツールを通す）。データセットとモデルの検索は候補。実験の起動と状態の確認は gh で足りる。
- hook の設定は、テンプレート側の `.claude/settings.json` に置く。plugin に置くと、入れ忘れや外したときに agent のログが取れない。plugin は skills と MCP だけになる。
- リポジトリの用意（テンプレートから作る、main の保護、secret）は、agent のツールにしない。main の書き換えを防ぐ前提は、agent に管理者の権限が無いこと。人が CLI の命令で動かす。

テンプレート（airas-template）に入るもの。

- Lean の環境（`lakefile.toml`、`lean-toolchain`、`lake-manifest.json`）。辞書は入れない
- workflow（実験、検証、論文のビルド、artifact の保存、宣言と主張のビルド）。手元では Mathlib が重いので、ビルドの workflow が agent の確かめ先になる
- 論文の LaTeX テンプレート
- `AGENTS.md`、`formal/execution.json` のひな形、hook の設定
- AIRAS の版の指定（1 か所）

扱いが決まっていないもの: ダッシュボード（React と FastAPI）。`research_record/` は削除の方針。`workflows/` の LangGraph の決まった流れと、生成の usecases（仮説、実験コード、論文）は、agent が担うので役目が無くなりそう。

## 宣言と主張を作る順番（skills に書くこと）

1. メインの主張 T0 を `TargetClaims.lean` に書く。使う宣言の名前は、`Declarations.lean` に `opaque` で置く。ビルドが通れば、辞書の言葉だけで書けている
2. T0 を分解し、すべての枝を C（辞書の定義に、この研究の引数を渡した命題）か数式で止める。C の引数から、要る宣言がすべて決まる
3. 宣言に値を入れる。データセット、モデル、ひな形、設定値、仕様 S を決め、仕様 S に沿って実験コードを書き、最後に `declaredCommit` を入れる。`opaque` は全部値にする（`opaque` のままだと、判定で Lean が中を見られない）
4. 両方のファイルを commit してから、実験の run を起動する
5. 検証器が値を取り、Lean が T0 を判定する
6. ボトムアップの T は、検証の後で別のファイルに書く

## AIRAS の版と辞書

- AIRAS の版の指定は、テンプレートの 1 か所にまとめる。辞書と検証器を同じ版にするため。これまでの研究リポジトリでは、workflow ごとに版が分かれていた。
- 辞書の版が、宣言のチェックサム（`github.declaration_checksum`）に入っていない。claims.json の形では、共通の定義が claims.json の `preamble` にあったので、チェックサムで固定されていた。今は辞書が検証機構から来るので、版の指定を変えると、同じ T0 が別の辞書で判定される。埋めるなら、写した辞書のハッシュもチェックサムに入れる、など。
- Lake の `require` で辞書だけを rev 指定で取る形もある。ただ、辞書と検証器が別の版になりうる。

## ファイルの名前の約束

次の名前は、コードに直に書いてある。AIRAS とテンプレートの間の約束になる。

| 名前 | 書いてある所 |
|---|---|
| `formal/lean/Declarations.lean`、`formal/lean/TargetClaims.lean` | `schema/declarations.py` の定数 |
| Lean のモジュール名 `Declarations` | `verifiers/specification.py`（`lake build Declarations` と `import Declarations`）、研究の `TargetClaims.lean`、テンプレートの `lakefile.toml` |
| `formal/execution.json` | `observation/run.py` に 2 か所、`verifiers/configuration.py` に 1 か所、文字で直に |
| `formal` | `observation/run.py` と `schema/declarations.py` で別々に定めている |

場所を変えるなら、先に 1 つの定数にまとめる。workflow、artifact、ブランチの名前も、`verifiers/github.py` などが文字で持つ。

## execution.json と宣言の重なり

`formal/execution.json` は、観測機構（`run`、`execute`）が実験を動かすための設定。実験コードの commit の中にあるので、`declaredCommit` で固定される。欄の半分は、辞書の宣言と重なる。

| execution.json | 辞書の宣言 |
|---|---|
| `setup_command`、`command` | `DeclaredCode.setupCommand`、`command` |
| `parallelism` | `DeclaredHardwareAndOs.parallelism` |
| `datasets` の `location` | `DeclaredDataset.location` |
| `inference_server` のコマンドと並列数 | `DeclaredInferenceServer` |

ほかの欄（`code_paths`、`outputs`、`watch_writes`、`watch_reads`、`llm_proxy`、データの置き場 `path` と試運転の `sanity`）は、観測機構だけの設定で、辞書に無い。重なる半分は、`Declarations.lean` から読める。

## 実験のコンテナ環境（イメージの digest）

uv の lock が固定するのは、Python のライブラリまで。OS のライブラリ、CUDA、コンパイラは、コンテナで固定する。基準は Dockerfile ではなく、イメージの digest にする（Dockerfile は、作り直すと中身が変わりうる。`apt-get update` など）。

1. テンプレートに Dockerfile を置く
2. workflow がビルドして ghcr に置き、digest を得る
3. 宣言に digest を書き、実験の前に固定する
4. 実験の job は、その digest のイメージの中で動かす

辞書の変更（形は、作るときに見せて決める）: `DeclaredCode` と `ObservedCode` に `imageDigest` の欄。表に 2 行。

- 記録条件（公理）: イメージの digest が artifact に記録される
- 宣言一致の条件（Lean）: Lean に渡された digest が、宣言と一致する

気をつける所。

- OS の観測は ptrace と py-spy を使うので、コンテナに `SYS_PTRACE` の権限が要る。Actions の job のコンテナで指定できるはず
- GPU の runner では、コンテナから GPU を使う設定が要る
- CPU が違うと出力が変わることがある（Qwen3 の試し）。コンテナが固定するのはソフトウェアだけ。ハードウェアは、今までどおり宣言と観測で見る

## RIKYU（Apptainer）

RIKYU では、Docker ではなく Apptainer を使う。

- イメージは digest 付きで取る（`apptainer pull docker://ghcr.io/…@sha256:<digest>`）
- できた `.sif` のハッシュは、元の digest とは別の値。`.sif` を作った参照（digest 付き）と、`.sif` のハッシュを、両方記録する
- Apptainer は、既定では別の PID 名前空間を作らない。なので OS の観測は、ふつうのプロセスと同じように動くと見ている

## 移すときに引っかかる所

- AIRAS の `requires-python` は `>=3.10,<3.13`。検証機構とテンプレートは `--python 3.13`。関数の呼び出しの観測（引数と戻り値）は、Python 3.12 以上が要る。
