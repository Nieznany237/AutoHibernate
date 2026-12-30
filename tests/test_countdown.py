import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src.main as application


class CountdownTests(unittest.TestCase):
    def test_long_callback_gap_terminates_without_hibernating(self):
        app = application.AutoHibernateApp.__new__(
            application.AutoHibernateApp
        )
        app.hibernation_time = 10
        app.target_fps = 25
        app.show_decimal_seconds = False
        app.countdown_terminated = False
        app.countdown_after_id = None
        app.root = mock.Mock()
        app.time_label = mock.Mock()
        app.progress_bar = mock.MagicMock()
        app.hibernate_system_call = mock.Mock()

        with self.assertLogs(level="WARNING") as warning_log:
            with mock.patch.object(
                application.time,
                "monotonic",
                side_effect=(100.0, 100.0, 100.0, 106.0),
            ):
                app.countdown()
                callback = app.root.after.call_args.args[1]
                callback()

        self.assertTrue(app.countdown_terminated)
        app.time_label.config.assert_called_with(text="Countdown terminated\n")
        app.hibernate_system_call.assert_not_called()
        app.root.after.assert_called_once()
        self.assertIn("delayed by 6.0 seconds", warning_log.output[0])


if __name__ == "__main__":
    unittest.main()
