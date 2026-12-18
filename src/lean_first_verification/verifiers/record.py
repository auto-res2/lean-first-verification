"""Lean に渡す記録（Record）を作り、formal/lean に書く。
記録の組み立て（Builder.build）は、artifact と、artifact の外の事実（GitHub の記録、宣言の commit）を集めるだけで、Observations.lean に書く。
検証器の結果（CHECK_FIELDS）は、check が、Observations.lean のビルドと同時に作り、Checks.lean に書く。Values.lean は、2 つから Values.record を組むだけ。

値の取り方（記録の型の説明は、ML研究の信頼性条件の Record）:
- 呼び出し（calls）は、OS の観測の記録の、実験コードの関数の呼び出し。関数の名前は「ファイルの名前.関数の名前」。
  process は、呼び出しが起きたプロセス。order は、OS の観測の記録での、呼び出しの番号（始まった順）。argumentsRead は、OS の観測が引数を読めたか。
- プロセス（processes）は、OS の観測の記録の、実験のプロセスと子孫のプロセス（スレッドは入らない）。起動と終了の時点は、それまでに始まった呼び出しの数。
  引数のうち、値が数、文字列、真偽、None のものは設定値（JSON の表記）。ほかは、渡された値（並びは要素に分ける）。
  戻り値も、並びは要素に分ける。（列の名前、値）の組の並びは、表や辞書の 1 行として分けない（項目の名前と、値の並びの SHA-256 を持つ）。
  読んだファイル（中身をすべて読んだもの）と書いたファイルは、その呼び出しの間に、その関数が読み書きしたもの。
- メモリの値の場所は「memory」。中身（SHA-256、数、項目の名前）で追う。関数の入口の検査（pydantic など）で値が写し直されても、同じ値として追える。
  中身を読めない値（辞書やオブジェクト、それを含む並び）の場所は「memory@<アドレス>」。同じオブジェクトだけが同じ値になる。
- 行（rows）は、行ごとの SHA-256 を持つメモリの値（numpy の配列）の、中身の SHA-256 と、行の SHA-256。
- シードと乱数生成器（呼び出しの seed と generator）は、引数 seed を受けて乱数生成器を返した呼び出しから取り、その生成器（アドレス）を受け取った呼び出しに入れる。
- 相互作用の照合（interactionChecks）は、Declarations.lean の DeclaredInteraction の関数の呼び出しごと。環境は、environmentArgument の引数の値の SHA-256。
  入力は、inputsArgument の引数の値（行、または行の並び）の、（項目の名前、数）。
- 学習の照合（trainingChecks）は、Declarations.lean の DeclaredTraining の関数の呼び出しごと。データは、配列の引数の SHA-256。
  エポックごとの行は、その呼び出しの中の epochFunction の呼び出しごとの、配列の引数の行の SHA-256。
- モデルの構造（modelStructures）は、呼び出しの引数と戻り値の torch のモデルの、重みの SHA-256 ごとの層（型の名前と、整数の属性の値）。
- 推論の前後のモデル（modelStates）は、Declarations.lean の DeclaredInference の関数の呼び出しごとの、引数のモデルの、
  入口と戻る時点の重みの SHA-256 と、戻る時点のモード（train か eval。読めなければ空）。引数にモデルが無い呼び出しは、数えない。
  ファイルの値の場所は、リポジトリの一番上からのパス。中身の SHA-256 は、artifact の実験の出力（outputs/）か、データの用意の記録から取る。
- やりとり（exchanges）は、中継の記録。送った関数は、リクエストのプロンプトと同じ中身のファイルを読んだ呼び出しの関数。
  推論サーバーの kind が vllm なら、サンプリングの設定値、シード、テンプレートを当てた後のプロンプトは、サーバーのログの、応答と同じ id の行から取る。
  切り詰めは、プロンプトと出力のトークンの数の和が、コンテキスト長に達したか。
- 別の計算機での実行（remoteRun）は、runner が書いた remote_run.json。宣言した commit の中身（tree）は、ここで計算する。
- プロンプトのひな形の照合は、引数 template と placeholder を受ける関数ごと。データの行のどれかの値を、印に入れたものと、書いたプロンプトを比べる。
- 取り出しの照合は、ファイルを書く関数ごと。書いたファイルのどの行も、その呼び出しに渡されたもの（読んだファイル、文字列の値）の中にあるか。
値が取れなかった欄は、その欄の行が成り立たない値にし、理由を formal/values_errors.json に残す。
"""
import ast
import functools
import hashlib
import json
import os
import re
import resource
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

import jinja2.sandbox

from ..observation.run import literature_file_name, row_sha256
from ..schema import declarations
from . import behavior, code_location, configuration, github, literature, llm_judge, specification, types, value_range

EMPTY = hashlib.sha256(b"").hexdigest()
SCALARS = ("NoneType", "bool", "int", "float", "str")
# 乱数生成器の型の名前（OS の観測が読む型の名前）
GENERATORS = ("numpy.random._generator.Generator", "numpy.random.mtrand.RandomState", "torch._C.Generator")

def lean_structures() -> dict[str, list[tuple[str, str]]]:
    """ML研究の信頼性条件の、構造体の欄の名前と型（宣言の順）。"""
    structures, current = {}, None
    for line in (Path(__file__).parent.parent / "schema" / "MlReliabilityConditions.lean").read_text(encoding="utf-8").splitlines():
        if match := re.match(r"structure (\w+) where$", line):
            current = structures.setdefault(match.group(1), [])
        elif current is not None and (match := re.match(r"  (\w+) : (.+)$", line)):
            current.append((match.group(1), match.group(2).strip()))
        else:
            current = None
    return structures


STRUCTURES = lean_structures()


def _split(type_: str, separator: str) -> list[str]:
    """型の文字を、一番外の separator で分ける（括弧の中は分けない）。"""
    parts, depth, start, index = [], 0, 0, 0
    while index < len(type_):
        if type_[index] == "(":
            depth += 1
        elif type_[index] == ")":
            depth -= 1
        elif depth == 0 and type_.startswith(separator, index):
            parts.append(type_[start:index])
            index += len(separator)
            start = index
            continue
        index += 1
    return parts + [type_[start:]]


def _unwrap(type_: str) -> str:
    """型の文字の全体を囲む括弧を外す。"""
    while type_.startswith("(") and type_.endswith(")"):
        depth = 0
        for index, character in enumerate(type_):
            depth += (character == "(") - (character == ")")
            if depth == 0 and index < len(type_) - 1:
                return type_
        type_ = type_[1:-1].strip()
    return type_


def lean_string(text: str) -> str:
    escaped = []
    for character in text:
        if character in '\\"':
            escaped.append("\\" + character)
        elif character == "\n":
            escaped.append("\\n")
        elif character == "\t":
            escaped.append("\\t")
        elif character == "\r":
            escaped.append("\\r")
        elif ord(character) < 0x20 or ord(character) == 0x7f:
            escaped.append(f"\\x{ord(character):02x}")
        else:
            escaped.append(character)
    return '"' + "".join(escaped) + '"'


LIST_CHUNK = 64
# 同じ値が何度も出る型（呼び出しの引数と戻り値、書いたファイルなど）。Values.lean では種類ごとに 1 回だけ定義し、名前で参照する
SHARED_TYPES = {"ObservedValue"}
# 仕様の検査を同時に回す数。LLM の判定を同時に投げる数でもある
CODE_CHECK_WORKERS = 8


def report_time(name: str, started: float) -> None:
    """工程の秒数をログに出す（検証の時間の内訳を見るため）。"""
    print(f"時間 {name}: {time.monotonic() - started:.1f} s", flush=True)


def lean_literal(type_: str, value, parts: list[str] | None = None, shared: dict[str, str] | None = None) -> str:
    """Python の値を、型 type_ の Lean の式にする。

    parts を渡すと、長い並びの区切りを、それぞれ別の定義（def part<番号>）にして parts に足し、式はその名前をつなぐ。
    1 つの定義が大きいと、Lean のコンパイルが深く再帰して止まるので、記録の全体（Values.lean）はこの形で書く。
    shared も渡すと、SHARED_TYPES の型の値は、種類ごとに 1 回だけ別の定義（def observed<番号>）にして parts に足し、式はその名前にする。"""
    type_ = _unwrap(type_.strip())
    if type_ == "String":
        return lean_string(value)
    if type_ == "ℕ":
        return str(int(value))
    if type_ == "Bool":
        return "true" if value else "false"
    if type_ == "ℚ":
        fraction = Fraction(value)
        return f"({fraction.numerator} / {fraction.denominator} : ℚ)"
    # Lean の × は List や Option より弱く結びつく（List A × B は (List A) × B）ので、先に分ける
    if " × " in type_ and len(product := _split(type_, " × ")) > 1:
        return "(" + ", ".join(lean_literal(part_type, item, parts, shared) for part_type, item in zip(product, value)) + ")"
    if type_.startswith("Option "):
        return "none" if value is None else f"(some {lean_literal(type_[len('Option '):], value, parts, shared)})"
    if type_.startswith("List "):
        inner = type_[len("List "):]
        items = [lean_literal(inner, item, parts, shared) for item in value]
        # 長い並びの字面は、Lean の展開が深くなるので、短い並びをつなぐ。
        # ++ でつなぐと、左から写し直した途中の並びが評価の間残り、メモリが短い並びの数の 2 乗で増えるので、List.flatten でつなぐ
        chunks = ["[" + ", ".join(items[start:start + LIST_CHUNK]) + "]" for start in range(0, len(items), LIST_CHUNK)] or ["[]"]
        if len(chunks) == 1:
            return chunks[0]
        if parts is not None:
            names = []
            for chunk in chunks:
                names.append(f"part{len(parts)}")
                parts.append(f"def {names[-1]} : List ({inner}) := {chunk}")
            chunks = names
        return "List.flatten [" + ", ".join(chunks) + "]"
    fields = STRUCTURES[type_]
    literal = "{ " + ", ".join(f"{name} := {lean_literal(field_type, value[name], parts, shared)}" for name, field_type in fields) + " }"
    if parts is None or shared is None or type_ not in SHARED_TYPES:
        return literal
    if literal not in shared:
        shared[literal] = f"observed{len(shared)}"
        parts.append(f"def {shared[literal]} : {type_} := {literal}")
    return shared[literal]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _plain(value: dict | None):
    """OS の観測が読んだ値を、Python の値に戻す。バイト列と配列は、中身の SHA-256。読めなかったものは None。"""
    if value is None:
        return None
    if value.get("type") in SCALARS:
        return value.get("value")
    if value.get("type") in ("list", "tuple") and "items" in value:
        return [_plain(item) for item in value["items"]]
    if "sha256" in value:
        return {"sha256": value["sha256"]}
    return None


def _readable(value: dict | None) -> bool:
    """中身を読めた値か（並びは、どの要素も）。"""
    if value is None:
        return True
    if value.get("type") in SCALARS:
        return "value" in value
    if value.get("type") in ("list", "tuple"):
        return "items" in value and all(_readable(item) for item in value["items"])
    return "sha256" in value


def _row_like(value: dict) -> bool:
    """（列の名前、値）の組の並び（表や辞書の 1 行）か。"""
    items = value.get("items")
    return (value.get("type") in ("list", "tuple") and bool(items)
            and all(item and item.get("type") == "tuple" and len(item.get("items", [])) == 2
                    and item["items"][0] and item["items"][0].get("type") == "str" for item in items))


def observed_value(value: dict | None) -> dict:
    """メモリの値 1 つの、記録の値（場所、SHA-256、数、項目の名前）。"""
    location, kind = MEMORY, (value or {}).get("type")
    if value is None:
        return {"location": location, "checksum": None, "number": None, "fields": []}
    if not _readable(value):
        return {"location": f"{location}@{value.get('address')}", "checksum": None, "number": None, "fields": []}
    if kind in SCALARS and "value" in value:
        plain = value["value"]
        text = plain if kind == "str" else json.dumps(plain)
        number = Fraction(repr(plain)) if kind in ("int", "float") and plain == plain and abs(plain) != float("inf") else None
        return {"location": location, "checksum": _sha(text.encode()), "number": number, "fields": []}
    if kind == "bytes":
        return {"location": location, "checksum": value.get("sha256"), "number": None, "fields": []}
    if _row_like(value):
        pairs = [_plain(item) for item in value["items"]]
        return {"location": location, "checksum": row_sha256([pair[1] for pair in pairs]), "number": None, "fields": [pair[0] for pair in pairs]}
    plain = _plain(value)
    checksum = value.get("sha256") or (_sha(json.dumps(plain, ensure_ascii=False, separators=(",", ":")).encode()) if plain is not None else None)
    return {"location": location, "checksum": checksum, "number": None, "fields": []}


def _elements(value: dict | None) -> list[dict | None]:
    """値を、記録の値の並びにする。並び（表や辞書の 1 行でないもの）は、要素に分ける。"""
    if value is not None and value.get("type") in ("list", "tuple") and "items" in value and not _row_like(value):
        return value["items"]
    return [value]


def _numbers(value: dict | None) -> list[tuple[str, Fraction]]:
    """値（行、または行の並び）の中の、（項目の名前、数）。読めない値は、例外。"""
    if value is None or not _readable(value):
        raise ValueError(f"入力の値が読めない: {value}")
    if _row_like(value):
        pairs = [_plain(item) for item in value["items"]]
        return [(name, Fraction(repr(number))) for name, number in pairs if isinstance(number, (int, float)) and not isinstance(number, bool)]
    if value.get("type") in ("list", "tuple"):
        return [pair for item in value["items"] for pair in _numbers(item)]
    return []


def _arrays(arguments: dict) -> list[dict]:
    """引数（並びは要素に分ける）のうち、行ごとの SHA-256 を持つ値（配列）。"""
    return [item for value in arguments.values() for item in _elements(value) if item and "rows" in item]


def _text_values(value: dict | None) -> list[str]:
    """値の中の文字列（並びの中も）。取り出しの照合で、呼び出しに渡された文として使う。"""
    if value is None:
        return []
    if value.get("type") == "str" and "value" in value:
        return [value["value"]]
    return [text for item in value.get("items", []) for text in _text_values(item)]


class Builder:
    def __init__(self, repository: str, mode: str):
        self.repository, self.mode = repository, mode
        self.errors: dict[str, str] = {}
        self.archive = github._artifact(repository, github._evidence_run(repository, mode)["id"])
        self.names = set(self.archive.namelist())

    def read(self, path: str) -> bytes:
        return self.archive.read(path)

    def json(self, path: str):
        return json.loads(self.read(path))

    def attempt(self, name: str, compute, fallback):
        try:
            return compute()
        except Exception as error:  # 取れなかった欄は、その欄の行が成り立たない値にする
            self.errors[name] = f"{type(error).__name__}: {error}"
            return fallback

    def file_value(self, path: str) -> dict:
        """ファイルの記録の値。中身は、実験の出力か、データの用意の記録から取る。"""
        output = f"outputs/{path}"
        checksum = _sha(self.read(output)) if output in self.names else self.prepared_checksums.get(path)
        return {"location": path, "checksum": checksum, "number": None, "fields": []}

    def file_text(self, path: str) -> str | None:
        output = f"outputs/{path}"
        return self.read(output).decode(errors="replace") if output in self.names else None

    def build(self) -> dict:
        """記録の組み立て（verify の工程は、準備 → 記録の組み立て → Lean 以外の検証＋ビルド → Lean の検証 → アップロード）。
        Lean に渡す記録のうち、artifact と、artifact の外の事実（GitHub の記録、宣言の commit）を集めたもの。
        Lean 以外の検証器の結果（CHECK_FIELDS）は入れない（check が、この後に作る）。検証器が読む artifact の中身は、Builder に残す。"""
        repository, mode = self.repository, self.mode
        self.prepared = prepared = self.json("prepared.json")
        self.prepared_checksums = {entry["path"]: entry["checksum"] for entry in prepared if "path" in entry}
        trace = self.json("observed_operations.json")
        events = trace["events"]
        self.raw_calls = trace["calls"] or []
        usage = self.json("usage.json")
        self.inference_server = server = self.json("inference_server.json") if "inference_server.json" in self.names else None
        calls = self.calls(trace)
        exchanges = self.exchanges(calls, prepared, server)
        self.metrics = metrics = json.loads(self.read(github.OUTPUT_PATH), parse_float=Fraction)
        record = {
            "artifact": self.attempt("artifact", lambda: github.artifact_digest(repository, mode, ""), {"digest": ""}),
            "downloadedArtifactDigest": self.attempt("downloadedArtifactDigest", lambda: github.downloaded_artifact_digest(repository, mode, ""), "?"),
            "declaredCommit": declarations.declared_commit(),
            "verifiedCommit": self.json("repository_commit.json")["commit"],
            "declarationChecksumAtExperimentRun": self.attempt(
                "declarationChecksumAtExperimentRun", lambda: github.declaration_checksum(repository, mode, "", True), "?"),
            "declarationChecksumAtVerification": github.declaration_checksum(repository, mode, "", False),
            "environment": self.json("environment.json"),
            "parallelism": usage["configured"],
            "sampledUsage": usage["sampled"],
            "maxMemoryMebibytes": usage["final"]["maxMemoryMebibytes"],
            "remoteRun": self.remote_run(),
            "code": self.json("code.json"),
            "datasetDownloads": [{key: entry[key] for key, _ in STRUCTURES["ObservedDatasetFile"]} for entry in prepared],
            "modelDownloads": [{"location": server["model"]["location"], "checksum": server["model"]["checksum"]}] if server else [],
            "calls": calls,
            "processes": trace["processes"],
            "folderOperations": self.folder_operations(events),
            "fileWriters": self.file_writers(events),
            "connections": sorted({(event["address"], event["port"]) for event in events if event["operation"] == "connect"}),
            "server": self.server(server, exchanges),
            "exchanges": exchanges,
            "outputs": [(key, [value] if isinstance(value, Fraction) else value) for key, value in metrics.items()
                        if isinstance(value, Fraction) or (isinstance(value, list) and all(isinstance(v, (Fraction, int)) and not isinstance(v, bool) for v in value))],
            "outputFlags": [(key, value) for key, value in metrics.items() if isinstance(value, list) and value and all(isinstance(v, bool) for v in value)],
            "experimentRunCount": self.attempt("experimentRunCount", lambda: github.experiment_run_count(repository, mode, ""), 0),
            "rows": sorted({value["sha256"]: value["rows"] for original in trace["calls"] or []
                            for value in _arrays((original.get("arguments") or {}) | {"": original.get("returned")})}.items()),
            "modelStructures": model_structures(trace["calls"] or []), "trialScores": [], "saveEpochs": [],
            "literatureDownloads": [{"source": entry["source"], "checksum": entry["checksum"]} for entry in self.json("literature.json")]
            if "literature.json" in self.names else [],
            "literatureEntries": self.attempt("literatureEntries", self.literature_entries, []),
        }
        return record

    def literature_entries(self) -> list[dict]:
        """宣言した記載ごとの、宣言した場所の文（取得した文献から読む）。宣言した意味は、文献の判定（check）のために Builder に残す。"""
        entries, self.literature_meanings = [], []
        for entry in literature.declared_entries():
            source, path, first, last = literature.parse_location(entry["location"])
            data = self.read(f"literature/{literature_file_name(source)}")
            content = literature.entry_content(literature.archive_files(data), path, first, last)
            entries.append({"source": source, "location": entry["location"], "content": content, "headers": []})
            self.literature_meanings.append(entry["meaning"])
        return entries

    def calls(self, trace: dict) -> list[dict]:
        events = trace["events"]
        result = []
        for call in trace["calls"] or []:
            name = f"{Path(call['file']).stem}.{call['function'].split('.')[-1]}"
            arguments = call.get("arguments") or {}
            settings = [(key, json.dumps(value["value"], ensure_ascii=False)) for key, value in arguments.items()
                        if value and value.get("type") in SCALARS and "value" in value]
            numeric = [(key, Fraction(repr(value["value"]))) for key, value in arguments.items()
                       if value and value.get("type") in ("int", "float") and "value" in value]
            passed = [observed_value(item) for key, value in arguments.items()
                      if not (value and value.get("type") in SCALARS and "value" in value) for item in _elements(value)]
            inside = [event for event in events[call.get("eventsBefore", 0):call.get("eventsAfter", 0)]
                      if event["writer"] == name and event["thread"] == call["thread"]]
            reads = sorted({event["path"] for event in inside if event["operation"] == "read" and event["bytesRead"] >= event["size"]})
            writes = sorted({event["path"] for event in inside if event["operation"] in github.WRITE_OPERATIONS and event["path"]})
            returned = [] if call.get("raised") or "returned" not in call else [observed_value(item) for item in _elements(call["returned"])]
            result.append({"function": name, "settings": settings, "numericSettings": numeric, "arguments": passed, "returned": returned,
                           "raised": bool(call.get("raised")), "reads": [self.file_value(path) for path in reads],
                           "writes": [self.file_value(path) for path in writes], "seed": None, "generator": None,
                           "process": call["process"], "order": len(result), "argumentsRead": call.get("arguments") is not None})
        made: dict[int, tuple[int, str]] = {}  # 乱数生成器のアドレス → （作ったときのシード、型の名前）
        for call, original in zip(result, trace["calls"] or []):
            arguments = original.get("arguments") or {}
            given = [item for value in arguments.values() for item in _elements(value)
                     if item and item.get("type") in GENERATORS and item.get("address") in made]
            if given:
                call["seed"], call["generator"] = made[given[0]["address"]]
            returned, seed = original.get("returned"), arguments.get("seed")
            if (returned and returned.get("type") in GENERATORS and seed and seed.get("type") == "int"
                    and isinstance(seed.get("value"), int) and seed["value"] >= 0):
                made[returned["address"]] = (seed["value"], returned["type"])
        return result

    def folder_operations(self, events: list[dict]) -> list[dict]:
        """フォルダごと（ファイルの上のフォルダ、すべての段）の、読み書きした関数と、ファイルの数。"""
        counted: dict[tuple[str, str, str], set[str]] = {}
        for event in events:
            path = event.get("path")
            if not path:
                continue
            if event["operation"] in github.WRITE_OPERATIONS:
                operation = "write"
            elif event["operation"] == "read" and event["bytesRead"] >= event["size"]:
                operation = "read"
            else:
                continue
            parts = Path(path).parts
            for depth in range(1, len(parts)):
                counted.setdefault((operation, str(Path(*parts[:depth])), event["writer"] or "(不明)"), set()).add(path)
        return [{"operation": operation, "folder": folder, "function": function, "fileCount": len(paths)}
                for (operation, folder, function), paths in sorted(counted.items())]

    def file_writers(self, events: list[dict]) -> list[tuple[str, list[str]]]:
        writers: dict[str, set[str]] = {}
        for event in events:
            if event["operation"] in github.WRITE_OPERATIONS and event["path"]:
                writers.setdefault(event["path"], set()).add(event["writer"] or "(不明)")
        return [(path, sorted(functions)) for path, functions in sorted(writers.items())]

    def remote_run(self) -> dict | None:
        if "remote_run.json" not in self.names:
            return None
        remote = self.json("remote_run.json")
        tree = self.attempt("remoteRun.declaredCodeChecksum", lambda: subprocess.run(
            ["git", "rev-parse", f"{declarations.declared_commit()}^{{tree}}"], check=True, capture_output=True, text=True).stdout.strip(), "")
        return {key: tree if key == "declaredCodeChecksum" else remote[key] for key, _ in STRUCTURES["RemoteRun"]}

    def server_log(self) -> str:
        return self.read("inference_server.log").decode(errors="replace") if "inference_server.log" in self.names else ""

    def exchanges(self, calls: list[dict], prepared: list[dict], server: dict | None) -> list[dict]:
        if "llm_exchanges.jsonl" not in self.names:
            return []
        config = _server_config() if server else {}
        vllm = config.get("kind") == "vllm"
        served = _vllm_requests(self.server_log()) if vllm else {}
        context_length = _context_length(server, config) if vllm else 0
        answer_lines = {line for entry in prepared for line in entry.get("testLineSha256s", [])}
        # 送った関数は、そのプロンプトを読み、そのレスポンスを書いた呼び出しの関数。会話をつなぐ関数が、後で同じプロンプトを読むことや、
        # 別の関数が同じ中身のプロンプトを送ることがあるので、プロンプトだけでは決めない。同じ組（同じプロンプトに空のレスポンスなど）が
        # 何度もあれば、呼び出しの順に 1 つずつ割り当てる。合う呼び出しが無ければ、プロンプトを最初に読んだ呼び出しの関数
        senders: dict[tuple[str, str], list[str]] = {}
        for call in calls:
            for read in call["reads"]:
                for written in call["writes"]:
                    if read["checksum"] and written["checksum"]:
                        senders.setdefault((read["checksum"], written["checksum"]), []).append(call["function"])
        readers: dict[str, str] = {}
        for call in calls:
            for value in call["reads"]:
                if value["checksum"]:
                    readers.setdefault(value["checksum"], call["function"])
        result = []
        for line in self.read("llm_exchanges.jsonl").decode().splitlines():
            if not line:
                continue
            exchange = json.loads(line)
            request = exchange["request"] if isinstance(exchange["request"], dict) else {}
            messages = request.get("messages") or []
            prompt = messages[0].get("content", "") if len(messages) == 1 and isinstance(messages[0], dict) else json.dumps(messages)
            response = exchange["response"] if isinstance(exchange["response"], dict) else {}
            succeeded = exchange["status"] == 200
            settings = response.get("__verbose", {}).get("generation_settings", {}) if succeeded else {}
            sampling = [json.dumps(settings[field], ensure_ascii=False) for field in SAMPLING_FIELDS if field in settings]
            seed, verbose_prompt = settings.get("seed"), response.get("__verbose", {}).get("prompt") if succeeded else None
            truncated = bool(response.get("__verbose", {}).get("truncated", False))
            if vllm:
                request_log = served.get(response.get("id"), {}) if succeeded else {}
                sampling, seed, verbose_prompt = request_log.get("sampling", []), request_log.get("seed"), request_log.get("prompt")
                usage = response.get("usage") or {}
                truncated = (usage.get("prompt_tokens") or 0) + (usage.get("completion_tokens") or 0) >= context_length
            content = github._content(response) if succeeded else ""
            prompt_checksum, response_checksum = _sha(prompt.encode()), _sha(content.encode()) if succeeded else EMPTY
            result.append({
                "function": matching.pop(0) if (matching := senders.get((prompt_checksum, response_checksum))) else readers.get(prompt_checksum, "(不明)"),
                "upstream": exchange.get("url", ""),
                "settings": sorted((key, json.dumps(value, ensure_ascii=False)) for key, value in request.items() if key != "messages"),
                "prompt": prompt_checksum, "status": exchange["status"], "response": response_checksum,
                "model": response.get("model", ""),
                "sampling": sampling,
                "seed": seed if isinstance(seed, int) and not isinstance(seed, bool) and seed >= 0 else None,
                "serverVersion": response.get("system_fingerprint"),
                "truncated": truncated,
                "cachedTokenCount": int(((response.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0),
                "answerLineCount": sum(_sha(text.strip().encode()) in answer_lines for text in prompt.splitlines()),
                "_promptText": prompt, "_verbosePrompt": verbose_prompt,
                "_messages": messages})
        return result

    def server(self, server: dict | None, exchanges: list[dict]) -> dict:
        if server is None:
            return {"address": "", "archive": {"location": "", "checksum": ""}, "command": [], "parallelism": ZERO_PARALLELISM,
                    "sampledUsage": ZERO_USAGE, "maxMemoryMebibytes": 0, "contextLength": 0, "concurrentRequestCount": 0, "loadedModelChecksum": "",
                    "processedRequestCount": 0, "chatTemplateCheck": {"templateChecksum": "", "thinking": False, "responseCount": 0,
                                                                      "mismatchedPromptCount": 0}}
        config = _server_config()
        props = server["queries"].get("props", {})
        if "archive" in server:
            archive = server["archive"]
        else:  # 取得元の git のタグから組んだ推論サーバーは、取得元とタグを場所、commit をチェックサムとする
            source = server["source"]
            archive = {"location": f"{source['repository']}@{source['tag']}", "checksum": source["commit"]}
        # 処理したリクエストの数は、processed_pattern（無ければ log_pattern）に合う行の数
        pattern = config.get("processed_pattern", config["log_pattern"])
        log = self.server_log()
        template = server.get("chatTemplate", props.get("chat_template", ""))
        succeeded = [exchange for exchange in exchanges if exchange["status"] == 200]
        sampled = server["usage"]["sampled"]
        return {"address": server.get("address", ""), "archive": archive, "command": server["command"],
                "parallelism": server["usage"]["configured"], "sampledUsage": {key: sampled[key] for key, _ in STRUCTURES["SampledUsage"]},
                "maxMemoryMebibytes": server["usage"]["final"]["maxMemoryMebibytes"],
                "contextLength": _context_length(server, config), "concurrentRequestCount": _concurrency(server, config, log),
                "loadedModelChecksum": server["loadedModel"]["checksum"],
                "processedRequestCount": sum(bool(re.search(pattern, line)) for line in log.splitlines()),
                # 合わないプロンプトの数は検証（check の chat_template_mismatches）が数え、Values.lean で上書きする。上書きされなければ、すべて合わない
                "chatTemplateCheck": {"templateChecksum": _sha(template.encode()), "thinking": True, "responseCount": len(succeeded),
                                      "mismatchedPromptCount": len(succeeded)}}


# Lean 以外の検証器の結果の欄。記録の組み立て（Builder.build）には入れず、check が、その後に、ビルドと同時に作る
CHECK_FIELDS = ("codeChecks", "promptTemplateChecks", "extractionChecks", "runValueChecks", "agentLog", "trainingChecks", "interactionChecks",
                "modelStates", "selectiveChecks", "paperCheck", "paperJudgements", "literatureJudgements", "literatureComparisons")


def check(builder: Builder, record: dict, judge_model: str, connecting_path: str) -> dict:
    """Lean 以外の検証。検証器の結果（CHECK_FIELDS の欄と、chat template に合わないプロンプトの数 mismatchedPromptCount）。record は、記録の組み立ての結果。
    どの検証も、記録と artifact と宣言だけを読み、ほかの検証の結果を使わないので、CODE_CHECK_WORKERS 個ずつ同時に回す。秒数は、検証ごとにログに出す。"""
    started = time.monotonic()
    calls, raw = record["calls"], builder.raw_calls
    names = declarations.specification_names()
    tasks = {
        "mismatchedPromptCount": lambda: chat_template_mismatches(builder.inference_server, record["exchanges"]),
        "promptTemplateChecks": lambda: prompt_template_checks(builder, calls, raw),
        "extractionChecks": lambda: extraction_checks(builder, calls, raw),
        "runValueChecks": lambda: run_value_checks(calls, builder.metrics, builder.mode),
        # 学習とやり取りと推論は、どれも宣言を同じファイル（DeclaredValues.lean）で問い合わせるので、続けて回す
        "trainingAndInteractionChecks": lambda: (training_checks(calls, raw), interaction_checks(calls, raw), model_states(calls, raw)),
        "agentLog": lambda: agent_log(builder),
        "literatureJudgements": lambda: builder.attempt(
            "literatureJudgements", lambda: literature_judgements(record["literatureEntries"], builder.literature_meanings, judge_model), []),
        **{f"codeChecks.{name}": functools.partial(code_check, builder, name, judge_model, connecting_path) for name in names},
    }

    def run(name: str):
        task_started = time.monotonic()
        value = tasks[name]()
        report_time(f"Lean 以外の検証 {name}", task_started)
        return value

    with ThreadPoolExecutor(max_workers=CODE_CHECK_WORKERS) as pool:
        results = dict(zip(tasks, pool.map(run, tasks)))
    report_time("Lean 以外の検証", started)
    training, interaction, states = results.pop("trainingAndInteractionChecks")
    return {key: value for key, value in results.items() if not key.startswith("codeChecks.")} | {
        "codeChecks": [results[f"codeChecks.{name}"] for name in names], "trainingChecks": training, "interactionChecks": interaction, "modelStates": states,
        "selectiveChecks": [], "paperCheck": EMPTY_PAPER_CHECK, "paperJudgements": [], "literatureComparisons": []}


def merged(record: dict, checks: dict) -> dict:
    """記録の組み立ての結果に、検証器の結果をはめた、記録の全体（values.json の形）。"""
    server = record["server"]
    return record | {key: checks[key] for key in CHECK_FIELDS} | {
        "server": server | {"chatTemplateCheck": server["chatTemplateCheck"] | {"mismatchedPromptCount": checks["mismatchedPromptCount"]}}}


def literature_judgements(entries: list[dict], meanings: list[list[str]], judge_model: str) -> list[dict]:
    """宣言した記載ごとに、宣言した場所の文が、宣言した意味を支えるかを、LLM as a judge に判定させる。"""
    return [{"location": entry["location"], "aspect": "meaning", "verdict": literature.meaning_judgement(judge_model, entry["content"], meaning)["verdict"]}
            for entry, meaning in zip(entries, meanings)]


def chat_template_mismatches(server: dict | None, exchanges: list[dict]) -> int:
    """成功したやりとりのうち、chat template をメッセージに当てたものが、推論サーバーが受け取ったプロンプトと違うものの数。"""
    if server is None:
        return 0
    config = _server_config()
    template = server.get("chatTemplate", server["queries"].get("props", {}).get("chat_template", ""))
    compiled = _chat_template_environment().from_string(template)
    mismatched = 0
    for exchange in exchanges:
        if exchange["status"] != 200:
            continue
        try:
            rendered = compiled.render(messages=exchange["_messages"], add_generation_prompt=True, **config.get("template_variables", {}))
        except jinja2.TemplateError:
            rendered = None
        mismatched += rendered != exchange["_verbosePrompt"]
    return mismatched


def code_check(builder: Builder, name: str, judge_model: str, connecting_path: str) -> dict:
    """仕様 name の検査。検査ごとの秒数をログに出す。"""
    repository, mode = builder.repository, builder.mode

    def timed(key: str, compute, fallback):
        started = time.monotonic()
        value = builder.attempt(f"{name}.{key}", compute, fallback)
        report_time(f"Lean 以外の検証 {name}.{key}", started)
        return value

    return {
        "specification": name,
        "specificationCheck": timed("specificationCheck", lambda: specification.specification_check(repository, mode, "", name),
                                           {"built": False, "declarationsOutsideLibrary": ["(検査できなかった)"], "namesMissingFromLibrary": []}),
        "codeLocationFound": timed("codeLocationFound", lambda: code_location.code_location_check(repository, mode, "", name), False),
        "typeCheck": timed("typeCheck", lambda: types.type_check(repository, mode, "", name), {"verdict": "error", "reason": "検査できなかった"}),
        "rangeCheck": timed("rangeCheck", lambda: value_range.range_check(repository, mode, "", name),
                                   {"verdict": "error", "reason": "検査できなかった", "notChecked": []}),
        "configurationCheck": timed("configurationCheck", lambda: configuration_record(configuration.configuration_check(repository, mode, "", name)),
                                           {"missingFromCode": ["(検査できなかった)"], "outsideConfiguration": [], "forwardedToJudge": []}),
        "behaviorCheck": timed("behaviorCheck", lambda: behavior_record(behavior.behavior_check(repository, mode, "", name)),
                                      {"hiddenFailures": ["(検査できなかった)"], "undeclaredSideEffects": []}),
        "judgement": timed("judgement", lambda: llm_judge.code_llm_judgement(repository, mode, "", name, connecting_path, judge_model),
                                  {"verdict": "inconclusive", "reason": "判定が取れなかった"}),
    }


def interaction_checks(calls: list[dict], raw: list[dict]) -> list[dict]:
    checks = []
    for declared in declarations.declared_values("DeclaredInteraction",
                                                 {"function": "function.name", "environment": "environmentArgument", "inputs": "inputsArgument"}):
        for call, original in zip(calls, raw):
            if call["function"] != declared["function"]:
                continue
            arguments = original.get("arguments") or {}
            environment = arguments.get(declared["environment"])
            if environment is None or not _readable(environment):
                raise ValueError(f"{declared['function']} の環境の値（引数 {declared['environment']}）が読めない")
            checks.append({"function": declared["function"], "environment": observed_value(environment)["checksum"],
                           "inputs": _numbers(arguments.get(declared["inputs"]))})
    return checks


def model_structures(raw: list[dict]) -> list[tuple[str, list[dict]]]:
    """呼び出しの引数と戻り値（戻る時点の引数も）の torch のモデルの、重みの SHA-256 → 層。"""
    found = {item["sha256"]: [{"kind": layer["kind"], "size": layer["size"]} for layer in item["layers"]]
             for original in raw for group in (original.get("arguments") or {}, original.get("argumentsAfter") or {}, {"": original.get("returned")})
             for value in group.values() for item in _elements(value) if item and "layers" in item and "sha256" in item}
    return sorted(found.items())


def model_states(calls: list[dict], raw: list[dict]) -> list[dict]:
    states = []
    for declared in declarations.declared_values("DeclaredInference", {"function": "function.name"}):
        for call, original in zip(calls, raw):
            if call["function"] != declared["function"]:
                continue
            after = original.get("argumentsAfter") or {}
            states += [{"function": declared["function"], "before": value.get("sha256", ""), "after": after.get(name, {}).get("sha256", ""),
                        "mode": {True: "train", False: "eval"}.get(after.get(name, {}).get("training"), "")}
                       for name, value in (original.get("arguments") or {}).items() if value and "layers" in value]
    return states


def training_checks(calls: list[dict], raw: list[dict]) -> list[dict]:
    checks = []
    for declared in declarations.declared_values("DeclaredTraining", {"function": "function.name", "epoch": "epochFunction"}):
        epochs: dict[int, list[list[str]]] = {}
        for index, call in enumerate(calls):
            if call["function"] != declared["epoch"]:
                continue
            # 外側をたどり、いちばん近い学習の関数の呼び出しに付ける
            outer = raw[index].get("parent")
            while outer is not None and calls[outer]["function"] != declared["function"]:
                outer = raw[outer].get("parent")
            if outer is not None:
                epochs.setdefault(outer, []).append([row for value in _arrays(raw[index].get("arguments") or {}) for row in value["rows"]])
        checks += [{"function": declared["function"], "data": [value["sha256"] for value in _arrays(raw[index].get("arguments") or {})],
                    "epochRows": epochs.get(index, [])}
                   for index, call in enumerate(calls) if call["function"] == declared["function"]]
    return checks


def prompt_template_checks(builder: Builder, calls: list[dict], raw: list[dict]) -> list[dict]:
    checks: dict[str, dict] = {}
    for call, original in zip(calls, raw):
        arguments = original.get("arguments") or {}
        if not ({"template", "placeholder"} <= arguments.keys()):
            continue
        template, placeholder = arguments["template"].get("value"), arguments["placeholder"].get("value")
        check = checks.setdefault(call["function"], {"template": template, "placeholder": placeholder, "pairs": [], "mismatched": []})
        texts = [text for key, value in arguments.items() if key not in ("template", "placeholder") for text in _text_values(value)]
        for data, prompt in zip(call["arguments"], call["writes"]):
            check["pairs"].append(([data], prompt))
            written = builder.file_text(prompt["location"])
            if written is None or not any(written == template.replace(placeholder, text) for text in texts):
                check["mismatched"].append(([data], prompt))
    return list(checks.values())


def extraction_checks(builder: Builder, calls: list[dict], raw: list[dict]) -> list[dict]:
    checks: dict[str, dict] = {}
    for call, original in zip(calls, raw):
        if not call["writes"]:
            continue
        check = checks.setdefault(call["function"], {"function": call["function"], "outputs": [], "fromInputs": []})
        given = [text for value in (original.get("arguments") or {}).values() for text in _text_values(value)]
        given += [text for value in call["reads"] if (text := builder.file_text(value["location"])) is not None]
        for output in call["writes"]:
            check["outputs"].append(output)
            text = builder.file_text(output["location"])
            if text and all(any(line.strip() in source for source in given) for line in text.splitlines() if line.strip()):
                check["fromInputs"].append(output)
    return list(checks.values())


def run_value_checks(calls: list[dict], metrics: dict, mode: str) -> list[tuple[str, int]]:
    """集計の関数ごとに、本番の run の評価指標の値が、そのまま渡された run の数。値の並びが、出力の、ある評価指標の並びと同じなら、その run を数える。"""
    lists = [value for value in metrics.values() if isinstance(value, list) and value and not isinstance(value[0], bool)]
    result = []
    for call in calls:
        numbers = [value["number"] for value in call["arguments"]]
        if numbers and all(number is not None for number in numbers) and any(numbers == list(values) for values in lists):
            result.append((call["function"], 1 if mode == "full" else 0))
    return result


def agent_log(builder: Builder) -> dict:
    locations = [entry["location"] for entry in builder.prepared]
    unavailable = {"toolCallCount": 0, "unanchoredToolCallCount": 1, "mismatchedAnchorCount": 0, "rewriteCount": 0, "pushCountAfterRunStart": 0,
                   "checkedLocations": [], "checkedRowHashes": [], "locationHits": [], "contentHits": [], "searchResults": [],
                   "retrievalsOutsideSearch": 0, "userUrls": []}
    return builder.attempt("agentLog", lambda: github.agent_log_record(builder.repository, builder.mode, locations, builder.prepared), unavailable)


MEMORY = "memory"
SAMPLING_FIELDS = ("temperature", "top_k", "top_p", "min_p", "repeat_penalty", "samplers")
# vLLM がログの SamplingParams に書く、サンプリングの設定値（この順に並べる）
VLLM_SAMPLING_FIELDS = ("temperature", "top_k", "top_p", "min_p", "repetition_penalty", "presence_penalty", "frequency_penalty")


def _server_config() -> dict:
    return json.loads(Path("formal/execution.json").read_text(encoding="utf-8")).get("inference_server") or {}


def _context_length(server: dict, config: dict) -> int:
    """推論サーバーのコンテキスト長。llama.cpp は問い合わせ props の n_ctx、vLLM は問い合わせ models の max_model_len。"""
    if config.get("kind") == "vllm":
        return server["queries"]["models"]["data"][0]["max_model_len"]
    return server["queries"].get("props", {}).get("default_generation_settings", {}).get("n_ctx", 0)


def _concurrency(server: dict, config: dict, log: str) -> int:
    """リクエストの同時処理数。llama.cpp は問い合わせ props の total_slots。vLLM は問い合わせで答えないので、起動のログの max_num_seqs（既定のままなら 0）。"""
    if config.get("kind") == "vllm":
        match = re.search(r"non-default args: .*'max_num_seqs': (\d+)", log)
        return int(match.group(1)) if match else 0
    return server["queries"].get("props", {}).get("total_slots", 0)


def _vllm_requests(log: str) -> dict[str, dict]:
    """vLLM のログ（--enable-log-requests と --log-level DEBUG）の、リクエストの id ごとの、サンプリングの設定値、シード、テンプレートを当てた後のプロンプト。"""
    requests: dict[str, dict] = {}
    for line in log.splitlines():
        if match := re.search(r"Received request ([^\s:]+): params: SamplingParams\((.*)\), lora_request", line):
            values = {name: ast.literal_eval(value) for name, value in re.findall(r"(?<![\w.])(\w+)=([-+\w.]+)(?=, |$)", match.group(2))}
            requests.setdefault(match.group(1), {}).update(
                sampling=[json.dumps(values[field]) for field in VLLM_SAMPLING_FIELDS if field in values], seed=values.get("seed"))
        elif match := re.search(r"Request (\S+) details: prompt: (.*), prompt_token_ids: ", line):
            requests.setdefault(match.group(1), {})["prompt"] = ast.literal_eval(match.group(2))
    return requests


def _chat_template_environment() -> jinja2.sandbox.ImmutableSandboxedEnvironment:
    """chat template を当てる環境。transformers の apply_chat_template と同じ設定（tojson の引数、raise_exception、loopcontrols）。"""
    environment = jinja2.sandbox.ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, extensions=["jinja2.ext.loopcontrols"])
    environment.filters["tojson"] = lambda value, ensure_ascii=False, indent=None, separators=None, sort_keys=False: json.dumps(
        value, ensure_ascii=ensure_ascii, indent=indent, separators=separators, sort_keys=sort_keys)

    def raise_exception(message):
        raise jinja2.TemplateError(message)

    environment.globals["raise_exception"] = raise_exception
    return environment
ZERO_PARALLELISM = {"threadCount": 0, "processCount": 0, "gpuCount": 0}
ZERO_USAGE = {"peakMemoryMebibytes": 0, "peakThreadCount": 0, "peakProcessCount": 0, "peakGpuProcessCount": 0}
EMPTY_PAPER_CHECK = {"source": "", "buildCommit": "", "sourceMatchesBuildCommit": False, "judgedCommit": "", "sentences": [], "unpointedSentences": [],
                     "embeddedValueChecksums": [], "judgedValueChecksums": [], "unboundDeclaredValues": [], "writtenNumbers": [], "falseNodes": [], "negatedSentences": [],
                     "mainRewriteCount": 0}


# 構成の検証の違反の頭。逆向き（構成に無いものを使う）と、前提（動的な読み書き）は outsideConfiguration、ほかは missingFromCode
OUTSIDE_CONFIGURATION = ("逆向き", "ライブラリ", "前提")
# 振る舞いの検証の違反の頭。副作用は undeclaredSideEffects、ほかは hiddenFailures。前提（動的な読み書き）は、どちらにも入れる
SIDE_EFFECTS = ("グローバル変数", "環境変数")
PREMISE = "前提"


def configuration_record(check: dict) -> dict:
    """構成の検証の結果を、Lean の ConfigurationCheck の形にする。"""
    outside = [item for item in check["violations"] if item.startswith(OUTSIDE_CONFIGURATION)]
    return {"missingFromCode": [item for item in check["violations"] if item not in outside], "outsideConfiguration": outside,
            "forwardedToJudge": check["forwardedToJudge"]}


def behavior_record(check: dict) -> dict:
    """振る舞いの検証の結果を、Lean の BehaviorCheck の形にする。"""
    violations = check["violations"]
    return {"hiddenFailures": [item for item in violations if not item.startswith(SIDE_EFFECTS)],
            "undeclaredSideEffects": [item for item in violations if item.startswith(SIDE_EFFECTS + (PREMISE,))]}


def _without_private(value):
    if isinstance(value, dict):
        return {key: _without_private(item) for key, item in value.items() if not key.startswith("_")}
    if isinstance(value, (list, tuple)):
        return [_without_private(item) for item in value]
    return value


def _lean_module(name: str, imports: list[str], definitions: list[str]) -> str:
    return "\n".join([*(f"import {module}" for module in imports),
                      "/-! 検証器から Lean に渡す記録。lean_first_verification verify が生成する。手で編集しない。 -/",
                      "open MlReliabilityConditions", "set_option maxRecDepth 100000", "set_option maxHeartbeats 0", f"namespace {name}", "",
                      *definitions, "", f"end {name}", ""])


def _definitions(fields: list[tuple[str, str]], values: dict, shared: dict[str, str]) -> list[str]:
    """欄ごとの定義（def <欄> : <型> := ...）。長い並びの区切りと、観測した値は、その前に、別の定義として書く。"""
    parts: list[str] = []
    definitions = [f"def {name} : {type_} := {lean_literal(type_, values[name], parts, shared)}" for name, type_ in fields]
    return parts + definitions


def observations_lean(record: dict, shared: dict[str, str]) -> str:
    """Observations.lean の中身。記録の組み立ての欄（CHECK_FIELDS の外）を、欄ごとに Observations.<欄> の定義にする。shared に、定義した観測した値を足す。"""
    fields = [(name, type_) for name, type_ in STRUCTURES["Record"] if name not in CHECK_FIELDS]
    return _lean_module("Observations", ["MlReliabilityConditions"], _definitions(fields, _without_private(record), shared))


def checks_lean(record: dict, shared: dict[str, str]) -> str:
    """Checks.lean の中身。検証器の結果の欄（CHECK_FIELDS と mismatchedPromptCount）を、欄ごとに Checks.<欄> の定義にする。
    観測した値は、Observations.lean で定義したもの（shared）を、その名前で参照する。"""
    fields = [(name, type_) for name, type_ in STRUCTURES["Record"] if name in CHECK_FIELDS] + [("mismatchedPromptCount", "ℕ")]
    values = _without_private(record) | {"mismatchedPromptCount": record["server"]["chatTemplateCheck"]["mismatchedPromptCount"]}
    return _lean_module("Checks", ["Observations"], _definitions(fields, values, shared))


def values_lean() -> str:
    """Values.lean の中身。Observations と Checks の欄から、記録（Values.record）を組むだけ。"""
    fields = [f"{name} := {'Checks' if name in CHECK_FIELDS else 'Observations'}.{name}" for name, _ in STRUCTURES["Record"] if name != "server"]
    fields.append("server := { Observations.server with chatTemplateCheck := "
                  "{ Observations.server.chatTemplateCheck with mismatchedPromptCount := Checks.mismatchedPromptCount } }")
    return _lean_module("Values", ["Observations", "Checks"], ["def record : Record := {", "  " + ",\n  ".join(fields), "}"])


def write_observations(record: dict) -> dict[str, str]:
    """Observations.lean を書き、そこで定義した観測した値（字面 → 名前）を返す。Checks.lean は、同じ値を、その名前で参照する。"""
    shared: dict[str, str] = {}
    (declarations.LEAN / "Observations.lean").write_text(observations_lean(record, shared), encoding="utf-8")
    return {literal: f"Observations.{name}" for literal, name in shared.items()}


def write_lean(record: dict, shared: dict[str, str]) -> None:
    """Checks.lean と Values.lean を書く。record は記録の全体（merged の形）、shared は write_observations の返す値。"""
    (declarations.LEAN / "Checks.lean").write_text(checks_lean(record, dict(shared)), encoding="utf-8")
    (declarations.LEAN / "Values.lean").write_text(values_lean(), encoding="utf-8")


def write(record: dict, errors: dict[str, str], shared: dict[str, str]) -> None:
    write_lean(record, shared)
    (declarations.FORMAL / "values.json").write_text(json.dumps(_without_private(record), ensure_ascii=False, indent=1, default=str) + "\n",
                                                     encoding="utf-8")
    (declarations.FORMAL / "values_errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def lake_build(*modules: str) -> None:
    started = time.monotonic()
    subprocess.run(["lake", "build", *modules], cwd=declarations.LEAN, check=True)
    report_time(f"ビルド {' '.join(modules)}", started)


def _lean_judge(lean: Path, path: Path, command: str, module: str) -> dict:
    """判定のコマンドを path に書き、1 本の Lean で動かして、出力の最後の行（判定の木の JSON）を返す。"""
    # 判定も、Values.lean と同じく、再帰の深さと計算の量の上限を広げる
    path.write_text(f"import Judge\nimport {module}\nimport Values\n\nset_option maxRecDepth 100000\nset_option maxHeartbeats 0\n\n{command}\n",
                    encoding="utf-8")
    done = subprocess.run(["lake", "env", "lean", str(path)], cwd=lean, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"判定の Lean（{command}）が失敗した（終了コード {done.returncode}）:\n{(done.stdout + done.stderr)[-3000:]}")
    return json.loads(done.stdout.strip().splitlines()[-1])


def _nodes(node: dict):
    yield node
    for child in node["children"]:
        yield from _nodes(child)


def _filled(node: dict, claims: dict[str, dict]) -> dict:
    """木の形の pending の C に、C ごとの判定をはめる。C の外の子を持つ節は、子の判定でまとめ直す（Judge.lean の combine と同じ）。"""
    if node["verdict"] == "pending":
        return claims[node["name"]]
    if not node["children"]:
        return node
    children = [_filled(child, claims) for child in node["children"]]
    verdicts = {child["verdict"] for child in children}
    return node | {"verdict": "false" if "false" in verdicts else "undetermined" if "undetermined" in verdicts else "true", "children": children}


def declared() -> dict:
    """宣言（Declarations.lean）の、名前空間の外にある値の定義の、名前 → 値（論文の \\decl{鍵} が引く）。judge の後に呼ぶ（Values を build した後）。"""
    with tempfile.TemporaryDirectory() as folder:
        return _lean_judge(declarations.LEAN, Path(folder) / "Declared.lean", "#declared Declarations", "Declarations")


def judge_workers(peak: int, available: int, cpus: int) -> int:
    """同時に動かす判定の Lean の数。1 本の最大のメモリ peak で、使えるメモリ available の 8 割を割った数（1 以上、コアの数以下）。"""
    return max(1, min(cpus, int(available * 0.8) // max(peak, 1)))


def judge(root: str, module: str = "TargetClaims") -> dict:
    """Lean の検証。Values.lean をビルドし、根の T（モジュール module の定義）の木の判定を出す。
    #judgeTree で木の形を出し、C ごとに #judge を別の Lean で同時に動かして、木にはめる。C には、判定にかかった秒数（seconds）を付ける。"""
    lean = declarations.LEAN
    lake_build("Values", module, "Judge")
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        tree = _lean_judge(lean, Path(folder) / "Tree.lean", f"#judgeTree {root} Values.record", module)
        names = sorted({node["name"] for node in _nodes(tree) if node["verdict"] == "pending"})

        def claim(name: str) -> dict:
            started = time.monotonic()
            judged = _lean_judge(lean, Path(folder) / f"{name}.lean", f"#judge {name} Values.record", module)
            return judged | {"seconds": round(time.monotonic() - started, 1)}

        # C は記録だけを受け取り、ほかの C の判定を使わないので、同時に判定できる。木の 2 か所に出る C も、判定は 1 回。
        # 大きな記録では Lean 1 本のメモリが大きくなるので、同時に動かす数は、それまでの Lean（ビルドと木の形）の最大のメモリから決める
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * 1024
        available = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) * 1024
        workers = judge_workers(peak, available, os.cpu_count() or 1)
        print(f"判定の Lean: 1 本の最大のメモリ {peak >> 20} MiB、使えるメモリ {available >> 20} MiB、同時に {workers} 本", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            claims = dict(zip(names, pool.map(claim, names)))
    report_time("Lean の検証（R の計算と伝播）", started)
    return _filled(tree, claims)
