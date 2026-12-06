import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from ui.ClientShutdown import ClientShutdown



class TestClientShutdown(unittest.TestCase):
    def setUp(self):
        self.controller = Mock(active=True, pending_count=1, result=None)
        self.close, self.quit = Mock(), Mock()
        self.shutdown = ClientShutdown(self.controller, self.close, self.quit)

    def test_shutdown_waits_for_worker_and_pending_results_then_closes_once(self):
        self.shutdown.request()
        self.shutdown.request()
        self.shutdown.poll()
        self.controller.request_stop.assert_called_once()
        self.close.assert_not_called()
        self.controller.active = False
        self.shutdown.poll()
        self.close.assert_not_called()
        self.controller.pending_count = 0
        self.shutdown.poll()
        self.shutdown.poll()
        self.close.assert_called_once()
        self.quit.assert_called_once()
        self.assertTrue(self.shutdown.finished)

    def test_native_loop_finally_cleanup_does_not_quit_a_closed_window(self):
        self.controller.active, self.controller.pending_count = False, 0
        self.shutdown.request()
        self.shutdown.poll(quit_window=False)
        self.close.assert_called_once()
        self.quit.assert_not_called()

    def test_cleanup_failures_are_reported_and_do_not_skip_human_cleanup(self):
        self.controller.active, self.controller.pending_count = False, 0
        self.controller.result = SimpleNamespace(exit_code=1, error="OSError", cleanup_errors=("checkpoint: OSError",))
        self.close.side_effect = RuntimeError("private detail")
        self.shutdown.request()
        with self.assertLogs("ui.ClientShutdown", level="ERROR") as logs:
            self.shutdown.poll()
        self.assertEqual(self.shutdown.exit_code, 1)
        self.assertNotIn("private detail", "\n".join(logs.output))
        self.quit.assert_called_once()

