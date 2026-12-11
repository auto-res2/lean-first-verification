import gzip
import io
import tarfile
from fractions import Fraction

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
