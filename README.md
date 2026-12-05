# csv-formula-scan

Report CSV cells that a spreadsheet may treat as a formula, without editing the file.

[![Checks](https://github.com/bde-labs/csv-formula-scan/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/csv-formula-scan/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing on your own files
uvx --from git+https://github.com/bde-labs/csv-formula-scan csv-formula-scan path/to/file.csv

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/csv-formula-scan
csv-formula-scan path/to/file.csv

# Or clone the repository and run on a bundled sample
git clone https://github.com/bde-labs/csv-formula-scan.git && cd csv-formula-scan
python3 -B -m csv_formula_scan samples/clean-ledger.csv
```

The bundled sample exits 0:

```
summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 3
```

This offline teaching tool reports CSV cells that a spreadsheet may treat as a formula. Behavior differs by app and locale. It does not edit the file, and a clean result is not a guarantee for every spreadsheet program.

Run from this directory:

```sh
python3 -B -m csv_formula_scan samples/formula-lead.csv
python3 -B -m csv_formula_scan --delimiter ';' samples/semicolon.csv
python3 -B -m csv_formula_scan --delimiter tab -
```

The delimiter is comma by default; `--delimiter` accepts `,`, `;`, or `tab`. Use `-` to read standard input.

The rules run in this order; the first match wins, with at most one ID per cell:

1. `formula-lead`: a cell starts with `=`, `+`, `-`, or `@`, unless it is a plain signed number, which is `signed-number` and counted only.
2. `control-lead`: a cell starts with carriage return or line feed.
3. A tab followed by `=`, `+`, `-`, or `@` is `neutralized`; any other leading tab is `control-lead`.
4. An apostrophe followed by `=`, `+`, `-`, or `@` is `neutralized`; otherwise it is ignored.
5. `fullwidth-lead`: a cell starts with fullwidth `＝`, `＋`, `－`, or `＠`.

Other cells are ignored. The number rule is `[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)`, matching the whole cell with ASCII digits. It over-reports on purpose: `-` alone, `-12,50` with a decimal comma, and a signed number with a trailing space are `formula-lead`. CSV quoting is not neutralizing: `"=1+2"` is reported. `neutralized` means neutralized as written; OWASP notes Excel may drop quotes or escapes on save and re-open.

Findings show Python `ascii()` of the first 40 characters, followed by `...` if longer. Rows are record numbers: a quoted cell with a line break is one record. The summary counts all five IDs. Exit 1 means at least one formula, control, or fullwidth finding; exit 0 means none; exit 2 means invalid input or arguments. Errors go to stderr and produce no stdout.

Input is limited to 1 MiB and UTF-8 only, with one leading BOM removed. The CSV module's default field limit is 131,072 characters. Malformed CSV or a NUL character stops the run with exit 2 instead of a guess. The tool does not check leading spaces before `=`, separator injection inside a cell, XLSX or ODS, macros, or other encodings.

The samples are synthetic, with made-up names and harmless formulas such as `=1+2` and `=SUM(A1:A2)`. They contain no exfiltration or DDE payloads.

[defusedcsv](https://pypi.org/project/defusedcsv/) and [League\Csv EscapeFormula](https://csv.thephpleague.com/9.0/interoperability/escape-formula-injection/) neutralize values when writing; this small teaching tool checks a finished file. No code was copied from either. Sources: [OWASP CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection), [League\Csv Prevents CSV Formula Injection](https://csv.thephpleague.com/9.0/interoperability/escape-formula-injection/), and the [GitHub Advisory Database CWE-1236 list](https://github.com/advisories?query=cwe%3A1236).

## Contributing

Bug reports and sanitized fixtures are welcome. Open an [issue](https://github.com/bde-labs/csv-formula-scan/issues) or start a [discussion](https://github.com/bde-labs/csv-formula-scan/discussions). Run `bash check` from the repository root to verify all tests offline.
