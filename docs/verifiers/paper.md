# 論文の作成と照合

役目: 論文の原稿の文を、ターゲット主張の木の節に結び、埋め込みの定義と開発用の版を作る（`paper_build`）。
論文のビルドの run と判定の結果から、Lean の `PaperCheck` と文ごとの LLM の判定を作り、`PaperClaims.lean` の根の T を判定する（`paper_verify`）。

元のコード: `verifiers/paper.py`、`__main__.py` の `paper_build`、`paper_verify`。

## 原稿の書き方

| 書き方 | 中身 |
|---|---|
| `\target{<節>}{<文>}` | 文が指す節。節は、判定の木の根からの名前の並び（`T0/T3/C8`）。同じ名前の兄弟は、2 つ目から `[2]` を付ける |
| `\negtarget{<節>}{<文>}` | 偽の節を指す、否定の形の文 |
| `\val{<鍵>}` | 埋め込む記録の値。鍵は、`formal/values.json` の欄をたどる名前。（名前、値）の組の並びは名前で引く。整数でない数は小数点以下 4 桁 |
| `\decl{<鍵>}` | 埋め込む宣言の値。鍵は、`formal/declared.json`（verify が `Declarations.lean` から書く。[record.md](record.md) の「宣言の値」）の欄をたどる名前（`model.revision`、`settings.request.max_tokens` など）。引き方は `\val` と同じ |
| `\input{values}` | 前置きに置く。ビルドが `values.tex`（埋め込みの定義）を書く |

要旨と本文が照合の対象。題、見出し、参考文献の環境は、文に数えない。

何を使ったか（モデル、設定値、件数など）は、宣言の値で書く。C が真なら、記録は宣言と一致するので、そのまま書ける。C が偽なら、否定の形の文に宣言の値が残り、予定と違ったことが論文から分かる。
宣言の値は、その宣言を使う C（か、その C を下に持つ T）を指す文にだけ書ける（`WritesPaper.declaredValuesBound`）。
記録の値は、宣言に値の無いもの（評価指標の集計値など）に使う。

開発用の版（`review.pdf`）は、文の終わりに番号を付ける。指す節が決まらないときと、木に無いときだけ、文を赤にする（真と偽は黒）。

## 照合の値（PaperCheck）

| 欄 | 取り方 |
|---|---|
| `buildCommit` | 論文のビルド（`build_paper.yml`）の最新の成功した run の commit |
| `sourceMatchesBuildCommit` | run の artifact の原稿が、その commit の原稿と同じか |
| `judgedCommit` | その commit から見て、`formal/judgement.json` を最後に変えた commit |
| `sentences`、`negatedSentences` | 原稿の、節を指す文と、否定の形の文 |
| `unpointedSentences` | 本文のうち、節を指す文の外にある文字 |
| `embeddedValueChecksums`、`judgedValueChecksums` | ビルドが埋め込んだ値の SHA-256 と、判定の commit の `values.json` と `declared.json` から作った値の SHA-256。宣言の値の名前は `decl:<鍵>` |
| `unboundDeclaredValues` | 宣言の値の埋め込み（文、鍵）のうち、文が指す節と、その下の T と C の Lean の式（判定の commit の `TargetClaims.lean`）に、鍵の先頭の名前（宣言の名前）が出てこないもの |
| `writtenNumbers` | 本文の、埋め込みの外に書かれた数 |
| `falseNodes` | 判定の commit の、偽の節 |
| `mainRewriteCount` | main の force push と削除の数（GitHub の操作の記録） |

文ごとの LLM の判定（`paperJudgements`）は、ターゲット主張の Lean の式（`Declarations.lean` と `TargetClaims.lean` から、コメントを外したもの）と、C が引数を渡した定義の説明と、節ごとの判定と、文に埋め込んだ値（鍵と値。宣言の値には declared と添える）を見せて、文が節の言うことだけを言っているか（偽の節なら否定の形か）を聞く。

## 見つけられないもの

- 本文の文の区切りは、句点と改行で取る。節を指す文の中に、別の文が入っていても分からない。
- 宣言の値の縛りは、宣言の名前が C の式に出てくるかまでを見る。C が渡した定義が、その欄（`settings` の中の `seed` など）まで宣言と照らしているかは見ない。
