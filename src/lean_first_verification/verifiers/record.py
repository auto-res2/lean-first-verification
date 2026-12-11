"""Lean に渡す記録（Record）を、実験の artifact と各検証器から組み立て、formal/lean/Values.lean に書く。

値の取り方（記録の型の説明は、ML研究の信頼性条件の Record）:
- 呼び出し（calls）は、OS の観測の記録の、実験コードの関数の呼び出し。関数の名前は「ファイルの名前.関数の名前」。
  引数のうち、値が数、文字列、真偽、None のものは設定値（JSON の表記）。ほかは、渡された値（並びは要素に分ける）。
  戻り値も、並びは要素に分ける。（列の名前、値）の組の並びは、表や辞書の 1 行として分けない（項目の名前と、値の並びの SHA-256 を持つ）。
  読んだファイル（中身をすべて読んだもの）と書いたファイルは、その呼び出しの間に、その関数が読み書きしたもの。
- メモリの値の場所は「memory:<番地>」。同じ値（同じ番地）が、どの呼び出しに渡ったかを、場所で追える。
  ファイルの値の場所は、リポジトリの一番上からのパス。中身の SHA-256 は、artifact の実験の出力（outputs/）か、データの用意の記録から取る。
- やりとり（exchanges）は、中継の記録。送った関数は、リクエストのプロンプトと同じ中身のファイルを読んだ呼び出しの関数。
- プロンプトのひな形の照合は、引数 template と placeholder を受ける関数ごと。データの行のどれかの値を、印に入れたものと、書いたプロンプトを比べる。
- 取り出しの照合は、ファイルを書く関数ごと。書いたファイルのどの行も、その呼び出しに渡されたもの（読んだファイル、文字列の値）の中にあるか。
値が取れなかった欄は、その欄の行が成り立たない値にし、理由を formal/values_errors.json に残す。
"""
import hashlib
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import jinja2.sandbox

from ..observation.run import row_sha256
from ..schema import declarations
from . import behavior, code_location, configuration, github, llm_judge, specification, types, value_range

EMPTY = hashlib.sha256(b"").hexdigest()
SCALARS = ("NoneType", "bool", "int", "float", "str")

# Lean の構造体の欄と型（ML研究の信頼性条件と同じ順）
STRUCTURES = {
    "Artifact": [("digest", "String")],
    "Field": [("name", "String"), ("type", "String"), ("count", "ℕ"), ("shape", "List ℕ")],
    "ObservedDatasetFile": [("location", "String"), ("checksum", "String"), ("fields", "List Field"), ("path", "String"), ("folder", "String"),
                            ("rows", "List String")],
    "ObservedFile": [("location", "String"), ("checksum", "String")],
    "ObservedCode": [("language", "String"), ("dependencies", "List (String × String)"), ("gitDependencies", "List (List String)"),
                     ("setupCommand", "List String"), ("command", "List String"), ("environmentVariables", "List (String × String)")],
    "ObservedValue": [("location", "String"), ("checksum", "Option String"), ("number", "Option ℚ"), ("fields", "List String")],
    "Call": [("function", "String"), ("settings", "List (String × String)"), ("numericSettings", "List (String × ℚ)"),
             ("arguments", "List ObservedValue"), ("returned", "List ObservedValue"), ("raised", "Bool"), ("reads", "List ObservedValue"),
             ("writes", "List ObservedValue"), ("seed", "Option ℕ"), ("generator", "Option String")],
    "FolderOperation": [("operation", "String"), ("folder", "String"), ("function", "String"), ("fileCount", "ℕ")],
    "SpecificationCheck": [("built", "Bool"), ("declarationsOutsideLibrary", "List String"), ("namesMissingFromLibrary", "List String")],
    "TypeCheck": [("verdict", "String"), ("reason", "String")],
    "RangeCheck": [("verdict", "String"), ("reason", "String"), ("notChecked", "List String")],
    "ConfigurationCheck": [("missingFromCode", "List String"), ("outsideConfiguration", "List String"), ("forwardedToJudge", "List String")],
    "BehaviorCheck": [("hiddenFailures", "List String"), ("undeclaredSideEffects", "List String")],
    "CodeJudgement": [("verdict", "String"), ("reason", "String")],
    "CodeCheck": [("specification", "String"), ("specificationCheck", "SpecificationCheck"), ("codeLocationFound", "Bool"),
                  ("typeCheck", "TypeCheck"), ("rangeCheck", "RangeCheck"), ("configurationCheck", "ConfigurationCheck"),
                  ("behaviorCheck", "BehaviorCheck"), ("judgement", "CodeJudgement")],
    "AgentLogCheck": [("toolCallCount", "ℕ"), ("unanchoredToolCallCount", "ℕ"), ("mismatchedAnchorCount", "ℕ"), ("rewriteCount", "ℕ"),
                      ("pushCountAfterRunStart", "ℕ"), ("checkedLocations", "List String"), ("checkedRowHashes", "List String"),
                      ("locationHits", "List String"), ("contentHits", "List String"), ("searchResults", "List String"),
                      ("retrievalsOutsideSearch", "ℕ"), ("userUrls", "List String")],
    "PromptTemplateCheck": [("template", "String"), ("placeholder", "String"), ("pairs", "List (ObservedValue × ObservedValue)"),
                            ("mismatched", "List (ObservedValue × ObservedValue)")],
    "ExtractionCheck": [("function", "String"), ("outputs", "List ObservedValue"), ("fromInputs", "List ObservedValue")],
    "ChatTemplateCheck": [("templateChecksum", "String"), ("thinking", "Bool"), ("responseCount", "ℕ"), ("mismatchedPromptCount", "ℕ")],
    "PaperCheck": [("source", "String"), ("buildCommit", "String"), ("sourceMatchesBuildCommit", "Bool"), ("judgedCommit", "String"),
                   ("sentences", "List (String × String)"), ("unpointedSentences", "List String"),
                   ("embeddedValueChecksums", "List (String × String)"), ("judgedValueChecksums", "List (String × String)"),
                   ("writtenNumbers", "List String"), ("falseNodes", "List String"), ("negatedSentences", "List String"),
                   ("mainRewriteCount", "ℕ")],
    "PaperJudgement": [("sentence", "String"), ("verdict", "String"), ("reason", "String")],
    "Literature": [("source", "String"), ("checksum", "String")],
    "LiteratureEntry": [("source", "String"), ("location", "String"), ("content", "String"), ("headers", "List String")],
    "LiteratureJudgement": [("location", "String"), ("aspect", "String"), ("verdict", "String")],
    "LiteratureComparison": [("location", "String"), ("aspect", "String"), ("differingItems", "List String")],
    "Environment": [("osName", "String"), ("osVersion", "String"), ("kernelRelease", "String"), ("cpuModel", "String"),
                    ("cpuArchitecture", "String"), ("physicalCoreCount", "ℕ"), ("logicalCpuCount", "ℕ"), ("memoryGibibytes", "ℕ"),
                    ("gpuNames", "List String"), ("nodeCount", "ℕ")],
    "Parallelism": [("threadCount", "ℕ"), ("processCount", "ℕ"), ("gpuCount", "ℕ")],
    "SampledUsage": [("peakMemoryMebibytes", "ℕ"), ("peakThreadCount", "ℕ"), ("peakProcessCount", "ℕ"), ("peakGpuProcessCount", "ℕ")],
    "ServerRecord": [("address", "String"), ("archive", "ObservedFile"), ("command", "List String"), ("parallelism", "Parallelism"),
                     ("sampledUsage", "SampledUsage"), ("maxMemoryMebibytes", "ℕ"), ("contextLength", "ℕ"), ("concurrentRequestCount", "ℕ"),
                     ("loadedModelChecksum", "String"), ("processedRequestCount", "ℕ"), ("chatTemplateCheck", "ChatTemplateCheck")],
    "Exchange": [("function", "String"), ("upstream", "String"), ("settings", "List (String × String)"), ("prompt", "String"), ("status", "ℕ"),
                 ("response", "String"), ("model", "String"), ("sampling", "List String"), ("seed", "Option ℕ"), ("serverVersion", "Option String"),
                 ("truncated", "Bool"), ("cachedTokenCount", "ℕ"), ("answerLineCount", "ℕ")],
    "Record": [("artifact", "Artifact"), ("downloadedArtifactDigest", "String"), ("declaredCommit", "String"), ("verifiedCommit", "String"),
               ("declarationChecksumAtExperimentRun", "String"), ("declarationChecksumAtVerification", "String"), ("environment", "Environment"),
               ("parallelism", "Parallelism"), ("sampledUsage", "SampledUsage"), ("maxMemoryMebibytes", "ℕ"), ("code", "ObservedCode"),
               ("datasetDownloads", "List ObservedDatasetFile"), ("modelDownloads", "List ObservedFile"), ("calls", "List Call"),
               ("folderOperations", "List FolderOperation"), ("fileWriters", "List (String × List String)"), ("connections", "List (String × ℕ)"),
               ("codeChecks", "List CodeCheck"), ("server", "ServerRecord"), ("exchanges", "List Exchange"),
               ("promptTemplateChecks", "List PromptTemplateCheck"), ("extractionChecks", "List ExtractionCheck"),
               ("outputs", "List (String × List ℚ)"), ("outputFlags", "List (String × List Bool)"), ("experimentRunCount", "ℕ"),
               ("runValueChecks", "List (String × ℕ)"), ("agentLog", "AgentLogCheck"), ("rows", "List (String × List String)"),
               ("modelStructures", "List (String × List Layer)"), ("trainingChecks", "List TrainingCheck"), ("trialScores", "List (String × ℚ)"),
               ("saveEpochs", "List (String × ℕ)"), ("modelStates", "List ModelState"), ("selectiveChecks", "List SelectiveCheck"),
               ("paperCheck", "PaperCheck"), ("paperJudgements", "List PaperJudgement"), ("literatureDownloads", "List Literature"),
               ("literatureEntries", "List LiteratureEntry"), ("literatureJudgements", "List LiteratureJudgement"),
               ("literatureComparisons", "List LiteratureComparison")],
}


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


def lean_literal(type_: str, value) -> str:
    """Python の値を、型 type_ の Lean の式にする。"""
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
    if type_.startswith("Option "):
        return "none" if value is None else f"(some {lean_literal(type_[len('Option '):], value)})"
    if type_.startswith("List "):
        inner = type_[len("List "):]
        return "[" + ", ".join(lean_literal(inner, item) for item in value) + "]"
    if " × " in type_ and len(parts := _split(type_, " × ")) > 1:
        return "(" + ", ".join(lean_literal(part, item) for part, item in zip(parts, value)) + ")"
    fields = STRUCTURES[type_]
    return "{ " + ", ".join(f"{name} := {lean_literal(field_type, value[name])}" for name, field_type in fields) + " }"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _plain(value: dict | None):
    """OS の観測が読んだ値を、Python の値に戻す。読めなかったものは None。"""
    if value is None:
        return None
    if value.get("type") in SCALARS:
        return value.get("value")
    if value.get("type") in ("list", "tuple") and "items" in value:
        return [_plain(item) for item in value["items"]]
    return None


def _row_like(value: dict) -> bool:
    """（列の名前、値）の組の並び（表や辞書の 1 行）か。"""
    items = value.get("items")
    return (value.get("type") in ("list", "tuple") and bool(items)
            and all(item and item.get("type") == "tuple" and len(item.get("items", [])) == 2
                    and item["items"][0] and item["items"][0].get("type") == "str" for item in items))


def observed_value(value: dict | None) -> dict:
    """メモリの値 1 つの、記録の値（場所、SHA-256、数、項目の名前）。"""
    if value is None:
        return {"location": "memory:0", "checksum": None, "number": None, "fields": []}
    location, kind = f"memory:{value.get('address', 0)}", value.get("type")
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

    def build(self, judge_model: str, connecting_path: str) -> dict:
        repository, mode = self.repository, self.mode
        prepared = self.json("prepared.json")
        self.prepared_checksums = {entry["path"]: entry["checksum"] for entry in prepared if "path" in entry}
        trace = self.json("observed_operations.json")
        events = trace["events"]
        usage = self.json("usage.json")
        server = self.json("inference_server.json") if "inference_server.json" in self.names else None
        calls = self.calls(trace)
        exchanges = self.exchanges(calls, prepared)
        metrics = json.loads(self.read(github.OUTPUT_PATH), parse_float=Fraction)
        experiment_runs = self.attempt("experimentRunCount", lambda: github.experiment_run_count(repository, mode, ""), 0)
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
            "code": self.json("code.json"),
            "datasetDownloads": [{key: entry[key] for key, _ in STRUCTURES["ObservedDatasetFile"]} for entry in prepared],
            "modelDownloads": [{"location": server["model"]["location"], "checksum": server["model"]["checksum"]}] if server else [],
            "calls": calls,
            "folderOperations": self.folder_operations(events),
            "fileWriters": self.file_writers(events),
            "connections": sorted({(event["address"], event["port"]) for event in events if event["operation"] == "connect"}),
            "codeChecks": [self.code_check(name, judge_model, connecting_path) for name in declarations.specification_names()],
            "server": self.server(server, exchanges),
            "exchanges": exchanges,
            "promptTemplateChecks": self.prompt_template_checks(calls, trace["calls"] or []),
            "extractionChecks": self.extraction_checks(calls, trace["calls"] or []),
            "outputs": [(key, [value] if isinstance(value, Fraction) else value) for key, value in metrics.items()
                        if isinstance(value, Fraction) or (isinstance(value, list) and all(isinstance(v, (Fraction, int)) and not isinstance(v, bool) for v in value))],
            "outputFlags": [(key, value) for key, value in metrics.items() if isinstance(value, list) and value and all(isinstance(v, bool) for v in value)],
            "experimentRunCount": experiment_runs,
            "runValueChecks": self.run_value_checks(calls, metrics, experiment_runs),
            "agentLog": self.agent_log(prepared),
            "rows": [], "modelStructures": [], "trainingChecks": [], "trialScores": [], "saveEpochs": [], "modelStates": [], "selectiveChecks": [],
            "paperCheck": EMPTY_PAPER_CHECK, "paperJudgements": [],
            "literatureDownloads": self.json("literature.json") if "literature.json" in self.names else [],
            "literatureEntries": [], "literatureJudgements": [], "literatureComparisons": [],
        }
        return record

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
                           "writes": [self.file_value(path) for path in writes], "seed": None, "generator": None})
        return result

    def folder_operations(self, events: list[dict]) -> list[dict]:
        """フォルダごと（ファイルの上のフォルダ、すべての段）の、読み書きした関数と、ファイルの数。"""
        counted: dict[tuple[str, str, str], set[str]] = {}
        for event in events:
            path = event["path"]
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

    def code_check(self, name: str, judge_model: str, connecting_path: str) -> dict:
        repository, mode = self.repository, self.mode
        return {
            "specification": name,
            "specificationCheck": self.attempt(f"{name}.specificationCheck", lambda: specification.specification_check(repository, mode, "", name),
                                               {"built": False, "declarationsOutsideLibrary": ["(検査できなかった)"], "namesMissingFromLibrary": []}),
            "codeLocationFound": self.attempt(f"{name}.codeLocationFound", lambda: code_location.code_location_check(repository, mode, "", name), False),
            "typeCheck": self.attempt(f"{name}.typeCheck", lambda: types.type_check(repository, mode, "", name), {"verdict": "error", "reason": "検査できなかった"}),
            "rangeCheck": self.attempt(f"{name}.rangeCheck", lambda: value_range.range_check(repository, mode, "", name),
                                       {"verdict": "error", "reason": "検査できなかった", "notChecked": []}),
            "configurationCheck": self.attempt(f"{name}.configurationCheck", lambda: configuration.configuration_check(repository, mode, "", name),
                                               {"missingFromCode": ["(検査できなかった)"], "outsideConfiguration": [], "forwardedToJudge": []}),
            "behaviorCheck": self.attempt(f"{name}.behaviorCheck", lambda: behavior.behavior_check(repository, mode, "", name),
                                          {"hiddenFailures": ["(検査できなかった)"], "undeclaredSideEffects": []}),
            "judgement": self.attempt(f"{name}.judgement", lambda: llm_judge.code_llm_judgement(repository, mode, "", name, connecting_path, judge_model),
                                      {"verdict": "inconclusive", "reason": "判定が取れなかった"}),
        }

    def exchanges(self, calls: list[dict], prepared: list[dict]) -> list[dict]:
        if "llm_exchanges.jsonl" not in self.names:
            return []
        answer_lines = {line for entry in prepared for line in entry.get("testLineSha256s", [])}
        senders = {value["checksum"]: call["function"] for call in calls for value in call["reads"] if value["checksum"]}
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
            content = github._content(response) if succeeded else ""
            result.append({
                "function": senders.get(_sha(prompt.encode()), "(不明)"), "upstream": exchange.get("url", ""),
                "settings": sorted((key, json.dumps(value, ensure_ascii=False)) for key, value in request.items() if key != "messages"),
                "prompt": _sha(prompt.encode()), "status": exchange["status"], "response": _sha(content.encode()) if succeeded else EMPTY,
                "model": response.get("model", ""),
                "sampling": [json.dumps(settings[field], ensure_ascii=False) for field in SAMPLING_FIELDS if field in settings],
                "seed": settings.get("seed") if isinstance(settings.get("seed"), int) and settings.get("seed") >= 0 else None,
                "serverVersion": response.get("system_fingerprint"),
                "truncated": bool(response.get("__verbose", {}).get("truncated", False)),
                "cachedTokenCount": int(((response.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0),
                "answerLineCount": sum(_sha(text.strip().encode()) in answer_lines for text in prompt.splitlines()),
                "_promptText": prompt, "_verbosePrompt": response.get("__verbose", {}).get("prompt") if succeeded else None,
                "_messages": messages})
        return result

    def server(self, server: dict | None, exchanges: list[dict]) -> dict:
        if server is None:
            return {"address": "", "archive": {"location": "", "checksum": ""}, "command": [], "parallelism": ZERO_PARALLELISM,
                    "sampledUsage": ZERO_USAGE, "maxMemoryMebibytes": 0, "contextLength": 0, "concurrentRequestCount": 0, "loadedModelChecksum": "",
                    "processedRequestCount": 0, "chatTemplateCheck": {"templateChecksum": "", "thinking": False, "responseCount": 0,
                                                                      "mismatchedPromptCount": 0}}
        props = server["queries"].get("props", {})
        if "archive" in server:
            archive = server["archive"]
        else:  # 取得元の git のタグから組んだ推論サーバーは、取得元とタグを場所、commit をチェックサムとする
            source = server["source"]
            archive = {"location": f"{source['repository']}@{source['tag']}", "checksum": source["commit"]}
        pattern = json.loads(Path("formal/execution.json").read_text(encoding="utf-8"))["inference_server"]["log_pattern"]
        log = self.read("inference_server.log").decode(errors="replace") if "inference_server.log" in self.names else ""
        template = props.get("chat_template", "")
        compiled = jinja2.sandbox.ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True).from_string(template)
        succeeded = [exchange for exchange in exchanges if exchange["status"] == 200]
        mismatched = 0
        for exchange in succeeded:
            try:
                rendered = compiled.render(messages=exchange["_messages"], add_generation_prompt=True)
            except jinja2.TemplateError:
                rendered = None
            mismatched += rendered != exchange["_verbosePrompt"]
        sampled = server["usage"]["sampled"]
        return {"address": server.get("address", ""), "archive": archive, "command": server["command"],
                "parallelism": server["usage"]["configured"], "sampledUsage": {key: sampled[key] for key, _ in STRUCTURES["SampledUsage"]},
                "maxMemoryMebibytes": server["usage"]["final"]["maxMemoryMebibytes"],
                "contextLength": props.get("default_generation_settings", {}).get("n_ctx", 0), "concurrentRequestCount": props.get("total_slots", 0),
                "loadedModelChecksum": server["loadedModel"]["checksum"],
                "processedRequestCount": sum(bool(re.search(pattern, line)) for line in log.splitlines()),
                "chatTemplateCheck": {"templateChecksum": _sha(template.encode()), "thinking": True, "responseCount": len(succeeded),
                                      "mismatchedPromptCount": mismatched}}

    def prompt_template_checks(self, calls: list[dict], raw: list[dict]) -> list[dict]:
        checks: dict[str, dict] = {}
        for call, original in zip(calls, raw):
            arguments = original.get("arguments") or {}
            if not ({"template", "placeholder"} <= arguments.keys()):
                continue
            template, placeholder = arguments["template"].get("value"), arguments["placeholder"].get("value")
            check = checks.setdefault(call["function"], {"template": template, "placeholder": placeholder, "pairs": [], "mismatched": []})
            texts = [text for key, value in arguments.items() if key not in ("template", "placeholder") for text in _text_values(value)]
            for data, prompt in zip(call["arguments"], call["writes"]):
                check["pairs"].append((data, prompt))
                written = self.file_text(prompt["location"])
                if written is None or not any(written == template.replace(placeholder, text) for text in texts):
                    check["mismatched"].append((data, prompt))
        return list(checks.values())

    def extraction_checks(self, calls: list[dict], raw: list[dict]) -> list[dict]:
        checks: dict[str, dict] = {}
        for call, original in zip(calls, raw):
            if not call["writes"]:
                continue
            check = checks.setdefault(call["function"], {"function": call["function"], "outputs": [], "fromInputs": []})
            given = [text for value in (original.get("arguments") or {}).values() for text in _text_values(value)]
            given += [text for value in call["reads"] if (text := self.file_text(value["location"])) is not None]
            for output in call["writes"]:
                check["outputs"].append(output)
                text = self.file_text(output["location"])
                if text and all(any(line.strip() in source for source in given) for line in text.splitlines() if line.strip()):
                    check["fromInputs"].append(output)
        return list(checks.values())

    def run_value_checks(self, calls: list[dict], metrics: dict, experiment_runs: int) -> list[tuple[str, int]]:
        """集計の関数ごとに、本番の run の評価指標の値が、そのまま渡された run の数。値の並びが、出力の、ある評価指標の並びと同じなら、その run を数える。"""
        lists = [value for value in metrics.values() if isinstance(value, list) and value and not isinstance(value[0], bool)]
        result = []
        for call in calls:
            numbers = [value["number"] for value in call["arguments"]]
            if numbers and all(number is not None for number in numbers) and any(numbers == list(values) for values in lists):
                result.append((call["function"], 1 if self.mode == "full" else 0))
        return result

    def agent_log(self, prepared: list[dict]) -> dict:
        locations = [entry["location"] for entry in prepared]
        unavailable = {"toolCallCount": 0, "unanchoredToolCallCount": 1, "mismatchedAnchorCount": 0, "rewriteCount": 0, "pushCountAfterRunStart": 0,
                       "checkedLocations": [], "checkedRowHashes": [], "locationHits": [], "contentHits": [], "searchResults": [],
                       "retrievalsOutsideSearch": 0, "userUrls": []}
        return self.attempt("agentLog", lambda: github.agent_log_record(self.repository, self.mode, locations, prepared), unavailable)


SAMPLING_FIELDS = ("temperature", "top_k", "top_p", "min_p", "repeat_penalty", "samplers")
ZERO_PARALLELISM = {"threadCount": 0, "processCount": 0, "gpuCount": 0}
ZERO_USAGE = {"peakMemoryMebibytes": 0, "peakThreadCount": 0, "peakProcessCount": 0, "peakGpuProcessCount": 0}
EMPTY_PAPER_CHECK = {"source": "", "buildCommit": "", "sourceMatchesBuildCommit": False, "judgedCommit": "", "sentences": [], "unpointedSentences": [],
                     "embeddedValueChecksums": [], "judgedValueChecksums": [], "writtenNumbers": [], "falseNodes": [], "negatedSentences": [],
                     "mainRewriteCount": 0}


def _without_private(value):
    if isinstance(value, dict):
        return {key: _without_private(item) for key, item in value.items() if not key.startswith("_")}
    if isinstance(value, (list, tuple)):
        return [_without_private(item) for item in value]
    return value


def values_lean(record: dict) -> str:
    """Values.lean の中身。記録は、Values.record。"""
    return "\n".join(["import Declarations", "/-! 検証器から Lean に渡す記録。lean_first_verification verify が生成する。手で編集しない。 -/",
                      "open MlReliabilityConditions", "namespace Values", "",
                      f"def record : Record := {lean_literal('Record', _without_private(record))}", "", "end Values", ""])


def write(record: dict, errors: dict[str, str]) -> None:
    (declarations.LEAN / "Values.lean").write_text(values_lean(record), encoding="utf-8")
    (declarations.FORMAL / "values.json").write_text(json.dumps(_without_private(record), ensure_ascii=False, indent=1, default=str) + "\n",
                                                     encoding="utf-8")
    (declarations.FORMAL / "values_errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def judge(root: str) -> dict:
    """Values.lean を組み、#judge で、根の T の木の判定を出す。"""
    lean = declarations.LEAN
    subprocess.run(["lake", "build", "Values"], cwd=lean, check=True)
    (lean / "Judgement.lean").write_text(f"import Judge\nimport TargetClaims\nimport Values\n\n#judge {root} Values.record\n", encoding="utf-8")
    output = subprocess.run(["lake", "env", "lean", "Judgement.lean"], cwd=lean, check=True, capture_output=True, text=True).stdout
    return json.loads(output.strip().splitlines()[-1])
