import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hackasm import functional, oop
from hackasm.common import AssemblyError

ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATIONS = {
    "functional": functional.assemble,
    "oop": oop.Assembler.assemble,
}


class AssemblerTests(unittest.TestCase):
    def assert_assembles(self, source, expected):
        for name, assemble in IMPLEMENTATIONS.items():
            with self.subTest(implementation=name):
                self.assertEqual(assemble(source), expected)

    def test_example_matches_expected_words(self):
        source = (ROOT / "examples/sum.asm").read_text(encoding="utf-8")
        expected = (ROOT / "tests/sum.expected").read_text().splitlines()
        self.assert_assembles(source, expected)

    def test_forward_label_and_first_use_order(self):
        self.assert_assembles(
            "@END\n@first\n@second\n@first\n(END)\n@END\n",
            [f"{address:016b}" for address in (4, 16, 17, 16, 4)],
        )

    def test_predefined_symbols(self):
        self.assert_assembles(
            "@SP\n@LCL\n@ARG\n@THIS\n@THAT\n@R15\n@SCREEN\n@KBD",
            [f"{address:016b}" for address in (0, 1, 2, 3, 4, 15, 16384, 24576)],
        )

    def test_whitespace_comments_and_c_fields(self):
        self.assert_assembles(
            "// comment\n\n @001 // comment\n AMD = D | M ; JNE\n D\n",
            ["0000000000000001", "1111010101111101", "1110001100000000"],
        )

    def test_address_limits_and_empty_input(self):
        self.assert_assembles("@0\n@32767", ["0" * 16, "0" + "1" * 15])
        self.assert_assembles("// comment\n\n", [])

    def test_destination_register_order_does_not_change_bits(self):
        self.assert_assembles(
            "DM=D\nMD=D\nMDA=D\nAMD=D",
            ["1110001100011000"] * 2 + ["1110001100111000"] * 2,
        )

    def test_maximum_program_size(self):
        self.assert_assembles("@0\n" * 32768, ["0" * 16] * 32768)

    def test_bad_input_reports_source_line(self):
        cases = {
            "@32768": 3,
            "@-1": 3,
            "@": 3,
            "@1name": 3,
            "(BAD": 3,
            "(1BAD)": 3,
            "(SCREEN)": 3,
            "(END)\n(END)": 4,
            "=D": 3,
            "Z=D": 3,
            "DD=D": 3,
            "D=E": 3,
            "D;": 3,
            "D;JUNK": 3,
            "D;JMP;JGT": 3,
        }
        for name, assemble in IMPLEMENTATIONS.items():
            for source, line in cases.items():
                with self.subTest(implementation=name, source=source):
                    with self.assertRaisesRegex(AssemblyError, f"^{line}: "):
                        assemble("\n// comment\n" + source)

    def test_program_and_variable_overflow(self):
        cases = (
            ("@0\n" * 32769, "32769: превышен размер ПЗУ"),
            ("\n".join(f"@v{i}" for i in range(16369)), "16369: закончились адреса"),
        )
        for name, assemble in IMPLEMENTATIONS.items():
            for source, error in cases:
                with self.subTest(implementation=name, error=error):
                    with self.assertRaisesRegex(AssemblyError, f"^{error}"):
                        assemble(source)

    def test_calls_are_independent_after_success_and_error(self):
        for name, assemble in IMPLEMENTATIONS.items():
            with self.subTest(implementation=name):
                assemble("@left\n@right")
                with self.assertRaises(AssemblyError):
                    assemble("@left\n@right\nD=BAD")
                self.assertEqual(assemble("@right"), ["0000000000010000"])

    def test_functional_second_pass_does_not_change_labels(self):
        instructions, labels = functional.first_pass("(LOOP)\n@value\n@LOOP")
        before = labels.copy()
        functional.second_pass(instructions, labels)
        self.assertEqual(labels, before)


class CliTests(unittest.TestCase):
    def run_assembler(self, implementation, *args):
        return subprocess.run(
            [sys.executable, "-m", f"hackasm.{implementation}", *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_default_and_explicit_output(self):
        expected = (ROOT / "tests/sum.expected").read_bytes()
        for name in IMPLEMENTATIONS:
            with self.subTest(implementation=name), tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "sum.asm"
                source.write_bytes((ROOT / "examples/sum.asm").read_bytes())
                custom = Path(tmp) / "custom.hack"
                for args, output in (((), source.with_suffix(".hack")), (("-o", custom), custom)):
                    result = self.run_assembler(name, source, *args)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(output.read_bytes(), expected)

    def test_invalid_input_leaves_existing_output_intact(self):
        for name in IMPLEMENTATIONS:
            with self.subTest(implementation=name), tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "broken.asm"
                source.write_text("@1\nD=BAD\n")
                output = source.with_suffix(".hack")
                output.write_text("unchanged")
                result = self.run_assembler(name, source)
                self.assertEqual(result.returncode, 1)
                self.assertIn("broken.asm: 2:", result.stderr)
                self.assertEqual(output.read_text(), "unchanged")

    def test_cannot_overwrite_source(self):
        for name in IMPLEMENTATIONS:
            with self.subTest(implementation=name), tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "sum.asm"
                source.write_text("@1\n")
                result = self.run_assembler(name, source, "-o", source)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(source.read_text(), "@1\n")


if __name__ == "__main__":
    unittest.main()
