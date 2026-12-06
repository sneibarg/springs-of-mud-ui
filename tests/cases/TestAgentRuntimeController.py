import sys
import tempfile
import unittest
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from ui.agent.AgentIntegrationError import AgentIntegrationError
from ui.agent.AgentRuntimeController import AgentRuntimeController
from ui.agent.AgentSettings import AgentSettings


def operation(request_id, name="play"):
    future = Future()
    future.request_id = request_id
    future.operation = name
    future.accepted = True
    return future


def fake_runtime():
    runtime = Mock()
    runtime.start.return_value = Future()
    runtime.status.return_value = SimpleNamespace(state="starting", dropped_events=0, logged_on=False)
    runtime.poll_events.return_value = []
    runtime.join.return_value = None
    return runtime


def shutdown_result(exit_code=0):
    return SimpleNamespace(exit_code=exit_code, error=None, cleanup_errors=(), persistence={"checkpoint": {"enabled": False}})



class TestAgentRuntimeController(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2])
        self.addCleanup(self.directory.cleanup)
        self.runtime = fake_runtime()
        self.factory = Mock(return_value=self.runtime)
        self.controller = AgentRuntimeController(runtime_factory=self.factory, config_factory=lambda mapping, **kwargs: mapping)
        self.settings = AgentSettings(agent_name="Example")

    def start(self):
        return self.controller.start(self.settings, self.directory.name)

    def test_start_and_poll_are_nonblocking_until_readiness_and_login_remains_separate(self):
        self.assertEqual(self.controller.poll(), [])
        readiness = self.start()
        self.assertIs(readiness, self.runtime.start.return_value)
        self.assertTrue(self.controller.active)
        self.assertEqual(self.controller.poll(), [])
        self.runtime.join.assert_not_called()
        readiness.set_result(None)
        updates = self.controller.poll()
        self.assertEqual([update.kind for update in updates], ["startup_ready"])
        self.assertFalse(self.controller.status.logged_on)
        self.assertEqual(self.controller.poll(), [])
        with self.assertRaises(AgentIntegrationError):
            self.start()
        self.factory.assert_called_once()

    def test_command_acceptance_completion_reply_and_raw_event_are_distinct(self):
        self.start()
        future = operation(1)
        self.runtime.submit.return_value = future
        self.assertIs(self.controller.submit("play"), future)
        self.assertEqual(self.controller.pending_count, 1)
        self.assertEqual(self.controller.poll(), [])
        event = SimpleNamespace(kind="operation_completed", message="Operation completed.", request_id=1, operation="play", code=None, data={})
        self.runtime.poll_events.side_effect = [[event], []]
        future.set_result(SimpleNamespace(message="Playing.", operation="play", data={"status": {"mode": "play"}}))
        updates = self.controller.poll()
        self.assertEqual([update.kind for update in updates], ["operation_completed", "command_result"])
        self.assertEqual(updates[-1].message, "Playing.")
        self.assertEqual(updates[-1].data["status"]["mode"], "play")
        self.assertEqual(updates[-1].generation, 1)
        self.assertEqual(self.controller.pending_count, 0)
        self.assertEqual(self.controller.poll(), [])

    def test_queue_rejection_cancellation_and_completion_budget(self):
        self.controller = AgentRuntimeController(runtime_factory=self.factory, config_factory=lambda mapping, **kwargs: mapping, max_pending=2)
        self.start()
        rejected, cancelled = operation(1), operation(2)
        rejected.accepted = False
        error = RuntimeError("private secret")
        error.code, error.retryable = "queue_full", True
        rejected.set_exception(error)
        cancelled.cancel()
        self.runtime.submit.side_effect = [rejected, cancelled]
        self.controller.submit("play")
        self.controller.submit("idle")
        with self.assertRaises(AgentIntegrationError):
            self.controller.submit("bootstrap")
        self.assertEqual(self.runtime.submit.call_count, 2)
        updates = self.controller.poll(max_events=2, max_completions=1)
        self.assertEqual(updates[0].code, "queue_full")
        self.assertTrue(updates[0].retryable)
        self.assertNotIn("private secret", repr(updates))
        self.assertEqual(self.controller.pending_count, 1)
        self.assertEqual(self.controller.poll()[0].kind, "command_cancelled")
        self.assertEqual(self.controller.pending_count, 0)

    def test_explore_completion_preserves_structured_data_and_rejection_is_typed(self):
        self.start()
        future = operation(1, "explore")
        self.runtime.submit.return_value = future
        self.controller.submit("explore steady")
        self.runtime.submit.assert_called_once_with("explore steady")
        self.assertEqual(self.controller.poll(), [])
        data = {"explore": {"enabled": True, "risk": "steady"}, "status": {"mode": "idle"}}
        future.set_result(SimpleNamespace(operation="explore", message="Explore on. Risk steady.", data=data))
        updates = self.controller.poll()
        self.assertEqual([(update.kind, update.operation) for update in updates], [("command_result", "explore")])
        self.assertEqual(updates[0].data, data)
        self.assertEqual(self.controller.pending_count, 0)
        self.assertEqual(self.controller.poll(), [])
        rejected = operation(2, "explore")
        rejected.accepted = False
        error = ValueError("private argument")
        error.code, error.retryable = "invalid_command", False
        rejected.set_exception(error)
        self.runtime.submit.return_value = rejected
        self.controller.submit("explore invalid")
        failure = self.controller.poll()[0]
        self.assertEqual((failure.kind, failure.code), ("command_failed", "invalid_command"))
        self.assertNotIn("private argument", failure.message)

    def test_events_are_bounded_and_overflow_notice_does_not_repeat(self):
        self.start()
        self.runtime.status.return_value.dropped_events = 4
        event = SimpleNamespace(kind="gameplay", message="\tRoom\n\n", request_id=None, operation=None, code=None, data={})
        self.runtime.poll_events.side_effect = [[event], []]
        updates = self.controller.poll(max_events=3)
        self.runtime.poll_events.assert_called_with(max_events=3)
        self.assertEqual([update.kind for update in updates], ["transcript_gap", "gameplay"])
        self.assertEqual(updates[-1].message, "\tRoom\n\n")
        self.assertEqual(self.controller.poll(), [])

    def test_stop_retains_runtime_until_join_finishes_and_restart_changes_generation(self):
        self.start()
        self.controller.request_stop()
        self.controller.request_stop()
        self.runtime.request_stop.assert_called_once()
        with self.assertRaises(AgentIntegrationError):
            self.controller.submit("idle")
        self.assertEqual(self.controller.poll(), [])
        self.runtime.join.assert_called_with(timeout=0)
        self.assertTrue(self.controller.active)
        with self.assertRaises(AgentIntegrationError):
            self.start()
        self.runtime.join.return_value = shutdown_result()
        update = self.controller.poll()[-1]
        self.assertEqual(update.kind, "shutdown_result")
        self.assertFalse(self.controller.active)
        self.assertIs(self.controller.result, self.runtime.join.return_value)
        self.assertEqual(update.data["persistence"], self.controller.result.persistence)
        self.assertEqual(self.controller.poll(), [])
        next_runtime = fake_runtime()
        self.factory.return_value = next_runtime
        self.start()
        self.assertEqual(self.controller.generation, 2)
        self.assertTrue(self.controller.active)
        next_runtime.start.assert_called_once()

    def test_unexpected_worker_failure_is_reaped_without_explicit_stop(self):
        readiness = self.start()
        readiness.set_exception(ValueError("secret original startup detail"))
        self.runtime.status.return_value.state = "failed"
        result = shutdown_result(1)
        result.cleanup_errors = ("checkpoint: OSError",)
        self.runtime.join.return_value = result
        updates = self.controller.poll()
        self.assertEqual([update.kind for update in updates], ["startup_failed", "shutdown_result"])
        self.assertNotIn("secret original", repr(updates))
        self.assertEqual(updates[-1].data["cleanup_errors"], ("checkpoint: OSError",))
        self.runtime.join.assert_called_once_with(timeout=0)

    def test_start_exception_still_leaves_a_cleanup_owner(self):
        self.runtime.start.side_effect = RuntimeError("secret startup")
        with self.assertRaises(AgentIntegrationError) as caught:
            self.start()
        self.assertNotIn("secret startup", str(caught.exception))
        self.assertTrue(self.controller.active)
        self.runtime.request_stop.assert_called_once()
        self.runtime.join.return_value = shutdown_result(1)
        self.assertEqual(self.controller.poll()[-1].kind, "shutdown_result")

    def test_agent_store_failure_identifies_configured_endpoint_without_exception_details(self):
        self.settings = AgentSettings(agent_name="Example", api_base_url="http://agents.example:9080/")
        readiness = self.start()
        error_type = type("AgentStoreError", (RuntimeError,), {})
        readiness.set_exception(error_type("private response or credential detail"))
        update = self.controller.poll()[0]
        self.assertEqual((update.kind, update.code), ("startup_failed", "startup_failed"))
        self.assertIn("http://agents.example:9080/api/v1/agents", update.message)
        self.assertIn("Content API URL", update.message)
        self.assertIn("Human connect does not change agent endpoints", update.message)
        self.assertNotIn("private response", update.message)

    def test_km_startup_failure_identifies_service_and_first_time_initialization(self):
        self.settings = AgentSettings(agent_name="Example", km_base_url="http://km.example:9081/")
        readiness = self.start()
        error_type = type("KmError", (RuntimeError,), {})
        readiness.set_exception(error_type("KM instance private-identity exists but is not a Som-Agentic-Player"))
        update = self.controller.poll()[0]
        self.assertEqual((update.kind, update.code), ("startup_failed", "startup_failed"))
        self.assertIn("http://km.example:9081", update.message)
        self.assertIn("Knowledge Machine URL", update.message)
        self.assertIn("create a missing player automatically", update.message)
        self.assertIn("before attempting creation", update.message)
        self.assertNotIn("private-identity", update.message)

    def test_parameterless_connect_is_a_tracked_library_operation(self):
        with self.assertRaises(AgentIntegrationError):
            self.controller.connect()
        self.start()
        self.runtime.connect.return_value = operation(1, "connect")
        self.assertIs(self.controller.connect(), self.runtime.connect.return_value)
        self.runtime.connect.assert_called_once_with(None)
        self.assertEqual(self.controller.pending_count, 1)

    def test_running_auth_endpoint_snapshot_does_not_change_with_later_settings(self):
        from dataclasses import replace

        self.settings = AgentSettings(agent_name="Example", auth_base_url="http://localhost:8169", connections_path="resources/connections.json")
        self.start()
        self.settings = replace(self.settings, auth_base_url="http://auth.example:8169")
        self.assertEqual(self.controller.auth_base_url, "http://localhost:8169")
        self.assertEqual(self.controller.connections_path, "resources/connections.json")

    def test_cancelled_and_base_exception_readiness_are_safe_ui_deliveries(self):
        readiness = self.start()
        readiness.set_exception(SystemExit("private startup detail"))
        updates = self.controller.poll()
        self.assertEqual(updates[0].kind, "startup_failed")
        self.assertIn("SystemExit", updates[0].message)
        self.assertNotIn("private startup detail", repr(updates))
        other = fake_runtime()
        other.start.return_value.cancel()
        controller = AgentRuntimeController(runtime_factory=lambda *args: other, config_factory=lambda mapping, **kwargs: mapping)
        controller.start(self.settings, self.directory.name)
        self.assertEqual(controller.poll()[0].kind, "startup_cancelled")

    def test_final_result_does_not_discard_unpolled_operation_completions(self):
        self.start()
        first, second = operation(1), operation(2)
        for future in (first, second):
            future.set_result(SimpleNamespace(message="Done.", operation="play", data={}))
        self.runtime.submit.side_effect = [first, second]
        self.controller.submit("play")
        self.controller.submit("play")
        self.controller.request_stop()
        self.runtime.join.return_value = shutdown_result()
        self.controller.poll(max_completions=1)
        self.assertFalse(self.controller.active)
        with self.assertRaises(AgentIntegrationError):
            self.start()
        self.assertEqual(self.controller.poll()[0].request_id, 2)
        self.assertEqual(self.controller.pending_count, 0)

