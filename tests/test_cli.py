import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.main import parse_arguments


class CliArgumentTests(unittest.TestCase):
    def test_valid_time_forms(self):
        for arguments in (["-t", "3600"], ["--time", "3600"],
                          ["--time=3600"], ["-t3600"]):
            with self.subTest(arguments=arguments):
                self.assertEqual(parse_arguments(arguments), 3600)

    def test_no_arguments_uses_no_override(self):
        self.assertIsNone(parse_arguments([]))

    def test_invalid_arguments_exit_nonzero(self):
        cases = (["-t"], ["--time"], ["-t", ""], ["-t", "abc"],
                 ["--time=abc"], ["-t", "0"], ["-t", "-5"],
                 ["-t", "1h"], ["--dry"], ["/t", "3600"],
                 ["unexpected"], ["-t", "1", "--time", "2"])
        for arguments in cases:
            with self.subTest(arguments=arguments):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as result:
                        parse_arguments(arguments)
                self.assertNotEqual(result.exception.code, 0)

    def test_help_prints_without_starting_application(self):
        for arguments in (["-h"], ["--help"]):
            output = io.StringIO()
            with self.subTest(arguments=arguments), contextlib.redirect_stdout(output):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as result:
                        parse_arguments(arguments)
            self.assertEqual(result.exception.code, 0)
            self.assertIn("default countdown", output.getvalue().lower())
            self.assertIn("--time", output.getvalue())


if __name__ == "__main__":
    unittest.main()
