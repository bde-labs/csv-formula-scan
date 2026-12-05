import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from typing import Callable, List, Optional, Tuple

from csv_formula_scan import cli as cli_module
from csv_formula_scan.cli import scan_text
from csv_formula_scan.rules import show

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
S0 = "summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n"
SF1 = "summary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n"


class ScannerTests(unittest.TestCase):
    def test_text_formula_equals(self) -> None:
        self.assertEqual(scan_text('=1+2\n'), ("formula-lead row 1 col 1: '=1+2'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_plus_letter(self) -> None:
        self.assertEqual(scan_text('+A1\n'), ("formula-lead row 1 col 1: '+A1'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_minus_expression(self) -> None:
        self.assertEqual(scan_text('-1+2\n'), ("formula-lead row 1 col 1: '-1+2'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_at(self) -> None:
        self.assertEqual(scan_text('@x\n'), ("formula-lead row 1 col 1: '@x'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_minus_exponent(self) -> None:
        self.assertEqual(scan_text('-2E3\n'), ("formula-lead row 1 col 1: '-2E3'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_lone_minus(self) -> None:
        self.assertEqual(scan_text('-\n'), ("formula-lead row 1 col 1: '-'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_lone_equals(self) -> None:
        self.assertEqual(scan_text('=\n'), ("formula-lead row 1 col 1: '='\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_number_with_trailing_space(self) -> None:
        self.assertEqual(scan_text('-12.50 \n'), ("formula-lead row 1 col 1: '-12.50 '\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_decimal_comma(self) -> None:
        self.assertEqual(scan_text('a;-12,50\n', ';'), ("formula-lead row 1 col 2: '-12,50'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_non_ascii_digits(self) -> None:
        self.assertEqual(scan_text('-\u0661\u0662\n'), ("formula-lead row 1 col 1: '-\\u0661\\u0662'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_number_then_newline_in_cell(self) -> None:
        self.assertEqual(scan_text('"-12\n"\n'), ("formula-lead row 1 col 1: '-12\\n'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_long_cell_is_cut(self) -> None:
        self.assertEqual(scan_text('=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n'), ("formula-lead row 1 col 1: '=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'...\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_formula_bidi_control_shown_as_ascii(self) -> None:
        self.assertEqual(scan_text('=\u202e1\n'), ("formula-lead row 1 col 1: '=\\u202e1'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_number_negative_decimal(self) -> None:
        self.assertEqual(scan_text('-12.50\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 1\n', 0))

    def test_text_number_plus_integer(self) -> None:
        self.assertEqual(scan_text('+3\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 1\n', 0))

    def test_text_number_trailing_dot(self) -> None:
        self.assertEqual(scan_text('-5.\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 1\n', 0))

    def test_text_number_leading_dot(self) -> None:
        self.assertEqual(scan_text('-.5\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 1\n', 0))

    def test_text_number_unsigned_not_counted(self) -> None:
        self.assertEqual(scan_text('12.50\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_unicode_minus_sign_not_checked(self) -> None:
        self.assertEqual(scan_text('\u221212\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_leading_space_not_checked(self) -> None:
        self.assertEqual(scan_text(' =1+2\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_empty_cells_and_blank_rows(self) -> None:
        self.assertEqual(scan_text(',\n\n'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_control_carriage_return(self) -> None:
        self.assertEqual(scan_text('"\r=1"\n'), ("control-lead row 1 col 1: '\\r=1'\nsummary: formula-lead 0, control-lead 1, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_control_line_feed(self) -> None:
        self.assertEqual(scan_text('"\nx"\n'), ("control-lead row 1 col 1: '\\nx'\nsummary: formula-lead 0, control-lead 1, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_control_tab_then_text(self) -> None:
        self.assertEqual(scan_text('"\tx"\n'), ("control-lead row 1 col 1: '\\tx'\nsummary: formula-lead 0, control-lead 1, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_control_lone_tab(self) -> None:
        self.assertEqual(scan_text('"\t"\n'), ("control-lead row 1 col 1: '\\t'\nsummary: formula-lead 0, control-lead 1, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_control_tab_tab_equals(self) -> None:
        self.assertEqual(scan_text('"\t\t=1"\n'), ("control-lead row 1 col 1: '\\t\\t=1'\nsummary: formula-lead 0, control-lead 1, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_fullwidth_equals(self) -> None:
        self.assertEqual(scan_text('\uff1d1\n'), ("fullwidth-lead row 1 col 1: '\\uff1d1'\nsummary: formula-lead 0, control-lead 0, fullwidth-lead 1, neutralized 0, signed-number 0\n", 1))

    def test_text_fullwidth_after_apostrophe_not_checked(self) -> None:
        self.assertEqual(scan_text("'\uff20x\n"), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_neutralized_apostrophe_equals(self) -> None:
        self.assertEqual(scan_text("'=1+2\n"), ('neutralized row 1 col 1: "\'=1+2"\nsummary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 1, signed-number 0\n', 0))

    def test_text_neutralized_tab_equals(self) -> None:
        self.assertEqual(scan_text('"\t=1+2"\n'), ("neutralized row 1 col 1: '\\t=1+2'\nsummary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 1, signed-number 0\n", 0))

    def test_text_neutralized_tab_minus_number(self) -> None:
        self.assertEqual(scan_text('"\t-12.50"\n'), ("neutralized row 1 col 1: '\\t-12.50'\nsummary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 1, signed-number 0\n", 0))

    def test_text_apostrophe_text_not_reported(self) -> None:
        self.assertEqual(scan_text("'hello\n"), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_lone_apostrophe_not_reported(self) -> None:
        self.assertEqual(scan_text("'\n"), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_tab_delimiter(self) -> None:
        self.assertEqual(scan_text('a\t=1\n', '\t'), ("formula-lead row 1 col 2: '=1'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_comma_file_read_with_semicolon(self) -> None:
        self.assertEqual(scan_text('a,=1\n', ';'), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_rows_count_records_not_lines(self) -> None:
        self.assertEqual(scan_text('"a\nb",x\n=1\n'), ("formula-lead row 2 col 1: '=1'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_crlf_line_endings(self) -> None:
        self.assertEqual(scan_text('a,b\r\n=1,x\r\n'), ("formula-lead row 2 col 1: '=1'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", 1))

    def test_text_empty_input(self) -> None:
        self.assertEqual(scan_text(''), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n', 0))

    def test_text_several_findings_in_column_order(self) -> None:
        self.assertEqual(scan_text("=1,@x,'=2\n"), ('formula-lead row 1 col 1: \'=1\'\nformula-lead row 1 col 2: \'@x\'\nneutralized row 1 col 3: "\'=2"\nsummary: formula-lead 2, control-lead 0, fullwidth-lead 0, neutralized 1, signed-number 0\n', 1))

    def test_sample_clean_ledger_exit_0(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'clean-ledger.csv')]), ('summary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 3\n', '', 0))

    def test_sample_formula_lead_exit_1(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'formula-lead.csv')]), ("formula-lead row 2 col 2: '=1+2'\nformula-lead row 3 col 2: '=SUM(A1:A2)'\nformula-lead row 4 col 2: '@x'\nformula-lead row 5 col 2: '-1+2'\nformula-lead row 6 col 2: '-2E3'\nformula-lead row 7 col 2: '+A1'\nsummary: formula-lead 6, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", '', 1))

    def test_sample_control_lead_exit_1(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'control-lead.csv')]), ("control-lead row 2 col 2: '\\nstarts with a line break'\nsummary: formula-lead 0, control-lead 1, fullwidth-lead 0, neutralized 0, signed-number 0\n", '', 1))

    def test_sample_fullwidth_lead_exit_1(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'fullwidth-lead.csv')]), ("fullwidth-lead row 2 col 2: '\\uff1d1+2'\nfullwidth-lead row 3 col 2: '\\uff0b1'\nfullwidth-lead row 4 col 2: '\\uff0d2'\nfullwidth-lead row 5 col 2: '\\uff20x'\nsummary: formula-lead 0, control-lead 0, fullwidth-lead 4, neutralized 0, signed-number 0\n", '', 1))

    def test_sample_partial_fix_reports_only_raw_column(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'partial-fix.csv')]), ('neutralized row 2 col 2: "\'=1+2"\nformula-lead row 2 col 3: \'=1+2\'\nneutralized row 3 col 2: "\'@x"\nformula-lead row 3 col 3: \'@x\'\nsummary: formula-lead 2, control-lead 0, fullwidth-lead 0, neutralized 2, signed-number 0\n', '', 1))

    def test_sample_quoted_formula_still_reported(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'quoted-formula.csv')]), ("formula-lead row 2 col 2: '=1+2'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 0\n", '', 1))

    def test_sample_semicolon_delimiter_exit_1(self) -> None:
        self.assertEqual(self.run_cli(["--delimiter", ";", str(SAMPLES / 'semicolon.csv')]), ("formula-lead row 3 col 3: '=1+2'\nsummary: formula-lead 1, control-lead 0, fullwidth-lead 0, neutralized 0, signed-number 1\n", '', 1))

    def test_sample_neutralized_exit_0(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'neutralized.csv')]), ('neutralized row 2 col 2: "\'=1+2"\nneutralized row 3 col 2: "\'+3"\nneutralized row 4 col 2: "\'-x"\nneutralized row 5 col 2: "\'@x"\nsummary: formula-lead 0, control-lead 0, fullwidth-lead 0, neutralized 4, signed-number 1\n', '', 0))

    def test_sample_latin1_not_utf8_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sample = Path(directory) / 'latin1.csv'
            sample.write_bytes(bytes.fromhex((SAMPLES / 'latin1.hex').read_text()))
            self.assertEqual(self.run_cli([str(sample)]), ('', 'error: input is not UTF-8\n', 2))

    def run_cli(self, argv: List[str], data: bytes = b"", reader: Optional[Callable[[str, int], bytes]] = None) -> Tuple[str, str, int]:
        out, err = io.StringIO(), io.StringIO()
        code = cli_module.main(argv, io.BytesIO(data), out, err, reader)
        return out.getvalue(), err.getvalue(), code

    def test_cli_stdin_dash(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'=1+2\n'), ("formula-lead row 1 col 1: '=1+2'\n" + SF1, '', 1))

    def test_cli_delimiter_semicolon_stdin(self) -> None:
        self.assertEqual(self.run_cli(['--delimiter', ';', '-'], b'a;=1\n'), ("formula-lead row 1 col 2: '=1'\n" + SF1, '', 1))

    def test_cli_delimiter_tab_stdin(self) -> None:
        self.assertEqual(self.run_cli(['--delimiter', 'tab', '-'], b'a\t=1\n'), ("formula-lead row 1 col 2: '=1'\n" + SF1, '', 1))

    def test_cli_default_delimiter_is_comma(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'a;=1\n'), (S0, '', 0))

    def test_cli_bad_delimiter_value(self) -> None:
        self.assertEqual(self.run_cli(['--delimiter', '|', '-']), ('', 'error: --delimiter must be one of , ; tab\n', 2))

    def test_cli_delimiter_missing_value(self) -> None:
        self.assertEqual(self.run_cli(['--delimiter']), ('', 'error: --delimiter needs a value\n', 2))

    def test_cli_no_arguments(self) -> None:
        self.assertEqual(self.run_cli([]), ('', 'error: expected one FILE argument (or - for stdin)\n', 2))

    def test_cli_two_arguments(self) -> None:
        self.assertEqual(self.run_cli(['a.csv', 'b.csv']), ('', 'error: expected one FILE argument (or - for stdin)\n', 2))

    def test_cli_delimiter_after_file(self) -> None:
        self.assertEqual(self.run_cli(['a.csv', '--delimiter', ';']), ('', 'error: expected one FILE argument (or - for stdin)\n', 2))

    def test_cli_unknown_option(self) -> None:
        self.assertEqual(self.run_cli(['--help']), ('', 'error: unknown option\n', 2))

    def test_cli_unreadable_file(self) -> None:
        def fail(path: str, limit: int) -> bytes:
            raise OSError()
        self.assertEqual(self.run_cli(['x.csv'], reader=fail), ('', 'error: cannot read input\n', 2))

    def test_cli_missing_sample_path(self) -> None:
        self.assertEqual(self.run_cli([str(SAMPLES / 'does-not-exist.csv')]), ('', 'error: cannot read input\n', 2))

    def test_cli_too_large_stdin(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'a\n' * 524288 + b'a'), ('', 'error: input is too large\n', 2))

    def test_cli_exactly_at_limit_is_read(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'a\n' * 524288), (S0, '', 0))

    def test_cli_not_utf8(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'\xff\n'), ('', 'error: input is not UTF-8\n', 2))

    def test_cli_bom_is_stripped(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'\xef\xbb\xbf=1\n'), ("formula-lead row 1 col 1: '=1'\n" + SF1, '', 1))

    def test_cli_nul_is_invalid_csv(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'a\x00b\n'), ('', 'error: input is not valid CSV\n', 2))

    def test_cli_unterminated_quote_is_invalid_csv(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'"abc\n'), ('', 'error: input is not valid CSV\n', 2))

    def test_cli_text_after_closing_quote_is_invalid_csv(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'"abc"def\n'), ('', 'error: input is not valid CSV\n', 2))

    def test_cli_oversized_field_is_invalid_csv(self) -> None:
        self.assertEqual(self.run_cli(['-'], b'a' * 131073 + b'\n'), ('', 'error: input is not valid CSV\n', 2))

    def test_cli_error_does_not_echo_input(self) -> None:
        result = self.run_cli(['-'], b'secretvalue\xff')
        self.assertEqual(result, ('', 'error: input is not UTF-8\n', 2))
        self.assertNotIn('secretvalue', result[0] + result[1])

    def test_cli_read_bytes_seam_gets_path_and_limit(self) -> None:
        calls: List[Tuple[str, int]] = []
        def read(path: str, limit: int) -> bytes:
            calls.append((path, limit))
            return b'a,b\n'
        self.assertEqual(self.run_cli(['x.csv'], reader=read), (S0, '', 0))
        self.assertEqual(calls, [('x.csv', 1048577)])

    def test_cli_input_limit_constant(self) -> None:
        with patch.object(cli_module, 'INPUT_LIMIT', 3):
            self.assertEqual(self.run_cli(['-'], b'a\nb'), (S0, '', 0))
            self.assertEqual(self.run_cli(['-'], b'a\nbc'), ('', 'error: input is too large\n', 2))

    def test_cli_main_module_block(self) -> None:
        text = (ROOT / 'csv_formula_scan' / '__main__.py').read_text()
        self.assertIn('if __name__ == "__main__":', text)
        self.assertIn('main(sys.argv[1:], sys.stdin.buffer, sys.stdout, sys.stderr)', text)

    def test_show_short_cell(self) -> None:
        self.assertEqual(show('=1+2'), "'=1+2'")

    def test_show_escapes_non_ascii_and_control(self) -> None:
        self.assertEqual(show('\uff1d\t\x1b'), "'\\uff1d\\t\\x1b'")

    def test_show_cuts_at_40_with_dots(self) -> None:
        self.assertEqual(show('x' * 40), "'" + 'x' * 40 + "'")
        self.assertEqual(show('x' * 41), "'" + 'x' * 40 + "'...")

    def test_show_empty(self) -> None:
        self.assertEqual(show(''), "''")

    def test_check_script_is_executable(self) -> None:
        self.assertTrue(os.access(ROOT / 'check', os.X_OK))

    def test_code_has_no_forbidden_text(self) -> None:
        forbidden = ('os.environ', 'os.getenv', 'import os', 'subprocess', 'socket', 'urllib', 'tempfile', 'eval(', 'exec(', 'field_size_limit')
        for path in (ROOT / 'csv_formula_scan').glob('*.py'):
            source = path.read_text()
            for word in forbidden:
                self.assertNotIn(word, source)

    def test_sample_latin1_bytes_exact(self) -> None:
        self.assertEqual(bytes.fromhex((SAMPLES / 'latin1.hex').read_text()), b'Name,Amount\nJos\xe9 Test,-1\n')
