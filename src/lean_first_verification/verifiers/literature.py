"""文献の照合。宣言した文献（arXiv の識別子と版）の原稿（e-print）を取得し、宣言した記載が、宣言した場所にあるかを確かめる。

記載は、表の 1 行と、その表の見出しの 1 行を、原稿の TeX のまま引用して宣言する。値は、見出しの列（column の文字を含むセル）と同じ位置の、行のセル。

宣言した記載（Declarations.lean の DeclaredEntry）の読み取り: 場所は「<識別子と版>/<アーカイブの中のパス>#L<始めの行>-L<終わりの行>」。
その行を、実験の実行が取得して artifact に置いた原稿から読み、空白を 1 つにまとめてつなぐ。読んだ文が宣言した記載と一致するかは、Lean が比べる。
LLM as a judge は、読んだ文（宣言した記載ではない）が、宣言した意味を支えるかを判定する。
"""
import gzip
import hashlib
import io
import json
import re
import subprocess
import tarfile
import urllib.request
from fractions import Fraction

from ..schema import declarations
from . import llm_judge

E_PRINT = "https://arxiv.org/e-print/{identifier}{version}"


def fetch(identifier: str, version: str) -> bytes:
    request = urllib.request.Request(E_PRINT.format(identifier=identifier, version=version), headers={"User-Agent": "lean-first-verification"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().removesuffix("\\\\").split("&")]


def _plain(cell: str) -> str:
    """セルの TeX の書式（\\textbf{…} など）を除いた文字。"""
    while (inner := re.sub(r"\\\w+\{([^{}]*)\}", r"\1", cell)) != cell:
        cell = inner
    return cell.strip()


def find(source: bytes, file: str, header: str, row: str, column: str) -> tuple[bool, Fraction]:
    """原稿（tar.gz）の file に、見出しの行と、表の行が、この順に、同じ表の中にあるか。あれば、見出しの column の列の、行の値。"""
    with tarfile.open(fileobj=io.BytesIO(source)) as archive:
        lines = [line.strip() for line in archive.extractfile(file).read().decode(errors="replace").splitlines()]
    if header.strip() not in lines or row.strip() not in lines:
        return False, Fraction(0)
    start, end = lines.index(header.strip()), lines.index(row.strip())
    if not start < end or any(line.startswith("\\end{tabular}") for line in lines[start:end]):
        return False, Fraction(0)
    position = next((n for n, cell in enumerate(_cells(header)) if column in cell), None)
    cells = _cells(row)
    if position is None or position >= len(cells):
        return False, Fraction(0)
    return True, Fraction(_plain(cells[position]))


def literature_check(repository: str, mode: str, variable: str, identifier: str, version: str, file: str, header: str, row: str,
                     column: str) -> dict:
    """取得した文献（arXiv:<識別子><版>）、原稿のチェックサム（SHA-256）、引用した 2 行が見つかったか、見出しの列の値。"""
    source = fetch(identifier, version)
    found, value = find(source, file, header, row, column)
    return {"source": f"arXiv:{identifier}{version}", "checksum": hashlib.sha256(source).hexdigest(), "quotedLinesFound": found, "value": value}


LOCATION = re.compile(r"^(?P<source>[^/]+)/(?P<path>.+)#L(?P<first>\d+)-L(?P<last>\d+)$")
ENTRY = re.compile(r"^def (\w+) : DeclaredEntry\b", re.M)
SINGLE_FILE = "main.tex"
MEANING_INSTRUCTION = """You check a citation. You are given a passage quoted from a paper (its LaTeX source) and the meaning that the citing study
states for the passage, as a list of items. Decide whether the passage supports every item.
Answer with one JSON object and nothing else: {"meaning": {"verdict": "...", "reason": "..."}}.
- same: the passage supports every item. Leave the reason empty.
- different: the passage contradicts an item, or does not support it. The reason names each such item in one short sentence.
- inconclusive: the passage alone is not enough to decide. The reason says what is missing."""


def parse_location(location: str) -> tuple[str, str, int, int]:
    match = LOCATION.match(location)
    if match is None:
        raise ValueError(f"記載の場所の形が違う: {location}")
    return match["source"], match["path"], int(match["first"]), int(match["last"])


def archive_files(data: bytes) -> dict[str, bytes]:
    """原稿の中のファイル。tar でなければ、1 ファイルの TeX（gzip なら、ほどいたもの）を main.tex とする。"""
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as archive:
            return {member.name: archive.extractfile(member).read() for member in archive.getmembers() if member.isfile()}
    except tarfile.ReadError:
        return {SINGLE_FILE: gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data}


def entry_content(files: dict[str, bytes], path: str, first: int, last: int) -> str:
    lines = files[path].decode(errors="replace").splitlines()[first - 1:last]
    return " ".join(" ".join(lines).split())


def declared_entries() -> list[dict]:
    """宣言した記載の、場所、記載、意味。Lean が出す。"""
    names = ENTRY.findall(declarations.DECLARATIONS.read_text(encoding="utf-8"))
    if not names:
        return []
    path = declarations.LEAN / "DeclaredEntries.lean"
    shown = ", ".join(f"entryJson {name}" for name in names)
    path.write_text("import Declarations\nopen MlReliabilityConditions\n\n"
                    "def entryJson (e : DeclaredEntry) : Lean.Json :=\n"
                    "  Lean.Json.mkObj [(\"location\", e.location), (\"content\", e.content), (\"meaning\", Lean.toJson e.meaning)]\n\n"
                    f"#eval IO.println (Lean.Json.arr #[{shown}]).compress\n", encoding="utf-8")
    subprocess.run(["lake", "build", "Declarations"], cwd=declarations.LEAN, check=True)
    output = subprocess.run(["lake", "env", "lean", path.name], cwd=declarations.LEAN, check=True, capture_output=True, text=True).stdout
    path.unlink()
    return json.loads(next(line for line in output.splitlines() if line.startswith("[")))


def meaning_judgement(model: str, content: str, meaning: list[str]) -> dict:
    """読んだ文が、宣言した意味を支えるかの、LLM の判定（same、different、inconclusive）。"""
    question = f"Passage:\n\n{content}\n\nStated meaning:\n\n" + "\n".join(f"- {item}" for item in meaning)
    return llm_judge.read_answer(llm_judge._answer(model, MEANING_INSTRUCTION, question), ("meaning",))


QUERIES = {"文献の照合": {"literature_check": literature_check}}
