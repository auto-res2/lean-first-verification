import gzip
import io
import tarfile
from fractions import Fraction

import pytest

from lean_first_verification.verifiers import literature, record


def test_lean_literal_writes_nested_types():
    assert record.lean_literal("List (String × List String)", [("a", ["b"])]) == '[("a", ["b"])]'
    assert record.lean_literal("Option ℚ", Fraction(-3, 10)) == "(some (-3 / 10 : ℚ))"
    assert record.lean_literal("Option String", None) == "none"
    assert record.lean_literal("ObservedValue", {"location": "m", "checksum": "c", "number": None, "fields": []}) == \
        '{ location := "m", checksum := (some "c"), number := none, fields := [] }'


def test_lean_literal_splits_long_lists():
    written = record.lean_literal("List ℕ", list(range(record.LIST_CHUNK + 1)))
    assert written.startswith("([0, ") and written.endswith(f"] ++ [{record.LIST_CHUNK}])")


def test_lean_string_escapes():
    assert record.lean_string('a"b\\c\nd\x01') == '"a\\"b\\\\c\\nd\\x01"'


def test_observed_value_follows_content_not_address():
    row = {"type": "tuple", "address": 5, "items": [{"type": "tuple", "items": [{"type": "str", "value": "a"}, {"type": "str", "value": "1"}]}]}
    copied = row | {"address": 9}
    assert record.observed_value(row) == record.observed_value(copied)
    assert record.observed_value(row)["fields"] == ["a"]
    assert record.observed_value({"type": "float", "address": 7, "value": 0.1})["number"] == Fraction(1, 10)


def test_elements_split_lists_but_not_rows():
    rows = {"type": "list", "items": [{"type": "tuple", "items": [{"type": "tuple", "items": [{"type": "str", "value": "a"}, {"type": "str", "value": "1"}]}]}] * 2}
    assert len(record._elements(rows)) == 2
    pair = {"type": "tuple", "items": [{"type": "float", "value": 0.5}, {"type": "NoneType", "value": None}]}
    assert len(record._elements(pair)) == 2


def test_configuration_and_behavior_records_split_violations():
    configured = record.configuration_record({"violations": ["逆向き: 構成に無い部品 x", "部品: 構成の y を、呼んでいない"], "forwardedToJudge": ["z"]})
    assert configured == {"missingFromCode": ["部品: 構成の y を、呼んでいない"], "outsideConfiguration": ["逆向き: 構成に無い部品 x"], "forwardedToJudge": ["z"]}
    behaved = record.behavior_record({"violations": ["グローバル変数: global 文", "finally: return", "前提: getattr"]})
    assert behaved == {"hiddenFailures": ["finally: return", "前提: getattr"], "undeclaredSideEffects": ["グローバル変数: global 文", "前提: getattr"]}


def test_entry_content_reads_lines_from_e_print():
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        data = "intro\nWe measure the   error\nof each model.\nend\n".encode()
        info = tarfile.TarInfo("sections/method.tex")
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
    source, path, first, last = literature.parse_location("arXiv:1234.56789v1/sections/method.tex#L2-L3")
    assert (source, path, first, last) == ("arXiv:1234.56789v1", "sections/method.tex", 2, 3)
    assert literature.entry_content(literature.archive_files(buffer.getvalue()), path, first, last) == "We measure the error of each model."
    assert literature.archive_files(gzip.compress(b"x\n")) == {"main.tex": b"x\n"}


def _str(text):
    return {"type": "str", "value": text}


def _number(value):
    return {"type": "float", "value": value}


def _row(*pairs, address=1):
    return {"type": "tuple", "address": address, "items": [{"type": "tuple", "items": [_str(name), value]} for name, value in pairs]}


def _array(sha, rows, address=2):
    return {"type": "numpy.ndarray", "address": address, "shape": [len(rows)], "sha256": sha, "rows": rows}


def test_unreadable_values_are_told_apart_by_address():
    first, second = {"type": "dict", "address": 11}, {"type": "dict", "address": 12}
    assert record.observed_value(first)["location"] == "memory@11"
    assert record.observed_value(first) != record.observed_value(second)
    assert record.observed_value({"type": "list", "address": 13, "items": [first]})["location"] == "memory@13"
    assert record.observed_value(_array("a", ["r"]))["checksum"] == "a"


def test_generators_carry_the_seed_they_were_made_with():
    generator = {"type": "numpy.random._generator.Generator", "address": 40}
    raw = [{"file": "src/steps.py", "function": "make_generator", "process": 1, "arguments": {"seed": {"type": "int", "value": 0}}, "returned": generator},
           {"file": "src/steps.py", "function": "resample", "process": 1, "arguments": {"generator": generator}, "returned": {"type": "NoneType", "value": None}},
           {"file": "src/steps.py", "function": "other", "process": 1, "arguments": {"generator": {"type": "dict", "address": 40}}},
           {"file": "src/steps.py", "function": "unread", "process": 1, "arguments": None}]
    calls = record.Builder.__new__(record.Builder).calls({"events": [], "calls": raw})
    assert [(call["seed"], call["generator"]) for call in calls] == [
        (None, None), (0, "numpy.random._generator.Generator"), (None, None), (None, None)]
    assert [(call["process"], call["order"], call["argumentsRead"]) for call in calls] == [(1, 0, True), (1, 1, True), (1, 2, True), (1, 3, False)]


def test_interaction_checks_read_the_declared_arguments(monkeypatch):
    monkeypatch.setattr(record.declarations, "declared_values", lambda *_: [{"function": "steps.experiment", "environment": "problem", "inputs": "points"}])
    problem = _row(("problem", _str("p1")))
    points = {"type": "list", "address": 3, "items": [_row(("signal", _number(2.0)), ("pert_A", _number(0.05)))]}
    raw = [{"arguments": {"problem": problem, "points": points}}]
    checks = record.Builder.__new__(record.Builder).interaction_checks([{"function": "steps.experiment"}], raw)
    assert checks == [{"function": "steps.experiment", "environment": record.observed_value(problem)["checksum"],
                       "inputs": [("signal", Fraction(2)), ("pert_A", Fraction(1, 20))]}]
    raw = [{"arguments": {"problem": {"type": "dict", "address": 9}, "points": points}}]
    with pytest.raises(ValueError):
        record.Builder.__new__(record.Builder).interaction_checks([{"function": "steps.experiment"}], raw)


def test_training_checks_collect_the_epochs_inside_each_call(monkeypatch):
    monkeypatch.setattr(record.declarations, "declared_values", lambda *_: [{"function": "steps.fit", "epoch": "steps.step"}])
    theta, y = _array("t", ["t1", "t2"]), _array("y", ["y1", "y2"], address=3)
    keep = {"type": "list", "address": 4, "items": [{"type": "bool", "value": True}]}
    raw = [{"arguments": {"theta": theta, "y": y}, "parent": None},
           {"arguments": {"theta": theta, "y": y, "keep": keep}, "parent": 0},
           {"arguments": {"theta": theta, "y": y, "keep": keep}, "parent": 0},
           {"arguments": {"theta": theta, "y": y, "keep": keep}, "parent": None}]
    calls = [{"function": name} for name in ("steps.fit", "steps.step", "steps.step", "steps.step")]
    assert record.Builder.__new__(record.Builder).training_checks(calls, raw) == [
        {"function": "steps.fit", "data": ["t", "y"], "epochRows": [["t1", "t2", "y1", "y2"]] * 2}]
