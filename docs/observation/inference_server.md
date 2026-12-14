# 推論サーバーの用意と記録

役目: 自前の推論サーバー（LLM を動かすサーバー）を、実験のプロセスの外で用意し、起動し、測り、記録する。サーバーの種類（llama.cpp、vLLM など）に固有の名前は、ここには埋めない。実行の設定と、宣言の問い合わせの引数で渡す。

元のコード: `observation/run.py` の `_start_inference_server`、`_stop_inference_server`、`_sample`。

## 入力

`execution.json` の `inference_server`（無ければ、何もしない）。

| 欄 | 中身 |
|---|---|
| `kind` | 応答とログの読み方。`vllm` なら vLLM の形で読む（無ければ llama.cpp の形）。読むのは検証器（`verifiers/record.py`）で、観測は種類を問わない |
| `archive` | サーバーの配布物。`location`（URL かパス）、`path`（置く場所）、`extract_to`（展開する場所）。`path` を書かなければ、写さずに、その場でチェックサムを計算する（計算機の上の大きなコンテナのイメージなど）。`extract_to` を書かなければ、展開しない |
| `source` | 配布物の代わりに、ソースから組むとき。`repository`（git の URL）、`tag`、`commit`（tag が指すはずの commit）、`path`（取り出す場所）、`modules`（組むときと動かすときに要る環境モジュール。無ければ書かない）、`configure` と `build`（組むコマンド）、`version_command`（組んだものの版を表示するコマンド） |
| `model` | モデルのファイルかフォルダ。`location`（URL かパス）、`path`（置く場所）。`path` を書かなければ、写さずに、その場でチェックサムを計算する |
| `chat_template_file` | chat template のファイルのパス（問い合わせで chat template を答えないサーバーのとき）。中身を記録する |
| `command` | サーバーの実行コマンドと引数 |
| `parallelism` | サーバーの並列数（`threadCount`、`processCount`、`gpuCount`）。実験のプロセスの `parallelism` とは別に書く |
| `ready_url` | 応答するまで待つ URL。200 が返れば、起動している |
| `queries` | 起動した後に、サーバーに問い合わせる URL（GET）。名前 → URL |
| `loaded_model_keys` | 問い合わせの結果のうち、サーバーが読み込んだモデルのファイルのパスがある場所（`queries` の名前から始まる、キーの並び） |
| `log_pattern` | サーバーの出力のうち、artifact に残す行の形（正規表現） |
| `processed_pattern` | 残した行のうち、処理したリクエストの数として数える行の形（無ければ `log_pattern`） |
| `template_variables` | chat template を当てるときに渡す値（`bos_token` など。transformers がトークナイザーの設定から渡すもの） |

中継（[llm_proxy.md](llm_proxy.md)）の `upstream` に、このサーバーの URL を書く。鍵が要らなければ、`key_variable` は書かない。

llama.cpp のサーバーでの例。

```json
"inference_server": {
  "archive": {"location": "https://github.com/ggml-org/llama.cpp/releases/download/<版>/<配布物>.tar.gz",
              "path": "server/llama.tar.gz", "extract_to": "server"},
  "model": {"location": "https://huggingface.co/<リポジトリ>/resolve/<revision>/<ファイル>.gguf", "path": "models/model.gguf"},
  "command": ["server/<フォルダ>/llama-server", "-m", "models/model.gguf", "--port", "18081", "-t", "2", "-np", "1", "-c", "8192", "-v"],
  "parallelism": {"threadCount": 2, "processCount": 1, "gpuCount": 0},
  "ready_url": "http://127.0.0.1:18081/health",
  "queries": {"props": "http://127.0.0.1:18081/props"},
  "loaded_model_keys": ["props", "model_path"],
  "log_pattern": "stop processing|n_slots"
}
```

GPU の計算機（RIKYU の GB200）で、llama.cpp を tag から CUDA で組むときの例（`archive` の代わりに書く）。

```json
"source": {"repository": "https://github.com/ggml-org/llama.cpp", "tag": "b12977", "commit": "1579b02545274244eb159d204218d8dfab37baf0",
           "path": "server/llama.cpp", "modules": ["cuda/12.9.2"],
           "configure": ["cmake", "-S", "server/llama.cpp", "-B", "server/build", "-DGGML_CUDA=ON", "-DCMAKE_CUDA_ARCHITECTURES=100",
                         "-DLLAMA_CURL=OFF", "-DCMAKE_BUILD_TYPE=Release"],
           "build": ["cmake", "--build", "server/build", "-j", "32", "--target", "llama-server"],
           "version_command": ["server/build/bin/llama-server", "--version"]}
```

`command` の最初は `server/build/bin/llama-server` になる。

RIKYU の GB200 で、vLLM の公式のコンテナのイメージ（共有の場所の SIF）を apptainer で動かすときの例。イメージとモデルのフォルダは写さない。
SIF を開く道具（`unsquashfs`）が要る。run を起動する側（ジョブのスクリプト）が入れて、`PATH` に置く。

```json
"inference_server": {
  "kind": "vllm",
  "archive": {"location": "<共有の場所>/vllm-openai_v0.35.0-aarch64.sif"},
  "model": {"location": "<hub>/models--<組織>--<モデル>/snapshots/<revision>"},
  "chat_template_file": "<hub>/models--<組織>--<モデル>/snapshots/<revision>/chat_template.jinja",
  "command": ["apptainer", "exec", "--nv", "--bind", "<hub>:<hub>:ro", "<共有の場所>/vllm-openai_v0.35.0-aarch64.sif",
              "vllm", "serve", "<hub>/models--<組織>--<モデル>/snapshots/<revision>", "--served-model-name", "<名前>", "--port", "18081",
              "--enable-log-requests", "--log-level", "DEBUG", "--enable-prompt-tokens-details", "--no-enable-prefix-caching",
              "--max-model-len", "32768", "--max-num-seqs", "4"],
  "parallelism": {"threadCount": 32, "processCount": 1, "gpuCount": 1},
  "ready_url": "http://127.0.0.1:18081/v1/models",
  "queries": {"models": "http://127.0.0.1:18081/v1/models"},
  "loaded_model_keys": ["models", "data", 0, "root"],
  "log_pattern": "Received request|details: prompt|non-default args",
  "processed_pattern": "Received request",
  "template_variables": {"bos_token": "<s>", "eos_token": "</s>"}
}
```

vLLM は、llama.cpp が応答に載せる値の一部を、応答に載せない。検証器は、次の所から読む（vLLM 0.35.0 で確かめた）。

| 値 | 読む所 |
|---|---|
| サンプリングの設定値、シード | ログの `Received request <id>: params: SamplingParams(...)`（`--enable-log-requests`）。設定値は、温度、top-k、top-p、min-p、repetition_penalty、presence_penalty、frequency_penalty の順 |
| モデルの入力のプロンプト | ログの `Request <id> details: prompt: ...`（`--log-level DEBUG` のときだけ出る） |
| コンテキスト長 | 問い合わせ `models` の `max_model_len` |
| リクエストの同時処理数 | 起動のログの `non-default args` の `max_num_seqs`（`--max-num-seqs` を書かなければ 0） |
| 打ち切り | 応答の `usage` の、プロンプトと出力のトークンの数の和が、コンテキスト長に達したか（vLLM は、長すぎるプロンプトを切り詰めずに 400 で断る） |
| 版、キャッシュのトークンの数 | 応答の `system_fingerprint` と `usage`（llama.cpp と同じ） |

ログの行は、応答の `id` と同じ id で、やりとりに結びつける。

## 仕組み

1. モデルのファイルを、`location` から取得する。取得しながら SHA-256 を計算し、記録する。
2. サーバーを用意する。
   - `archive` なら、`location` から取得してチェックサムを記録し、展開する（展開先の外に出るパスは、受け付けない）。
   - `source` なら、組む。
     - `modules` が、すべて読み込まれているか（環境変数 `LOADEDMODULES`）を確かめる。読み込むのは、run を起動する側（ジョブのスクリプト）。
     - `repository` を、履歴ごと、中身は取り出すときに取る形（`--filter=blob:none`）で取得し、`tag` を取り出す。取り出した commit が `commit` と違えば、止まる。llama.cpp は、版の番号を commit の数で決めるので、履歴が要る（`--depth 1` だと、番号は 1 になる）。
     - `configure` と `build` を動かす。
     - `version_command` の表示に、取り出した commit の頭（7 字以上）が無ければ、止まる。
3. `command` で、サーバーを起動する。
   - 並列数は、実験のプロセスと同じ環境変数（スレッドの数、`CUDA_VISIBLE_DEVICES`）で渡す。サーバーが引数で受けるものは、`command` に書く。
   - 出力（標準出力と標準エラー）は、一時のファイルに書く。
4. `ready_url` が 200 を返すまで待つ（0.1 秒ごと、1800 秒まで）。その前にサーバーが終われば、止まる。
5. `queries` の URL に GET で問い合わせ、返った JSON を、そのまま記録する。
6. `loaded_model_keys` の先にあるパスのファイルの SHA-256 を計算し、`loadedModel` に記録する。サーバーが、用意したファイルと別のファイルを読み込めば、チェックサムが違う。
   - フォルダのチェックサムは、中のすべてのファイルの「相対パス SHA-256」の行を、パスの順に並べたものの SHA-256（リンクは先をたどる）。モデルのフォルダも同じ。
7. 中継を起動し、実験を動かす。その間、実験のプロセスと同じ間隔（10 ミリ秒）で、サーバーのプロセスの木を測り、最大を残す。メモリ（`VmRSS`）、スレッドの数、プロセスの数、GPU を使うプロセスの数、GPU のメモリ使用量（`nvidia-smi` の `used_memory` の、木の和）。
8. 実験が終わったら、サーバーのプロセスの木の、プロセスごとの最大のメモリ使用量（OS が持っている `VmHWM`）を読んで最大のものを取り、サーバーを止める。
9. 出力のうち、`log_pattern` に合う行だけを、`inference_server.log` に残す。出力のすべては、消す。
   - llama.cpp のサーバーは、実際に使われた設定値と最終のプロンプトを、詳しいログの設定（`-v`）のときだけ応答に入れる。その設定の出力は大きい（手元の試しでは、数回の呼び出しで 2.8 MB）ので、すべては artifact に入れない。
10. `inference_server.json` を書く。

## 出力

`run-output/inference_server.json`。読む問い合わせは `artifact_json`（[../verifiers/github.md](../verifiers/github.md)）。

| 欄 | 中身 |
|---|---|
| `archive` | 配布物の `location` と `checksum` |
| `source` | ソースから組んだとき（`archive` の代わり）。`repository`、`tag`、取り出した `commit`、読み込まれていた環境モジュール（`loadedModules`）、`configure`、`build`、版の表示（`version`） |
| `model` | モデルのファイルの `location`、`path`（写さなければ `location`）、`checksum` |
| `chatTemplate` | `chat_template_file` の中身（書いたときだけ） |
| `command`、`environmentVariables` | 起動に使ったコマンドと、渡した環境変数 |
| `queries` | 問い合わせの名前 → 返った JSON |
| `loadedModel` | サーバーが読み込んだと答えたファイルの `path` と `checksum` |
| `usage` | `configured`（宣言した並列数）、`sampled`（実行中の最大。`peakMemoryMebibytes`、`peakThreadCount`、`peakProcessCount`、`peakGpuProcessCount`、`peakGpuMemoryMebibytes`）、`final`（`maxMemoryMebibytes`） |

`run-output/inference_server.log`。サーバーの出力のうち、`log_pattern` に合う行。読む問い合わせは `artifact_line_count`。

レスポンスに入る値（設定値、最終のプロンプト、切り詰め、キャッシュ）は、中継の記録から、`llm_response_values` と `chat_template_check` で読む（[../verifiers/communication.md](../verifiers/communication.md)）。

## 見つけられないもの

- `queries` の値と `loadedModel` のパスは、サーバーが答えたもの。サーバーの答えが正しいかは、見ない。
- vLLM のサンプリングの設定値、シード、モデルの入力のプロンプト、同時処理数は、サーバーがログに書いたもの。ログが正しいかは、見ない。
- 実験が失敗したときは、記録を書かずに、サーバーを止める（`execute` が、どこで止まっても、終わるときに止める）。
- サーバーのプロセスは、OS の観測（ptrace）の下では動かさない。サーバーが読み書きしたファイルと、外への接続は、記録しない。
- 最大のメモリは、木のうち一番大きいプロセスの `VmHWM`（実行中の最大と同じく、プロセスの和ではない）。止める前に終わった子プロセスの分は入らない。
- 起動する計算機は、実験と同じ 1 台。別の計算機で動くサーバーは、扱わない。
- llama.cpp は、RIKYU の GB200 で、実験リポジトリの run として動かした。vLLM は、RIKYU の GB200 で手で起動して応答とログの形を確かめたが、run としては、まだ動かしていない。
- vLLM のコンテナを動かす apptainer と `unsquashfs` は、記録しない（起動するのは `command`）。
- `source` の環境モジュールは、読み込まれているかを見るだけ。読み込むのは、run を起動する側。
- 組んだものが `commit` から来たかは、版の表示に commit の頭が出るかで見る。表示に commit を出さないプログラムは、組めても止まる。
- GPU のメモリは、`nvidia-smi` が返すプロセスごとの値。数を返さない行（`[N/A]`）は 0 とする。GB200 では、まだ確かめていない。

## テスト

- `tests/test_inference_server.py` の `test_the_server_is_prepared_started_measured_and_recorded`（サーバーは、応答を返すだけの作り物）。
- `tests/test_inference_server.py` の `test_a_local_image_and_model_folder_are_checksummed_in_place`（イメージとモデルのフォルダを写さず、フォルダのチェックサムを計算する）。
- `tests/test_record.py` の `test_vllm_values_come_from_the_log_lines_with_the_response_id`（vLLM のログの形の作り物から、設定値、シード、プロンプト、打ち切り、同時処理数を読む）。
