import Lean
import MlReliabilityConditions
/-! ターゲット主張の判定。`#judge T0 Values.record` は、T0 の木を、Lean の定義のとおりにたどり、節ごとの判定を JSON で出す。

- ターゲット主張のファイル（モジュール TargetClaims と、論文の主張の PaperClaims）の定義のうち、名前が C と数字のもの（C3 など）は C、ほかは T。
  C は、ML研究の信頼性条件の定義に、この研究の引数を渡した命題。定義を開いて、その「かつ」の項（R）を子にする。T は、展開して「かつ」の項に分ける。
- commit の条件（R0）も、展開して「かつ」の項に分ける。R0 は R で、子を持つ。
- それ以外の項は、信頼性条件の行（R）か、論理・数学の式（math。Lean の標準ライブラリの記号で始まる項。名前は式そのもの）。
  R と式は、決定手続き（Decidable）で真偽を計算する。中身の無い記号（公理の行）に行き着く R は、公理とする。
- 節の判定: 偽の子があれば偽。決まらない子があれば決まらない。ほかは真（公理の子があれば、公理に頼る真）。 -/

open Lean Meta Elab Command

namespace Judge

structure Node where
  name : String
  kind : String
  verdict : String
  reason : String
  children : Array Node
  -- C が引数を渡した、信頼性条件の定義の名前（C のほかは空）
  definition : String

partial def Node.toJson (node : Node) : Json :=
  Json.mkObj [("name", node.name), ("kind", node.kind), ("verdict", node.verdict), ("reason", node.reason), ("definition", node.definition),
              ("children", Json.arr (node.children.map Node.toJson))]

partial def conjuncts (e : Expr) : List Expr :=
  match e.getAppFnArgs with
  | (``And, #[a, b]) => conjuncts a ++ conjuncts b
  | _ => [e]

def shortName (name : Name) : String :=
  (name.replacePrefix `MlReliabilityConditions .anonymous).toString

/-- 定義を 1 段展開した本体。定義でなければ none。 -/
def unfold? (e : Expr) : MetaM (Option Expr) := do
  match ← unfoldDefinition? e with
  | some body => return some body.headBeta
  | none => return none

/-- 中身の無い記号（opaque、axiom）か。 -/
def isOpaqueConstant (name : Name) : MetaM Bool := do
  match (← getEnv).find? name with
  | some (.opaqueInfo _) | some (.axiomInfo _) => return true
  | _ => return false

/-- 展開しきった本体の先頭が、中身の無い記号か（公理の行）。含意なら、結論を見る。「かつ」なら、どの項も公理の行か。 -/
partial def reachesOpaque (e : Expr) : MetaM Bool := do
  let e ← whnfR e
  if e.isForall then
    return ← forallTelescope e fun _ body => reachesOpaque body
  if let (``And, #[a, b]) := e.getAppFnArgs then
    return (← reachesOpaque a) && (← reachesOpaque b)
  match e.getAppFn.constName? with
  | some name =>
    if ← isOpaqueConstant name then return true
    match ← unfold? e with
    | some body => reachesOpaque body
    | none => return false
  | none => return false

unsafe def decideProp (e : Expr) : MetaM (Except String Bool) := do
  let instance? ← try some <$> synthInstance (mkApp (mkConst ``Decidable) e) catch _ => pure none
  match instance? with
  | none => return .error "決定手続きが無い"
  | some inst =>
    try
      return .ok (← evalExpr Bool (mkConst ``Bool) (mkApp2 (mkConst ``Decidable.decide) e inst))
    catch error => return .error s!"計算できない: {← error.toMessageData.toString}"

/-- 含意 p → q で、p が偽なら、真（その場合でないとき）。 -/
unsafe def vacuous (e : Expr) : MetaM Bool := do
  let e ← whnfR e
  match e with
  | .forallE _ premise _ _ =>
    if e.isArrow then
      return (← decideProp premise) matches .ok false
    return false
  | _ => return false

unsafe def judgeLeaf (name : String) (kind : String) (e : Expr) : MetaM Node := do
  match ← decideProp e with
  | .ok result => return ⟨name, kind, if result then "true" else "false", "", #[], ""⟩
  | .error reason =>
    if ← vacuous e then return ⟨name, kind, "true", "その場合でない", #[], ""⟩
    if ← reachesOpaque e then return ⟨name, kind, "axiom", "", #[], ""⟩
    return ⟨name, kind, "undetermined", reason, #[], ""⟩

def combine (children : Array Node) : String :=
  if children.any (·.verdict == "false") then "false"
  else if children.any (·.verdict == "undetermined") then "undetermined"
  else "true"

/-- 名前が C と数字か（C3 など）。 -/
def isClaimName (name : Name) : Bool :=
  match name with
  | .str _ s => match s.toList with
    | 'C' :: digits => !digits.isEmpty && digits.all Char.isDigit
    | _ => false
  | _ => false

/-- Lean の標準ライブラリ（Init、Std、Lean、Mathlib）の記号か。 -/
def isLibraryConstant (name : Name) : MetaM Bool := do
  let env ← getEnv
  let some index := env.getModuleIdxFor? name | return false
  return [`Init, `Std, `Lean, `Mathlib].contains env.header.moduleNames[index.toNat]!.getRoot

/-- 展開して分ける節か。ターゲット主張のファイルの C と T、commit の条件（R0）。 -/
def nodeKind (name : Name) : MetaM (Option String) := do
  let env ← getEnv
  if let some index := env.getModuleIdxFor? name then
    if env.header.moduleNames[index.toNat]! ∈ [`TargetClaims, `PaperClaims] then
      return some (if isClaimName name then "C" else "T")
  return if name == ``MlReliabilityConditions.R0 then some "R" else none

unsafe def judge (e : Expr) : MetaM Node := do
  let some head := e.getAppFn.constName? | judgeLeaf (toString (← ppExpr e)) "math" e
  if ← isLibraryConstant head then
    return ← judgeLeaf (toString (← ppExpr e)) "math" e
  let name := shortName head
  let some body ← unfold? e | judgeLeaf name "R" e
  match ← nodeKind head with
  | some "C" =>
    -- C は、信頼性条件の定義に引数を渡したもの。定義を開いて、その項を子にする
    let definition := (body.getAppFn.constName?.map shortName).getD ""
    let some inner ← unfold? body | judgeLeaf name "C" e
    let children ← (conjuncts inner).toArray.mapM judge
    return { name, kind := "C", verdict := combine children, reason := "", children, definition }
  | some kind =>
    let parts := conjuncts body
    -- 「かつ」でない T（値の比較など）は、それ自体を計算する
    if parts.length == 1 && kind == "T" && (← nodeKind' parts.head!).isNone then
      return ← judgeLeaf name "T" body
    let children ← parts.toArray.mapM judge
    return ⟨name, kind, combine children, "", children, ""⟩
  | none => judgeLeaf name "R" e
where
  nodeKind' (e : Expr) : MetaM (Option String) := do
    let some head := e.getAppFn.constName? | return none
    nodeKind head

elab "#judge " term:term : command => liftTermElabM do
  let e ← instantiateMVars (← Term.elabTerm term (some (mkSort .zero)))
  let node ← unsafe judge e
  IO.println (node.toJson.compress)

end Judge
