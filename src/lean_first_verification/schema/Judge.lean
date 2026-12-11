import Lean
import MlReliabilityConditions
/-! ターゲット主張の判定。`#judge T0 Values.record` は、T0 の木を、Lean の定義のとおりにたどり、節ごとの判定を JSON で出す。

- ターゲット主張のファイル（モジュール TargetClaims と、論文の主張の PaperClaims）の定義（T）と、ML研究の信頼性条件の定義（C。本体が L01 で始まる「かつ」）と、L01 は、展開して「かつ」の項に分ける。
- それ以外の項は、信頼性条件の行（R）。R は、決定手続き（Decidable）で真偽を計算する。中身の無い記号（公理の行）に行き着く R は、公理とする。
- 節の判定: 偽の子があれば偽。決まらない子があれば決まらない。ほかは真（公理の子があれば、公理に頼る真）。 -/

open Lean Meta Elab Command

namespace Judge

structure Node where
  name : String
  kind : String
  verdict : String
  reason : String
  children : Array Node

partial def Node.toJson (node : Node) : Json :=
  Json.mkObj [("name", node.name), ("kind", node.kind), ("verdict", node.verdict), ("reason", node.reason),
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
  | .ok result => return ⟨name, kind, if result then "true" else "false", "", #[]⟩
  | .error reason =>
    if ← vacuous e then return ⟨name, kind, "true", "その場合でない", #[]⟩
    if ← reachesOpaque e then return ⟨name, kind, "axiom", "", #[]⟩
    return ⟨name, kind, "undetermined", reason, #[]⟩

def combine (children : Array Node) : String :=
  if children.any (·.verdict == "false") then "false"
  else if children.any (·.verdict == "undetermined") then "undetermined"
  else "true"

/-- 展開して「かつ」の項に分ける節か。T（TargetClaims の定義）、C（本体が L01 で始まる）、L01。 -/
def nodeKind (name : Name) (body : Expr) : MetaM (Option String) := do
  let env ← getEnv
  if let some index := env.getModuleIdxFor? name then
    if env.header.moduleNames[index.toNat]! ∈ [`TargetClaims, `PaperClaims] then return some "T"
  if name == ``MlReliabilityConditions.L01 then return some "L01"
  match (conjuncts body).head?.bind (·.getAppFn.constName?) with
  | some first => return if first == ``MlReliabilityConditions.L01 then some "C" else none
  | none => return none

unsafe def judge (e : Expr) : MetaM Node := do
  let some head := e.getAppFn.constName? | judgeLeaf (toString (← ppExpr e)) "R" e
  let name := shortName head
  let some body ← unfold? e | judgeLeaf name "R" e
  match ← nodeKind head body with
  | some kind =>
    let parts := conjuncts body
    -- 「かつ」でない T（値の比較など）は、それ自体を計算する
    if parts.length == 1 && kind == "T" && (← nodeKind' parts.head!).isNone then
      return ← judgeLeaf name "T" body
    let children ← parts.toArray.mapM judge
    return ⟨name, kind, combine children, "", children⟩
  | none => judgeLeaf name "R" e
where
  nodeKind' (e : Expr) : MetaM (Option String) := do
    let some head := e.getAppFn.constName? | return none
    let some body ← unfold? e | return none
    nodeKind head body

elab "#judge " term:term : command => liftTermElabM do
  let e ← instantiateMVars (← Term.elabTerm term (some (mkSort .zero)))
  let node ← unsafe judge e
  IO.println (node.toJson.compress)

end Judge
