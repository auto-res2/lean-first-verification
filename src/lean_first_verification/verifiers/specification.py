"""仕様 S の検査。対象 X の仕様 S が、テンプレートの欄を、すべて定義しているかを見る。

検査 1: 仕様が、テンプレートの型の定義として、Lean を通る（宣言のファイルがビルドできなければ、検査は止まる）
検査 2: 仕様が頼る、中身の無い宣言は、Library の下のものだけである
検査 3: Library の下の名前は、実験の環境の、宣言したライブラリにある（実験の実行のときに調べて、artifact に記録したものを読む）
"""
import functools
import json
import re
import secrets
import subprocess
import threading

from pathlib import Path

from ..schema import declarations
from ..schema.declarations import LEAN
from . import github

LIBRARY_NAMES_PATH = "library_names.json"
NAMESPACE = "Specifications."
LIBRARY_PREFIX = NAMESPACE + "Library."
CHECK_COMMANDS = Path(__file__).parents[1] / "schema" / "specification_check.lean"


_LEAN = threading.RLock()


def _lean_cache(function):
    """Lean に問い合わせた結果のキャッシュ。仕様の検査は同時に回すので、最初の 1 回だけ Lean を動かし、ほかはそれを待って使う
    （同じ検査のファイルを、いくつもの Lean で取り合わない）。"""
    cached = functools.cache(function)

    @functools.wraps(function)
    def locked():
        with _LEAN:
            return cached()
    return locked


def _lean_output(lines: list[str]) -> str:
    """宣言をビルドし、検査の命令と、その呼び出しを、Lean に通した出力。"""
    subprocess.run(["lake", "build", "Declarations"], cwd=LEAN, check=True)
    path = LEAN / "SpecificationChecks.lean"
    path.write_text("import Lean\nimport SpecificationTemplate\nimport Declarations\n\n" + CHECK_COMMANDS.read_text(encoding="utf-8").strip()
                    + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    output = subprocess.run(["lake", "env", "lean", path.name], cwd=LEAN, capture_output=True, text=True).stdout
    path.unlink()
    return output


def read_checks(lean_output: str, password: str) -> dict[str, dict]:
    """Lean の出力から、検査の行を読む。合言葉の付いた行だけを読む。"""
    checks = {}
    for name, built, rest in re.findall(rf"SPECIFICATION_CHECK {password} ([\w.]+) built=(true|false)(.*)", lean_output):
        lists = dict(re.findall(r"(outside|library)=\[([^\]]*)\]", rest))
        names = lambda key: [item for item in lists.get(key, "").split(",") if item]
        checks[name.removeprefix(NAMESPACE)] = {"built": built == "true", "outside": names("outside"),
                        "library": [item.removeprefix(LIBRARY_PREFIX) for item in names("library")]}
    return checks


@_lean_cache
def _checks() -> dict[str, dict]:
    """宣言の中の仕様 S を、Lean に通して、検査 1 と検査 2 の結果を取る。"""
    password = secrets.token_hex(16)
    names = declarations.specification_names()
    output = _lean_output([f'#check_specification "{password}" {NAMESPACE}{name}' for name in names])
    checks = read_checks(output, password)
    missing = [name for name in names if name not in checks]
    if missing:
        raise ValueError(f"検査の結果が出ていない仕様がある: {missing}\n{output[-2000:]}")
    return checks


def read_interfaces(lean_output: str, password: str) -> dict[str, dict]:
    """Lean の出力から、仕様ごとの入力と出力の型（JSON）を読む。合言葉の付いた行だけを読む。"""
    return {name.removeprefix(NAMESPACE): json.loads(value)
            for name, value in re.findall(rf"SPECIFICATION_INTERFACE {password} ([\w.]+) (\{{.*\}})$", lean_output, re.M)}


@_lean_cache
def interfaces() -> dict[str, dict]:
    """宣言の中の仕様 S の、入力と出力の型。Lean が、別名をほどいて出す。"""
    password = secrets.token_hex(16)
    names = declarations.specification_names()
    output = _lean_output([f'#print_interface "{password}" {NAMESPACE}{name}' for name in names])
    found = read_interfaces(output, password)
    missing = [name for name in names if name not in found]
    if missing:
        raise ValueError(f"入力と出力の型が出ていない仕様がある: {missing}\n{output[-2000:]}")
    return found


def read_ranges(lean_output: str, password: str) -> dict[str, dict]:
    """Lean の出力から、仕様ごとの範囲の条件（JSON）を読む。Lean が読めなかった仕様は、{"error": 理由}。合言葉の付いた行だけを読む。"""
    return {name.removeprefix(NAMESPACE): json.loads(rest) if rest.startswith("{") else {"error": rest.removeprefix("error").strip()}
            for name, rest in re.findall(rf"SPECIFICATION_RANGES {password} ([\w.]+) (.*)$", lean_output, re.M)}


@_lean_cache
def ranges() -> dict[str, dict]:
    """宣言の中の仕様 S の、入力と出力の範囲を、∧ で分けた条件。Lean が出す。

    入力の変数の名前は、振る舞いの inputs の名前にする。振る舞いを読めない仕様は、出さない。"""
    password = secrets.token_hex(16)
    inputs = {name: behavior["inputs"] for name, behavior in behaviors().items() if "error" not in behavior}
    lines = [f'#print_ranges "{password}" {NAMESPACE}{name} ' + " ".join(f"«{argument}»" for argument in arguments)
             for name, arguments in inputs.items()]
    output = _lean_output(lines)
    found = read_ranges(output, password)
    missing = [name for name in inputs if name not in found]
    if missing:
        raise ValueError(f"範囲が出ていない仕様がある: {missing}\n{output[-2000:]}")
    return found


def read_configurations(lean_output: str, password: str) -> dict[str, dict]:
    """Lean の出力から、仕様ごとの構成（JSON）を読む。Lean が読めなかった仕様は、{"error": 理由}。合言葉の付いた行だけを読む。"""
    return {name.removeprefix(NAMESPACE): json.loads(rest) if rest.startswith("{") else {"error": rest.removeprefix("error").strip()}
            for name, rest in re.findall(rf"SPECIFICATION_CONFIGURATION {password} ([\w.]+) (.*)$", lean_output, re.M)}


@_lean_cache
def configurations() -> dict[str, dict]:
    """宣言の中の仕様 S の、構成の値。ライブラリの部品、並び、構造体の欄、ほかの値（表示の文字）に分けて、Lean が出す。"""
    password = secrets.token_hex(16)
    names = declarations.specification_names()
    output = _lean_output([f'#print_configuration "{password}" {NAMESPACE}{name}' for name in names])
    found = read_configurations(output, password)
    missing = [name for name in names if name not in found]
    if missing:
        raise ValueError(f"構成が出ていない仕様がある: {missing}\n{output[-2000:]}")
    return found


def read_behaviors(lean_output: str, password: str) -> dict[str, dict]:
    """Lean の出力から、仕様ごとの振る舞い（実験コードの file と function）を読む。Lean が読めなかった仕様は、{"error": 理由}。合言葉の付いた行だけを読む。"""
    return {name.removeprefix(NAMESPACE): json.loads(rest) if rest.startswith("{") else {"error": rest.removeprefix("error").strip()}
            for name, rest in re.findall(rf"SPECIFICATION_BEHAVIOR {password} ([\w.]+) (.*)$", lean_output, re.M)}


@_lean_cache
def behaviors() -> dict[str, dict]:
    """宣言の中の仕様 S の、振る舞い（実験コードの場所）。Lean が出す。"""
    password = secrets.token_hex(16)
    names = declarations.specification_names()
    output = _lean_output([f'#print_behavior "{password}" {NAMESPACE}{name}' for name in names])
    found = read_behaviors(output, password)
    missing = [name for name in names if name not in found]
    if missing:
        raise ValueError(f"振る舞いが出ていない仕様がある: {missing}\n{output[-2000:]}")
    return found


def specification_check(repository: str, mode: str, variable: str, name: str) -> dict:
    """仕様 S の検査の結果。built = 検査 1、declarationsOutsideLibrary = 検査 2、namesMissingFromLibrary = 検査 3。"""
    check = _checks()[name]
    found = {entry["name"]: entry["found"] for entry in json.loads(github._read(repository, mode, LIBRARY_NAMES_PATH))}
    return {"built": check["built"], "declarationsOutsideLibrary": check["outside"],
            "namesMissingFromLibrary": sorted(part for part in check["library"] if not found.get(part, False))}


QUERIES = {"仕様 S の検査": {"specification_check": specification_check}}
