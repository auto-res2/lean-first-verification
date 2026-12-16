# ML研究の信頼性条件

ML 研究でよく取る工程について、宣言するものと、検証するものを、先に決めておく辞書。Lean の定義は `src/formal_first_verification/schema/MlReliabilityConditions.lean`（表の「Lean」の列が、その名前）。

- ML 研究での一般的な工程を、クラスタ（小分類）に分ける
- 小分類ごとに、工程を表す文を、「検証するもの」がすべて真であること、と定義する。文の変数は、工程の入力（データセット X など）、宣言するもの（関数 F など）、出力（データセット Y など）を表す。「宣言と一致する」は、宣言するものの変数の値と一致すること
- Lean では、小分類ごとに、まず信頼性条件の定義（R。表の 1 行に 1 つ）を表と同じ順に並べ、その後に定義を置く。R の説明の文は、表の「条件名（検証器）：検証するもの」
- 定義は、ほかの工程を見ない。工程どうしのつながりは、ターゲット主張の中で、前の工程の出力の変数を、次の工程の入力の変数に渡して表す（例: 読み込みの Y を、プロンプトの作成の D に渡す）。工程の順番も、この渡し方で決まる
- 宣言した関数と出力の名前は 1 つの工程でだけ使う
- 「検証するもの」の読み方
  - 検証器が「公理」の行が、いちばん下にある
  - 「Lean に渡された〜」の行は、Lean に渡された記録についての命題で、Lean が決める
  - 実験について言えるのは、この 2 つを合わせたときである。例: 「Lean に渡された記録に、関数 F の呼び出しで、読んだファイルがファイル Z、戻り値がデータセット Y のものがある」（検証）と、「実験のプロセスの読み込みの値は、OS レベルで観測され、artifact に記録される」「AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される」（公理）から、「実験で、F に Z を読ませたら Y が返った」が言える
- Lean に渡された記録（`record : Record`）は、検証器から Lean に渡された値のすべて。研究ごとに、値を 1 つ、Lean の値のファイルに書く。宣言した commit だけは、宣言の値
- その工程で使わないもの（シード、正解のファイル、ブラックリストなど）は、宣言を空（none、空の並び）にする。行は、空のときも置く
- 同じ関数を繰り返し呼ぶ工程では、入力と出力の変数を、呼び出しごとの並びにする（i 番目どうしが同じ呼び出し）。1 回だけの工程は、長さ 1 の並びにする
- 系列は、1 問（環境との相互作用の 1 つの環境）の呼び出しの並び。観測が記録した、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番から決まる。自分の呼び出しがある子孫のプロセスごとに、そのプロセスの呼び出しと、親のプロセスでそのプロセスが動いている間に始まった呼び出しを、1 つの系列とする。そうしたプロセスが無ければ、記録の呼び出し全体を 1 つの系列とする（Lean: `Record.series`）。実験コードは、1 問ずつ手法を別のプロセスで動かし、1 つのプロセスで同時に複数の問題を扱わない
- 宣言する数（呼び出しの数、エポック数、試行の回数、出力の数、ファイルの数）は、ちょうどの数か、上限（実行中に決まる繰り返しの場合）のどちらかで宣言する
- どの定義も、先頭に commit の条件（R0）を持つ。どの定義にも入るので、共通にしている
- 条件は列挙し切れない（随時、修正・拡張する）ので、この表にあるものを満たすことを、「信頼できる」とする
- artifact への記録
  - 実験のプロセスの外で観測する: 別の step で、OS のコマンドで読む（公理。AIRAS の仕組み）
  - 実験のプロセスの実行中に観測する: 別のプロセスが、一定の間隔で、OS から読む（公理。AIRAS の仕組み）
  - 実験のプロセスの起動時に渡す: 環境変数として渡す（公理。AIRAS の仕組み）
  - 実験のプロセスの終了時に観測する: OS の返り値を受け取る（公理。AIRAS の仕組み）
  - 実験のプロセスを OS レベルで観測する: 実験のプロセスを子として起動し、ファイルの読み書き、外への接続、実験コードの関数の呼び出し（引数、戻り値、シード、乱数生成器）を、外から記録する（公理。AIRAS の仕組み）
  - 実験のプロセスの通信を中継で観測する: 実験のプロセスの外で、LLM の API との通信を中継し、リクエストとレスポンスを記録する（公理。AIRAS の仕組み）
  - agent のログに残る: 呼び出しと結果は、agent の実行環境がログに記録し、hook が GitHub に足す（公理。agent の実行環境と AIRAS の仕組み）
- グローバルな仮定
  - Lean の形式化器は信用できる（仕様 S が、元の文と合っているかは、この仮定に移る）

## commit の条件（R0）

どの定義にも入るので、共通にしている。HARKing の条件を含む。対象の commit は、宣言した commit。Lean: `R0 record`

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| artifact への記録条件 | workflow ファイルが checkout した commit は、artifact に記録される | 公理（AIRAS の仕組み） | `R0.checkoutRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された commit を読む | 公理（AIRAS の仕組み） | `R0.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `R0.converted` |
| 宣言一致の条件 | 対象の commit と、Lean に渡された commit が一致する | Lean | `R0.commitMatches` |
| HARKing の条件 | 宣言は、実験の run が始まる前の commit に含まれている | GitHub | `R0.declarationBeforeRun` |

## 共通の信頼性条件の定義

どの小分類でも同じ文で入る行。小分類の表では、同じ Lean の名前で入る。

### artifact の digest

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |

### 仕様 S の条件

引数 s は、その工程の仕様 S の名前。

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |

### 乱数

引数 f は関数の名前。宣言が none なら、シードを渡していない、乱数生成器を使っていない、を確かめる。

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

### 引数の観測

引数 f は関数の名前。OS の観測が引数を読めなかった呼び出しでは、引数が空になる。空のまま、引数についての行が真にならないように、この行で確かめる。

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| artifact への記録条件 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |

### 系列

引数 f は関数の名前。X は、関数 F に渡される値のうち、同じ系列の前の呼び出しから来るべきもの。n は、系列ごとの呼び出しの上限（宣言しなければ none で、確かめない）。

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| 入力と出力の条件 | 関数 F に渡された X の値は、どれも同じ系列でそれより前に始まった呼び出しが返したか書いたものである | Lean | `FromEarlierInSeries` |
| コードの条件 | どの系列でも、関数 F の呼び出しの数は宣言した上限以下である（上限を宣言した場合） | Lean | `CallsWithinSeriesLimit` |
| 〃 | 関数 F のどの呼び出しも、どれかの系列に入っている | Lean | `CallsInSeries` |

### agent がその場所の中身を閲覧していない（R の中で使う補助）

Lean: `AgentDidNotView record B`（B は、場所と、行ごとのハッシュ値のブラックリスト）。検証器は、Agentのログを検証する（ブラックリストとの照合、ログの改変の検知）。

- agent のログにある道具の呼び出しには、すべて、hook の値が付いている
- 積み上がったログから計算し直したハッシュチェーンの値は、hook が足した値と、すべて合う
- ログのブランチに、書き換え（force push）と削除は無い
- 実験の run の起動より後に、ログのブランチに足された commit がある
- 照合したブラックリストに、B の場所と、行ごとのハッシュ値がある
- 道具の呼び出しの引数に、B の場所は無い
- 道具の戻り値に、B の場所の中身の行は無い

## 計算環境

### ハードウェア・OS

**定義**: 計算環境 E を使用する（Lean: `UsesEnvironment record E`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| E | 宣言 | `DeclaredHardwareAndOs` | 計算機の値（OS の名前と版、カーネルの版、CPU と GPU のデバイス名、コア数、スレッド数、メモリの容量、台数）、メモリ使用量の上限、並列数（スレッド数、プロセス数、使う GPU の数）、別の計算機で動かすか |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験に使われた計算機の値（OS の名前と版、カーネルの版、CPU と GPU のデバイス名、コア数、スレッド数、メモリの容量、台数）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesEnvironment.machineRecorded` |
| 〃 | 並列数（スレッド数、プロセス数、使う GPU の数）は、起動時に実験のプロセスに渡され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesEnvironment.parallelismRecorded` |
| 〃 | 実験のプロセスの実行中の値（スレッド数、プロセス数、GPU を使うプロセスの数、メモリ使用量）は、実行中に観測され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesEnvironment.usageRecorded` |
| 〃 | 実験のプロセスの最大メモリ使用量は、終了時に観測され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesEnvironment.maxMemoryRecorded` |
| 〃 | 観測の仕組みは、実験のプロセスを動かす計算機の上で、そのプロセスを起動して観測する | 公理（AIRAS の仕組み） | `UsesEnvironment.observedOnMachine` |
| 〃 | 別の計算機で動かした実行の値（送ったコードとファイル、作業の場所の最初のファイル、記録のチェックサム）は、実験のプロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesEnvironment.remoteRunRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `UsesEnvironment.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `UsesEnvironment.converted` |
| 宣言一致の条件 | Lean に渡された計算機の値は、宣言と一致する | Lean | `UsesEnvironment.environmentMatches` |
| 〃 | Lean に渡された並列数は、宣言と一致する | Lean | `UsesEnvironment.parallelismMatches` |
| 〃 | Lean に渡された実行中の値は、Lean に渡された並列数を超えない | Lean | `UsesEnvironment.usageWithinParallelism` |
| 〃 | Lean に渡された実行中のメモリ使用量は、Lean に渡された最大メモリ使用量を超えない | Lean | `UsesEnvironment.usageWithinMaxMemory` |
| 〃 | Lean に渡された最大メモリ使用量は、宣言した上限以下である | Lean | `UsesEnvironment.maxMemoryWithinLimit` |
| 〃 | 別の計算機で動かしたかどうかは宣言と一致する | Lean | `UsesEnvironment.remoteMatches` |
| 〃 | （別の計算機で動かす場合）計算機に送ったコードのチェックサムは、宣言した commit のコードのチェックサムと一致する | Lean | `UsesEnvironment.sentCodeMatches` |
| 〃 | （別の計算機で動かす場合）計算機の作業の場所の最初のファイルは、送ったコードのファイルだけである | Lean | `UsesEnvironment.freshWorkspace` |
| 〃 | （別の計算機で動かす場合）持ち帰った記録のチェックサムは、計算機の側で計算したチェックサムと一致する | Lean | `UsesEnvironment.returnedRecordMatches` |

### コード・依存ライブラリ

**定義**: コードと依存ライブラリ K を使用する（Lean: `UsesCode record K`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| K | 宣言 | `DeclaredCode` | 言語とランタイムの版、依存ライブラリの名前と版、git から入れたライブラリの取得元と commit、実行コマンド、引数、設定（環境変数） |

リポジトリの commit は、commit の条件（R0）で宣言する。

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験に使われた言語と依存ライブラリの値（言語、ランタイムの版、依存ライブラリの名前と版、git から入れたライブラリの取得元と commit）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesCode.languageRecorded` |
| 〃 | 実行の値（実行コマンド、引数、設定）は、起動時に実験のプロセスに渡され、artifact に記録される | 公理（AIRAS の仕組み） | `UsesCode.executionRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `UsesCode.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `UsesCode.converted` |
| 宣言一致の条件 | Lean に渡された言語と依存ライブラリの値は、宣言と一致する | Lean | `UsesCode.languageMatches` |
| 〃 | Lean に渡された git から入れたライブラリの取得元と commit は、宣言と一致する | Lean | `UsesCode.gitDependenciesMatch` |
| 〃 | Lean に渡された実行の値は、宣言と一致する | Lean | `UsesCode.executionMatches` |

## データセット

### データセットのダウンロード

**定義**: データセット X をダウンロードし、ファイル Z を得る（Lean: `DownloadsDataset record X Z`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 宣言 | `DeclaredDataset` | 名前、URL またはパス、チェックサム、件数と項目（名前、型、形） |
| Z | 出力 | `ObservedDatasetFile` | ダウンロードしたファイルの、URL またはパス、チェックサム、件数と項目、手元のパス、置いたフォルダ、行ごとの SHA-256 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験の前にダウンロードしたファイルの値（URL またはパス、ファイルのチェックサム、件数、項目）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `DownloadsDataset.recorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `DownloadsDataset.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `DownloadsDataset.converted` |
| 入力と出力の条件 | Lean に渡された、ダウンロードしたファイルの値（パス、チェックサム、件数、項目）は、ファイル Z の値と一致する | Lean | `DownloadsDataset.inRecord` |
| 宣言一致の条件 | 宣言したデータセットの URL またはパスは、Lean に渡された URL またはパスにある | Lean | `DownloadsDataset.declaredInRecord` |
| 〃 | Lean に渡されたどのダウンロードでも、URL またはパスは宣言したデータセットのものである | Lean | `DownloadsDataset.onlyDeclared` |
| 〃 | Lean に渡されたどのダウンロードでも、ファイルのチェックサムは宣言と一致する | Lean | `DownloadsDataset.checksumMatches` |
| 〃 | Lean に渡されたどのダウンロードでも、データの件数と項目（名前、型、形）は宣言と一致する | Lean | `DownloadsDataset.fieldsMatch` |

### データセットの読み込み

**定義**: ファイル Z を、関数 F で読み込み、データセット Y を得る（Lean: `LoadsDataset record Z F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Z | 入力 | `List ObservedDatasetFile` | 読み込むファイル |
| F | 宣言 | `DeclaredLoad` | 読み込みの関数、引数、仕様 S、呼び出しの数、説明変数と目的変数の項目、正解のファイル（正解が別のファイルでなければ none）、評価指標の関数の名前（評価指標の計算の宣言と同じ値）、テストデータのブラックリスト（場所と、行ごとのハッシュ値。分割の関数があれば空） |
| Y | 出力 | `List (List ObservedValue)` | 読み込みの関数が返した値（並びは要素に分ける） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの読み込みの値（関数の名前、引数、読み込んだファイルのチェックサム、読み込んだデータの件数、項目、値、読み書きした関数、読み書きしたファイル）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `LoadsDataset.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `LoadsDataset.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `LoadsDataset.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡された読み込みの呼び出しの数は、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `LoadsDataset.callCountMatches` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `LoadsDataset.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、読んだファイルがファイル Zᵢ、戻り値がデータセット Yᵢ のものがある | Lean | `LoadsDataset.callMaps` |
| 〃 | どの i でも、データセット Yᵢ の件数と項目は、ファイル Zᵢ の件数と項目と一致する | Lean | `LoadsDataset.shapeMatches` |
| 〃 | どの i でも、データセット Yᵢ の値は、ファイル Zᵢ の値と一致する | Lean | `LoadsDataset.valuesMatch` |
| 〃 | Lean に渡された記録に、どのファイル Zᵢ のフォルダへの書き込みも無い | Lean | `LoadsDataset.folderUnchanged` |
| 宣言一致の条件 | 宣言した説明変数と目的変数の項目は、どのデータセット Yᵢ の項目とも一致する | Lean | `LoadsDataset.fieldsDeclared` |
| リーク防止の条件 | （正解が別のファイルの場合）正解のファイルを読んだどの呼び出しも、評価指標の関数のものである | Lean | `LoadsDataset.answerReadOnlyByEvaluation` |
| 〃 | （分割の関数が無い場合）agent は、テストデータの中身を閲覧していない | Agentのログを検証する（ブラックリストとの照合、ログの改変の検知） | `LoadsDataset.testDataNotViewed` |

### データセットの取り出し・生成

**定義**: 関数 F で、データセット Y を取り出す、または生成する（ライブラリの中のデータセットを取り出す場合を含む）（Lean: `GeneratesDataset record F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| F | 宣言 | `DeclaredGeneration` | 生成の関数、引数、仕様 S、呼び出しの数、生成するデータの件数と項目、正解の項目、正解を入力に受け取ってよい関数（評価指標の関数、正解から観測を作る環境の関数）、正解のブラックリスト（場所と、行ごとのハッシュ値）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y | 出力 | `List ObservedValue` | 生成の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの生成の値（関数の名前、引数、返したデータ、渡されたシード、使われた乱数生成器の名前）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `GeneratesDataset.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `GeneratesDataset.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `GeneratesDataset.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡された生成の呼び出しの数は、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `GeneratesDataset.callCountMatches` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `GeneratesDataset.functionMatches` |
| 入力と出力の条件 | データセット Y のどの値も、関数 F のどれかの呼び出しが返したものである | Lean | `GeneratesDataset.callMaps` |
| 宣言一致の条件 | データセット Y の件数は宣言と一致し、Y のどの値の項目も宣言と一致する | Lean | `GeneratesDataset.fieldsMatch` |
| リーク防止の条件 | 正解の項目を入力に受け取ったどの呼び出しも、宣言した関数のものである | Lean | `GeneratesDataset.answerOnlyToDeclared` |
| 〃 | agent は、データセット Y の正解の中身を閲覧していない | Agentのログを検証する（ブラックリストとの照合、ログの改変の検知） | `GeneratesDataset.answersNotViewed` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

### 環境との相互作用

**定義**: 環境 E に、関数 F で入力 X を渡し、観測 Y を得る（Lean: `InteractsWithEnvironment record E X F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| E | 入力 | `List ObservedValue` | 環境 |
| X | 入力 | `List (List ObservedValue)` | 環境に渡す入力 |
| F | 宣言 | `DeclaredInteraction` | 相互作用の関数、引数、仕様 S、環境と入力を渡す引数の名前、環境ごとの呼び出しの上限、入力の項目の名前と範囲（下限、上限）、観測の項目、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y | 出力 | `List (List ObservedValue)` | 相互作用の関数が返した観測 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの相互作用の値（関数の名前、引数、渡された環境と入力、返した観測、渡されたシード、使われた乱数生成器の名前、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `InteractsWithEnvironment.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `InteractsWithEnvironment.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `InteractsWithEnvironment.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `InteractsWithEnvironment.functionMatches` |
| 〃 | 関数 F のどの呼び出しも、どれかの系列に入っている | Lean | `CallsInSeries` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力が環境 E のどれかと入力 Xᵢ、戻り値が観測 Yᵢ のものがある | Lean | `InteractsWithEnvironment.callMaps` |
| 〃 | 関数 F に渡された入力 X の値は、どれも同じ系列でそれより前に始まった呼び出しが返したか書いたものである | Lean | `FromEarlierInSeries` |
| 〃 | どの系列でも、関数 F の呼び出しが受け取った環境は 1 つだけである | Lean | `InteractsWithEnvironment.oneEnvironmentPerSeries` |
| 〃 | どの環境も、関数 F の呼び出しがある系列は 1 つだけである | Lean | `InteractsWithEnvironment.oneSeriesPerEnvironment` |
| コードの条件 | Lean に渡された入力は、どの呼び出しでも、宣言した範囲に入っている | Lean | `InteractsWithEnvironment.inputsInRanges` |
| リーク防止の条件 | 観測 Y のどの値でも、項目は宣言した観測の項目だけである | Lean | `InteractsWithEnvironment.observedFieldsOnly` |
| コードの条件 | Lean に渡された呼び出しの数は、どの環境でも、宣言した上限以下である | Lean | `InteractsWithEnvironment.callsWithinLimit` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

### データセットの統計量の計算

**定義**: データセット X から、関数 F で、前処理の統計量 S を計算する（Lean: `ComputesStatistics record X F S`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 入力 | `List (List ObservedValue)` | 統計量を計算するデータ |
| F | 宣言 | `DeclaredStatisticsComputation` | 統計量の計算の関数、引数（設定値）、仕様 S |
| S | 出力 | `List (List ObservedValue)` | 統計量の計算の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの統計量の計算の値（関数の名前、引数、渡されたデータ、返した統計量）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `ComputesStatistics.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `ComputesStatistics.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `ComputesStatistics.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `ComputesStatistics.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力がデータセット Xᵢ、戻り値が統計量 Sᵢ のものがある | Lean | `ComputesStatistics.callMaps` |
| リーク防止の条件 | Lean に渡された記録で、関数 F のどの呼び出しでも、渡されたデータは、どれか 1 つのデータセット Xᵢ だけである | Lean | `ComputesStatistics.onlyInputData` |

### データセットの前処理

**定義**: データセット X を、統計量 S を使い、関数 F で前処理し、データセット Y を得る（統計量を使わない前処理では、Sᵢ は空）（Lean: `Preprocesses record X S F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 入力 | `List (List ObservedValue)` | 前処理するデータ |
| S | 入力 | `List (List ObservedValue)` | 前処理に使う統計量（統計量を使わない前処理では、空） |
| F | 宣言 | `DeclaredPreprocess` | 前処理の関数、引数（設定値）、仕様 S、呼び出しの数、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y | 出力 | `List (List ObservedValue)` | 前処理の関数が返した値 |

訓練データとテストデータに別々に行う場合は、それぞれを、この定義の別の C にする。

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの前処理の値（関数の名前、引数、渡されたデータ、渡された統計量、返したデータ、渡されたシード、使われた乱数生成器の名前）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `Preprocesses.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `Preprocesses.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `Preprocesses.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡された前処理の呼び出しの数は、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `Preprocesses.callCountMatches` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `Preprocesses.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力がデータセット Xᵢ と統計量 Sᵢ、戻り値がデータセット Yᵢ のものがある | Lean | `Preprocesses.callMaps` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

### データセットの分割

**定義**: データセット X を、関数 F で分割し、訓練データ Y₁ とテストデータ Y₂ を得る（Lean: `Splits record X F Y₁ Y₂`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 入力 | `List (List ObservedValue)` | 分割するデータ |
| F | 宣言 | `DeclaredSplit` | 分割の関数、引数（設定値）、仕様 S、呼び出しの数、宣言した割合から決まる訓練データとテストデータの件数、テストデータのブラックリスト（場所と、行ごとのハッシュ値）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y₁ | 出力 | `List (List ObservedValue)` | 訓練データ |
| Y₂ | 出力 | `List (List ObservedValue)` | テストデータ |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの分割の値（関数の名前、引数、渡されたデータ、返したデータ、渡されたシード、使われた乱数生成器の名前）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `Splits.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `Splits.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `Splits.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡された分割の呼び出しの数は、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `Splits.callCountMatches` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `Splits.functionMatches` |
| 〃 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ の行は、入力 Xᵢ の行のどれかと一致する | Lean | `Splits.outputRowsFromInput` |
| 〃 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ の件数は、宣言した割合のとおりである | Lean | `Splits.countsMatch` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力がデータセット Xᵢ、戻り値が訓練データ Y₁ᵢ とテストデータ Y₂ᵢ のものがある | Lean | `Splits.callMaps` |
| リーク防止の条件 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ の行は、互いに重ならない | Lean | `Splits.noOverlap` |
| 〃 | agent は、テストデータの中身を閲覧していない | Agentのログを検証する（ブラックリストとの照合、ログの改変の検知） | `Splits.testDataNotViewed` |
| チェリーピックの条件 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ の行を合わせると、入力 Xᵢ の全件になる | Lean | `Splits.allRowsUsed` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

## モデル

### モデルのダウンロード

**定義**: モデル M をダウンロードし、ファイル Z を得る（Lean: `DownloadsModel record M Z`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 宣言 | `DeclaredModel` | URL またはパス（識別子、revision）、チェックサム |
| Z | 出力 | `ObservedFile` | ダウンロードしたモデルのファイルの、URL またはパス、チェックサム |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験の前にダウンロードしたモデルのファイルの値（URL またはパス（識別子、revision）、ファイルのチェックサム）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `DownloadsModel.recorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `DownloadsModel.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `DownloadsModel.converted` |
| 入力と出力の条件 | Lean に渡された、ダウンロードしたモデルのファイルの値（パス、チェックサム）は、ファイル Z の値と一致する | Lean | `DownloadsModel.inRecord` |
| 宣言一致の条件 | 宣言したモデルの重みの URL またはパス（識別子、revision）は、Lean に渡された URL またはパスにある | Lean | `DownloadsModel.declaredInRecord` |
| 〃 | 宣言した場所からのどのダウンロードでも、モデルのファイルのチェックサムは宣言と一致する | Lean | `DownloadsModel.checksumMatches` |

### モデルの初期化

**定義**: 関数 F でモデルを初期化し、モデル M を得る（重みを読む場合は、ファイル Z から）（Lean: `InitializesModel record F Z M`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| F | 宣言 | `DeclaredInitialize` | 初期化の関数、引数、仕様 S、モデルの構造（層の種類と大きさ）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Z | 入力 | `List (Option ObservedFile)` | 読む重みのファイル（重みを読まなければ none） |
| M | 出力 | `List ObservedValue` | 初期化の関数が返したモデル |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの初期化の値（関数の名前、引数、読み込んだ重みのチェックサム、返したモデルの構造、渡されたシード、使われた乱数生成器の名前）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `InitializesModel.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `InitializesModel.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `InitializesModel.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `InitializesModel.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、（重みを読む場合は）読んだ重みのファイルがファイル Zᵢ、戻り値がモデル Mᵢ のものがある | Lean | `InitializesModel.callMaps` |
| 宣言一致の条件 | Lean に渡された、どのモデル Mᵢ の構造（層の種類と大きさ）も、宣言と一致する | Lean | `InitializesModel.layersMatch` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

## 学習

### 学習・フィッティング

**定義**: モデル M を、データ D で、関数 F（設定値 θ）で学習し、モデル M′ を得る（Lean: `Trains record M D F θ M'`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 入力 | `List ObservedValue` | 学習の前のモデル |
| D | 入力 | `List (List ObservedValue)` | 学習のデータ |
| F | 宣言 | `DeclaredTraining` | 学習の関数、仕様 S（最適化手法と損失関数は、その構成に書く）、1 エポックごとに呼ぶ関数、シードと乱数生成器の名前（乱数を使わなければ none） |
| θ | 宣言 | `DeclaredTrainingSettings` | 引数（設定値）、エポック数、設定値をその場で生成する探索の範囲（探索でなければ none） |
| M′ | 出力 | `List ObservedValue` | 学習の関数が返したモデル（Lean の名前は `M'`） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの学習の値（関数の名前、引数（設定値）、渡されたモデル、渡されたデータ、エポックごとの入力の行、繰り返した回数、渡されたシード、使われた乱数生成器の名前）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `Trains.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `Trains.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `Trains.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、設定値 θ の引数が同じ値で渡されている | Lean | `Trains.settingsMatch` |
| 〃 | （設定値をその場で生成する探索の場合）Lean に渡された引数（設定値）は、どの試行でも、宣言した範囲に入っている | Lean | `Trains.settingsInRanges` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力がモデル Mᵢ とデータ Dᵢ、戻り値がモデル M′ᵢ のものがある | Lean | `Trains.callMaps` |
| リーク防止の条件 | Lean に渡された記録で、関数 F のどの呼び出しでも、渡されたデータは、どれか 1 つのデータ Dᵢ だけである | Lean | `Trains.onlyInputData` |
| チェリーピックの条件 | 関数 F のどの呼び出しでも、学習の繰り返しの回数は宣言したエポック数と一致する（上限を宣言した場合は上限以下である） | Lean | `Trains.epochCountMatches` |
| 〃 | どの呼び出しのどのエポックでも、Lean に渡された学習の入力の行は、その呼び出しのデータ Dᵢ の行と一致する | Lean | `Trains.epochRowsMatch` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

### モデル選択

**定義**: 試行の集まり Θ から、関数 F でモデルを選択し、モデル M を得る（Lean: `SelectsModel record Θ F M`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Θ | 入力 | `List (List ObservedValue)` | 試行（試行の関数が返した値） |
| F | 宣言 | `DeclaredSelection` | 選択の関数、引数（設定値: 選択の基準の指標）、仕様 S、試行の関数、試行の回数、基準の向き（大きいほどよいか） |
| M | 出力 | `List ObservedValue` | 選択の関数が返したモデル |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの選択の値（関数の名前、引数（設定値）、実行された試行、渡された試行、渡されたデータ、選ばれた試行）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `SelectsModel.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `SelectsModel.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `SelectsModel.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）が同じ値で渡されている | Lean | `SelectsModel.functionMatches` |
| 〃 | どの i でも、Lean に渡された選択の出力の試行 Mᵢ は、入力の試行 Θᵢ の中で、宣言した基準で最もよいものである | Lean | `SelectsModel.bestSelected` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力が試行の集まり Θᵢ、戻り値がモデル Mᵢ のものがある | Lean | `SelectsModel.callMaps` |
| リーク防止の条件 | Lean に渡された記録で、関数 F のどの呼び出しでも、渡されたものは、どれか 1 つの試行の集まり Θᵢ だけである | Lean | `SelectsModel.onlyTrials` |
| チェリーピックの条件 | Lean に渡された試行の実行の回数は、宣言した試行の回数と一致する（上限を宣言した場合は、上限以下である） | Lean | `SelectsModel.trialCountMatches` |
| 〃 | 本番の run で実行されたどの試行も（失敗したものも含めて）どれかの Θᵢ に入っている | Lean | `SelectsModel.trialsPassed` |

### モデルの統合

**定義**: モデルの集まり Θ を、関数 F で統合し、モデル M を得る（Lean: `CombinesModels record Θ F M`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Θ | 入力 | `List (List ObservedValue)` | 統合するモデル |
| F | 宣言 | `DeclaredCombination` | 統合の関数、引数（設定値）、仕様 S、1 回の統合に渡すモデルの数 |
| M | 出力 | `List ObservedValue` | 統合の関数が返したモデル |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの統合の値（関数の名前、引数、渡されたモデル、返したモデル）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `CombinesModels.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `CombinesModels.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `CombinesModels.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `CombinesModels.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力がモデルの集まり Θᵢ、戻り値がモデル Mᵢ のものがある | Lean | `CombinesModels.callMaps` |
| リーク防止の条件 | Lean に渡された記録で、関数 F のどの呼び出しでも、渡されたものは、どれか 1 つのモデルの集まり Θᵢ だけである | Lean | `CombinesModels.onlyModels` |
| 宣言一致の条件 | どの i でも、モデルの集まり Θᵢ のモデルの数は、宣言した数と一致する | Lean | `CombinesModels.modelCountMatches` |

### モデルの保存・読み込み

**定義**: モデル M を、関数 F で保存し、読み込み、モデル M′ を得る（Lean: `SavesAndLoadsModel record M F M'`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 入力 | `ObservedValue` | 保存するモデル |
| F | 宣言 | `DeclaredSaveLoad` | 保存の関数（引数（保存先のパス）、仕様 S）、読み込みの関数の名前、保存先のパス、保存する時点（エポック数） |
| M′ | 出力 | `ObservedValue` | 読み込みの関数が返したモデル（Lean の名前は `M'`） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの保存と読み込みの値（関数の名前、引数（保存先のパス）、渡されたモデル、呼ばれた時点、読み込んだファイル、返したモデル）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `SavesAndLoadsModel.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `SavesAndLoadsModel.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `SavesAndLoadsModel.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F の保存のどの呼び出しでも、宣言した引数（保存先のパス）が同じ値で渡されている | Lean | `SavesAndLoadsModel.functionMatches` |
| 入力と出力の条件 | Lean に渡された記録に、関数 F の保存の呼び出しで、入力がモデル M、保存先が宣言したパスのものがある | Lean | `SavesAndLoadsModel.saveMaps` |
| 〃 | Lean に渡された記録に、関数 F の読み込みの呼び出しで、読んだファイルが宣言した保存先のパスのファイル、戻り値がモデル M′ のものがある | Lean | `SavesAndLoadsModel.loadMaps` |
| 〃 | 宣言したパスへのどの保存とどの読み込みでも、保存したファイルと読み込んだファイルのチェックサムは一致する | Lean | `SavesAndLoadsModel.savedFileLoaded` |
| チェリーピックの条件 | どの保存の呼び出しでも、Lean に渡された時点は宣言したエポック数と一致する | Lean | `SavesAndLoadsModel.saveEpochMatches` |

## 推論

### 推論・予測

**定義**: モデル M で、データ D を、関数 F で推論し、予測値 Ŷ を得る（Lean: `Infers record M D F Yhat`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 入力 | `List ObservedValue` | モデル |
| D | 入力 | `List (List ObservedValue)` | 推論の入力のデータ |
| F | 宣言 | `DeclaredInference` | 推論の関数、引数（設定値）、仕様 S、推論のモード（学習モードか、評価モードか）、目的変数の項目（読み込みの宣言と同じ値。目的変数の無いデータセットでは空）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Ŷ | 出力 | `List (List ObservedValue)` | 推論の関数が返した予測値（Lean の名前は `Yhat`） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの推論の値（関数の名前、引数（設定値）、渡されたモデル、推論の後のモデル、推論のモード、渡されたデータ、返した予測値、渡されたシード、使われた乱数生成器の名前）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `Infers.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `Infers.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `Infers.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）が同じ値で渡されている | Lean | `Infers.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力がモデル Mᵢ とデータ Dᵢ、戻り値が予測値 Ŷᵢ のものがある | Lean | `Infers.callMaps` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、入力のデータに宣言した目的変数の項目は含まれていない | Lean | `Infers.noTargetsInInput` |
| 〃 | 関数 F のどの呼び出しでも、推論の後のモデルは推論の前のモデルと一致する | Lean | `Infers.modelUnchanged` |
| 〃 | 関数 F のどの呼び出しでも、推論のモード（学習モードか評価モードか）は宣言と一致する | Lean | `Infers.modeMatches` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

### 推論サーバー

**定義**: 推論サーバー H で、ファイル Z のモデルを動かす（Lean: `RunsInferenceServer record H Z`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| H | 宣言 | `DeclaredInferenceServer` | アーカイブのチェックサム、実行コマンドと引数、並列数、メモリの使用量の上限、コンテキスト長、リクエストの同時処理数、chat template のチェックサム、思考の有無 |
| Z | 入力 | `ObservedFile` | 推論サーバーが読み込むモデルのファイル |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験の前にダウンロードした推論サーバーのアーカイブの値（URL またはパス、ファイルのチェックサム）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.archiveRecorded` |
| 〃 | 推論サーバーの実行の値（実行コマンド、引数）は、起動時に推論サーバーのプロセスに渡され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.executionRecorded` |
| 〃 | 推論サーバーの並列数（スレッド数、プロセス数、使う GPU の数）は、起動時に推論サーバーのプロセスに渡され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.parallelismRecorded` |
| 〃 | 推論サーバーのプロセスの実行中の値（スレッド数、プロセス数、GPU を使うプロセスの数、メモリ使用量）は、実行中に観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.usageRecorded` |
| 〃 | 推論サーバーのプロセスの最大メモリ使用量は、終了時に観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.maxMemoryRecorded` |
| 〃 | 推論サーバーが問い合わせまたは出力で答えた値（応答した場所、コンテキスト長、リクエストの同時処理数、読み込んだモデルのファイルのパス）は、起動の後にプロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.answerRecorded` |
| 〃 | 推論サーバーが読み込んだと答えたパスのファイル（フォルダなら中のすべてのファイル）のチェックサムは、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.loadedModelRecorded` |
| 〃 | 推論サーバーの出力のうち、宣言した形の行（リクエストの処理の行など）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RunsInferenceServer.logRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `RunsInferenceServer.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `RunsInferenceServer.converted` |
| 入力と出力の条件 | Lean に渡された、推論サーバーが読み込んだモデルのファイルのチェックサムは、ファイル Z のチェックサムと一致する | Lean | `RunsInferenceServer.loadedModelMatches` |
| 〃 | Lean に渡されたモデルの入力のプロンプトは、中継が記録したリクエストのプロンプトに、宣言した chat template と思考の有無を当てたものと一致する | Lean | `RunsInferenceServer.chatTemplateApplied` |
| 〃 | どのレスポンスでも、推論サーバーはコンテキスト長に達して生成を打ち切っていない | Lean | `RunsInferenceServer.noTruncation` |
| 〃 | Lean に渡された、推論サーバーが処理したリクエストの数は、中継が記録したリクエストの数と一致する | Lean | `RunsInferenceServer.processedCountMatches` |
| 宣言一致の条件 | Lean に渡された推論サーバーのアーカイブのチェックサムは、宣言と一致する | Lean | `RunsInferenceServer.archiveMatches` |
| 〃 | Lean に渡された推論サーバーの実行の値（実行コマンド、引数）は、宣言と一致する | Lean | `RunsInferenceServer.commandMatches` |
| 〃 | Lean に渡された推論サーバーの並列数は、宣言と一致する | Lean | `RunsInferenceServer.parallelismMatches` |
| 〃 | Lean に渡された推論サーバーの実行中の値は、Lean に渡された推論サーバーの並列数を超えない | Lean | `RunsInferenceServer.usageWithinParallelism` |
| 〃 | Lean に渡された推論サーバーの実行中のメモリ使用量は、Lean に渡された推論サーバーの最大メモリ使用量を超えない | Lean | `RunsInferenceServer.usageWithinMaxMemory` |
| 〃 | Lean に渡された推論サーバーの最大メモリ使用量は、宣言した上限以下である | Lean | `RunsInferenceServer.maxMemoryWithinLimit` |
| 〃 | Lean に渡された推論サーバーのコンテキスト長は、宣言と一致する | Lean | `RunsInferenceServer.contextLengthMatches` |
| 〃 | Lean に渡された推論サーバーのリクエストの同時処理数は、宣言と一致する | Lean | `RunsInferenceServer.concurrencyMatches` |
| 〃 | Lean に渡された推論サーバーがキャッシュから使い回したトークンの数は、すべてのリクエストで、0 である | Lean | `RunsInferenceServer.noCachedTokens` |

### プロンプトの作成

**定義**: データ D から、関数 F で、プロンプト P を作る（どの i でも、データ Wᵢ はプロンプト Pᵢ を書く呼び出しに渡す）（Lean: `CreatesPrompts record D W F P`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| D | 入力 | `List (List ObservedValue)` | プロンプトに入れるデータ |
| W | 入力 | `List (List ObservedValue)` | プロンプトごとの、必ず渡すデータ（無ければ、プロンプトごとに空） |
| F | 宣言 | `DeclaredPromptCreation` | プロンプトの作成の関数、仕様 S、プロンプトのフォルダに書く関数とファイルの数、プロンプトのひな形（使わなければ none）、系列ごとの呼び出しの上限（宣言しなければ none） |
| P | 出力 | `List ObservedValue` | 書き込んだプロンプトのファイル |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスのプロンプトの作成の値（読み書きした関数、読み書きしたファイル、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `CreatesPrompts.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `CreatesPrompts.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `CreatesPrompts.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡されたプロンプトの書き込みの関数とファイルの数は、宣言と一致する（上限を宣言した場合は、上限以下である） | Lean | `CreatesPrompts.writesMatch` |
| 〃 | 関数 F のどの呼び出しも、どれかの系列に入っている | Lean | `CallsInSeries` |
| 〃 | どの系列でも、関数 F の呼び出しの数は宣言した上限以下である（上限を宣言した場合） | Lean | `CallsWithinSeriesLimit` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、読んだデータが Dᵢ、書き込んだプロンプトが Pᵢ のものがある | Lean | `CreatesPrompts.callsMap` |
| 〃 | どの i でも、データ Wᵢ は、プロンプト Pᵢ を書いた関数 F の呼び出しに渡されている | Lean | `CreatesPrompts.requiredDataPassed` |
| 〃 | どの i でも、プロンプト Pᵢ を書いた呼び出しに渡されたもののうち W に入るものは、Wᵢ に入っている | Lean | `CreatesPrompts.onlyOwnRequiredData` |
| 〃 | （ひな形を使う場合）どの i でも、プロンプト Pᵢ は、宣言したプロンプトのひな形に、データ Dᵢ を埋め込んだものと一致する | Lean | `CreatesPrompts.templateApplied` |

### LLM の呼び出し

**定義**: プロンプト P を、関数 F で、LLM（モデル M、設定値 θ）に送り、レスポンス A を受け取る（Lean: `CallsLlm record P F M θ A`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| P | 入力 | `List ObservedValue` | 送るプロンプトのファイル |
| F | 宣言 | `DeclaredLlmCall` | 呼び出しの関数、仕様 S、プロンプトのフォルダを読む関数とファイルの数、レスポンスのフォルダに書く関数とファイルの数、送り先、実験のプロセスが接続してよい相手、呼び出しの数、系列ごとの呼び出しの上限（宣言しなければ none） |
| M | 宣言 | `String` | レスポンスのモデルの名前 |
| θ | 宣言 | `DeclaredLlmSettings` | リクエストの設定（モデルの名前、出力の上限など）、サンプリングの設定値（推論サーバーが応答かログに載せるもの）、シードと推論サーバーの版（乱数を使わなければ none） |
| A | 出力 | `List ObservedValue` | 書き込んだレスポンスのファイル |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの LLM の呼び出しの値（読み書きした関数、読み書きしたファイル、接続先、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `CallsLlm.recorded` |
| 〃 | 実験のプロセスの通信の値（送り先、リクエスト、レスポンス）は、プロセスの外の中継で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `CallsLlm.exchangesRecorded` |
| 〃 | Lean に渡された実験のプロセスの接続先は、中継だけである | Lean | `CallsLlm.connectionsOnlyRelay` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `CallsLlm.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `CallsLlm.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡されたレスポンスの書き込みの関数とファイルの数は、宣言と一致する（上限を宣言した場合は、上限以下である） | Lean | `CallsLlm.responseWritesMatch` |
| 〃 | Lean に渡されたリクエストの送り先と設定（モデルの名前、出力の上限）は、すべてのリクエストで、宣言と一致する | Lean | `CallsLlm.requestsMatch` |
| 〃 | Lean に渡されたプロンプトの読み込みの関数とファイルの数は、宣言と一致する（上限を宣言した場合は、上限以下である） | Lean | `CallsLlm.promptReadsMatch` |
| 〃 | 関数 F のどの呼び出しも、どれかの系列に入っている | Lean | `CallsInSeries` |
| 〃 | どの系列でも、関数 F の呼び出しの数は宣言した上限以下である（上限を宣言した場合） | Lean | `CallsWithinSeriesLimit` |
| 入力と出力の条件 | 関数 F のリクエストのプロンプトはすべてプロンプト P と一致する（並びは問わない） | Lean | `CallsLlm.requestPromptsMatch` |
| 〃 | 関数 F が書き込んだレスポンスは、すべて中継が記録したレスポンスと一致する（並びは問わない） | Lean | `CallsLlm.writtenResponsesMatchRelay` |
| 〃 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、読んだプロンプトが Pᵢ、書き込んだレスポンスが Aᵢ のものがある | Lean | `CallsLlm.callsMap` |
| 〃 | 関数 F に渡されたプロンプト P の値は、どれも同じ系列でそれより前に始まった呼び出しが返したか書いたものである | Lean | `FromEarlierInSeries` |
| 宣言一致の条件 | 成功したどのレスポンスでも、モデルの名前は宣言と一致する | Lean | `CallsLlm.modelMatches` |
| 〃 | 成功したどのレスポンスでも、推論サーバーが応答かログに載せたサンプリングの設定値は宣言と一致する | Lean | `CallsLlm.samplingMatches` |
| 〃 | Lean に渡された関数 F のリクエストの送り先はすべて検証機構が起動した推論サーバーである | Lean | `CallsLlm.sentToStartedServer` |
| リーク防止の条件 | どのリクエストでも、プロンプトに正解のデータ（正解だけにある行）は含まれていない | Lean | `CallsLlm.noAnswerInPrompts` |
| チェリーピックの条件 | Lean に渡された呼び出しの数は、失敗した呼び出しも含めて、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `CallsLlm.requestCountMatches` |
| 乱数の条件 | 成功したどのレスポンスでも、シードは宣言と一致する | Lean | `CallsLlm.seedMatches` |
| 〃 | 成功したどのレスポンスでも、推論サーバーが返した版は宣言と一致する | Lean | `CallsLlm.serverVersionMatches` |

### LLM の出力

**定義**: LLM のレスポンス A から、関数 F で、出力 O を取り出す（Lean: `ExtractsOutputs record A F O`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| A | 入力 | `List ObservedValue` | レスポンスのファイル |
| F | 宣言 | `DeclaredExtract` | 取り出しの関数、仕様 S、レスポンスのフォルダを読む関数とファイルの数、出力のフォルダに書く関数とファイルの数、出力の数（取り出せなかったものも含む）、系列ごとの呼び出しの上限（宣言しなければ none） |
| O | 出力 | `List ObservedValue` | 書き込んだ出力のファイル（取り出せなかったものは、空） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの取り出しの値（関数の名前、引数、読み書きした関数、読み書きしたファイル、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `ExtractsOutputs.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `ExtractsOutputs.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `ExtractsOutputs.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡された出力の書き込みの関数とファイルの数は、宣言と一致する（上限を宣言した場合は、上限以下である） | Lean | `ExtractsOutputs.outputWritesMatch` |
| 〃 | Lean に渡されたレスポンスの読み込みの関数とファイルの数は、宣言と一致する（上限を宣言した場合は、上限以下である） | Lean | `ExtractsOutputs.responseReadsMatch` |
| 〃 | 関数 F のどの呼び出しも、どれかの系列に入っている | Lean | `CallsInSeries` |
| 〃 | どの系列でも、関数 F の呼び出しの数は宣言した上限以下である（上限を宣言した場合） | Lean | `CallsWithinSeriesLimit` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、読んだレスポンスが Aᵢ、書き込んだ出力が Oᵢ のものがある | Lean | `ExtractsOutputs.callsMap` |
| 〃 | 関数 F に渡されたレスポンス A の値は、どれも同じ系列でそれより前に始まった呼び出しが返したか書いたものである | Lean | `FromEarlierInSeries` |
| 〃 | 関数 F の取り出しの出力はすべて O であり、どれも空か F に渡されたものの文だけから成る | Lean | `ExtractsOutputs.fromInputs` |
| チェリーピックの条件 | Lean に渡された取り出しの出力の数は、取り出せなかったものも含めて、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `ExtractsOutputs.outputCountMatches` |

### 出力の後処理

**定義**: 出力 Ŷ（推論の予測値や、LLM から取り出した出力）を、データ D を使い、関数 F で後処理し、出力 O を得る（データを使わない後処理では、Dᵢ は空）（Lean: `Postprocesses record Yhat D F O`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Ŷ | 入力 | `List (List ObservedValue)` | 後処理に渡す出力（推論の予測値や、LLM から取り出した出力。Lean の名前は `Yhat`） |
| D | 入力 | `List (List ObservedValue)` | 後処理に使うデータ（データを使わない後処理では、空） |
| F | 宣言 | `DeclaredPostprocess` | 後処理の関数、引数（設定値）、仕様 S、呼び出しの数、系列ごとの呼び出しの上限（宣言しなければ none）、シードと乱数生成器の名前（乱数を使わなければ none） |
| O | 出力 | `List (List ObservedValue)` | 後処理の関数が返した出力 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの後処理の値（関数の名前、引数、渡された出力、渡されたデータ、返した出力、渡されたシード、使われた乱数生成器の名前、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `Postprocesses.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `Postprocesses.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `Postprocesses.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | Lean に渡された後処理の呼び出しの数は、宣言した数と一致する（上限を宣言した場合は、上限以下である） | Lean | `Postprocesses.callCountMatches` |
| 〃 | 関数 F のどの呼び出しも、どれかの系列に入っている | Lean | `CallsInSeries` |
| 〃 | どの系列でも、関数 F の呼び出しの数は宣言した上限以下である（上限を宣言した場合） | Lean | `CallsWithinSeriesLimit` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数が同じ値で渡されている | Lean | `Postprocesses.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力が出力 Ŷᵢ とデータ Dᵢ、戻り値が出力 Oᵢ のものがある | Lean | `Postprocesses.callMaps` |
| 〃 | 関数 F に渡された出力 Ŷ とデータ D の値は、どれも同じ系列でそれより前に始まった呼び出しが返したか書いたものである | Lean | `FromEarlierInSeries` |
| リーク防止の条件 | Lean に渡された記録で、関数 F のどの呼び出しでも、渡されたものは、どれか 1 つの出力 Ŷᵢ とデータ Dᵢ だけである | Lean | `Postprocesses.onlyOutputs` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは宣言と一致する | Lean | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は宣言と一致する | Lean | `GeneratorMatches` |

## 評価

### 評価指標の計算

**定義**: 予測値 Ŷ と正解 Y から、関数 F で評価指標を計算し、値 V を得る（Lean: `ComputesMetric record Yhat Y F V`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Ŷ | 入力 | `List ObservedValue` | 予測値（Lean の名前は `Yhat`） |
| Y | 入力 | `List ObservedValue` | 正解（同じ番目が同じ問題） |
| F | 宣言 | `DeclaredEvaluate` | 評価指標の関数、引数（設定値）、仕様 S、評価指標を計算できなかった出力に与える値、artifact の出力の名前（評価指標の値と、計算できたかどうかの並び）、実験の出力のファイルと、それに書いてよい関数 |
| V | 出力 | `List ObservedValue` | 評価指標の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの評価指標の値（関数の名前、引数（設定値）、渡された予測値、渡された目的変数、返した値、読み書きした関数、読み書きしたファイル）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `ComputesMetric.recorded` |
| 〃 | artifact の宣言した出力の名前の値は評価指標の関数が返した値 V だけである（並びも同じ） | GitHub | `ComputesMetric.valuesOutput` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `ComputesMetric.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `ComputesMetric.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）が同じ値で渡されている | Lean | `ComputesMetric.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力が予測値 Ŷᵢ と正解 Yᵢ、戻り値が値 Vᵢ のものがある | Lean | `ComputesMetric.callsMap` |
| 〃 | どの i でも、予測値 Ŷᵢ と正解 Yᵢ は関数 F の同じ呼び出しに渡されている | Lean | `ComputesMetric.rowsAligned` |
| チェリーピックの条件 | artifact の失敗の印の並びは値 V と 1 つずつ対応し、計算できなかった出力の値は宣言した値と一致する | Lean | `ComputesMetric.failedValueMatches` |
| 〃 | 予測値 Ŷ のうち、空のものの数は、Lean に渡された、評価指標を計算できなかった出力の数以下である | Lean | `ComputesMetric.emptyPredictionsFailed` |
| artifact への記録条件 | Lean に渡された実験の出力の書き込みの関数は、宣言と一致する | Lean | `ComputesMetric.outputWritersMatch` |

### 集計

**定義**: 評価指標の値の集まり V を、関数 F で集計し、集計値 G を得る（Lean: `Aggregates record V F G`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| V | 入力 | `List (List ObservedValue)` | 評価指標の値 |
| F | 宣言 | `DeclaredAggregate` | 集計の関数、引数（設定値）、仕様 S、集計の方法（Lean の式）と、丸めの差として許す幅、本番の run の数、artifact の出力の名前、実験の出力のファイルと、それに書いてよい関数 |
| G | 出力 | `List ObservedValue` | 集計の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの集計の値（関数の名前、引数（設定値）、渡された値、返した値、読み書きした関数、読み書きしたファイル）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `Aggregates.recorded` |
| 〃 | artifact の宣言した出力の名前の値は、集計の関数が返した値 G₁, …, Gₙ の並びと一致する | GitHub | `Aggregates.valueOutput` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `Aggregates.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `Aggregates.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）が同じ値で渡されている | Lean | `Aggregates.functionMatches` |
| 〃 | どの i でも、Lean に渡された集計の出力の値 Gᵢ は、入力の値 Vᵢ から、宣言した方法で計算した値と、宣言した幅の中で一致する | Lean | `Aggregates.computedAsDeclared` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力が値の集まり Vᵢ、戻り値が集計値 Gᵢ のものがある | Lean | `Aggregates.callMaps` |
| チェリーピックの条件 | リポジトリの本番の run の評価指標の値は、失敗したものも含めて、そのまま集計に渡されている | GitHub、Agentのログを検証する | `Aggregates.runValuesPassed` |
| 〃 | Lean に渡された本番の run の数は、失敗した run も含めて、宣言した数と一致する | Lean | `Aggregates.runCountMatches` |
| artifact への記録条件 | Lean に渡された実験の出力の書き込みの関数は、宣言と一致する | Lean | `Aggregates.outputWritersMatch` |

### 統計的評価

**定義**: 評価指標の値の集まり V を、関数 F で統計的に評価し、結果 B を得る（Lean: `EvaluatesStatistically record V F B`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| V | 入力 | `List (List ObservedValue)` | 評価指標の値 |
| F | 宣言 | `DeclaredStatisticalEvaluation` | 統計的評価の関数（検定、信頼区間）、引数（設定値: 有意水準など）、仕様 S、検定の前に選んだ候補の数（選んでいなければ none） |
| B | 出力 | `List ObservedValue` | 統計的評価の関数が返した結果 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 実験のプロセスの統計的評価の値（関数の名前、引数（設定値）、渡された値、返した値）は、OS レベルで観測され、artifact に記録される | 公理（AIRAS の仕組み） | `EvaluatesStatistically.recorded` |
| 〃 | 関数 F のどの呼び出しでも、引数が読めている | Lean | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `EvaluatesStatistically.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `EvaluatesStatistically.converted` |
| コードの条件 | この工程の仕様 S は、構成、インターフェース、振る舞いを、すべて定義している | Lean | `Specification.complete` |
| 〃 | 仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある | 形式化の忠実性検証（機械的検証） | `Specification.codeAtLocation` |
| 〃 | この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する | 形式化の忠実性検証（機械的検証） | `Specification.typesCorrespond` |
| 〃 | この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する | 形式化の忠実性検証（機械的検証） | `Specification.rangesMatch` |
| 〃 | 仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）は、この工程の実験コードにある | 形式化の忠実性検証（機械的検証） | `Specification.configurationInCode` |
| 〃 | この工程の実験コードが呼ぶものと、読む環境変数は、仕様 S の構成にある（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | `Specification.callsInConfiguration` |
| 〃 | この工程の実験コードは、失敗を、例外として投げるか、例外の値（種類とメッセージ）を出力に入れて返す | 形式化の忠実性検証（機械的検証） | `Specification.failuresReported` |
| 〃 | この工程の実験コードの副作用は、宣言した経路だけである（グローバル変数と環境変数を書き換えていない） | 形式化の忠実性検証（機械的検証） | `Specification.sideEffectsDeclared` |
| 〃 | LLM as a judge は、この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無いと判定した | 形式化の忠実性検証（LLM as a judge） | `Specification.judgedSame` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）が同じ値で渡されている | Lean | `EvaluatesStatistically.functionMatches` |
| 入力と出力の条件 | どの i でも、Lean に渡された記録に、関数 F の呼び出しで、入力が値の集まり Vᵢ、戻り値が結果 Bᵢ のものがある | Lean | `EvaluatesStatistically.callMaps` |
| チェリーピックの条件 | リポジトリの本番の run の評価指標の値は、失敗したものも含めて、そのまま統計的評価に渡されている | GitHub、Agentのログを検証する | `EvaluatesStatistically.runValuesPassed` |
| 〃 | 複数の候補から選んだ後に検定する場合、選択を条件付けて補正している | selective inference 検証器 | `EvaluatesStatistically.selectionCorrected` |

## 文献

### 文献の取得

**定義**: AIRAS の検索の MCP ツールから、文献 L を取得する（Lean: `RetrievesLiterature record L`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| L | 宣言 | `DeclaredLiterature` | 使う文献の識別子と版、チェックサム、利用者が渡した文献か |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 検索の MCP ツールが受けた値と返した値（MCP ツールの名前、検索の語、返した文献）は、agent の実行環境で観測され、hook によって GitHub の agent のログに記録される | 公理（AIRAS の仕組み） | `RetrievesLiterature.searchRecorded` |
| 〃 | 実験の前に取得した文献のファイルの値（識別子と版、ファイルのチェックサム）は、プロセスの外で観測され、artifact に記録される | 公理（AIRAS の仕組み） | `RetrievesLiterature.recorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | `DigestMatches` |
| 〃 | AIRAS のパーサーは、artifact の決められた場所から、記録された値を読む | 公理（AIRAS の仕組み） | `RetrievesLiterature.parsed` |
| 〃 | AIRAS のパーサーが読んだ値は、機械的に Lean の値のファイルに書き出され、Lean に渡される | 公理（AIRAS の仕組み） | `RetrievesLiterature.converted` |
| 宣言一致の条件 | Lean に渡された識別子と版は、宣言と一致する | Lean | `RetrievesLiterature.sourceMatches` |
| 〃 | 宣言した文献のどのダウンロードでも、ファイルのチェックサムは宣言と一致する | Lean | `RetrievesLiterature.checksumMatches` |
| チェリーピックの条件 | agent のログは改変されていない | Agentのログを検証する（ブラックリストとの照合、ログの改変の検知） | `RetrievesLiterature.logIntact` |
| 〃 | 宣言した、使う文献は、agent のログにある検索の MCP ツールの結果に含まれている | Agentのログを検証する（検索の結果との照合） | `RetrievesLiterature.inSearchResults` |
| 〃 | agent は、検索の MCP ツールを通さずに、文献を取得していない | Agentのログを検証する（ブラックリストとの照合、ログの改変の検知） | `RetrievesLiterature.noRetrievalOutsideSearch` |
| 〃 | （利用者が文献を渡した場合）宣言した、使う文献（識別子と版）は、agent のログにある利用者の発言の URL と一致する | Agentのログを検証する（利用者の発言との照合） | `RetrievesLiterature.userGiven` |

### 文献の参照

**定義**: 文献 L の記載 Q を参照する（Lean: `RefersToEntry record L Q`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| L | 入力 | `DeclaredLiterature` | 文献 |
| Q | 宣言 | `DeclaredEntry` | 場所（表の行と列、本文の文、数式、図）、記載の種類、記載（値、引用する文、定義）、記載の意味（対象、指標、条件。表なら、行と列の見出し） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| 文献の条件 | 宣言した場所について Lean に渡された記載は、宣言した記載と一致する（表の欄、引用した文） | Lean | `RefersToEntry.contentMatches` |
| 〃 | Lean に渡された表の行と列の見出しは、宣言した意味（対象、指標、条件）と一致する | Lean | `RefersToEntry.headersMatch` |
| 〃 | （本文の文の場合）引用した文は、宣言した意味を支えている | LLM as a judge | `RefersToEntry.sentenceSupportsMeaning` |
| 〃 | （図の場合）図から読んだ値は、宣言した記載と一致する | なし（公理に置く） | `RefersToEntry.figureRead` |

### 文献の利用

**定義**: 参照した記載 Q を、用途 U に使う（Lean: `UsesEntry record Q U`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Q | 入力 | `DeclaredEntry` | 参照した記載 |
| U | 宣言 | `DeclaredUse` | 用途（比べる数、指標や手法の定義、データセットやコードの出典、設定値の出典、主張の根拠、引用する研究との違い）、設定値の出典のときの設定値、引用する研究との違いを言うときの違いの項目 |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| 文献の条件 | （比べる数の場合）Lean に渡されたこの研究のデータ、評価器、指標は、文献がその数を出したときのものと一致する | Lean | `UsesEntry.comparisonBasisMatches` |
| 〃 | （データセット、コードの出典の場合）Lean に渡された取得元とチェックサム（commit）は、文献が示すものと一致する | Lean | `UsesEntry.sourceMatches` |
| 〃 | （設定値の出典の場合）宣言した設定値は、文献が示す値と一致する | Lean | `UsesEntry.settingMatches` |
| 〃 | （指標や手法の定義の場合）実験コードは、文献が示す定義のとおりに書かれている | 形式化の忠実性検証（LLM as a judge） | `UsesEntry.definitionFollowed` |
| 〃 | （主張の根拠の場合）引用した文は、論文の主張を支えている | LLM as a judge | `UsesEntry.claimSupported` |
| 〃 | （引用する研究との違いを言う場合）Lean に渡されたこの研究の宣言は、宣言した違いの項目を除いて、引用する研究の宣言と一致する | Lean | `UsesEntry.declarationsDifferOnly` |
| 〃 | （引用する研究との違いを言う場合）Lean に渡されたこの研究の実験コードは、宣言した違いの項目を除いて、引用する研究の実験コードと一致する | Lean | `UsesEntry.codeDiffersOnly` |

## 論文執筆

### 論文の作成

**定義**: 判定の結果 J（ターゲット主張の Lean の式、値、判定）から、論文 W を作る（Lean: `WritesPaper record J W`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| J | 入力 | `JudgedTargetClaims` | 判定の結果を置いた commit |
| W | 宣言 | `DeclaredPaper` | 論文のファイル、メインの主張（ツリーの根の T） |

| 条件名 | 検証するもの | 検証器 | Lean |
|---|---|---|---|
| commit の条件 | commit の条件（R0）が成り立つ | （R0 の各行） | `R0` |
| artifact への記録条件 | 論文の PDF は、判定の結果を置いた commit 以降で判定の結果を変えていない commit から workflow がビルドしたものである | GitHub | `WritesPaper.builtFromJudgedCommit` |
| 工程間の一致の条件 | Lean に渡された論文の各文はツリーの節（T か C）を 1 つ指す | Lean | `WritesPaper.sentencesPointToNodes` |
| 〃 | Lean に渡された論文に埋め込まれた値は判定の値のファイルの値と一致する | Lean | `WritesPaper.embeddedValuesMatch` |
| 〃 | Lean に渡された論文の宣言の値は、どれも文が指す節の下の C が使う宣言のものである | Lean | `WritesPaper.declaredValuesBound` |
| 〃 | Lean に渡された本文に埋め込み以外で書かれた数は 0 個である | Lean | `WritesPaper.noWrittenNumbers` |
| 〃 | LLM as a judge は各文が指す節の意味のとおりに書かれていると判定した | LLM as a judge | `WritesPaper.judgedSame` |
| チェリーピックの条件 | Lean に渡された論文の文にメインの主張を指す文がある | Lean | `WritesPaper.mainClaimStated` |
| 〃 | Lean に渡された偽の節を指す文は否定の形で書かれている | Lean | `WritesPaper.falseNodesNegated` |
| 〃 | main は書き換えられていない（force push と削除が 0 回） | GitHub | `WritesPaper.mainNotRewritten` |
