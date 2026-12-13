import importlib.util
import json
import sys
import tempfile
import unittest
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.input.TextInput import TextInput
from component.input import Keys
from tests.mocks import MockKeySource
from ui.agent.AgentRuntimeController import AgentRuntimeController
from ui.agent.AgentSettings import AgentSettings
from ui.layout.DisplayMode import DisplayMode
from ui.layout.DisplayPreferences import DisplayPreferences

spec = importlib.util.spec_from_file_location("agent_integration_ui", Path(__file__).resolve().parents[2] / "src/ui/MudClientUI.py")
ui_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ui_module)


def runtime_stub():
    runtime = Mock()
    runtime.start.return_value = Future()
    runtime.status.return_value = SimpleNamespace(agent_name="Example", state="starting", mode="idle", logged_on=False, command_owner="runtime", dropped_events=0)
    runtime.poll_events.return_value = []
    runtime.join.return_value = None
    return runtime


def clean_result():
    return SimpleNamespace(exit_code=0, error=None, cleanup_errors=(), persistence={"km_export": {"status": "saved"}, "checkpoint": {"writes": 1}})



class TestAgentUIIntegration(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2])
        self.addCleanup(self.directory.cleanup)
        self.runtime = runtime_stub()
        self.factory = Mock(return_value=self.runtime)
        self.controller = AgentRuntimeController(runtime_factory=self.factory, config_factory=lambda mapping, **kwargs: mapping)
        self.app = Mock()
        self.requests = []
        self.runtime.submit.side_effect = self.operation

    def operation(self, command):
        future = Future()
        future.request_id = len(self.requests) + 1
        future.operation = command.split()[0]
        future.accepted = True
        self.requests.append(future)
        return future

    def build_ui(self, second_controller=None):
        with patch.object(ui_module, "AgentRuntimeController", side_effect=[self.controller, second_controller or AgentRuntimeController()]), patch.object(ui_module, "MudClientApp", return_value=self.app), patch.object(ui_module, "TextInput", side_effect=lambda **kwargs: TextInput(clipboard=Mock(), keys=MockKeySource())), patch.object(ui_module.MudClientUI, "_finish_shutdown"):
            return ui_module.MudClientUI(install_dir=self.directory.name)

    def start_pair(self):
        second_runtime = runtime_stub()
        controller = AgentRuntimeController(runtime_factory=lambda *args: second_runtime, config_factory=lambda mapping, **kwargs: mapping)
        ui = self.build_ui(controller)
        self.start_agent(ui)
        ui.agents["agent2"].settings_pane.settings = AgentSettings(agent_name="Second")
        ui.start_agent("agent2")
        second_runtime.start.return_value.set_result(None)
        ui._poll_sessions()
        return ui, second_runtime

    def test_two_agent_mode_restores_without_starting_and_mounts_only_agent_inputs(self):
        DisplayPreferences(DisplayMode.AGENT_AGENT, 0.4).save(self.directory.name)
        ui = self.build_ui()
        self.assertEqual(ui.layout.mode, DisplayMode.AGENT_AGENT)
        self.assertEqual((ui.agent_bounds.w, ui.agent2_bounds.w, ui.layout.w), (262, 394, 657))
        self.assertEqual(ui.terminal_focus.focused, "agent")
        components = [call.args[0] for call in self.app.add.call_args_list]
        panes = [component for component in components if type(component).__name__ == "TextPane"]
        inputs = [component for component in components if type(component).__name__ == "InputCommand"]
        self.assertEqual([pane.terminal for pane in panes], [ui.agent_terminal, ui.agents["agent2"].terminal])
        self.assertEqual([component.terminal for component in inputs], [pane.terminal for pane in panes])
        self.assertFalse(any(type(component).__name__ == "GameWorld" for component in components))
        self.factory.assert_not_called()
        self.assertFalse(any(session.controller.active for session in ui.agents.values()))

    def test_both_agents_route_commands_and_hidden_events_independently(self):
        ui, second_runtime = self.start_pair()
        second = ui.agents["agent2"]
        second_future = Future()
        second_future.request_id, second_future.operation, second_future.accepted = 1, "play", True
        second_runtime.submit.return_value = second_future
        ui.agent_commands.dispatch("play")
        second.commands.dispatch("play")
        self.assertEqual(self.requests[-1].request_id, second_future.request_id)
        self.requests[-1].set_result(SimpleNamespace(operation="play", message="First playing.", data={}))
        second_future.set_result(SimpleNamespace(operation="play", message="Second playing.", data={}))
        ui.set_display_mode(DisplayMode.HUMAN_TEXT)
        ui._poll_sessions()
        self.assertIn("First playing.", ui.agent_terminal.scrollback)
        self.assertNotIn("Second playing.", ui.agent_terminal.scrollback)
        self.assertIn("Second playing.", second.terminal.scrollback)
        self.assertNotIn("First playing.", second.terminal.scrollback)
        self.assertNotIn("Second playing.", ui.human_terminal.scrollback)
        ui.set_display_mode(DisplayMode.AGENT_AGENT)
        ui.stop_agent("agent2")
        second_runtime.request_stop.assert_called_once()
        self.runtime.request_stop.assert_not_called()
        self.assertEqual(ui.layout.mode, DisplayMode.AGENT_AGENT)

    def test_bootstrap_options_route_to_each_agent_and_complete_once_while_hidden(self):
        ui, second_runtime = self.start_pair()
        second = ui.agents["agent2"]
        second_future = Future()
        second_future.request_id, second_future.operation, second_future.accepted = 1, "bootstrap", True
        second_runtime.submit.return_value = second_future
        human = Mock()
        human.poll_line.return_value = None
        ui._telnet = human
        before = tuple(ui.human_terminal.scrollback)
        self.runtime.status.return_value.mode = "play"
        ui.agent_commands.dispatch("bootstrap commands")
        second.commands.dispatch("bootstrap items")
        self.runtime.submit.assert_called_once_with("bootstrap commands")
        second_runtime.submit.assert_called_once_with("bootstrap items")
        first_future = self.requests[-1]
        self.assertEqual(first_future.request_id, second_future.request_id)
        first_future.set_result(SimpleNamespace(operation="bootstrap", message="First bootstrap refresh completed.", data={"bootstrap": {"status": "complete"}}))
        second_future.set_result(SimpleNamespace(operation="bootstrap", message="Second bootstrap refresh completed.", data={"bootstrap": {"status": "incomplete"}}))
        self.runtime.poll_events.return_value = [SimpleNamespace(kind="operation_completed", message="Operation completed.", request_id=first_future.request_id, operation="bootstrap", code=None, data={})]
        ui.set_display_mode(DisplayMode.HUMAN_TEXT)
        ui._poll_sessions()
        ui._poll_sessions()
        self.assertEqual(tuple(ui.agent_terminal.scrollback).count("First bootstrap refresh completed."), 1)
        self.assertEqual(tuple(second.terminal.scrollback).count("Second bootstrap refresh completed."), 1)
        self.assertNotIn("Second bootstrap refresh completed.", ui.agent_terminal.scrollback)
        self.assertNotIn("First bootstrap refresh completed.", second.terminal.scrollback)
        self.assertNotIn("Operation completed.", ui.agent_terminal.scrollback)
        self.assertEqual(tuple(ui.human_terminal.scrollback), before)
        human.send_line.assert_not_called()
        self.assertEqual(self.controller.status.mode, "play")
        self.assertEqual(second.controller.status.mode, "idle")

    def test_invalid_bootstrap_options_surface_runtime_rejection(self):
        ui = self.build_ui()
        self.start_agent(ui)
        for command in ("bootstrap unknown", "bootstrap areas extra"):
            with self.subTest(command=command):
                future = Future()
                future.request_id, future.operation, future.accepted = 100, "invalid", False
                error = ValueError("private argument details")
                error.code, error.retryable = "invalid_command", False
                future.set_exception(error)
                self.runtime.submit.side_effect = None
                self.runtime.submit.return_value = future
                ui.agent_commands.dispatch(command)
                self.runtime.submit.assert_called_with(command)
                self.assertEqual(self.controller.pending_count, 1)
                ui._poll_sessions()
                self.assertEqual(self.controller.pending_count, 0)
                self.assertEqual(ui.agent_terminal.scrollback[-1], "Agent operation failed: invalid_command.")
                self.assertNotIn("private argument details", "\n".join(ui.agent_terminal.scrollback))

    def test_both_agents_preserve_drafts_focus_and_history_across_modes(self):
        ui = self.build_ui()
        ui.set_display_mode(DisplayMode.AGENT_AGENT)
        terminals = [ui.human_terminal, ui.agent_terminal, ui.agents["agent2"].terminal]
        for index, terminal in enumerate(terminals):
            terminal.text_input.buf = f"draft {index}"
            terminal.append_text(f"transcript {index}")
        ui.terminal_focus.focused = "agent2"
        ui.set_agent_fraction(0.6)
        self.assertEqual(ui.terminal_focus.focused, "agent2")
        ui.set_display_mode(DisplayMode.HUMAN_AGENT)
        self.assertEqual(ui.terminal_focus.focused, "human")
        ui.set_display_mode(DisplayMode.AGENT_AGENT)
        self.assertEqual(ui.terminal_focus.focused, "agent")
        self.assertEqual([terminal.text_input.buf for terminal in terminals], [f"draft {index}" for index in range(3)])
        for index, terminal in enumerate(terminals):
            self.assertIn(f"transcript {index}", terminal.scrollback)
        self.assertEqual(len({id(terminal.text_input) for terminal in terminals}), 3)

    def test_second_agent_settings_are_independent_and_modal_gated(self):
        ui = self.build_ui()
        first, second = ui.agent_settings, ui.agents["agent2"].settings_pane
        first.models["agent_name"].value = "First"
        second.models["agent_name"].value = "Second"
        self.assertTrue(first.save())
        self.assertTrue(second.save())
        self.assertEqual(AgentSettings.load(self.directory.name).agent_name, "First")
        self.assertEqual(AgentSettings.load(self.directory.name, slot="agent2").agent_name, "Second")
        restored = self.build_ui()
        self.assertEqual(restored.agents["agent2"].settings_pane.settings.agent_name, "Second")
        ui.show_agent_settings("agent2")
        self.assertIn(second, ui.gate.modals)
        overlay = next(call.args[0] for call in self.app.add.call_args_list if type(call.args[0]).__name__ == "UIOverlay")
        self.assertIn(second, overlay.modals())
        self.assertTrue(second.visible)
        self.assertFalse(first.visible)

    def test_two_agent_shutdown_waits_for_both_and_reports_second_failure(self):
        ui, second_runtime = self.start_pair()
        ui.close_app()
        self.runtime.request_stop.assert_called_once()
        second_runtime.request_stop.assert_called_once()
        self.runtime.join.return_value = clean_result()
        ui._poll_sessions()
        self.assertFalse(ui.shutdown.finished)
        self.app.driver.quit.assert_not_called()
        result = clean_result()
        result.exit_code, result.error = 1, "OSError"
        second_runtime.join.return_value = result
        with self.assertLogs("ui.ClientShutdown", level="ERROR"):
            ui._poll_sessions()
        self.assertTrue(ui.shutdown.finished)
        self.assertEqual(ui.shutdown.exit_code, 1)
        self.app.driver.quit.assert_called_once()

    def test_character_guards_include_other_agent_pending_requests_and_hidden_human(self):
        ui, second_runtime = self.start_pair()
        second = ui.agents["agent2"]
        ui.agent_commands.dispatch("logon Shared")
        second.commands.dispatch("logon shared")
        second_runtime.submit.assert_not_called()
        self.assertIn("other agent pane", second.terminal.scrollback[-1])
        self.requests[-1].cancel()
        ui._poll_sessions()
        ui._human_character_name = "Human"
        second.commands.dispatch("logon human")
        self.assertIn("human pane", second.terminal.scrollback[-1])
        second.logon_requests[1] = "Second"
        ui._auth_data = SimpleNamespace(playerCharacterList=[])
        ui.handle_command("logon Second")
        self.assertIn("already selected by the agent", ui.human_terminal.scrollback[-1])

    def test_same_agent_definition_cannot_start_twice(self):
        ui = self.build_ui()
        self.start_agent(ui)
        ui.agents["agent2"].settings_pane.settings = AgentSettings(agent_name="example")
        ui.start_agent("agent2")
        self.assertFalse(ui.agents["agent2"].controller.active)
        self.assertIn("already running", ui.agents["agent2"].terminal.scrollback[-1])

    def test_two_agent_click_tab_and_modal_frames_isolate_keyboard_input(self):
        ui = self.build_ui()
        self.app.add.reset_mock()
        ui.set_display_mode(DisplayMode.AGENT_AGENT)
        components = [call.args[0] for call in self.app.add.call_args_list]
        handlers = [component for component in components if type(component).__name__ == "InputCommand"]
        keys = MockKeySource()
        ui.terminal_focus.keys = keys
        for session in ui.agents.values():
            session.terminal.text_input.keys = keys
        ui.human_terminal.text_input.keys = keys
        ctx = SimpleNamespace(input=SimpleNamespace(mx=ui.agent2_bounds.x + 5, my=ui.layout.h - 5, click=True), input_consumed=False)
        keys.press_key(Keys.KEY_A)
        ui.terminal_focus.update(ctx)
        for handler in handlers:
            handler.update(ctx)
        self.assertEqual(ui.terminal_focus.focused, "agent2")
        self.assertEqual(ui.agents["agent2"].terminal.text_input.buf, "a")
        self.assertEqual(ui.agent_terminal.text_input.buf, "")
        self.assertEqual(ui.human_terminal.text_input.buf, "")
        keys.clear_all()
        keys.press_key(Keys.KEY_TAB)
        keys.press_key(Keys.KEY_RETURN)
        ctx.input.click = False
        ui.terminal_focus.update(ctx)
        for handler in handlers:
            handler.update(ctx)
        self.assertEqual(ui.terminal_focus.focused, "agent")
        self.assertFalse(ui.agents["agent2"].terminal.text_input.history)
        ui.show_agent_settings("agent2")
        keys.clear_all()
        keys.press_key(Keys.KEY_B)
        ctx.input_consumed = False
        for handler in handlers:
            handler.update(ctx)
        self.assertEqual(ui.agent_terminal.text_input.buf, "")

    def test_display_settings_apply_to_both_agents_and_output_defaults_are_separate(self):
        ui, second_runtime = self.start_pair()
        ui.apply_display_settings(70, 18, 2, 8, scroll_buffer=20)
        for terminal in (ui.human_terminal, *(session.terminal for session in ui.agents.values())):
            self.assertEqual((terminal.chars_per_line, terminal.visible_lines, terminal.font_scale, terminal.line_spacing, terminal.scrollback.maxlen), (70, 18, 2, 8, 20))
        ui.agent_commands.dispatch("output file")
        ui.agents["agent2"].commands.dispatch("output file")
        self.runtime.submit.assert_called_with("output file " + str(Path(self.directory.name) / "session.txt"))
        second_runtime.submit.assert_called_with("output file " + str(Path(self.directory.name) / "session-agent2.txt"))

    def start_agent(self, ui):
        ui.agent_settings.settings = AgentSettings(agent_name="Example", connections_path="resources/connections.json")
        ui.start_agent()
        self.runtime.start.return_value.set_result(None)
        self.runtime.status.return_value.state = "running"
        ui._poll_sessions()

    def test_restore_mode_before_driver_setup_without_starting_an_agent(self):
        DisplayPreferences(DisplayMode.HUMAN_AGENT, 0.6).save(self.directory.name)
        ui = self.build_ui()
        self.assertEqual(ui.layout.mode, DisplayMode.HUMAN_AGENT)
        self.assertEqual((ui.layout.agent_w, ui.layout.w), (393, 657))
        self.factory.assert_not_called()
        self.assertFalse(ui._agent_stop_item.enabled)
        self.assertIn(ui.agent_settings, ui.gate.modals)
        self.assertIn("AGENT", ui._agent_header())

    def test_settings_save_preserves_mode_and_split_and_restarts_remain_explicit(self):
        ui = self.build_ui()
        ui.set_display_mode(DisplayMode.HUMAN_AGENT)
        ui.set_agent_fraction(0.4)
        ui.display_settings._save_settings()
        saved = DisplayPreferences.load(self.directory.name)
        self.assertEqual((saved.display_mode, saved.agent_fraction), (DisplayMode.HUMAN_AGENT, 0.4))
        restored = self.build_ui()
        self.assertEqual(restored.layout.agent_w, 262)
        self.factory.assert_not_called()

    def test_hidden_runtime_is_polled_and_replies_gameplay_and_human_lines_stay_separate(self):
        ui = self.build_ui()
        self.start_agent(ui)
        self.assertFalse(ui._agent_start_item.enabled)
        self.assertEqual(ui._agent_menu.label, "Agent*")
        ui._handle_agent_command("play")
        self.requests[-1].set_result(SimpleNamespace(operation="play", message="Playing.", data={"status": {"mode": "play"}}))
        event = SimpleNamespace(sequence=1, kind="gameplay", message="\tAgent room", request_id=None, operation=None, code=None, data={})
        self.runtime.poll_events.side_effect = [[event], []]
        ui.set_display_mode(DisplayMode.HUMAN_TEXT)
        human = Mock()
        human.poll_line.side_effect = ["Human room", None, None]
        ui._telnet = human
        ui._status_messages.put("Human status")
        ui._poll_sessions()
        self.assertIn("Playing.", ui.agent_terminal.scrollback)
        self.assertIn("\tAgent room", ui.agent_terminal.scrollback)
        self.assertNotIn("Human room", ui.agent_terminal.scrollback)
        self.assertIn("Human room", ui.human_terminal.scrollback)
        self.assertNotIn("Playing.", ui.human_terminal.scrollback)
        ui.stop_agent()
        human.close.assert_not_called()
        self.runtime.status.return_value.state = "stopped"
        self.runtime.join.return_value = clean_result()
        ui._poll_sessions()
        human.close.assert_not_called()
        self.assertEqual(ui._agent_menu.label, "Agent")
        self.assertTrue(ui._agent_start_item.enabled)

    def test_stop_then_restart_creates_a_new_runtime_and_resets_request_generation(self):
        ui = self.build_ui()
        self.start_agent(ui)
        ui.stop_agent()
        self.runtime.join.return_value = clean_result()
        ui._poll_sessions()
        next_runtime = runtime_stub()
        self.factory.return_value = next_runtime
        ui.start_agent()
        self.assertEqual(self.factory.call_count, 2)
        self.assertEqual(self.controller.generation, 2)
        next_runtime.start.assert_called_once()

    def test_start_passes_human_catalog_to_runtime_instead_of_separate_agent_path(self):
        ui = self.build_ui()
        ui.agent_settings.settings = AgentSettings(agent_name="Example", connections_path="other/connections.json")
        ui.start_agent()
        expected = str(Path(self.directory.name) / "resources" / "connections.json")
        runtime_config = self.factory.call_args.args[1]
        self.assertEqual(ui.connection_settings.connections_path, expected)
        self.assertEqual(runtime_config["connections"]["path"], expected)
        self.assertEqual(ui._agent_settings_in_use.connections_path, expected)

    def test_explore_stays_in_agent_pane_and_renders_one_completion(self):
        ui = self.build_ui()
        self.start_agent(ui)
        human = Mock()
        human.poll_line.return_value = None
        ui._telnet = human
        before = tuple(ui.human_terminal.scrollback)
        ui._handle_agent_command("explore bold")
        future = self.requests[-1]
        self.assertEqual(future.operation, "explore")
        reply = "Explore on. Risk bold."
        future.set_result(SimpleNamespace(operation="explore", message=reply, data={"explore": {"enabled": True, "risk": "bold"}}))
        self.runtime.poll_events.side_effect = [[SimpleNamespace(kind="operation_completed", message="Operation completed.", request_id=future.request_id, operation="explore", code=None, data={})], []]
        ui._poll_sessions()
        ui._poll_sessions()
        self.assertEqual(tuple(ui.agent_terminal.scrollback).count(reply), 1)
        self.assertNotIn("Operation completed.", ui.agent_terminal.scrollback)
        self.assertEqual(tuple(ui.human_terminal.scrollback), before)
        human.send_line.assert_not_called()
        self.assertEqual(self.controller.status.mode, "idle")

    def test_evidence_review_and_discard_stay_in_agent_pane_and_render_once(self):
        ui = self.build_ui()
        self.start_agent(ui)
        human = Mock()
        human.poll_line.return_value = None
        ui._telnet = human
        before = tuple(ui.human_terminal.scrollback)
        cases = (("evidence review", '{"pending_review": 1, "items": [{"id": "Stream-AbC:1"}]}'), ("evidence review Stream-AbC:1", '{\n  "id": "Stream-AbC:1",\n  "frame_lines": ["  preserved text  ", ""]\n}'), ("evidence discard Stream-AbC:1", "Discarded 1 review evidence records. KM acceptance is unchanged."), ("evidence discard all", "No matching evidence in the review queue."))
        for command, reply in cases:
            with self.subTest(command=command):
                ui._handle_agent_command(command)
                self.runtime.submit.assert_called_with(command)
                future = self.requests[-1]
                self.assertEqual(future.operation, "evidence")
                future.set_result(SimpleNamespace(operation="evidence", message=reply, data={}))
                self.runtime.poll_events.side_effect = [[SimpleNamespace(kind="operation_completed", message="Operation completed.", request_id=future.request_id, operation="evidence", code=None, data={})], []]
                ui._poll_sessions()
                ui._poll_sessions()
                self.assertEqual("\n".join(ui.agent_terminal.scrollback).count(reply), 1)
        self.assertNotIn("Operation completed.", ui.agent_terminal.scrollback)
        self.assertEqual(tuple(ui.human_terminal.scrollback), before)
        human.send_line.assert_not_called()
        self.assertEqual(self.controller.status.mode, "idle")

    def test_close_keeps_polling_until_join_finishes_and_closes_human_once(self):
        ui = self.build_ui()
        self.start_agent(ui)
        human = Mock()
        human.poll_line.return_value = None
        ui._telnet = human
        ui.close_app()
        ui.close_app()
        ui._poll_sessions()
        self.assertFalse(ui.shutdown.finished)
        human.close.assert_not_called()
        self.runtime.request_stop.assert_called_once()
        self.runtime.join.return_value = clean_result()
        ui._poll_sessions()
        ui._poll_sessions()
        human.close.assert_called_once()
        self.app.driver.quit.assert_called_once()
        self.assertTrue(ui.shutdown.finished)

    def test_native_close_finally_waits_and_does_not_quit_window_twice(self):
        ui = self.build_ui()
        self.start_agent(ui)
        self.runtime.join.side_effect = [None, clean_result()]
        with patch.object(ui_module.time, "sleep"):
            ui._finish_shutdown()
        self.assertTrue(ui.shutdown.finished)
        self.runtime.request_stop.assert_called_once()
        self.app.driver.quit.assert_not_called()
        ui._finish_shutdown()
        self.runtime.request_stop.assert_called_once()

    def test_known_human_character_blocks_agent_logon_and_pending_agent_logon_blocks_human(self):
        ui = self.build_ui()
        self.start_agent(ui)
        ui._human_character_name = "Human"
        ui._handle_agent_command("logon human")
        self.runtime.submit.assert_not_called()
        ui._handle_agent_command("logon Agent")
        self.assertEqual(ui._agent_logon_requests, {1: "Agent"})
        ui._auth_data = SimpleNamespace(playerCharacterList=[])
        ui.handle_command("logon Agent")
        self.assertIn("already selected by the agent", ui.human_terminal.scrollback[-1])
        self.assertIsNone(ui._telnet)
        self.requests[-1].cancel()
        ui._poll_sessions()
        self.assertFalse(ui._agent_logon_requests)

    def test_human_ui_list_shows_authenticated_characters_before_telnet_logon(self):
        ui = self.build_ui()
        ui._auth_data = SimpleNamespace(playerCharacterList=[SimpleNamespace(name="Example", level=3, race="human", character_class="warrior")])
        ui.handle_command("ui-list")
        self.assertIn("Available characters:", ui.human_terminal.scrollback)
        self.assertIn("- Example (Level 3 human warrior)", ui.human_terminal.scrollback)
        self.assertIsNone(ui._telnet)

    def test_content_api_failure_does_not_misreport_successful_authentication(self):
        from requests import ConnectionError

        ui = self.build_ui()
        profile = {"name": "ExampleProfile", "server_url": "http://localhost:8169", "api_port": "9080", "account_name": "example-account", "password": "dGVzdC1vbmx5", "telnet_host": "localhost", "telnet_port": "6969"}
        catalog = Path(ui.connection_settings.connections_path)
        catalog.write_text(json.dumps([profile]), encoding="utf-8")
        character = SimpleNamespace(id="character-id", name="Example", level=1, race="human", character_class="warrior")
        auth = SimpleNamespace(id="account-id", firstName="Example", lastName="Player", accountName="example-account", playerCharacterList=[character])
        ui.connection_settings.auth_client.login = Mock(return_value=auth)
        with patch.object(ui_module.CharacterClient, "fetch_content", side_effect=ConnectionError("private detail")):
            ui.handle_command("connect ExampleProfile")
            ui.handle_command("create-char start")
        transcript = "\n".join(ui.human_terminal.scrollback)
        self.assertIn("Connected using saved connection 'ExampleProfile'", transcript)
        self.assertIn("Character creation data could not load", transcript)
        self.assertNotIn("Connect failed", transcript)
        self.assertNotIn("private detail", transcript)
        self.assertIs(ui._auth_data, auth)
        self.assertIsNone(ui._character_creation)
        ui.handle_command("ui-list")
        self.assertIn("- Example (Level 1 human warrior)", ui.human_terminal.scrollback)
        telnet = Mock()
        with patch.object(ui, "_ensure_telnet", return_value=telnet):
            ui.handle_command("logon Example")
        payload = json.loads(telnet.send_line.call_args.args[0].removeprefix("logon "))
        self.assertEqual(payload, {"accountId": "account-id", "characterId": "character-id", "characterName": "Example"})

    def test_human_ui_list_requires_authentication_and_preserves_game_list(self):
        ui = self.build_ui()
        ui.handle_command("ui-list")
        self.assertIn("Please authenticate first", ui.human_terminal.scrollback[-1])
        ui._auth_data = SimpleNamespace(playerCharacterList=[])
        human = Mock(connected=True)
        ui._telnet = human
        ui.handle_command("list")
        human.send_line.assert_called_once_with("list")
        ui.handle_command("ui-list")
        human.send_line.assert_called_once_with("list")

    def test_human_help_advertises_ui_list_and_offline_list_stays_a_game_command(self):
        ui = self.build_ui()
        ui.handle_command("ui-help")
        help_line = next(line for line in ui.human_terminal.scrollback if line.startswith("Commands:"))
        self.assertIn(", ui-list,", help_line)
        self.assertNotIn(", list,", help_line)
        ui.handle_command("list")
        self.assertIn("Not connected to telnet session", ui.human_terminal.scrollback[-1])

    def test_small_supported_canvas_can_still_open_agent_settings(self):
        path = DisplayPreferences.path(self.directory.name)
        path.parent.mkdir()
        path.write_text(json.dumps({"game_pane_width": 100, "text_pane_width": 160, "window_height": 200}), encoding="utf-8")
        ui = self.build_ui()
        ui.show_agent_settings()
        self.assertTrue(ui.agent_settings.visible)
        self.assertEqual((ui.agent_settings.width, ui.agent_settings.height), (241, 180))

    def test_missing_optional_package_start_error_is_shown_without_damaging_human_session(self):
        ui = self.build_ui()
        ui.agent_settings.settings = AgentSettings(agent_name="Example")
        self.controller._config_factory = None
        with patch("ui.agent.AgentSettings.load_agent_api", side_effect=ui_module.AgentIntegrationError("dependency_unavailable", "Install optional agent dependencies.")):
            ui.start_agent()
        self.assertIn("Install optional agent dependencies.", ui.agent_terminal.scrollback)
        self.assertFalse(self.controller.active)
        self.assertFalse(ui.shutdown.closing)

    def test_app_loop_exception_still_stops_and_joins_started_agent(self):
        def make_app(**kwargs):
            ui = kwargs["poll_callback"].__self__
            def run():
                ui.agent_settings.settings = AgentSettings(agent_name="Example")
                ui.start_agent()
                raise RuntimeError("render failed")
            self.app.run.side_effect = run
            return self.app
        self.runtime.join.return_value = clean_result()
        with patch.object(ui_module, "AgentRuntimeController", side_effect=[self.controller, AgentRuntimeController()]), patch.object(ui_module, "MudClientApp", side_effect=make_app), patch.object(ui_module, "TextInput", side_effect=lambda **kwargs: TextInput(clipboard=Mock(), keys=MockKeySource())):
            with self.assertRaisesRegex(RuntimeError, "render failed"):
                ui_module.MudClientUI(install_dir=self.directory.name)
        self.runtime.request_stop.assert_called_once()
        self.runtime.join.assert_called_with(timeout=0)

    def test_keyboard_interrupt_returns_after_cleanup_and_keeps_shutdown_exit_code(self):
        self.app.run.side_effect = KeyboardInterrupt()
        with patch.object(ui_module, "AgentRuntimeController", side_effect=[self.controller, AgentRuntimeController()]), patch.object(ui_module, "MudClientApp", return_value=self.app), patch.object(ui_module, "TextInput", side_effect=lambda **kwargs: TextInput(clipboard=Mock(), keys=MockKeySource())):
            ui = ui_module.MudClientUI(install_dir=self.directory.name)
        self.assertTrue(ui.shutdown.finished)
        self.assertEqual(ui.shutdown.exit_code, 0)

