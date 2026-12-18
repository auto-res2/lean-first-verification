# ML研究の信頼性条件

ML 研究でよく取る工程について、宣言するものと、検証するものを、先に決めておく辞書。Lean の定義は `src/formal_first_verification/schema/MlReliabilityConditions.lean`（表の「Lean」の列が、その名前）。

- ML 研究での一般的な工程を、クラスタ（小分類）に分ける
- 小分類ごとに、工程を表す文を、「検証するもの」がすべて真であること、と定義する。文の変数は、工程の入力（データセット X など）、宣言するもの（関数 F など）、出力（データセット Y など）を表す。「宣言と一致する」は、宣言するものの変数の値と一致すること
- Lean では、小分類ごとに、まず信頼性条件の定義（R。表の 1 行に 1 つ）を表と同じ順に並べ、その後に定義を置く。R の説明の文は、表の「条件名（検証器）：検証するもの」
- どの R も、公理 A1〜A4 のどれかに、引数を渡したもの。表の「A・B」の列が、その R が使う A（下の「公理 A1〜A4 と B」）。A から作った B（一致、未満、範囲）は、ターゲット主張 T で使う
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
- どの定義も、先頭に commit の条件（CommitCondition）を持つ。どの定義にも入るので、共通にしている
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

## 公理 A1〜A4 と B

R の中の比べる所は、どれもここの A に引数を渡す形で書く。B は、A から作った述語で、ターゲット主張 T で使う（R では、定義の右辺のとおり A4 に展開して書く）。R の前には、「どの…でも」（∀）、「どれかの…で」（∃）、「どの i でも」、「（…の場合）」（→）を置くことがある。比べる値の型は変えない。構造体と並びは、フィールドごと、何番目ごとに一致で比べる。「X は Y に含まれる」は「X は Y のどれかと一致する」（∃ と一致）、「X は Y に含まれない」は「X は Y のどれとも一致しない」と書く。並びを問わない一致は、どの値でも、その値と一致するものの数が一致する、と書く。

| 記号 | 文 | 定義 | Lean |
|---|---|---|---|
| A1 観測 | X の値は、W で観測される（読み取られる） | 公理 | `Observed W X` |
| A2 記録 | X の値は、K に記録される | 公理 | `RecordedIn K X` |
| A3 Lean に渡す | X の値は、機械的に Lean に渡される | 公理 | `PassedToLean X` |
| A4 以下 | X は、Y 以下である。X と Y は同一の空間の要素で、その空間では反射律と反対称律が成り立つ | X ≤ Y | `AtMost X Y` |
| B 一致 | X は、Y と一致する | X ≤ Y ∧ Y ≤ X = (X = Y) | `Matches X Y`（`matches_iff_eq`） |
| B 未満 | X は、Y 未満である | X ≤ Y ∧ ¬(Y ≤ X) = X ≤ Y ∧ ¬B1(X, Y) | `LessThan X Y`（`lessThan_iff_atMost_and_not_matches`） |
| B 範囲 | T は、L 以上 H 以下である | L ≤ T ∧ T ≤ H | `InRange L T H` |

値が無いことに意味がある値（Option）は、`OptionMatches`（どちらも値が無いか、どちらも値があって一致する）で比べる。

## commit の条件（CommitCondition）

どの定義にも入るので、共通にしている。HARKing の条件を含む。対象の commit は、宣言した commit。Lean: `CommitCondition record`

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| artifact への記録条件 | workflow ファイルが checkout した commit の値は、プロセスの外で観測される | 公理 | A1 | `CommitCondition.checkoutObserved` |
| 〃 | workflow ファイルが checkout した commit の値は、artifact に記録される | 公理 | A2 | `CommitCondition.checkoutRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | commit の値は、AIRAS のパーサーで観測される | 公理 | A1 | `CommitCondition.readByParser` |
| 〃 | commit の値は、機械的に Lean に渡される | 公理 | A3 | `CommitCondition.passedToLean` |
| 宣言一致の条件 | Lean に渡された commit は、宣言した commit と一致する | Lean | A4 | `CommitCondition.commitMatches` |
| HARKing の条件 | 検証の時の宣言のチェックサムは、実験の run の時の宣言のチェックサムと一致する（宣言は、実験の run が始まる前の commit に含まれている） | GitHub | A4 | `CommitCondition.declarationBeforeRun` |

## 共通の信頼性条件の定義

どの小分類でも同じ文で入る行。小分類の表では、同じ Lean の名前で入る。

### artifact の digest

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |

### 仕様 S の条件

引数 s は、その工程の仕様 S の名前。

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |

### 乱数

引数 f は関数の名前。宣言が none なら、シードを渡していない、乱数生成器を使っていない、を確かめる。

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

### 引数の観測

引数 f は関数の名前。OS の観測が引数を読めなかった呼び出しでは、引数が空になる。空のまま、引数についての行が真にならないように、この行で確かめる。

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| artifact への記録条件 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |

### 系列

引数 f は関数の名前。X は、関数 F に渡される値のうち、同じ系列の前の呼び出しから来るべきもの。n は、系列ごとの呼び出しの上限（宣言しなければ none で、確かめない）。

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| 入力と出力の条件 | どの系列でも、関数 F のどの呼び出しでも、渡された X のどの値も、同じ系列でそれより前に始まった呼び出しが返したか書いたもののどれかと一致する | Lean | A4 | `FromEarlierInSeries` |
| コードの条件 | （上限を宣言した場合）どの系列でも、Lean に渡された関数 F の呼び出しの数は、宣言した上限以下である | Lean | A4 | `CallsWithinSeriesLimit` |
| 〃 | 関数 F のどの呼び出しも、系列を合わせた呼び出しのどれかと一致する | Lean | A4 | `CallsInSeries` |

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

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験に使われた計算機（OS の名前と版、カーネルの版、CPU と GPU のデバイス名、コア数、スレッド数、メモリの容量、台数）の値は、プロセスの外で観測される | 公理 | A1 | `UsesEnvironment.machineObserved` |
| 〃 | 実験に使われた計算機（OS の名前と版、カーネルの版、CPU と GPU のデバイス名、コア数、スレッド数、メモリの容量、台数）の値は、artifact に記録される | 公理 | A2 | `UsesEnvironment.machineRecorded` |
| 〃 | 並列数（スレッド数、プロセス数、使う GPU の数）の値は、実験のプロセスの起動時の受け渡しで観測される | 公理 | A1 | `UsesEnvironment.parallelismObserved` |
| 〃 | 並列数（スレッド数、プロセス数、使う GPU の数）の値は、artifact に記録される | 公理 | A2 | `UsesEnvironment.parallelismRecorded` |
| 〃 | 実験のプロセス（スレッド数、プロセス数、GPU を使うプロセスの数、メモリ使用量）の値は、実行中の読み取りで観測される | 公理 | A1 | `UsesEnvironment.usageObserved` |
| 〃 | 実験のプロセス（スレッド数、プロセス数、GPU を使うプロセスの数、メモリ使用量）の値は、artifact に記録される | 公理 | A2 | `UsesEnvironment.usageRecorded` |
| 〃 | 実験のプロセスの最大メモリ使用量の値は、終了時の受け取りで観測される | 公理 | A1 | `UsesEnvironment.maxMemoryObserved` |
| 〃 | 実験のプロセスの最大メモリ使用量の値は、artifact に記録される | 公理 | A2 | `UsesEnvironment.maxMemoryRecorded` |
| 〃 | 別の計算機で動かした実行（送ったコードとファイル、作業の場所の最初のファイル、記録のチェックサム）の値は、プロセスの外で観測される | 公理 | A1 | `UsesEnvironment.remoteRunObserved` |
| 〃 | 別の計算機で動かした実行（送ったコードとファイル、作業の場所の最初のファイル、記録のチェックサム）の値は、artifact に記録される | 公理 | A2 | `UsesEnvironment.remoteRunRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `UsesEnvironment.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `UsesEnvironment.passedToLean` |
| 宣言一致の条件 | Lean に渡された計算機の値は、宣言した計算機の値と一致する | Lean | A4 | `UsesEnvironment.environmentMatches` |
| 〃 | Lean に渡された並列数は、宣言した並列数と一致する | Lean | A4 | `UsesEnvironment.parallelismMatches` |
| 〃 | Lean に渡された実行中の値（スレッド数、プロセス数、GPU を使うプロセスの数）は、それぞれ Lean に渡された並列数（スレッド数 × プロセス数、プロセス数、GPU の数）以下である | Lean | A4 | `UsesEnvironment.usageWithinParallelism` |
| 〃 | Lean に渡された実行中のメモリ使用量は、Lean に渡された最大メモリ使用量以下である | Lean | A4 | `UsesEnvironment.usageWithinMaxMemory` |
| 〃 | Lean に渡された最大メモリ使用量は、宣言した上限以下である | Lean | A4 | `UsesEnvironment.maxMemoryWithinLimit` |
| 〃 | 宣言した、別の計算機で動かすかどうかは、Lean に渡された、別の計算機で動かした実行があるかどうかと一致する | Lean | A4 | `UsesEnvironment.remoteMatches` |
| 〃 | （別の計算機で動かす場合）計算機に送ったコードのチェックサムは、宣言した commit のコードのチェックサムと一致する | Lean | A4 | `UsesEnvironment.sentCodeMatches` |
| 〃 | （別の計算機で動かす場合）どの値でも、計算機の作業の場所の最初のファイルのうちその値と一致するものの数は、送ったコードのファイルのうちその値と一致するものの数と一致する | Lean | A4 | `UsesEnvironment.freshWorkspace` |
| 〃 | （別の計算機で動かす場合）持ち帰った記録のチェックサムは、計算機の側で計算したチェックサムと一致する | Lean | A4 | `UsesEnvironment.returnedRecordMatches` |

### コード・依存ライブラリ

**定義**: コードと依存ライブラリ K を使用する（Lean: `UsesCode record K`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| K | 宣言 | `DeclaredCode` | 言語とランタイムの版、依存ライブラリの名前と版、git から入れたライブラリの取得元と commit、実行コマンド、引数、設定（環境変数） |

リポジトリの commit は、commit の条件（CommitCondition）で宣言する。

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験に使われた言語と依存ライブラリ（言語、ランタイムの版、依存ライブラリの名前と版、git から入れたライブラリの取得元と commit）の値は、プロセスの外で観測される | 公理 | A1 | `UsesCode.languageObserved` |
| 〃 | 実験に使われた言語と依存ライブラリ（言語、ランタイムの版、依存ライブラリの名前と版、git から入れたライブラリの取得元と commit）の値は、artifact に記録される | 公理 | A2 | `UsesCode.languageRecorded` |
| 〃 | 実行（実行コマンド、引数、設定）の値は、実験のプロセスの起動時の受け渡しで観測される | 公理 | A1 | `UsesCode.executionObserved` |
| 〃 | 実行（実行コマンド、引数、設定）の値は、artifact に記録される | 公理 | A2 | `UsesCode.executionRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `UsesCode.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `UsesCode.passedToLean` |
| 宣言一致の条件 | Lean に渡された言語と依存ライブラリの値は、宣言した言語と依存ライブラリの値と一致する | Lean | A4 | `UsesCode.languageMatches` |
| 〃 | Lean に渡された git から入れたライブラリの取得元と commit は、宣言した取得元と commit と一致する | Lean | A4 | `UsesCode.gitDependenciesMatch` |
| 〃 | Lean に渡された実行の値は、宣言した実行の値と一致する | Lean | A4 | `UsesCode.executionMatches` |

## データセット

### データセットのダウンロード

**定義**: データセット X をダウンロードし、ファイル Z を得る（Lean: `DownloadsDataset record X Z`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 宣言 | `DeclaredDataset` | 名前、URL またはパス、チェックサム、件数と項目（名前、型、形） |
| Z | 出力 | `ObservedDatasetFile` | ダウンロードしたファイルの、URL またはパス、チェックサム、件数と項目、手元のパス、置いたフォルダ、行ごとの SHA-256 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験の前にダウンロードしたファイル（URL またはパス、ファイルのチェックサム、件数、項目）の値は、プロセスの外で観測される | 公理 | A1 | `DownloadsDataset.observed` |
| 〃 | 実験の前にダウンロードしたファイル（URL またはパス、ファイルのチェックサム、件数、項目）の値は、artifact に記録される | 公理 | A2 | `DownloadsDataset.recorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `DownloadsDataset.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `DownloadsDataset.passedToLean` |
| 入力と出力の条件 | ファイル Z の値（パス、チェックサム、件数、項目）は、Lean に渡されたダウンロードしたファイルの値のどれかと一致する | Lean | A4 | `DownloadsDataset.inRecord` |
| 宣言一致の条件 | 宣言したデータセットの URL またはパスは、Lean に渡された URL またはパスのどれかと一致する | Lean | A4 | `DownloadsDataset.declaredInRecord` |
| 〃 | Lean に渡されたどのダウンロードでも、URL またはパスは、宣言したデータセットの URL またはパスと一致する | Lean | A4 | `DownloadsDataset.onlyDeclared` |
| 〃 | Lean に渡されたどのダウンロードでも、ファイルのチェックサムは、宣言したチェックサムと一致する | Lean | A4 | `DownloadsDataset.checksumMatches` |
| 〃 | Lean に渡されたどのダウンロードでも、項目の数は、宣言した項目の数と一致する | Lean | A4 | `DownloadsDataset.fieldCountMatches` |
| 〃 | Lean に渡されたどのダウンロードでも、項目（名前、型、件数、形）のどれも、宣言した項目のどれかと一致する | Lean | A4 | `DownloadsDataset.fieldsMatch` |

### データセットの読み込み

**定義**: ファイル Z を、関数 F で読み込み、データセット Y を得る（Lean: `LoadsDataset record Z F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Z | 入力 | `List ObservedDatasetFile` | 読み込むファイル |
| F | 宣言 | `DeclaredLoad` | 読み込みの関数、引数、仕様 S、呼び出しの数、説明変数と目的変数の項目、正解のファイル（正解が別のファイルでなければ none）、評価指標の関数の名前（評価指標の計算の宣言と同じ値）、テストデータのブラックリスト（場所と、行ごとのハッシュ値。分割の関数があれば空） |
| Y | 出力 | `List (List ObservedValue)` | 読み込みの関数が返した値（並びは要素に分ける） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの読み込み（関数の名前、引数、読み込んだファイルのチェックサム、読み込んだデータの件数、項目、値、読み書きした関数、読み書きしたファイル）の値は、OS レベルで観測される | 公理 | A1 | `LoadsDataset.observed` |
| 〃 | 実験のプロセスの読み込み（関数の名前、引数、読み込んだファイルのチェックサム、読み込んだデータの件数、項目、値、読み書きした関数、読み書きしたファイル）の値は、artifact に記録される | 公理 | A2 | `LoadsDataset.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `LoadsDataset.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `LoadsDataset.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | （数を宣言した場合）Lean に渡された読み込みの呼び出しの数は、宣言した数と一致する | Lean | A4 | `LoadsDataset.callCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された読み込みの呼び出しの数は、宣言した上限以下である | Lean | A4 | `LoadsDataset.callCountWithinLimit` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `LoadsDataset.functionMatches` |
| 入力と出力の条件 | どの i でも、データセット Yᵢ は、ファイル Zᵢ を読んだ関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `LoadsDataset.callMaps` |
| 〃 | （表のファイルの場合）どの i でも、データセット Yᵢ の件数は、ファイル Zᵢ のどの項目の件数とも一致する | Lean | A4 | `LoadsDataset.rowCountMatches` |
| 〃 | （表のファイルの場合）どの i でも、データセット Yᵢ のどの値でも、項目は、ファイル Zᵢ の項目と一致する | Lean | A4 | `LoadsDataset.fieldNamesMatch` |
| 〃 | どの i でも、データセット Yᵢ の値は、ファイル Zᵢ の値と一致する | Lean | A4 | `LoadsDataset.valuesMatch` |
| 〃 | どの i でも、Lean に渡された、ファイル Zᵢ のフォルダへの書き込みの集まりは、空の集まりと一致する | Lean | A4 | `LoadsDataset.folderUnchanged` |
| 宣言一致の条件 | （表のファイルの場合）どのデータセット Yᵢ のどの値でも、どの名前でも、項目のうちその名前と一致するものの数は、宣言した説明変数と目的変数の項目のうちその名前と一致するものの数と一致する | Lean | A4 | `LoadsDataset.fieldsDeclared` |
| リーク防止の条件 | （正解が別のファイルの場合）Lean に渡された、正解のファイルを読んだ呼び出しの関数のどれも、宣言した評価指標の関数のどれかと一致する | Lean | A4 | `LoadsDataset.answerReadOnlyByEvaluation` |
| ログの改変の条件 | （分割の関数が無い場合）Lean に渡された、ログの改変の検知の数は、どれも 0 と一致する | Agentのログを検証する（ログの改変の検知） | A4 | `LoadsDataset.testLogIntact` |
| リーク防止の条件 | （分割の関数が無い場合）Lean に渡された、実験の run の起動より後に hook が GitHub にログを足した回数は、1 以上である | Agentのログを検証する（ログの改変の検知） | A4 | `LoadsDataset.testLogContinues` |
| 〃 | （分割の関数が無い場合）宣言したテストデータのブラックリストのどれも、Lean に渡された、agent のログと照合したブラックリストのどれかと一致する | Agentのログを検証する（ブラックリストとの照合） | A4 | `LoadsDataset.testBlacklistChecked` |
| 〃 | （分割の関数が無い場合）Lean に渡された、ブラックリストとの照合で一致があった場所のどれも、宣言したテストデータの場所のどれとも一致しない | Agentのログを検証する（ブラックリストとの照合） | A4 | `LoadsDataset.testDataNotViewed` |

### データセットの取り出し・生成

**定義**: 関数 F で、データセット Y を取り出す、または生成する（ライブラリの中のデータセットを取り出す場合を含む）（Lean: `GeneratesDataset record F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| F | 宣言 | `DeclaredGeneration` | 生成の関数、引数、仕様 S、呼び出しの数、生成するデータの件数と項目、正解の項目、正解を入力に受け取ってよい関数（評価指標の関数、正解から観測を作る環境の関数）、正解のブラックリスト（場所と、行ごとのハッシュ値）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y | 出力 | `List ObservedValue` | 生成の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの生成（関数の名前、引数、返したデータ、渡されたシード、使われた乱数生成器の名前）の値は、OS レベルで観測される | 公理 | A1 | `GeneratesDataset.observed` |
| 〃 | 実験のプロセスの生成（関数の名前、引数、返したデータ、渡されたシード、使われた乱数生成器の名前）の値は、artifact に記録される | 公理 | A2 | `GeneratesDataset.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `GeneratesDataset.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `GeneratesDataset.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | （数を宣言した場合）Lean に渡された生成の呼び出しの数は、宣言した数と一致する | Lean | A4 | `GeneratesDataset.callCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された生成の呼び出しの数は、宣言した上限以下である | Lean | A4 | `GeneratesDataset.callCountWithinLimit` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `GeneratesDataset.functionMatches` |
| 入力と出力の条件 | データセット Y のどの値も、関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `GeneratesDataset.callMaps` |
| 宣言一致の条件 | 宣言したどの項目でも、件数は、データセット Y の件数と一致する | Lean | A4 | `GeneratesDataset.rowCountMatches` |
| 〃 | データセット Y のどの値でも、項目は、宣言した項目と一致する | Lean | A4 | `GeneratesDataset.fieldsMatch` |
| リーク防止の条件 | Lean に渡された、正解の項目を入力に受け取った呼び出しの関数のどれも、宣言した関数のどれかと一致する | Lean | A4 | `GeneratesDataset.answerOnlyToDeclared` |
| ログの改変の条件 | （正解の場所を宣言した場合）Lean に渡された、ログの改変の検知の数は、どれも 0 と一致する | Agentのログを検証する（ログの改変の検知） | A4 | `GeneratesDataset.answerLogIntact` |
| リーク防止の条件 | （正解の場所を宣言した場合）Lean に渡された、実験の run の起動より後に hook が GitHub にログを足した回数は、1 以上である | Agentのログを検証する（ログの改変の検知） | A4 | `GeneratesDataset.answerLogContinues` |
| 〃 | （正解の場所を宣言した場合）宣言したデータセット Y の正解のブラックリストのどれも、Lean に渡された、agent のログと照合したブラックリストのどれかと一致する | Agentのログを検証する（ブラックリストとの照合） | A4 | `GeneratesDataset.answerBlacklistChecked` |
| 〃 | （正解の場所を宣言した場合）Lean に渡された、ブラックリストとの照合で一致があった場所のどれも、宣言したデータセット Y の正解の場所のどれとも一致しない | Agentのログを検証する（ブラックリストとの照合） | A4 | `GeneratesDataset.answersNotViewed` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

### 環境との相互作用

**定義**: 環境 E に、関数 F で入力 X を渡し、観測 Y を得る（Lean: `InteractsWithEnvironment record E X F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| E | 入力 | `List ObservedValue` | 環境 |
| X | 入力 | `List (List ObservedValue)` | 環境に渡す入力 |
| F | 宣言 | `DeclaredInteraction` | 相互作用の関数、引数、仕様 S、環境と入力を渡す引数の名前、環境ごとの呼び出しの上限、入力の項目の名前と範囲（下限、上限）、観測の項目、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y | 出力 | `List (List ObservedValue)` | 相互作用の関数が返した観測 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの相互作用（関数の名前、引数、渡された環境と入力、返した観測、渡されたシード、使われた乱数生成器の名前、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、OS レベルで観測される | 公理 | A1 | `InteractsWithEnvironment.observed` |
| 〃 | 実験のプロセスの相互作用（関数の名前、引数、渡された環境と入力、返した観測、渡されたシード、使われた乱数生成器の名前、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、artifact に記録される | 公理 | A2 | `InteractsWithEnvironment.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `InteractsWithEnvironment.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `InteractsWithEnvironment.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `InteractsWithEnvironment.functionMatches` |
| 〃 | 関数 F のどの呼び出しも、系列を合わせた呼び出しのどれかと一致する | Lean | A4 | `CallsInSeries` |
| 入力と出力の条件 | どの i でも、観測 Yᵢ は、環境 E のどれかと入力 Xᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `InteractsWithEnvironment.callMaps` |
| 〃 | どの系列でも、関数 F のどの呼び出しでも、渡された X のどの値も、同じ系列でそれより前に始まった呼び出しが返したか書いたもののどれかと一致する | Lean | A4 | `FromEarlierInSeries` |
| 〃 | どの系列でも、関数 F のどの 2 つの呼び出しでも、環境 E のどの値も、一方が受け取ったもののどれかと一致するときに限り、もう一方が受け取ったもののどれかと一致する | Lean | A4 | `InteractsWithEnvironment.oneEnvironmentPerSeries` |
| 〃 | どの環境でも、関数 F の呼び出しがある系列の数は、1 以下である | Lean | A4 | `InteractsWithEnvironment.oneSeriesPerEnvironment` |
| コードの条件 | 関数 F のどの呼び出しでも、Lean に渡されたどの入力の値も、宣言した範囲の下限以上、上限以下である | Lean | A4 | `InteractsWithEnvironment.inputsInRanges` |
| リーク防止の条件 | 観測 Y のどの値でも、項目のどれも、宣言した観測の項目のどれかと一致する | Lean | A4 | `InteractsWithEnvironment.observedFieldsOnly` |
| コードの条件 | どの環境でも、Lean に渡された呼び出しの数は、宣言した上限以下である | Lean | A4 | `InteractsWithEnvironment.callsWithinLimit` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

### データセットの統計量の計算

**定義**: データセット X から、関数 F で、前処理の統計量 S を計算する（Lean: `ComputesStatistics record X F S`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 入力 | `List (List ObservedValue)` | 統計量を計算するデータ |
| F | 宣言 | `DeclaredStatisticsComputation` | 統計量の計算の関数、引数（設定値）、仕様 S |
| S | 出力 | `List (List ObservedValue)` | 統計量の計算の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの統計量の計算（関数の名前、引数、渡されたデータ、返した統計量）の値は、OS レベルで観測される | 公理 | A1 | `ComputesStatistics.observed` |
| 〃 | 実験のプロセスの統計量の計算（関数の名前、引数、渡されたデータ、返した統計量）の値は、artifact に記録される | 公理 | A2 | `ComputesStatistics.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `ComputesStatistics.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `ComputesStatistics.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `ComputesStatistics.functionMatches` |
| 入力と出力の条件 | どの i でも、統計量 Sᵢ は、データセット Xᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `ComputesStatistics.callMaps` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、どれか 1 つのデータセット Xᵢ で、Lean に渡された、渡されたデータのどれも、Xᵢ のどれかと一致する | Lean | A4 | `ComputesStatistics.onlyInputData` |

### データセットの前処理

**定義**: データセット X を、統計量 S を使い、関数 F で前処理し、データセット Y を得る（統計量を使わない前処理では、Sᵢ は空）（Lean: `Preprocesses record X S F Y`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 入力 | `List (List ObservedValue)` | 前処理するデータ |
| S | 入力 | `List (List ObservedValue)` | 前処理に使う統計量（統計量を使わない前処理では、空） |
| F | 宣言 | `DeclaredPreprocess` | 前処理の関数、引数（設定値）、仕様 S、呼び出しの数、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y | 出力 | `List (List ObservedValue)` | 前処理の関数が返した値 |

訓練データとテストデータに別々に行う場合は、それぞれを、この定義の別の C にする。

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの前処理（関数の名前、引数、渡されたデータ、渡された統計量、返したデータ、渡されたシード、使われた乱数生成器の名前）の値は、OS レベルで観測される | 公理 | A1 | `Preprocesses.observed` |
| 〃 | 実験のプロセスの前処理（関数の名前、引数、渡されたデータ、渡された統計量、返したデータ、渡されたシード、使われた乱数生成器の名前）の値は、artifact に記録される | 公理 | A2 | `Preprocesses.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `Preprocesses.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `Preprocesses.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | （数を宣言した場合）Lean に渡された前処理の呼び出しの数は、宣言した数と一致する | Lean | A4 | `Preprocesses.callCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された前処理の呼び出しの数は、宣言した上限以下である | Lean | A4 | `Preprocesses.callCountWithinLimit` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `Preprocesses.functionMatches` |
| 入力と出力の条件 | どの i でも、データセット Yᵢ は、データセット Xᵢ と統計量 Sᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `Preprocesses.callMaps` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

### データセットの分割

**定義**: データセット X を、関数 F で分割し、訓練データ Y₁ とテストデータ Y₂ を得る（Lean: `Splits record X F Y₁ Y₂`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| X | 入力 | `List (List ObservedValue)` | 分割するデータ |
| F | 宣言 | `DeclaredSplit` | 分割の関数、引数（設定値）、仕様 S、呼び出しの数、宣言した割合から決まる訓練データとテストデータの件数、テストデータのブラックリスト（場所と、行ごとのハッシュ値）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Y₁ | 出力 | `List (List ObservedValue)` | 訓練データ |
| Y₂ | 出力 | `List (List ObservedValue)` | テストデータ |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの分割（関数の名前、引数、渡されたデータ、返したデータ、渡されたシード、使われた乱数生成器の名前）の値は、OS レベルで観測される | 公理 | A1 | `Splits.observed` |
| 〃 | 実験のプロセスの分割（関数の名前、引数、渡されたデータ、返したデータ、渡されたシード、使われた乱数生成器の名前）の値は、artifact に記録される | 公理 | A2 | `Splits.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `Splits.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `Splits.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | （数を宣言した場合）Lean に渡された分割の呼び出しの数は、宣言した数と一致する | Lean | A4 | `Splits.callCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された分割の呼び出しの数は、宣言した上限以下である | Lean | A4 | `Splits.callCountWithinLimit` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `Splits.functionMatches` |
| 〃 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ の行のどれも、入力 Xᵢ の行のどれかと一致する | Lean | A4 | `Splits.outputRowsFromInput` |
| 〃 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ の件数は、それぞれ宣言した件数（訓練データ、テストデータ）と一致する | Lean | A4 | `Splits.countsMatch` |
| 入力と出力の条件 | どの i でも、訓練データ Y₁ᵢ とテストデータ Y₂ᵢ は、データセット Xᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `Splits.callMaps` |
| リーク防止の条件 | どの i でも、Lean に渡された分割の出力 Y₁ᵢ の行のどれも、分割の出力 Y₂ᵢ の行のどれとも一致しない | Lean | A4 | `Splits.noOverlap` |
| 〃 | 宣言したテストデータの場所の数は、1 以上である | Agentのログを検証する（ブラックリストとの照合） | A4 | `Splits.testDataDeclared` |
| ログの改変の条件 | Lean に渡された、ログの改変の検知の数（hook がハッシュチェーンの値を足していない道具の呼び出しの数、ログから計算し直したハッシュチェーンと合わない値の数、GitHub にあるログの書き換えと削除の数）は、どれも 0 と一致する | Agentのログを検証する（ログの改変の検知） | A4 | `AgentLogIntact` |
| リーク防止の条件 | Lean に渡された、実験の run の起動より後に hook が GitHub にログを足した回数は、1 以上である | Agentのログを検証する（ログの改変の検知） | A4 | `AgentLogContinues` |
| 〃 | 宣言したブラックリスト B（場所、中身の行ごとのハッシュ値）のどれも、Lean に渡された、agent のログと照合したブラックリストのどれかと一致する | Agentのログを検証する（ブラックリストとの照合） | A4 | `BlacklistChecked` |
| 〃 | Lean に渡された、ブラックリストとの照合で一致があった場所（道具の呼び出しの引数に現れた場所、道具の戻り値に中身の行が現れた場所）のどれも、宣言したブラックリスト B の場所のどれとも一致しない | Agentのログを検証する（ブラックリストとの照合） | A4 | `BlacklistNotHit` |
| チェリーピックの条件 | どの i でも、どの行でも、Lean に渡された分割の出力 Y₁ᵢ と Y₂ᵢ を合わせた行のうちその行と一致するものの数は、入力 Xᵢ の行のうちその行と一致するものの数と一致する | Lean | A4 | `Splits.allRowsUsed` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

## モデル

### モデルのダウンロード

**定義**: モデル M をダウンロードし、ファイル Z を得る（Lean: `DownloadsModel record M Z`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 宣言 | `DeclaredModel` | URL またはパス（識別子、revision）、チェックサム |
| Z | 出力 | `ObservedFile` | ダウンロードしたモデルのファイルの、URL またはパス、チェックサム |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験の前にダウンロードしたモデルのファイル（URL またはパス（識別子、revision）、ファイルのチェックサム）の値は、プロセスの外で観測される | 公理 | A1 | `DownloadsModel.observed` |
| 〃 | 実験の前にダウンロードしたモデルのファイル（URL またはパス（識別子、revision）、ファイルのチェックサム）の値は、artifact に記録される | 公理 | A2 | `DownloadsModel.recorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `DownloadsModel.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `DownloadsModel.passedToLean` |
| 入力と出力の条件 | ファイル Z の値（パス、チェックサム）は、Lean に渡されたダウンロードしたモデルのファイルの値のどれかと一致する | Lean | A4 | `DownloadsModel.inRecord` |
| 宣言一致の条件 | 宣言したモデルの重みの URL またはパス（識別子、revision）は、Lean に渡された URL またはパスのどれかと一致する | Lean | A4 | `DownloadsModel.declaredInRecord` |
| 〃 | 宣言した場所からのどのダウンロードでも、Lean に渡されたモデルのファイルのチェックサムは、宣言したチェックサムと一致する | Lean | A4 | `DownloadsModel.checksumMatches` |

### モデルの初期化

**定義**: 関数 F でモデルを初期化し、モデル M を得る（重みを読む場合は、ファイル Z から）（Lean: `InitializesModel record F Z M`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| F | 宣言 | `DeclaredInitialize` | 初期化の関数、引数、仕様 S、モデルの構造（層の種類と大きさ）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Z | 入力 | `List (Option ObservedFile)` | 読む重みのファイル（重みを読まなければ none） |
| M | 出力 | `List ObservedValue` | 初期化の関数が返したモデル |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの初期化（関数の名前、引数、読み込んだ重みのチェックサム、返したモデルの構造、渡されたシード、使われた乱数生成器の名前）の値は、OS レベルで観測される | 公理 | A1 | `InitializesModel.observed` |
| 〃 | 実験のプロセスの初期化（関数の名前、引数、読み込んだ重みのチェックサム、返したモデルの構造、渡されたシード、使われた乱数生成器の名前）の値は、artifact に記録される | 公理 | A2 | `InitializesModel.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `InitializesModel.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `InitializesModel.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `InitializesModel.functionMatches` |
| 入力と出力の条件 | どの i でも、モデル Mᵢ は、（重みを読む場合は）重みのファイル Zᵢ を読んだ関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `InitializesModel.callMaps` |
| 宣言一致の条件 | どのモデル Mᵢ でも、Lean に渡されたモデルの構造（層の種類と大きさ）は、宣言した構造と一致する | Lean | A4 | `InitializesModel.layersMatch` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

## 学習

### 学習・フィッティング

**定義**: モデル M を、データ D で、関数 F（設定値 θ）で学習し、モデル M′ を得る（Lean: `Trains record M D F θ M'`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 入力 | `List ObservedValue` | 学習の前のモデル |
| D | 入力 | `List (List ObservedValue)` | 学習のデータ（乱数生成器を渡す場合は、それも） |
| F | 宣言 | `DeclaredTraining` | 学習の関数、仕様 S（最適化手法と損失関数は、その構成に書く）、1 エポックごとに呼ぶ関数、シードと乱数生成器の名前（乱数を使わなければ none） |
| θ | 宣言 | `DeclaredTrainingSettings` | 引数（設定値）、エポック数、設定値をその場で生成する探索の範囲（探索でなければ none） |
| M′ | 出力 | `List ObservedValue` | 学習の関数が返したモデル（Lean の名前は `M'`） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの学習（関数の名前、引数（設定値）、渡されたモデル、渡されたデータ、エポックごとの入力の行、繰り返した回数、渡されたシード、使われた乱数生成器の名前）の値は、OS レベルで観測される | 公理 | A1 | `Trains.observed` |
| 〃 | 実験のプロセスの学習（関数の名前、引数（設定値）、渡されたモデル、渡されたデータ、エポックごとの入力の行、繰り返した回数、渡されたシード、使われた乱数生成器の名前）の値は、artifact に記録される | 公理 | A2 | `Trains.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `Trains.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `Trains.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、設定値 θ の引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `Trains.settingsMatch` |
| 〃 | （設定値をその場で生成する探索の場合）どの試行でも、Lean に渡された引数（設定値）は、宣言した範囲の下限以上、上限以下である | Lean | A4 | `Trains.settingsInRanges` |
| 入力と出力の条件 | どの i でも、モデル M′ᵢ は、モデル Mᵢ とデータ Dᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `Trains.callMaps` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、どれか 1 つのモデル Mᵢ とデータ Dᵢ で、Lean に渡された、渡されたもののどれも、Mᵢ と Dᵢ を合わせたもののどれかと一致する | Lean | A4 | `Trains.onlyInputData` |
| チェリーピックの条件 | （数を宣言した場合）関数 F のどの呼び出しでも、Lean に渡された学習の繰り返しの回数は、宣言したエポック数と一致する | Lean | A4 | `Trains.epochCountMatches` |
| 〃 | （上限を宣言した場合）関数 F のどの呼び出しでも、Lean に渡された学習の繰り返しの回数は、宣言した上限以下である | Lean | A4 | `Trains.epochCountWithinLimit` |
| 〃 | 関数 F のどの呼び出しでも、どれか 1 つのデータ Dᵢ で、Lean に渡された学習のデータ（値の鍵）のどれも、Dᵢ の鍵のどれかと一致する | Lean | A4 | `Trains.epochDataDeclared` |
| 〃 | どの呼び出しのどのエポックでも、どの行でも、Lean に渡された学習の入力の行のうちその行と一致するものの数は、その呼び出しのデータの行のうちその行と一致するものの数と一致する | Lean | A4 | `Trains.epochRowsMatch` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

### モデル選択

**定義**: 試行の集まり Θ から、関数 F でモデルを選択し、モデル M を得る（Lean: `SelectsModel record Θ F M`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Θ | 入力 | `List (List ObservedValue)` | 試行（試行の関数が返した値） |
| F | 宣言 | `DeclaredSelection` | 選択の関数、引数（設定値: 選択の基準の指標）、仕様 S、試行の関数、試行の回数、基準の向き（大きいほどよいか） |
| M | 出力 | `List ObservedValue` | 選択の関数が返したモデル |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの選択（関数の名前、引数（設定値）、実行された試行、渡された試行、渡されたデータ、選ばれた試行）の値は、OS レベルで観測される | 公理 | A1 | `SelectsModel.observed` |
| 〃 | 実験のプロセスの選択（関数の名前、引数（設定値）、実行された試行、渡された試行、渡されたデータ、選ばれた試行）の値は、artifact に記録される | 公理 | A2 | `SelectsModel.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `SelectsModel.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `SelectsModel.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）のどれも、Lean に渡された引数（設定値）のどれかと一致する | Lean | A4 | `SelectsModel.functionMatches` |
| 〃 | どの i でも、Lean に渡された選択の出力の試行 Mᵢ は、入力の試行 Θᵢ のどれかと一致する | Lean | A4 | `SelectsModel.selectedFromTrials` |
| 〃 | どの i でも、入力の試行 Θᵢ の場所のどれも、Lean に渡された、評価値のある試行の場所のどれかと一致する | Lean | A4 | `SelectsModel.trialsScored` |
| 〃 | （大きいほどよい基準の場合）どの i でも、Lean に渡された入力の試行 Θᵢ のどの評価値も、出力の試行 Mᵢ の評価値以下である | Lean | A4 | `SelectsModel.bestByMaximum` |
| 〃 | （小さいほどよい基準の場合）どの i でも、Lean に渡された出力の試行 Mᵢ の評価値は、入力の試行 Θᵢ のどの評価値以下でもある | Lean | A4 | `SelectsModel.bestByMinimum` |
| 入力と出力の条件 | どの i でも、モデル Mᵢ は、試行の集まり Θᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `SelectsModel.callMaps` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、どれか 1 つの試行の集まり Θᵢ で、Lean に渡された、渡されたもののどれも、Θᵢ のどれかと一致する | Lean | A4 | `SelectsModel.onlyTrials` |
| チェリーピックの条件 | （数を宣言した場合）Lean に渡された試行の実行の回数は、宣言した試行の回数と一致する | Lean | A4 | `SelectsModel.trialCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された試行の実行の回数は、宣言した上限以下である | Lean | A4 | `SelectsModel.trialCountWithinLimit` |
| 〃 | Lean に渡された、本番の run で実行された試行の数は、失敗したものも含めて、試行の集まり Θ の試行の数の合計と一致する | Lean | A4 | `SelectsModel.trialCountMatchesTrials` |
| 〃 | Lean に渡された、本番の run で実行された試行のどれも、失敗したものも含めて、試行の集まり Θ を合わせたもののどれかと一致する | Lean | A4 | `SelectsModel.trialsPassed` |

### モデルの統合

**定義**: モデルの集まり Θ を、関数 F で統合し、モデル M を得る（Lean: `CombinesModels record Θ F M`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Θ | 入力 | `List (List ObservedValue)` | 統合するモデル |
| F | 宣言 | `DeclaredCombination` | 統合の関数、引数（設定値）、仕様 S、1 回の統合に渡すモデルの数 |
| M | 出力 | `List ObservedValue` | 統合の関数が返したモデル |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの統合（関数の名前、引数、渡されたモデル、返したモデル）の値は、OS レベルで観測される | 公理 | A1 | `CombinesModels.observed` |
| 〃 | 実験のプロセスの統合（関数の名前、引数、渡されたモデル、返したモデル）の値は、artifact に記録される | 公理 | A2 | `CombinesModels.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `CombinesModels.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `CombinesModels.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `CombinesModels.functionMatches` |
| 入力と出力の条件 | どの i でも、モデル Mᵢ は、モデルの集まり Θᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `CombinesModels.callMaps` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、どれか 1 つのモデルの集まり Θᵢ で、Lean に渡された、渡されたもののどれも、Θᵢ のどれかと一致する | Lean | A4 | `CombinesModels.onlyModels` |
| 宣言一致の条件 | どの i でも、モデルの集まり Θᵢ のモデルの数は、宣言した数と一致する | Lean | A4 | `CombinesModels.modelCountMatches` |

### モデルの保存・読み込み

**定義**: モデル M を、関数 F で保存し、読み込み、モデル M′ を得る（Lean: `SavesAndLoadsModel record M F M'`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 入力 | `ObservedValue` | 保存するモデル |
| F | 宣言 | `DeclaredSaveLoad` | 保存の関数（引数（保存先のパス）、仕様 S）、読み込みの関数の名前、保存先のパス、保存する時点（エポック数） |
| M′ | 出力 | `ObservedValue` | 読み込みの関数が返したモデル（Lean の名前は `M'`） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの保存と読み込み（関数の名前、引数（保存先のパス）、渡されたモデル、呼ばれた時点、読み込んだファイル、返したモデル）の値は、OS レベルで観測される | 公理 | A1 | `SavesAndLoadsModel.observed` |
| 〃 | 実験のプロセスの保存と読み込み（関数の名前、引数（保存先のパス）、渡されたモデル、呼ばれた時点、読み込んだファイル、返したモデル）の値は、artifact に記録される | 公理 | A2 | `SavesAndLoadsModel.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `SavesAndLoadsModel.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `SavesAndLoadsModel.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F の保存のどの呼び出しでも、宣言した引数（保存先のパス）のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `SavesAndLoadsModel.functionMatches` |
| 入力と出力の条件 | 宣言した保存先のパスは、モデル M を受け取った関数 F の保存の呼び出しが書き込んだファイルの場所のどれかと一致する | Lean | A4 | `SavesAndLoadsModel.saveMaps` |
| 〃 | モデル M′ は、宣言した保存先のパスのファイルを読んだ関数 F の読み込みの呼び出しの戻り値のどれかと一致する | Lean | A4 | `SavesAndLoadsModel.loadMaps` |
| 〃 | 宣言したパスへのどの保存とどの読み込みでも、Lean に渡された、読み込んだファイルのチェックサムは、保存したファイルのチェックサムと一致する | Lean | A4 | `SavesAndLoadsModel.savedFileLoaded` |
| チェリーピックの条件 | Lean に渡された、保存の呼び出しの時点の数は、保存の呼び出しの数と一致する | Lean | A4 | `SavesAndLoadsModel.saveEpochCountMatches` |
| 〃 | どの保存の呼び出しでも、Lean に渡された時点は、宣言したエポック数と一致する | Lean | A4 | `SavesAndLoadsModel.saveEpochMatches` |

## 推論

### 推論・予測

**定義**: モデル M で、データ D を、関数 F で推論し、予測値 Ŷ を得る（Lean: `Infers record M D F Yhat`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| M | 入力 | `List ObservedValue` | モデル |
| D | 入力 | `List (List ObservedValue)` | 推論の入力のデータ |
| F | 宣言 | `DeclaredInference` | 推論の関数、引数（設定値）、仕様 S、推論のモード（学習モードか、評価モードか）、目的変数の項目（読み込みの宣言と同じ値。目的変数の無いデータセットでは空）、シードと乱数生成器の名前（乱数を使わなければ none） |
| Ŷ | 出力 | `List (List ObservedValue)` | 推論の関数が返した予測値（Lean の名前は `Yhat`） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの推論（関数の名前、引数（設定値）、渡されたモデル、推論の後のモデル、推論のモード、渡されたデータ、返した予測値、渡されたシード、使われた乱数生成器の名前）の値は、OS レベルで観測される | 公理 | A1 | `Infers.observed` |
| 〃 | 実験のプロセスの推論（関数の名前、引数（設定値）、渡されたモデル、推論の後のモデル、推論のモード、渡されたデータ、返した予測値、渡されたシード、使われた乱数生成器の名前）の値は、artifact に記録される | 公理 | A2 | `Infers.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `Infers.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `Infers.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）のどれも、Lean に渡された引数（設定値）のどれかと一致する | Lean | A4 | `Infers.functionMatches` |
| 入力と出力の条件 | どの i でも、予測値 Ŷᵢ は、モデル Mᵢ とデータ Dᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `Infers.callMaps` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、Lean に渡された推論の入力のデータの項目のどれも、宣言した目的変数の項目のどれとも一致しない | Lean | A4 | `Infers.noTargetsInInput` |
| 〃 | Lean に渡された、推論の前後のモデルの記録の数は、関数 F の呼び出しの数と一致する | Lean | A4 | `Infers.modelStateCountMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された推論の後のモデルは、Lean に渡された推論の前のモデルと一致する | Lean | A4 | `Infers.modelUnchanged` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された推論のモード（学習モードか、評価モードか）は、宣言したモードと一致する | Lean | A4 | `Infers.modeMatches` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

### 推論サーバー

**定義**: 推論サーバー H で、ファイル Z のモデルを動かす（Lean: `RunsInferenceServer record H Z`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| H | 宣言 | `DeclaredInferenceServer` | アーカイブのチェックサム、実行コマンドと引数、並列数、メモリの使用量の上限、コンテキスト長、リクエストの同時処理数、chat template のチェックサム、思考の有無 |
| Z | 入力 | `ObservedFile` | 推論サーバーが読み込むモデルのファイル |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験の前にダウンロードした推論サーバーのアーカイブ（URL またはパス、ファイルのチェックサム）の値は、プロセスの外で観測される | 公理 | A1 | `RunsInferenceServer.archiveObserved` |
| 〃 | 実験の前にダウンロードした推論サーバーのアーカイブ（URL またはパス、ファイルのチェックサム）の値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.archiveRecorded` |
| 〃 | 推論サーバーの実行（実行コマンド、引数）の値は、推論サーバーのプロセスの起動時の受け渡しで観測される | 公理 | A1 | `RunsInferenceServer.executionObserved` |
| 〃 | 推論サーバーの実行（実行コマンド、引数）の値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.executionRecorded` |
| 〃 | 推論サーバーの並列数（スレッド数、プロセス数、使う GPU の数）の値は、推論サーバーのプロセスの起動時の受け渡しで観測される | 公理 | A1 | `RunsInferenceServer.parallelismObserved` |
| 〃 | 推論サーバーの並列数（スレッド数、プロセス数、使う GPU の数）の値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.parallelismRecorded` |
| 〃 | 推論サーバーのプロセス（スレッド数、プロセス数、GPU を使うプロセスの数、メモリ使用量）の値は、実行中の読み取りで観測される | 公理 | A1 | `RunsInferenceServer.usageObserved` |
| 〃 | 推論サーバーのプロセス（スレッド数、プロセス数、GPU を使うプロセスの数、メモリ使用量）の値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.usageRecorded` |
| 〃 | 推論サーバーのプロセスの最大メモリ使用量の値は、終了時の受け取りで観測される | 公理 | A1 | `RunsInferenceServer.maxMemoryObserved` |
| 〃 | 推論サーバーのプロセスの最大メモリ使用量の値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.maxMemoryRecorded` |
| 〃 | 推論サーバーが問い合わせまたは出力で答えた値（応答した場所、コンテキスト長、リクエストの同時処理数）は、起動の後にプロセスの外で観測される | 公理 | A1 | `RunsInferenceServer.answerObserved` |
| 〃 | 推論サーバーが問い合わせまたは出力で答えた値（応答した場所、コンテキスト長、リクエストの同時処理数）は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.answerRecorded` |
| 〃 | 推論サーバーが読み込んだと答えたパスのファイル（フォルダなら中のすべてのファイル）のチェックサムの値は、プロセスの外で観測される | 公理 | A1 | `RunsInferenceServer.loadedModelObserved` |
| 〃 | 推論サーバーが読み込んだと答えたパスのファイル（フォルダなら中のすべてのファイル）のチェックサムの値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.loadedModelRecorded` |
| 〃 | 推論サーバーの出力のうち、宣言した形の行（リクエストの処理の行など）の値は、プロセスの外で観測される | 公理 | A1 | `RunsInferenceServer.logObserved` |
| 〃 | 推論サーバーの出力のうち、宣言した形の行（リクエストの処理の行など）の値は、artifact に記録される | 公理 | A2 | `RunsInferenceServer.logRecorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `RunsInferenceServer.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `RunsInferenceServer.passedToLean` |
| 入力と出力の条件 | Lean に渡された、推論サーバーが読み込んだモデルのファイルのチェックサムは、ファイル Z のチェックサムと一致する | Lean | A4 | `RunsInferenceServer.loadedModelMatches` |
| 〃 | Lean に渡された chat template の照合の結果（ひな形のチェックサム、思考の有無、合わなかったプロンプトの数）は、それぞれ宣言した chat template と思考の有無を当てたものと一致する場合の値（宣言したチェックサム、宣言した思考の有無、0）と一致する | Lean | A4 | `RunsInferenceServer.chatTemplateApplied` |
| 〃 | どのレスポンスでも、Lean に渡された、推論サーバーがコンテキスト長に達して生成を打ち切ったかどうかは、false と一致する | Lean | A4 | `RunsInferenceServer.noTruncation` |
| 〃 | Lean に渡された、推論サーバーが処理したリクエストの数は、中継が記録したリクエストの数と一致する | Lean | A4 | `RunsInferenceServer.processedCountMatches` |
| 宣言一致の条件 | Lean に渡された推論サーバーのアーカイブのチェックサムは、宣言したチェックサムと一致する | Lean | A4 | `RunsInferenceServer.archiveMatches` |
| 〃 | Lean に渡された推論サーバーの実行の値（実行コマンド、引数）は、宣言した実行の値と一致する | Lean | A4 | `RunsInferenceServer.commandMatches` |
| 〃 | Lean に渡された推論サーバーの並列数は、宣言した並列数と一致する | Lean | A4 | `RunsInferenceServer.parallelismMatches` |
| 〃 | Lean に渡された推論サーバーの実行中の値（スレッド数、プロセス数、GPU を使うプロセスの数）は、それぞれ Lean に渡された推論サーバーの並列数（スレッド数 × プロセス数、プロセス数、GPU の数）以下である | Lean | A4 | `RunsInferenceServer.usageWithinParallelism` |
| 〃 | Lean に渡された推論サーバーの実行中のメモリ使用量は、Lean に渡された推論サーバーの最大メモリ使用量以下である | Lean | A4 | `RunsInferenceServer.usageWithinMaxMemory` |
| 〃 | Lean に渡された推論サーバーの最大メモリ使用量は、宣言した上限以下である | Lean | A4 | `RunsInferenceServer.maxMemoryWithinLimit` |
| 〃 | Lean に渡された推論サーバーのコンテキスト長は、宣言したコンテキスト長と一致する | Lean | A4 | `RunsInferenceServer.contextLengthMatches` |
| 〃 | Lean に渡された推論サーバーのリクエストの同時処理数は、宣言した同時処理数と一致する | Lean | A4 | `RunsInferenceServer.concurrencyMatches` |
| 〃 | どのリクエストでも、Lean に渡された、推論サーバーがキャッシュから使い回したトークンの数は、0 と一致する | Lean | A4 | `RunsInferenceServer.noCachedTokens` |

### プロンプトの作成

**定義**: データ D から、関数 F で、プロンプト P を作る（どの i でも、データ Wᵢ はプロンプト Pᵢ を書く呼び出しに渡す）（Lean: `CreatesPrompts record D W F P`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| D | 入力 | `List (List ObservedValue)` | プロンプトに入れるデータ |
| W | 入力 | `List (List ObservedValue)` | プロンプトごとの、必ず渡すデータ（無ければ、プロンプトごとに空） |
| F | 宣言 | `DeclaredPromptCreation` | プロンプトの作成の関数、仕様 S、プロンプトのフォルダに書く関数とファイルの数、プロンプトのひな形（使わなければ none）、系列ごとの呼び出しの上限（宣言しなければ none） |
| P | 出力 | `List ObservedValue` | 書き込んだプロンプトのファイル |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスのプロンプトの作成（読み書きした関数、読み書きしたファイル、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、OS レベルで観測される | 公理 | A1 | `CreatesPrompts.observed` |
| 〃 | 実験のプロセスのプロンプトの作成（読み書きした関数、読み書きしたファイル、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、artifact に記録される | 公理 | A2 | `CreatesPrompts.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `CreatesPrompts.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `CreatesPrompts.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | Lean に渡されたプロンプトの書き込みの関数の並びは、宣言した関数の並びと一致する | Lean | A4 | `CreatesPrompts.promptWritersMatch` |
| 〃 | （数を宣言した場合）どの関数でも、Lean に渡されたプロンプトの書き込みのファイルの数は、宣言した数と一致する | Lean | A4 | `CreatesPrompts.promptWriteCountsMatch` |
| 〃 | （上限を宣言した場合）どの関数でも、Lean に渡されたプロンプトの書き込みのファイルの数は、宣言した上限以下である | Lean | A4 | `CreatesPrompts.promptWriteCountsWithinLimit` |
| 〃 | 関数 F のどの呼び出しも、系列を合わせた呼び出しのどれかと一致する | Lean | A4 | `CallsInSeries` |
| 〃 | （上限を宣言した場合）どの系列でも、Lean に渡された関数 F の呼び出しの数は、宣言した上限以下である | Lean | A4 | `CallsWithinSeriesLimit` |
| 入力と出力の条件 | どの i でも、プロンプト Pᵢ は、データ Dᵢ を読んだ関数 F の呼び出しが書き込んだプロンプトのどれかと一致する | Lean | A4 | `CreatesPrompts.callsMap` |
| 〃 | どの i でも、プロンプト Pᵢ を書いた関数 F のどれかの呼び出しで、データ Wᵢ のどれも、Lean に渡された、渡されたもののどれかと一致する | Lean | A4 | `CreatesPrompts.requiredDataPassed` |
| 〃 | どの i でも、プロンプト Pᵢ を書いた関数 F のどの呼び出しでも、Lean に渡された、渡されたもののうち W に入るもののどれも、Wᵢ のどれかと一致する | Lean | A4 | `CreatesPrompts.onlyOwnRequiredData` |
| 〃 | （ひな形を使う場合）Lean に渡された、ひな形の照合の結果（データとプロンプトの組、合わなかった組）は、宣言したプロンプトのひな形に、どの i でもデータ Dᵢ を埋め込んだものがプロンプト Pᵢ である場合の値（D と P の組、空）と一致する | Lean | A4 | `CreatesPrompts.templateApplied` |

### LLM の呼び出し

**定義**: プロンプト P を、関数 F で、LLM（モデル M、設定値 θ）に送り、レスポンス A を受け取る（Lean: `CallsLlm record P F M θ A`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| P | 入力 | `List ObservedValue` | 送るプロンプトのファイル |
| F | 宣言 | `DeclaredLlmCall` | 呼び出しの関数、仕様 S、プロンプトのフォルダを読む関数とファイルの数、レスポンスのフォルダに書く関数とファイルの数、送り先、実験のプロセスが接続してよい相手、呼び出しの数、系列ごとの呼び出しの上限（宣言しなければ none） |
| M | 宣言 | `String` | レスポンスのモデルの名前 |
| θ | 宣言 | `DeclaredLlmSettings` | リクエストの設定（モデルの名前、出力の上限など）、サンプリングの設定値（推論サーバーが応答かログに載せるもの）、シードと推論サーバーの版（乱数を使わなければ none） |
| A | 出力 | `List ObservedValue` | 書き込んだレスポンスのファイル |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの LLM の呼び出し（読み書きした関数、読み書きしたファイル、接続先、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、OS レベルで観測される | 公理 | A1 | `CallsLlm.observed` |
| 〃 | 実験のプロセスの LLM の呼び出し（読み書きした関数、読み書きしたファイル、接続先、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、artifact に記録される | 公理 | A2 | `CallsLlm.recorded` |
| 〃 | 実験のプロセスの通信（送り先、リクエスト、レスポンス）の値は、プロセスの外の中継で観測される | 公理 | A1 | `CallsLlm.exchangesObserved` |
| 〃 | 実験のプロセスの通信（送り先、リクエスト、レスポンス）の値は、artifact に記録される | 公理 | A2 | `CallsLlm.exchangesRecorded` |
| 〃 | Lean に渡された実験のプロセスの接続先は、宣言した接続先（中継）と一致する | Lean | A4 | `CallsLlm.connectionsOnlyRelay` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `CallsLlm.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `CallsLlm.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | Lean に渡されたレスポンスの書き込みの関数の並びは、宣言した関数の並びと一致する | Lean | A4 | `CallsLlm.responseWritersMatch` |
| 〃 | （数を宣言した場合）どの関数でも、Lean に渡されたレスポンスの書き込みのファイルの数は、宣言した数と一致する | Lean | A4 | `CallsLlm.responseWriteCountsMatch` |
| 〃 | （上限を宣言した場合）どの関数でも、Lean に渡されたレスポンスの書き込みのファイルの数は、宣言した上限以下である | Lean | A4 | `CallsLlm.responseWriteCountsWithinLimit` |
| 〃 | どのリクエストでも、Lean に渡されたリクエストの送り先と設定（モデルの名前、出力の上限）は、宣言した送り先と設定と一致する | Lean | A4 | `CallsLlm.requestsMatch` |
| 〃 | Lean に渡されたプロンプトの読み込みの関数の並びは、宣言した関数の並びと一致する | Lean | A4 | `CallsLlm.promptReadersMatch` |
| 〃 | （数を宣言した場合）どの関数でも、Lean に渡されたプロンプトの読み込みのファイルの数は、宣言した数と一致する | Lean | A4 | `CallsLlm.promptReadCountsMatch` |
| 〃 | （上限を宣言した場合）どの関数でも、Lean に渡されたプロンプトの読み込みのファイルの数は、宣言した上限以下である | Lean | A4 | `CallsLlm.promptReadCountsWithinLimit` |
| 〃 | 関数 F のどの呼び出しも、系列を合わせた呼び出しのどれかと一致する | Lean | A4 | `CallsInSeries` |
| 〃 | （上限を宣言した場合）どの系列でも、Lean に渡された関数 F の呼び出しの数は、宣言した上限以下である | Lean | A4 | `CallsWithinSeriesLimit` |
| 入力と出力の条件 | どの値でも、Lean に渡された、関数 F のリクエストのプロンプトのうちその値と一致するものの数は、プロンプト P のうちその値と一致するものの数と一致する | Lean | A4 | `CallsLlm.requestPromptsMatch` |
| 〃 | どの値でも、Lean に渡された、関数 F が書き込んだレスポンスのうちその値と一致するものの数は、中継が記録したレスポンスのうちその値と一致するものの数と一致する | Lean | A4 | `CallsLlm.writtenResponsesMatchRelay` |
| 〃 | どの i でも、レスポンス Aᵢ は、プロンプト Pᵢ を読んだ関数 F の呼び出しが書き込んだレスポンスのどれかと一致する | Lean | A4 | `CallsLlm.callsMap` |
| 〃 | どの系列でも、関数 F のどの呼び出しでも、渡された X のどの値も、同じ系列でそれより前に始まった呼び出しが返したか書いたもののどれかと一致する | Lean | A4 | `FromEarlierInSeries` |
| 宣言一致の条件 | 成功したどのレスポンスでも、Lean に渡されたレスポンスのモデルの名前は、宣言したモデルの名前と一致する | Lean | A4 | `CallsLlm.modelMatches` |
| 〃 | 成功したどのレスポンスでも、Lean に渡された推論サーバーの応答のサンプリングの設定値（温度、top-k、top-p、min-p、繰り返しのペナルティ、サンプラーの並び）は、宣言した設定値と一致する | Lean | A4 | `CallsLlm.samplingMatches` |
| 〃 | Lean に渡された、検証機構が起動した推論サーバーの場所の長さは、1 以上である | Lean | A4 | `CallsLlm.serverStarted` |
| 〃 | どのリクエストでも、Lean に渡された、送り先が検証機構が起動した推論サーバーの場所から始まるかどうかは、true と一致する | Lean | A4 | `CallsLlm.sentToStartedServer` |
| リーク防止の条件 | どのリクエストでも、Lean に渡された、プロンプトにある正解のデータ（正解だけにある行）の行の数は、0 と一致する | Lean | A4 | `CallsLlm.noAnswerInPrompts` |
| チェリーピックの条件 | （数を宣言した場合）Lean に渡された呼び出しの数は、失敗した呼び出しも含めて、宣言した数と一致する | Lean | A4 | `CallsLlm.requestCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された呼び出しの数は、失敗した呼び出しも含めて、宣言した上限以下である | Lean | A4 | `CallsLlm.requestCountWithinLimit` |
| 乱数の条件 | 成功したどのレスポンスでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `CallsLlm.seedMatches` |
| 〃 | 成功したどのレスポンスでも、Lean に渡された、推論サーバーが返した版は、宣言した版と一致する | Lean | A4 | `CallsLlm.serverVersionMatches` |

### LLM の出力

**定義**: LLM のレスポンス A から、関数 F で、出力 O を取り出す（Lean: `ExtractsOutputs record A F O`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| A | 入力 | `List ObservedValue` | レスポンスのファイル |
| F | 宣言 | `DeclaredExtract` | 取り出しの関数、仕様 S、レスポンスのフォルダを読む関数とファイルの数、出力のフォルダに書く関数とファイルの数、出力の数（取り出せなかったものも含む）、系列ごとの呼び出しの上限（宣言しなければ none） |
| O | 出力 | `List ObservedValue` | 書き込んだ出力のファイル（取り出せなかったものは、空） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの取り出し（関数の名前、引数、読み書きした関数、読み書きしたファイル、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、OS レベルで観測される | 公理 | A1 | `ExtractsOutputs.observed` |
| 〃 | 実験のプロセスの取り出し（関数の名前、引数、読み書きした関数、読み書きしたファイル、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、artifact に記録される | 公理 | A2 | `ExtractsOutputs.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `ExtractsOutputs.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `ExtractsOutputs.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | Lean に渡された出力の書き込みの関数の並びは、宣言した関数の並びと一致する | Lean | A4 | `ExtractsOutputs.outputWritersMatch` |
| 〃 | （数を宣言した場合）どの関数でも、Lean に渡された出力の書き込みのファイルの数は、宣言した数と一致する | Lean | A4 | `ExtractsOutputs.outputWriteCountsMatch` |
| 〃 | （上限を宣言した場合）どの関数でも、Lean に渡された出力の書き込みのファイルの数は、宣言した上限以下である | Lean | A4 | `ExtractsOutputs.outputWriteCountsWithinLimit` |
| 〃 | Lean に渡されたレスポンスの読み込みの関数の並びは、宣言した関数の並びと一致する | Lean | A4 | `ExtractsOutputs.responseReadersMatch` |
| 〃 | （数を宣言した場合）どの関数でも、Lean に渡されたレスポンスの読み込みのファイルの数は、宣言した数と一致する | Lean | A4 | `ExtractsOutputs.responseReadCountsMatch` |
| 〃 | （上限を宣言した場合）どの関数でも、Lean に渡されたレスポンスの読み込みのファイルの数は、宣言した上限以下である | Lean | A4 | `ExtractsOutputs.responseReadCountsWithinLimit` |
| 〃 | 関数 F のどの呼び出しも、系列を合わせた呼び出しのどれかと一致する | Lean | A4 | `CallsInSeries` |
| 〃 | （上限を宣言した場合）どの系列でも、Lean に渡された関数 F の呼び出しの数は、宣言した上限以下である | Lean | A4 | `CallsWithinSeriesLimit` |
| 入力と出力の条件 | どの i でも、出力 Oᵢ は、レスポンス Aᵢ を読んだ関数 F の呼び出しが書き込んだ出力のどれかと一致する | Lean | A4 | `ExtractsOutputs.callsMap` |
| 〃 | どの系列でも、関数 F のどの呼び出しでも、渡された X のどの値も、同じ系列でそれより前に始まった呼び出しが返したか書いたもののどれかと一致する | Lean | A4 | `FromEarlierInSeries` |
| 〃 | Lean に渡された、関数 F の取り出しの出力は、出力 O と一致する | Lean | A4 | `ExtractsOutputs.outputsMatch` |
| 〃 | 出力 O のどの値も、Lean に渡された、関数 F に渡されたものの文だけから成る出力（空の出力を含む）のどれかと一致する | Lean | A4 | `ExtractsOutputs.fromInputs` |
| チェリーピックの条件 | （数を宣言した場合）Lean に渡された取り出しの出力の数は、取り出せなかったものも含めて、宣言した数と一致する | Lean | A4 | `ExtractsOutputs.outputCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された取り出しの出力の数は、取り出せなかったものも含めて、宣言した上限以下である | Lean | A4 | `ExtractsOutputs.outputCountWithinLimit` |

### 出力の後処理

**定義**: 出力 Ŷ（推論の予測値や、LLM から取り出した出力）を、データ D を使い、関数 F で後処理し、出力 O を得る（データを使わない後処理では、Dᵢ は空）（Lean: `Postprocesses record Yhat D F O`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Ŷ | 入力 | `List (List ObservedValue)` | 後処理に渡す出力（推論の予測値や、LLM から取り出した出力。Lean の名前は `Yhat`） |
| D | 入力 | `List (List ObservedValue)` | 後処理に使うデータ（データを使わない後処理では、空） |
| F | 宣言 | `DeclaredPostprocess` | 後処理の関数、引数（設定値）、仕様 S、呼び出しの数、系列ごとの呼び出しの上限（宣言しなければ none）、シードと乱数生成器の名前（乱数を使わなければ none） |
| O | 出力 | `List (List ObservedValue)` | 後処理の関数が返した出力 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの後処理（関数の名前、引数、渡された出力、渡されたデータ、返した出力、渡されたシード、使われた乱数生成器の名前、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、OS レベルで観測される | 公理 | A1 | `Postprocesses.observed` |
| 〃 | 実験のプロセスの後処理（関数の名前、引数、渡された出力、渡されたデータ、返した出力、渡されたシード、使われた乱数生成器の名前、呼び出しのプロセスと順番、プロセスの親子と起動・終了の順番）の値は、artifact に記録される | 公理 | A2 | `Postprocesses.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `Postprocesses.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `Postprocesses.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | （数を宣言した場合）Lean に渡された後処理の呼び出しの数は、宣言した数と一致する | Lean | A4 | `Postprocesses.callCountMatches` |
| 〃 | （上限を宣言した場合）Lean に渡された後処理の呼び出しの数は、宣言した上限以下である | Lean | A4 | `Postprocesses.callCountWithinLimit` |
| 〃 | 関数 F のどの呼び出しも、系列を合わせた呼び出しのどれかと一致する | Lean | A4 | `CallsInSeries` |
| 〃 | （上限を宣言した場合）どの系列でも、Lean に渡された関数 F の呼び出しの数は、宣言した上限以下である | Lean | A4 | `CallsWithinSeriesLimit` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数のどれも、Lean に渡された引数のどれかと一致する | Lean | A4 | `Postprocesses.functionMatches` |
| 入力と出力の条件 | どの i でも、出力 Oᵢ は、出力 Ŷᵢ とデータ Dᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `Postprocesses.callMaps` |
| 〃 | どの系列でも、関数 F のどの呼び出しでも、渡された X のどの値も、同じ系列でそれより前に始まった呼び出しが返したか書いたもののどれかと一致する | Lean | A4 | `FromEarlierInSeries` |
| リーク防止の条件 | 関数 F のどの呼び出しでも、どれか 1 つの出力 Ŷᵢ とデータ Dᵢ で、Lean に渡された、渡されたもののどれも、Ŷᵢ と Dᵢ を合わせたもののどれかと一致する | Lean | A4 | `Postprocesses.onlyOutputs` |
| 乱数の条件 | 関数 F のどの呼び出しでも、Lean に渡されたシードは、宣言したシードと一致する | Lean | A4 | `SeedMatches` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された乱数生成器（ライブラリの生成器の名前）は、宣言した乱数生成器と一致する | Lean | A4 | `GeneratorMatches` |

## 評価

### 評価指標の計算

**定義**: 予測値 Ŷ と正解 Y から、関数 F で評価指標を計算し、値 V を得る（Lean: `ComputesMetric record Yhat Y F V`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Ŷ | 入力 | `List ObservedValue` | 予測値（Lean の名前は `Yhat`） |
| Y | 入力 | `List ObservedValue` | 正解（同じ番目が同じ問題） |
| F | 宣言 | `DeclaredEvaluate` | 評価指標の関数、引数（設定値）、仕様 S、評価指標を計算できなかった出力に与える値、artifact の出力の名前（評価指標の値と、計算できたかどうかの並び）、実験の出力のファイルと、それに書いてよい関数 |
| V | 出力 | `List ObservedValue` | 評価指標の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの評価指標（関数の名前、引数（設定値）、渡された予測値、渡された目的変数、返した値、読み書きした関数、読み書きしたファイル）の値は、OS レベルで観測される | 公理 | A1 | `ComputesMetric.observed` |
| 〃 | 実験のプロセスの評価指標（関数の名前、引数（設定値）、渡された予測値、渡された目的変数、返した値、読み書きした関数、読み書きしたファイル）の値は、artifact に記録される | 公理 | A2 | `ComputesMetric.recorded` |
| 〃 | artifact の宣言した出力の名前の値の並びは、評価指標の関数が返した値 V の並びと一致する | GitHub | A4 | `ComputesMetric.valuesOutput` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `ComputesMetric.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `ComputesMetric.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）のどれも、Lean に渡された引数（設定値）のどれかと一致する | Lean | A4 | `ComputesMetric.functionMatches` |
| 入力と出力の条件 | どの i でも、値 Vᵢ は、予測値 Ŷᵢ と正解 Yᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `ComputesMetric.callsMap` |
| 〃 | どの i でも、正解 Yᵢ は、予測値 Ŷᵢ を受け取った関数 F の呼び出しの入力のどれかと一致する | Lean | A4 | `ComputesMetric.rowsAligned` |
| チェリーピックの条件 | Lean に渡された artifact の失敗の印の数は、値 V の数と一致する | Lean | A4 | `ComputesMetric.flagCountMatches` |
| 〃 | 評価指標を計算できなかったどの出力でも、値 Vᵢ は、宣言した値と一致する | Lean | A4 | `ComputesMetric.failedValueMatches` |
| 〃 | 予測値 Ŷ のうち、空のものの数は、Lean に渡された、評価指標を計算できなかった出力の数以下である | Lean | A4 | `ComputesMetric.emptyPredictionsFailed` |
| artifact への記録条件 | Lean に渡された実験の出力の書き込みの関数は、宣言した関数と一致する | Lean | A4 | `ComputesMetric.outputWritersMatch` |

### 集計

**定義**: 評価指標の値の集まり V を、関数 F で集計し、集計値 G を得る（Lean: `Aggregates record V F G`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| V | 入力 | `List (List ObservedValue)` | 評価指標の値 |
| F | 宣言 | `DeclaredAggregate` | 集計の関数、引数（設定値）、仕様 S、集計の方法（Lean の式）と、丸めの差として許す幅、本番の run の数、artifact の出力の名前、実験の出力のファイルと、それに書いてよい関数 |
| G | 出力 | `List ObservedValue` | 集計の関数が返した値 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの集計（関数の名前、引数（設定値）、渡された値、返した値、読み書きした関数、読み書きしたファイル）の値は、OS レベルで観測される | 公理 | A1 | `Aggregates.observed` |
| 〃 | 実験のプロセスの集計（関数の名前、引数（設定値）、渡された値、返した値、読み書きした関数、読み書きしたファイル）の値は、artifact に記録される | 公理 | A2 | `Aggregates.recorded` |
| 〃 | artifact の宣言した出力の名前の値は、集計の関数が返した値 G₁, …, Gₙ の並びと一致する | GitHub | A4 | `Aggregates.valueOutput` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `Aggregates.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `Aggregates.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）のどれも、Lean に渡された引数（設定値）のどれかと一致する | Lean | A4 | `Aggregates.functionMatches` |
| 〃 | どの i でも、Lean に渡された入力の値 Vᵢ と集計の出力の値 Gᵢ が数かどうかは、どちらも true と一致する | Lean | A4 | `Aggregates.valuesAreNumbers` |
| 〃 | どの i でも、Lean に渡された集計の出力の値 Gᵢ と、入力の値 Vᵢ から宣言した方法で計算した値との差は、宣言した幅以下である | Lean | A4 | `Aggregates.computedAsDeclared` |
| 入力と出力の条件 | どの i でも、集計値 Gᵢ は、値の集まり Vᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `Aggregates.callMaps` |
| チェリーピックの条件 | Lean に渡された、評価指標の値がそのまま集計に渡された本番の run の数は、失敗したものも含めて、Lean に渡された本番の run の数と一致する | GitHub、Agentのログを検証する | A4 | `Aggregates.runValuesPassed` |
| 〃 | Lean に渡された本番の run の数は、失敗した run も含めて、宣言した数と一致する | Lean | A4 | `Aggregates.runCountMatches` |
| artifact への記録条件 | Lean に渡された実験の出力の書き込みの関数は、宣言した関数と一致する | Lean | A4 | `Aggregates.outputWritersMatch` |

### 統計的評価

**定義**: 評価指標の値の集まり V を、関数 F で統計的に評価し、結果 B を得る（Lean: `EvaluatesStatistically record V F B`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| V | 入力 | `List (List ObservedValue)` | 評価指標の値 |
| F | 宣言 | `DeclaredStatisticalEvaluation` | 統計的評価の関数（検定、信頼区間）、引数（設定値: 有意水準など）、仕様 S、検定の前に選んだ候補の数（選んでいなければ none） |
| B | 出力 | `List ObservedValue` | 統計的評価の関数が返した結果 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 実験のプロセスの統計的評価（関数の名前、引数（設定値）、渡された値、返した値）の値は、OS レベルで観測される | 公理 | A1 | `EvaluatesStatistically.observed` |
| 〃 | 実験のプロセスの統計的評価（関数の名前、引数（設定値）、渡された値、返した値）の値は、artifact に記録される | 公理 | A2 | `EvaluatesStatistically.recorded` |
| 〃 | 関数 F のどの呼び出しでも、Lean に渡された、引数が読めたかどうかは、true と一致する | Lean | A4 | `ArgumentsRead` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `EvaluatesStatistically.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `EvaluatesStatistically.passedToLean` |
| コードの条件 | Lean に渡された、この工程の仕様 S の検査の結果（ビルドの成否、ライブラリの外で定義した宣言の集まり、ライブラリに無い名前の集まり）は、構成、インターフェース、振る舞いをすべて定義している場合の値（成功、空、空）と一致する | Lean | A4 | `Specification.complete` |
| 〃 | Lean に渡された、形式化の忠実性検証の「仕様 S の振る舞いで指定した場所（ファイル、関数）に、この工程の実験コードがある」の判定は、true と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.codeAtLocation` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の型注釈は、型の対応表で、仕様 S の型と対応する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.typesCorrespond` |
| 〃 | Lean に渡された、形式化の忠実性検証の「この工程の実験コードの入力と出力の値の範囲は、仕様 S の範囲と一致する」の判定は、pass と一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.rangesMatch` |
| 〃 | Lean に渡された、仕様 S の構成で指定したもの（ライブラリ、部品、層の並び、設定値）のうち、この工程の実験コードに無いものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.configurationInCode` |
| 〃 | Lean に渡された、この工程の実験コードが呼ぶものと読む環境変数のうち、仕様 S の構成に無いものの集まりは、空の集まりと一致する（値を変えない組み込みの関数など、共通の一覧にあるものを除く） | 形式化の忠実性検証（機械的検証） | A4 | `Specification.callsInConfiguration` |
| 〃 | Lean に渡された、この工程の実験コードの失敗のうち、例外として投げず、例外の値（種類とメッセージ）を出力に入れて返してもいないものの集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.failuresReported` |
| 〃 | Lean に渡された、この工程の実験コードの副作用のうち、宣言した経路に無いもの（グローバル変数と環境変数の書き換えを含む）の集まりは、空の集まりと一致する | 形式化の忠実性検証（機械的検証） | A4 | `Specification.sideEffectsDeclared` |
| 〃 | Lean に渡された、LLM as a judge の「この工程の実験コードのうち、機械検証（型、値の範囲、構成、振る舞い）が見ていない部分に、仕様 S に書かれていないデータ固有の分岐、データリーク、評価結果による選択は無く、ほかにも仕様 S に反する所は無い」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `Specification.judgedPass` |
| 〃 | 関数 F のどの呼び出しでも、宣言した引数（設定値）のどれも、Lean に渡された引数（設定値）のどれかと一致する | Lean | A4 | `EvaluatesStatistically.functionMatches` |
| 入力と出力の条件 | どの i でも、結果 Bᵢ は、値の集まり Vᵢ を受け取った関数 F の呼び出しの戻り値のどれかと一致する | Lean | A4 | `EvaluatesStatistically.callMaps` |
| チェリーピックの条件 | Lean に渡された、評価指標の値がそのまま統計的評価に渡された本番の run の数は、失敗したものも含めて、Lean に渡された本番の run の数と一致する | GitHub、Agentのログを検証する | A4 | `EvaluatesStatistically.runValuesPassed` |
| 〃 | （複数の候補から選んだ後に検定する場合）Lean に渡された、selective inference 検証器の「選択を条件付けて補正している」の判定は、true と一致する | selective inference 検証器 | A4 | `EvaluatesStatistically.selectionCorrected` |

## 文献

### 文献の取得

**定義**: AIRAS の検索の MCP ツールから、文献 L を取得する（Lean: `RetrievesLiterature record L`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| L | 宣言 | `DeclaredLiterature` | 使う文献の識別子と版、チェックサム、利用者が渡した文献か |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | 検索の MCP ツールが受けた値と返した値（MCP ツールの名前、検索の語、返した文献）は、agent の実行環境の hook で観測される | 公理 | A1 | `RetrievesLiterature.searchObserved` |
| 〃 | 検索の MCP ツールが受けた値と返した値（MCP ツールの名前、検索の語、返した文献）は、GitHub の agent のログに記録される | 公理 | A2 | `RetrievesLiterature.searchRecorded` |
| 〃 | 実験の前に取得した文献のファイル（識別子と版、ファイルのチェックサム）の値は、プロセスの外で観測される | 公理 | A1 | `RetrievesLiterature.observed` |
| 〃 | 実験の前に取得した文献のファイル（識別子と版、ファイルのチェックサム）の値は、artifact に記録される | 公理 | A2 | `RetrievesLiterature.recorded` |
| artifact からの読み取り条件 | 取得した artifact の digest は、GitHub が記録した digest と一致する | GitHub | A4 | `DigestMatches` |
| 〃 | 記録された値は、AIRAS のパーサーで観測される | 公理 | A1 | `RetrievesLiterature.readByParser` |
| 〃 | 記録された値は、機械的に Lean に渡される | 公理 | A3 | `RetrievesLiterature.passedToLean` |
| 宣言一致の条件 | 宣言した識別子と版は、Lean に渡された識別子と版のどれかと一致する | Lean | A4 | `RetrievesLiterature.sourceMatches` |
| 〃 | 宣言した文献のどのダウンロードでも、Lean に渡された文献のファイルのチェックサムは、宣言したチェックサムと一致する | Lean | A4 | `RetrievesLiterature.checksumMatches` |
| チェリーピックの条件 | Lean に渡された、ログの改変の検知の数は、どれも 0 と一致する | Agentのログを検証する（ログの改変の検知） | A4 | `RetrievesLiterature.logIntact` |
| 〃 | （利用者が文献を渡していない場合）宣言した、使う文献は、Lean に渡された、agent のログにある検索の MCP ツールの結果のどれかと一致する | Agentのログを検証する（検索の結果との照合） | A4 | `RetrievesLiterature.inSearchResults` |
| 〃 | Lean に渡された、agent が検索の MCP ツールを通さずに文献を取得した回数は、0 と一致する | Agentのログを検証する（ブラックリストとの照合、ログの改変の検知） | A4 | `RetrievesLiterature.noRetrievalOutsideSearch` |
| 〃 | （利用者が文献を渡した場合）宣言した、使う文献（識別子と版）は、Lean に渡された、agent のログにある利用者の発言の URL のどれかと一致する | Agentのログを検証する（利用者の発言との照合） | A4 | `RetrievesLiterature.userGiven` |

### 文献の参照

**定義**: 文献 L の記載 Q を参照する（Lean: `RefersToEntry record L Q`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| L | 入力 | `DeclaredLiterature` | 文献 |
| Q | 宣言 | `DeclaredEntry` | 場所（表の行と列、本文の文、数式、図）、記載の種類、記載（値、引用する文、定義）、記載の意味（対象、指標、条件。表なら、行と列の見出し） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| 文献の条件 | 宣言した場所について Lean に渡された記載は、宣言した記載と一致する（表の欄、引用した文） | Lean | A4 | `RefersToEntry.contentMatches` |
| 〃 | （表の場合）Lean に渡された表の行と列の見出しは、宣言した意味（対象、指標、条件）と一致する | Lean | A4 | `RefersToEntry.headersMatch` |
| 〃 | （本文の文の場合）Lean に渡された、LLM as a judge の「引用した文は、宣言した意味を支えている」の判定は、pass と一致する | LLM as a judge | A4 | `RefersToEntry.sentenceSupportsMeaning` |
| 〃 | （図の場合）図から読んだ値は、宣言した記載と一致する | なし（公理に置く） | — | `RefersToEntry.figureRead` |

### 文献の利用

**定義**: 参照した記載 Q を、用途 U に使う（Lean: `UsesEntry record Q U`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| Q | 入力 | `DeclaredEntry` | 参照した記載 |
| U | 宣言 | `DeclaredUse` | 用途（比べる数、指標や手法の定義、データセットやコードの出典、設定値の出典、主張の根拠、引用する研究との違い）、設定値の出典のときの設定値、引用する研究との違いを言うときの違いの項目 |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| 文献の条件 | （比べる数の場合）Lean に渡された、この研究のデータ、評価器、指標のうち、文献がその数を出したときのものと違う項目の集まりは、空の集まりと一致する | Lean | A4 | `UsesEntry.comparisonBasisMatches` |
| 〃 | （データセット、コードの出典の場合）Lean に渡された、取得元とチェックサム（commit）のうち、文献が示すものと違う項目の集まりは、空の集まりと一致する | Lean | A4 | `UsesEntry.sourceMatches` |
| 〃 | （設定値の出典の場合）宣言した設定値は、文献が示す値と一致する | Lean | A4 | `UsesEntry.settingMatches` |
| 〃 | （指標や手法の定義の場合）Lean に渡された、LLM as a judge の「実験コードは、文献が示す定義のとおりに書かれている」の判定は、pass と一致する | 形式化の忠実性検証（LLM as a judge） | A4 | `UsesEntry.definitionFollowed` |
| 〃 | （主張の根拠の場合）Lean に渡された、LLM as a judge の「引用した文は、論文の主張を支えている」の判定は、pass と一致する | LLM as a judge | A4 | `UsesEntry.claimSupported` |
| 〃 | （引用する研究との違いを言う場合）Lean に渡された、宣言の比較があり、この研究の宣言と引用する研究の宣言で違う項目のどれも、宣言した違いの項目のどれかと一致する | Lean | A4 | `UsesEntry.declarationsDifferOnly` |
| 〃 | （引用する研究との違いを言う場合）Lean に渡された、実験コードの比較があり、この研究の実験コードと引用する研究の実験コードで違う項目のどれも、宣言した違いの項目のどれかと一致する | Lean | A4 | `UsesEntry.codeDiffersOnly` |

## 論文執筆

### 論文の作成

**定義**: 判定の結果 J（ターゲット主張の Lean の式、値、判定）から、論文 W を作る（Lean: `WritesPaper record J W`）

| 変数 | 役割 | Lean の型 | 中身 |
|---|---|---|---|
| J | 入力 | `JudgedTargetClaims` | 判定の結果を置いた commit |
| W | 宣言 | `DeclaredPaper` | 論文のファイル、メインの主張（ツリーの根の T） |

| 条件名 | 検証するもの | 検証器 | A・B | Lean |
|---|---|---|---|---|
| commit の条件 | commit の条件（CommitCondition）が成り立つ | （CommitCondition の各行） | — | `CommitCondition` |
| artifact への記録条件 | Lean に渡された、論文のソース、判定の結果を置いた commit、ソースがビルドした commit と同じかどうかは、それぞれ宣言した論文のソース、判定の結果の commit、true と一致する（論文の PDF は、判定の結果を置いた commit 以降で判定の結果を変えていない commit から workflow がビルドしたものである） | GitHub | A4 | `WritesPaper.builtFromJudgedCommit` |
| 工程間の一致の条件 | Lean に渡された論文の文の数は、1 以上である | Lean | A4 | `WritesPaper.hasSentences` |
| 〃 | Lean に渡された、ツリーの節（T か C）を指さない論文の文の集まりは、空の集まりと一致する | Lean | A4 | `WritesPaper.sentencesPointToNodes` |
| 〃 | Lean に渡された、論文に埋め込まれた値のチェックサムは、判定の値のファイルの値のチェックサムと一致する | Lean | A4 | `WritesPaper.embeddedValuesMatch` |
| 〃 | Lean に渡された、論文の宣言の値のうち、文が指す節の下の C が使う宣言のものでない値の集まりは、空の集まりと一致する | Lean | A4 | `WritesPaper.declaredValuesBound` |
| 〃 | Lean に渡された、本文に埋め込み以外で書かれた数の集まりは、空の集まりと一致する | Lean | A4 | `WritesPaper.noWrittenNumbers` |
| 〃 | 論文のどの文でも、Lean に渡された、LLM as a judge の「文が指す節の意味のとおりに書かれている」の判定は、pass と一致する | LLM as a judge | A4 | `WritesPaper.judgedPass` |
| チェリーピックの条件 | 宣言したメインの主張は、Lean に渡された、論文の文が指す節のどれかと一致する | Lean | A4 | `WritesPaper.mainClaimStated` |
| 〃 | 偽の節を指すどの文も、Lean に渡された、否定の形で書かれた文のどれかと一致する | Lean | A4 | `WritesPaper.falseNodesNegated` |
| 〃 | Lean に渡された、main の書き換え（force push と削除）の回数は、0 と一致する | GitHub | A4 | `WritesPaper.mainNotRewritten` |
