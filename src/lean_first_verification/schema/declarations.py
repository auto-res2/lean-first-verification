"""実験リポジトリの宣言（formal/lean/Declarations.lean）と主張（formal/lean/TargetClaims.lean）を読む。

仕様 S は、Declarations.lean の namespace Specifications の中に置く。宣言した実験コードの commit は、`def declaredCommit : String := "<commit>"`。
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

FORMAL = Path("formal")
LEAN = FORMAL / "lean"
DECLARATIONS = LEAN / "Declarations.lean"
TARGET_CLAIMS = LEAN / "TargetClaims.lean"
# 検証機構が持ち、実験リポジトリの formal/lean に写す Lean のファイル
MECHANISM_FILES = ("MlReliabilityConditions.lean", "SpecificationTemplate.lean", "Judge.lean")
SPECIFICATION = re.compile(r"^\s*(?:noncomputable\s+)?def\s+(\w+)\s*:\s*Specification\s*:=", re.M)


def write_mechanism_files() -> None:
    """辞書と仕様のテンプレートを、formal/lean に写す。宣言のファイルが import する。"""
    for name in MECHANISM_FILES:
        shutil.copyfile(Path(__file__).parent / name, LEAN / name)


def _text() -> str:
    return DECLARATIONS.read_text(encoding="utf-8")


def declared_commit() -> str:
    """宣言した、実験コードの commit。"""
    return re.search(r'def declaredCommit : String := "([0-9a-f]{40})"', _text()).group(1)


def library_names() -> list[str]:
    """仕様 S が、名前で指しているライブラリの部品（`axiom Library.<ライブラリでの名前>`）。"""
    return sorted(set(re.findall(r"^axiom Library\.([\w.]+)", _text(), re.M)))


def specification_names() -> list[str]:
    """仕様 S の名前（Specification の定義）。"""
    return SPECIFICATION.findall(_text())


def specification_text(name: str) -> str:
    """namespace Specifications の中身から、ほかの仕様の定義を除いたもの（ライブラリの部品、型、その仕様）。"""
    section = re.search(r"^namespace Specifications\n(.*?)^end Specifications", _text(), re.M | re.S).group(1)
    blocks = [block.strip() for block in section.split("\n\n") if block.strip()]
    return "\n\n".join(block for block in blocks if (found := SPECIFICATION.search(block)) is None or found.group(1) == name)


def declared_call(name: str) -> str:
    """その仕様を指す、宣言した関数（`specification := "<name>"`）を含む定義。"""
    found = [block.strip() for block in _text().split("\n\n") if f'specification := "{name}"' in block]
    if len(found) != 1:
        raise ValueError(f"仕様 {name} を指す、宣言した関数の定義が {len(found)} 個ある")
    return found[0]


def declared_values(type_name: str, fields: dict[str, str]) -> list[dict]:
    """型 type_name の宣言（`def <名前> : <型> :=`）ごとの、欄の値。Lean が JSON で出す。fields は、JSON の名前と、宣言の欄（`function.name` など）。"""
    names = re.findall(rf"^def (\w+) : {type_name} :=", _text(), re.M)
    if not names:
        return []
    path = LEAN / "DeclaredValues.lean"
    shown = ", ".join("Lean.Json.mkObj [" + ", ".join(f'("{key}", Lean.toJson {name}.{field})' for key, field in fields.items()) + "]"
                      for name in names)
    path.write_text(f"import Declarations\nopen MlReliabilityConditions\n\n#eval IO.println (Lean.Json.arr #[{shown}]).compress\n", encoding="utf-8")
    try:
        subprocess.run(["lake", "build", "Declarations"], cwd=LEAN, check=True)
        output = subprocess.run(["lake", "env", "lean", path.name], cwd=LEAN, check=True, capture_output=True, text=True).stdout
    finally:
        path.unlink()
    return json.loads(next(line for line in output.splitlines() if line.startswith("[")))
