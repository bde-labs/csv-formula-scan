import re
from typing import Dict, List, NamedTuple, Optional, Tuple

FORMULA_CHARS = ("=", "+", "-", "@")
CONTROL_CHARS = ("\r", "\n")
FULLWIDTH_CHARS = ("\uff1d", "\uff0b", "\uff0d", "\uff20")
NUMBER_RE = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)", re.ASCII)
CHECK_IDS = ("formula-lead", "control-lead", "fullwidth-lead", "neutralized", "signed-number")
EXIT_CHECKS = ("formula-lead", "control-lead", "fullwidth-lead")
SHOW_LIMIT = 40


class Finding(NamedTuple):
    check_id: str
    row: int
    col: int
    cell: str


def is_plain_number(cell: str) -> bool:
    return NUMBER_RE.fullmatch(cell) is not None


def classify(cell: str) -> Optional[str]:
    if cell == "":
        return None
    first = cell[0]
    second = cell[1] if len(cell) > 1 else ""
    if first in FORMULA_CHARS:
        if is_plain_number(cell):
            return "signed-number" if first in ("+", "-") else None
        return "formula-lead"
    if first in CONTROL_CHARS:
        return "control-lead"
    if first == "\t":
        return "neutralized" if second in FORMULA_CHARS else "control-lead"
    if first == "'":
        return "neutralized" if second in FORMULA_CHARS else None
    if first in FULLWIDTH_CHARS:
        return "fullwidth-lead"
    return None


def show(cell: str) -> str:
    text = ascii(cell[:SHOW_LIMIT])
    if len(cell) > SHOW_LIMIT:
        text += "..."
    return text


def analyze(rows: List[List[str]]) -> Tuple[List[Finding], List[Tuple[str, int]]]:
    findings: List[Finding] = []
    counts: Dict[str, int] = {check_id: 0 for check_id in CHECK_IDS}
    for row_index, row in enumerate(rows, start=1):
        for col_index, cell in enumerate(row, start=1):
            check_id = classify(cell)
            if check_id is None:
                continue
            counts[check_id] += 1
            if check_id != "signed-number":
                findings.append(Finding(check_id, row_index, col_index, cell))
    return findings, [(check_id, counts[check_id]) for check_id in CHECK_IDS]
