# 記録の組み立てと判定（verify）

役目: Lean の記録（ML研究の信頼性条件の `Record`）を作り、ターゲット主張の木を判定する。
工程は、準備（workflow）→ 記録の組み立て → Lean 以外の検証＋ビルド（同時）→ Lean の検証 → アップロード（workflow）。

1. 記録の組み立て（`Builder.build`）: Lean に渡す情報を集めるだけ。実験の run の artifact の読み取り（呼び出し、プロセス、ファイルの操作、メモリ、環境、出力、推論サーバー、文献の該当箇所の文）と、artifact の外の事実（実験の run の数、artifact の digest、宣言のチェックサム、リモートの実行のコードのツリー、宣言の commit）。欄ごとに `Observations.<欄>` の定義にして、`formal/lean/Observations.lean` に書く。
2. Lean 以外の検証（`check`）: 検証器の結果の欄（`CHECK_FIELDS`。仕様の検査、文献の判定、agent のログの照合、プロンプトのひな形の照合、取り出しの照合、集計の値の照合、学習とやり取りの照合）と、chat template に合わないプロンプトの数。どの検証も、ほかの検証の結果を使わないので、8 個ずつ同時に回す。結果は、欄ごとに `Checks.<欄>` の定義にして、`formal/lean/Checks.lean` に書く。
   `formal/lean/Values.lean` は、2 つの欄から `Values.record` を組むだけ（推論サーバーの欄は、合わないプロンプトの数を `Checks` のもので上書きする）。記録の全体は `formal/values.json` にも書く。
3. ビルド: Lean 以外の検証と同時に、`Declarations`、`Observations`（記録の大きい部分）、`TargetClaims`、`Judge` をビルドする（Lean 以外の検証は、Lean のビルドを使わない）。
4. Lean の検証: 2 と 3 が終わった後、`Checks` と `Values` をビルドし、`schema/Judge.lean` の `#judgeTree` と `#judge` で、R の真偽を計算して C・T に伝播し、`formal/judgement.json` に書く。

長い並び（64 個を超えるもの）は、64 個ずつに分け、それぞれを `part<番号>` の定義にして、欄の定義はその名前を `List.flatten [part0, part1, …]` でつなぐ（`++` でつなぐと、評価の間、途中の並びが残り、メモリが短い並びの数の 2 乗で増える）（1 つの定義が大きいと、Lean のコンパイルが深く再帰して止まるため）。
観測した値（`ObservedValue`）は、同じものが何度も出る（同じ値が、いくつもの呼び出しに渡される）ので、種類ごとに 1 回だけ `observed<番号>` の定義にして、使う所はその名前にする（ファイルが短くなり、ビルドが速くなる）。`Checks.lean` は、`Observations.lean` で定義した値を、その名前で参照する。
研究のリポジトリの `formal/lean/lakefile.toml` には、`Observations`、`Checks`、`Values` の lean_lib が要る。

元のコード: `verifiers/record.py`、`__main__.py` の `verify`、`schema/Judge.lean`。

## 値の取り方

| 欄 | 取り方 |
|---|---|
| `calls` | OS の観測の、実験コードの関数の呼び出し。関数の名前は「ファイルの名前.関数の名前」。数、文字列、真偽、None の引数は `settings`（JSON の表記）、ほかは `arguments`（並びは要素に分ける）。`reads` と `writes` は、その呼び出しの間に、その関数が読み書きしたファイル（読み込みは、中身をすべて読んだもの） |
| メモリの値 | 場所は `memory`。中身（SHA-256、数、項目の名前）で追う。関数の入口の検査（pydantic）で写し直されても、同じ値になる。（列の名前、値）の組の並びは、項目の名前と、値の並びの SHA-256 を持つ |
| ファイルの値 | 場所は、リポジトリの一番上からのパス。中身の SHA-256 は、artifact の実験の出力か、データの用意の記録から取る |
| `exchanges` | 中継の記録。送った関数は、プロンプトと同じ中身のファイルを読み、レスポンスと同じ中身のファイルを書いた呼び出しの関数（同じ組が何度もあれば、呼び出しの順に 1 つずつ。無ければ、プロンプトと同じ中身のファイルを最初に読んだ呼び出しの関数）。版とキャッシュのトークンの数は、推論サーバーの応答から取る。サンプリングの設定値、シード、打ち切りは、llama.cpp なら応答から、vLLM（`kind: "vllm"`）なら、応答と同じ id のログの行と、トークンの数から取る（[../observation/inference_server.md](../observation/inference_server.md)） |
| `server.chatTemplateCheck` | 推論サーバーの chat template（llama.cpp は `/props`、vLLM は記録した `chat_template_file`）を、リクエストの messages に当て、モデルの入力のプロンプト（llama.cpp は応答、vLLM はログ）と比べる |
| `remoteRun` | 別の計算機で動かした run で、runner が書いた `remote_run.json`。`declaredCodeChecksum` は、宣言した commit の tree（`git rev-parse <commit>^{tree}`）を、ここで計算する。無ければ `none` |
| `codeChecks` | 仕様 S ごとに、仕様 S の検査、コードの場所、型、値の範囲、構成、振る舞い、LLM as a judge（検証。ほかの検証と一緒に、8 個ずつ同時に回す）。構成の違反は、逆向きのもの（`outsideConfiguration`）とほか（`missingFromCode`）に、振る舞いの違反は、副作用（`undeclaredSideEffects`）とほか（`hiddenFailures`）に分ける |
| `literatureEntries`、`literatureJudgements` | 宣言した記載（`DeclaredEntry`）ごとに、場所（`<識別子と版>/<原稿の中のパス>#L<始め>-L<終わり>`）の行を、実験の実行が取得した原稿から読む。LLM as a judge が、読んだ文が宣言した意味を支えるかを判定する |
| `agentLog` | Agent のログのブランチの照合（[agent_log.md](agent_log.md)）と、検索の MCP ツールの結果にある文献、検索を通さない文献の取得の数 |

値が取れなかった欄は、その欄の行が成り立たない値にし、理由を `formal/values_errors.json` に残す。

## 判定

`#judge` は、T（モジュール TargetClaims の定義）と commit の条件（CommitCondition）を展開して「かつ」の項に分ける。C（TargetClaims の定義で、名前が C と数字のもの）は、引数を渡した辞書の定義を開き、その「かつ」の項を子にする。
残りの項（R と、標準ライブラリの記号で始まる式）を決定手続きで計算する。
中身の無い記号に行き着く R は公理、決定手続きの無い R は決まらない、とする。節は、偽の子があれば偽、決まらない子があれば決まらない、ほかは真。
計算の前に、束縛変数（「どの x ∈ L でも」の x など）の内側にあって、その変数によらない値の部分（例: C が R に渡した、記録から作る並び）を、補助の定数に置き換える。
インタプリタは引数の無い定数を 1 回だけ計算するので、x ごとに同じ値を作り直さない。定数は元の式そのものなので、真偽は変わらない。置き換えは計算に渡す写しにだけ行い、反例の表示には元の式を使う。

C は記録だけを受け取り、ほかの C の判定を使わない。なので、C ごとに別の Lean で同時に判定する。
まず `#judgeTree <根の T> Values.record` で、C を開かずに木の形を出す（C の判定は `pending`。C の外の項は、ここで計算する）。
次に、C の名前ごとに 1 回、`#judge <C> Values.record` を動かす（同時に動かす数は、それまでの Lean（ビルドと木の形）の最大のメモリで、使えるメモリの 8 割を割った数。コアの数を超えない）。木の 2 か所に出る C も、判定は 1 回。
最後に、C の判定を木にはめ、C の外の節を、上の規則で子の判定からまとめ直す。C には、判定にかかった秒数（`seconds`。Lean の起動を含む）を付ける。

偽の R には、反例（`counterexamples`）を付ける。本体が「どの x ∈ L でも P x」なら、P を満たさない L の要素が、記録の L の何番目か（1 から数える）。
この形の R は、L を先頭から 1 回なめて P を満たさない要素を集め、その有無で真偽を決める。真偽と反例を、1 回の計算で出す。
入れ子なら、内側の番号も続ける（例: `record.series の 3 番目、その中の 5 番目`）。1 段ごとに 20 個まで出し、残りは数だけ書く。
「かつ」の R は、偽の項の反例。ほかの形（存在、含意の前提で止まるもの、等式）は、反例を出さない。反例が取れなくても、判定は変えない。

## 宣言の値

判定の後、`#declared Declarations` で、宣言（モジュール Declarations）の、名前空間の外にある、引数の無い値の定義を JSON にし、`formal/declared.json` に書く。
論文の `\decl{<鍵>}` は、これを引く（[paper.md](paper.md)）。値は、Lean のインタプリタで計算したもの（`11 * 3` は 33）。
構造体は欄の名前の object、並びは array、組は 2 つの要素の array、Option は null か中身。有理数は、記録と同じく「分子/分母」の文字（整数なら分子だけ）。
関数、型、命題の欄と、インスタンスと、名前空間の中の定義（仕様 S の `Specifications` など）は出さない。

## 見つけられないもの

- メモリの値は中身で追うので、同じ中身の別の値を区別しない。
- 並びの長さが観測の上限（`VALUE_LIMIT`）を超えた値は、中身が取れない。

## 時間の内訳

verify は、工程ごとの秒数を「時間 <工程>: <秒> s」の行でログに出す。工程は、記録の組み立て、Lean 以外の検証＋ビルド、Lean の検証。
その中の内訳として、Lean 以外の検証の全体と検証器ごと（仕様の検査は、仕様と検査ごと）、各ビルド、Lean の検証の R の計算と伝播も出す。
