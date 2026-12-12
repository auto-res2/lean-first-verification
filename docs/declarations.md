# 宣言のファイル

役目: 実験リポジトリの宣言（`formal/lean/Declarations.lean`）と主張（`formal/lean/TargetClaims.lean`）の約束を書く。実行の設定（`formal/execution.json`）の欄も、ここに書く。

元のコード: `schema/declarations.py`、`schema/SpecificationTemplate.lean`、`__main__.py` の `lean`。

## formal/lean の中身

| ファイル | 中身 | 書く人 |
|---|---|---|
| `MlReliabilityConditions.lean` | 辞書（ML研究の信頼性条件）。`lean` が、検証機構から写す | 検証機構 |
| `SpecificationTemplate.lean` | 仕様 S のテンプレート。`lean` が、検証機構から写す | 検証機構 |
| `Declarations.lean` | 宣言した値と、仕様 S。値は、決まるまで `opaque` | 研究 |
| `TargetClaims.lean` | ターゲット主張。C（辞書の定義に、この研究の引数を渡した命題。名前は `C1`、`C2` …）と、T（C と T の「かつ」）。`import Declarations` | 研究 |
| `lakefile.toml`、`lean-toolchain`、`lake-manifest.json` | Lean のプロジェクトの設定。Mathlib を使う | 研究（テンプレートから） |

自然言語の欄は、持たない。説明は、`--` のコメントに書く。例は [../examples/scigym_v4/formal/lean/](../examples/scigym_v4/formal/lean/)。

## Declarations.lean の約束

| もの | 書き方 | 読む所 |
|---|---|---|
| 実験コードの commit | `def declaredCommit : String := "<40 桁の commit>"` | `run`、実験コードを読む検証器 |
| 仕様 S | `namespace Specifications` の中に、`def <名前> : Specification := …`（`noncomputable def` でもよい）。`import SpecificationTemplate` が要る | 仕様 S の検査、型、値の範囲、構成、振る舞い、LLM の判定 |
| ライブラリの部品 | `namespace Specifications` の中に、`axiom Library.<ライブラリでの名前> : …` | 仕様 S の検査、`run`（実験の環境にあるかを調べる） |
| 仕様と、宣言した関数のつながり | 宣言した関数（`DeclaredFunction`）の `specification := "<仕様の名前>"` | LLM の判定（宣言した呼び出しとして見せる） |

Python の側は、これらを、ファイルの文字から正規表現で読む（`schema/declarations.py`）。値の中身は、Lean が出す（`#print_behavior` など）。

## 仕様 S のテンプレート

`schema/SpecificationTemplate.lean` の `structure Specification` と `structure CodeLocation`（`namespace Specifications`）。

| 欄 | 中身 |
|---|---|
| `Configuration`、`configuration` | 構成の型と、その値（何を使うか） |
| `Input`、`Output` | 入力と出力の型 |
| `inputRange`、`outputRange` | 入力と出力の範囲 |
| `behavior` | 振る舞い。実験コードそのもの。ここには、その場所（`CodeLocation`）を、文字の字面で書く。`file` と `function` と、仕様の入力に当たる引数の名前（`inputs`。設定値の引数は入れない）。どの版かは、宣言の commit で決まる |

## execution.json の欄

| 欄 | 中身 | 使う所 |
|---|---|---|
| `setup_command`、`command` | 環境を作るコマンドと、実験のコマンド。`command` の最初の語が、実験の Python | [observation/run.md](observation/run.md) |
| `code_paths` | 実験コードの置き場。OS の観測は、ここの関数を、読み書きした関数として記録する | [observation/os_trace.md](observation/os_trace.md) |
| `parallelism` | 並列数（`threadCount`、`gpuCount` など） | [observation/run.md](observation/run.md) |
| `datasets` | データ。`kind` が `parquet` なら表、無ければ npz | [observation/run.md](observation/run.md) |
| `inference_server` | 自前の推論サーバー（配布物、モデルのファイル、実行コマンド、並列数、問い合わせ、残すログの行の形）。無ければ、起動しない | [observation/inference_server.md](observation/inference_server.md) |
| `llm_proxy` | LLM の API との通信の中継 | [observation/llm_proxy.md](observation/llm_proxy.md) |
| `literature` | 実験の前に取得する文献（識別子と版 `source`、取得元 `url`）。artifact の `literature/` に置き、`literature.json` に SHA-256 を記録する | [verifiers/record.md](verifiers/record.md) |
| `outputs` | artifact に入れる、実験の出力（ファイルかフォルダ）。書き込みも見る | [observation/run.md](observation/run.md)、[observation/os_trace.md](observation/os_trace.md) |
| `watch_writes`、`watch_reads` | 書き込みと、読むために開くことを、OS の観測で見るファイルかフォルダ | [observation/os_trace.md](observation/os_trace.md) |

## 見つけられないもの

- 約束の形で書かれていないもの（`declaredCommit` が文字の字面でない、仕様が `namespace Specifications` の外にある、など）は、読めずに止まる。
- 宣言のファイルは、ビルドのときに Lean のコードとして動く（`#eval` やマクロ）。許す書き方の確かめは、まだ無い。
- 命題が、言いたいことを言っているか（形式化の忠実性）は、見ない。

## テスト

- `tests/test_declarations.py`（commit、ライブラリの部品、仕様の名前の読み取り、LLM の判定に見せる部分、宣言のチェックサム）。
- 例の研究のビルドは、workflow `lean`（`.github/workflows/lean.yml`）。
