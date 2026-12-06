import csv
import sys
import io
from typing import BinaryIO, Callable, List, Optional, TextIO, Tuple

from csv_formula_scan.rules import EXIT_CHECKS, analyze, show

INPUT_LIMIT = 1048576
DELIMITERS = {",": ",", ";": ";", "tab": "\t"}
BOM = "\ufeff"


class InputError(Exception):
    pass


def read_file(path: str, limit: int) -> bytes:
    with open(path, "rb") as handle:
        return handle.read(limit)


def parse_args(argv: List[str]) -> Tuple[str, str]:
    delimiter = ","
    rest = list(argv)
    if rest and rest[0] == "--delimiter":
        if len(rest) < 2:
            raise InputError("--delimiter needs a value")
        if rest[1] not in DELIMITERS:
            raise InputError("--delimiter must be one of , ; tab")
        delimiter = DELIMITERS[rest[1]]
        rest = rest[2:]
    if len(rest) != 1:
        raise InputError("expected one FILE argument (or - for stdin)")
    if rest[0].startswith("-") and rest[0] != "-":
        raise InputError("unknown option")
    return rest[0], delimiter


def read_input(path: str, stdin: BinaryIO, read_bytes: Callable[[str, int], bytes]) -> bytes:
    try:
        data = stdin.read(INPUT_LIMIT + 1) if path == "-" else read_bytes(path, INPUT_LIMIT + 1)
    except OSError:
        raise InputError("cannot read input")
    if len(data) > INPUT_LIMIT:
        raise InputError("input is too large")
    return data


def decode(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise InputError("input is not UTF-8")
    if text.startswith(BOM):
        text = text[1:]
    return text


def parse_rows(text: str, delimiter: str) -> List[List[str]]:
    if "\x00" in text:
        raise InputError("input is not valid CSV")
    try:
        return list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True))
    except csv.Error:
        raise InputError("input is not valid CSV")


def scan_text(text: str, delimiter: str = ",") -> Tuple[str, int]:
    findings, counts = analyze(parse_rows(text, delimiter))
    lines = ["%s row %d col %d: %s" % (f.check_id, f.row, f.col, show(f.cell)) for f in findings]
    lines.append("summary: " + ", ".join("%s %d" % (check_id, n) for check_id, n in counts))
    code = 1 if any(n > 0 for check_id, n in counts if check_id in EXIT_CHECKS) else 0
    return "".join(line + "\n" for line in lines), code


def main(
    argv: List[str],
    stdin: BinaryIO,
    stdout: TextIO,
    stderr: TextIO,
    read_bytes: Optional[Callable[[str, int], bytes]] = None,
) -> int:
    reader = read_file if read_bytes is None else read_bytes
    try:
        path, delimiter = parse_args(argv)
        output, code = scan_text(decode(read_input(path, stdin, reader)), delimiter)
    except InputError as error:
        stderr.write("error: %s\n" % error)
        return 2
    stdout.write(output)
    return code


def main_cli() -> int:
    return main(sys.argv[1:], sys.stdin.buffer, sys.stdout, sys.stderr)
