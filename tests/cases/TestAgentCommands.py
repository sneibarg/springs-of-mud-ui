import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.TerminalState import TerminalState
from ui.agent.AgentCommandHandler import AgentCommandHandler
from ui.agent.AgentRuntimeUpdate import AgentRuntimeUpdate



class TestAgentCommands(unittest.TestCase):
    def setUp(self):
        self.controller = Mock(generation=1, pending_count=0, status=None)
        self.controller.submit.return_value = SimpleNamespace(accepted=True, request_id=1, operation="play")
        self.controller.connect.return_value = SimpleNamespace(accepted=True, request_id=2, operation="connect")
        self.terminal = TerminalState(SimpleNamespace())
        self.start, self.stop = Mock(), Mock()
        self.handler = AgentCommandHandler(self.controller, self.terminal, Path.cwd(), start=self.start, stop=self.stop)

    def test_local_commands_and_library_connect_have_no_subprocess_or_human_route(self):
        for command in ("ui-help", "agent-start", "agent-stop", "agent-status", "agent-connect"):
            self.handler.dispatch(command)
        self.start.assert_called_once()
        self.stop.assert_called_once()
        self.controller.connect.assert_called_once_with()
        self.controller.submit.assert_not_called()

    def test_explore_forms_are_forwarded_with_safe_echo_and_documented_in_help(self):
        for command in ("explore", "explore on", "explore off", "explore cautious", "explore steady", "explore bold"):
            with self.subTest(command=command):
                self.handler.dispatch(command)
                self.controller.submit.assert_called_with(command)
                self.assertEqual(self.terminal.scrollback[-2], "> explore")
        self.handler.dispatch("ui-help")
        self.assertIn("explore [on|off|cautious|steady|bold]", "\n".join(self.terminal.scrollback))

    def test_runtime_grammar_is_forwarded_and_acceptance_is_only_queued(self):
        self.handler.dispatch("logon Example Agent")
        self.controller.submit.assert_called_once_with("logon Example Agent")
        self.assertEqual(tuple(self.terminal.scrollback), ("> logon", "Queued #1: play."))
        self.handler.render_update(AgentRuntimeUpdate(1, "operation_completed", "Operation completed.", request_id=1))
        self.handler.render_update(AgentRuntimeUpdate(1, "command_result", "Playing.", request_id=1))
        self.assertEqual(tuple(self.terminal.scrollback).count("Playing."), 1)
        self.assertNotIn("Operation completed.", self.terminal.scrollback)

    def test_evidence_forms_preserve_selectors_with_safe_echo_and_help(self):
        for command in ("evidence review", "evidence review 20", "evidence review Stream-AbC_1:42", "evidence discard Stream-AbC_1:42", "evidence discard all"):
            with self.subTest(command=command):
                self.handler.dispatch(command)
                self.controller.submit.assert_called_with(command)
                self.assertEqual(self.terminal.scrollback[-2], "> evidence")
        self.handler.dispatch("ui-help")
        help_text = "\n".join(self.terminal.scrollback)
        self.assertIn("evidence review [id|offset]", help_text)
        self.assertIn("evidence discard <id|all>", help_text)
        self.assertIn("KM acceptance is unchanged", help_text)

    def test_session_file_paths_use_install_directory_and_preserve_spaces(self):
        self.handler.dispatch("output file logs/agent session.txt")
        self.controller.submit.assert_called_with("output file " + str((Path.cwd() / "logs/agent session.txt").resolve()))
        self.handler.dispatch("output file")
        self.controller.submit.assert_called_with("output file " + str(Path.cwd() / "session.txt"))
        self.handler.dispatch("output file off")
        self.controller.submit.assert_called_with("output file off")
        count = self.controller.submit.call_count
        self.handler.dispatch("output file C:relative")
        self.assertEqual(self.controller.submit.call_count, count)

    def test_empty_control_characters_and_local_arguments_do_not_submit(self):
        for command in ("", "agent-start extra", "play\nidle"):
            self.handler.dispatch(command)
        self.start.assert_not_called()
        self.controller.submit.assert_not_called()

    def test_echo_and_failures_do_not_disclose_command_arguments(self):
        self.handler.dispatch("unknown private-token")
        self.assertNotIn("private-token", "\n".join(self.terminal.scrollback))
        self.assertIn("> [invalid command]", self.terminal.scrollback)
        self.handler.render_update(AgentRuntimeUpdate(1, "command_failed", "queue_full", retryable=True))
        self.assertIn("Retry is available.", self.terminal.scrollback[-1])

    def test_large_replies_are_bounded_and_stale_generations_are_ignored(self):
        self.handler.render_update(AgentRuntimeUpdate(0, "gameplay", "stale"))
        self.handler.render_update(AgentRuntimeUpdate(1, "command_result", "x" * 100000))
        self.assertNotIn("stale", self.terminal.scrollback)
        self.assertEqual(len(self.terminal.scrollback[0]), 8192)
        self.assertEqual(self.terminal.scrollback[-1], "[Display truncated]")

    def test_authentication_failures_explain_agent_connection_and_catalog_setup(self):
        for code, expected in (("not_authenticated", "In the agent pane"), ("connection_not_found", "shared UI connections catalog"), ("authentication_failed", "Authentication URL")):
            with self.subTest(code=code):
                self.handler.render_update(AgentRuntimeUpdate(1, "command_failed", "Agent operation failed: " + code, code=code))
                self.assertIn(expected, self.terminal.scrollback[-1])

    def test_auth_failure_and_status_show_worker_configuration_instead_of_disk_settings(self):
        self.controller.auth_base_url = "http://localhost:8169"
        self.controller.connections_path = "resources/connections.json"
        self.handler.render_update(AgentRuntimeUpdate(1, "command_failed", "Authentication failed.", code="authentication_failed"))
        self.assertIn("Running agent auth fallback: http://localhost:8169", self.terminal.scrollback[-1])
        self.assertIn("restart the UI", self.terminal.scrollback[-1])
        self.handler.show_status()
        self.assertIn("catalog: resources/connections.json", self.terminal.scrollback[-1])

    def test_shutdown_displays_independent_persistence_and_cleanup_outcomes(self):
        data = {"exit_code": 1, "cleanup_errors": ("checkpoint: OSError",), "persistence": {"km_export": {"status": "saved"}, "checkpoint": {"writes": 2, "error": "OSError"}}}
        self.handler.render_update(AgentRuntimeUpdate(1, "shutdown_result", "Stopped.", data=data))
        self.assertIn("KM export: saved", self.terminal.scrollback[-1])
        self.assertIn("checkpoints: 2", self.terminal.scrollback[-1])
        self.assertIn("checkpoint: OSError", self.terminal.scrollback[-1])

