import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src.main as application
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


class MainConfigLoadingTests(unittest.TestCase):
    def test_main_reuses_config_for_app_initialization(self):
        config = application.AppConfig(45, 30, True)
        root = mock.Mock()
        initialized_apps = []

        with (
            mock.patch.object(application, "parse_arguments", return_value=20),
            mock.patch.object(
                application, "load_config_from_file", return_value=config
            ) as load_config,
            mock.patch.object(
                application, "os", SimpleNamespace(name="nt")
            ),
            mock.patch.object(application.tk, "Tk", return_value=root),
            mock.patch.object(
                application, "get_windows_version", return_value="Windows_10"
            ),
            mock.patch.object(
                application, "corner_radius", None
            ),
            mock.patch.object(
                application, "maximize_minimize_button", None
            ),
            mock.patch.object(
                application.AutoHibernateApp,
                "_build_widgets",
                lambda app: initialized_apps.append(app),
            ),
            mock.patch.object(
                application.AutoHibernateApp,
                "check_hibernate_support",
                return_value=True,
            ),
            mock.patch.object(application.AutoHibernateApp, "countdown"),
        ):
            application.main()

        load_config.assert_called_once_with()
        self.assertEqual(len(initialized_apps), 1)
        self.assertEqual(initialized_apps[0].hibernation_time, 20)
        self.assertEqual(initialized_apps[0].target_fps, 30)
        self.assertTrue(initialized_apps[0].show_decimal_seconds)
        root.mainloop.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
