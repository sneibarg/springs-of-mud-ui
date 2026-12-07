from tests.mocks.FakeApp import FakeApp
import unittest
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

sys.modules.setdefault( "pyxel", SimpleNamespace( init=lambda *args, **kwargs: None, mouse=lambda *args, **kwargs: None, btn=lambda *args, **kwargs: False, btnp=lambda *args, **kwargs: False, cls=lambda *args, **kwargs: None, run=lambda *args, **kwargs: None, quit=lambda *args, **kwargs: None, rect=lambda *args, **kwargs: None, rectb=lambda *args, **kwargs: None, text=lambda *args, **kwargs: None, blt=lambda *args, **kwargs: None, clip=lambda *args, **kwargs: None, mouse_x=0, mouse_y=0, mouse_wheel=0, frame_count=0, MOUSE_BUTTON_LEFT=0))

from ui.layout import Layout
from component.app.TerminalState import TerminalState
from component.app.TerminalFocus import TerminalFocus
from component.geometry.Rect import Rect
from ui.layout.DisplayMode import DisplayMode
from ui.layout.DisplayPreferences import DisplayPreferences
from ui.agent.AgentRuntimeController import AgentRuntimeController
from ui.agent.AgentCommandHandler import AgentCommandHandler
from ui.agent.AgentSession import AgentSession

spec = importlib.util.spec_from_file_location( "mud_client_ui_module", Path(__file__).resolve().parents[2] / "src" / "ui" / "MudClientUI.py")
mud_client_ui_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mud_client_ui_module)
MudClientUI = mud_client_ui_module.MudClientUI





class TestMudClientUIToggle(unittest.TestCase):
    def _build_ui(self) -> MudClientUI:
        ui = MudClientUI.__new__(MudClientUI)
        ui.layout = Layout(game_w=256, ui_w=400, h=400, game_h=400, gutter=1)
        ui.agents = {slot: AgentSession(AgentRuntimeController(), TerminalState(text_input=SimpleNamespace(buf="agent draft", max_len=2000))) for slot in ("agent", "agent2")}
        ui.human_terminal = TerminalState(text_input=SimpleNamespace(buf="human draft", max_len=2000))
        ui.agent_terminal = TerminalState(text_input=SimpleNamespace(buf="agent draft", max_len=2000))
        ui.display_preferences = DisplayPreferences()
        ui._save_display_preferences = Mock()
        ui.agent_settings = None
        ui.agent_controller = AgentRuntimeController()
        ui.shutdown = SimpleNamespace(closing=False)
        ui.agent_commands = AgentCommandHandler(ui.agent_controller, ui.agent_terminal, Path.cwd(), start=Mock(), stop=Mock())
        ui.human_bounds = Rect(ui.layout.ui_x, 10, ui.layout.ui_w, ui.layout.h - 10)
        ui.agent_bounds = Rect(0, 10, 0, ui.layout.h - 10)
        ui.agent2_bounds = Rect(0, 10, 0, ui.layout.h - 10)
        ui.terminal_focus = TerminalFocus(keys=Mock())
        ui._canvas_width = ui.layout.w
        ui._configured_game_w = 256
        ui._configured_ui_w = 400
        ui._configured_gutter = 1
        ui._show_graphics = True
        ui.menu_bar = SimpleNamespace(width=ui.layout.w)
        ui.app = FakeApp()
        ui.gate = SimpleNamespace()
        ui.message_dialog = SimpleNamespace()
        ui.connection_settings = SimpleNamespace()
        ui.display_settings = SimpleNamespace()
        ui._toggle_graphics_menu_item = SimpleNamespace(label="Hide Graphics")
        ui.handle_command = lambda cmd: None
        ui.logged = []
        ui.log = ui.logged.append
        ui._refresh_render_mode_layout()
        return ui

    def test_refresh_render_mode_layout_expands_text_pane_without_graphics(self):
        ui = self._build_ui()

        ui._show_graphics = False
        ui._refresh_render_mode_layout()

        self.assertEqual(ui.layout.game_w, 0)
        self.assertEqual(ui.layout.ui_w, 657)
        self.assertEqual(ui.layout.gutter, 0)
        self.assertEqual(ui.menu_bar.width, 657)

        ui._show_graphics = True
        ui._refresh_render_mode_layout()

        self.assertEqual(ui.layout.game_w, 256)
        self.assertEqual(ui.layout.ui_w, 400)
        self.assertEqual(ui.layout.gutter, 1)
        self.assertEqual(ui.menu_bar.width, 657)

    def test_toggle_graphics_remounts_components_and_updates_menu_label(self):
        ui = self._build_ui()

        ui._mount_components()
        initial_types = [type(component).__name__ for component in ui.app.components]
        self.assertIn("GameWorld", initial_types)
        self.assertIn("Divider", initial_types)

        ui.toggle_graphics()

        toggled_types = [type(component).__name__ for component in ui.app.components]
        self.assertNotIn("GameWorld", toggled_types)
        self.assertNotIn("Divider", toggled_types)
        self.assertEqual(ui._toggle_graphics_menu_item.label, "Show Graphics")
        self.assertEqual(ui.logged[-1], "Graphics disabled. Telnet client is now the only rendered pane.")

        ui.toggle_graphics()

        restored_types = [type(component).__name__ for component in ui.app.components]
        self.assertIn("GameWorld", restored_types)
        self.assertIn("Divider", restored_types)
        self.assertEqual(ui._toggle_graphics_menu_item.label, "Hide Graphics")
        self.assertEqual(ui.logged[-1], "Graphics enabled. Game board restored.")

    def test_remount_retains_human_terminal_draft_history_and_bound_rectangle(self):
        ui = self._build_ui()
        terminal = ui.human_terminal
        terminal.append_text("preserved transcript")
        terminal.scroll_offset = 1
        ui._mount_components()
        ui.toggle_graphics()
        pane = next(component for component in ui.app.components if type(component).__name__ == "TextPane")
        command = next(component for component in ui.app.components if type(component).__name__ == "InputCommand")
        self.assertIs(pane.terminal, terminal)
        self.assertIs(command.terminal, terminal)
        self.assertEqual(ui.text_input.buf, "human draft")
        self.assertEqual(tuple(ui.scrollback), ("preserved transcript",))
        self.assertEqual((pane.rect.x, pane.rect.w), (0, 657))

    def test_settings_update_shared_terminal_and_existing_pane_while_graphics_hidden(self):
        ui = self._build_ui()
        ui.toggle_graphics()
        pane = next(component for component in ui.app.components if type(component).__name__ == "TextPane")
        ui.apply_display_settings(72, 18, 2, 8, window_height=420, scroll_buffer=10, game_pane_width=300, text_pane_width=500)
        self.assertIs(pane.terminal, ui.human_terminal)
        self.assertIs(pane.rect, ui.human_bounds)
        self.assertEqual((pane.rect.x, pane.rect.w, pane.rect.h), (0, 657, 390))
        self.assertEqual(ui.layout.game_w, 0)
        self.assertEqual((ui.chars_per_line, ui.visible_lines, ui.font_scale, ui.line_spacing), (72, 18, 2, 8))
        self.assertEqual(ui.scrollback.maxlen, 10)
        MudClientUI.log(ui, "abcdefgh\n\t\n")
        self.assertEqual(tuple(ui.scrollback), ("abcdefgh", "\t"))

    def test_startup_and_display_settings_callback_use_the_same_human_terminal(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            resources = Path(directory) / "resources"
            resources.mkdir()
            (resources / "display_settings.json").write_text(json.dumps({"chars_per_line": 80, "game_pane_width": 256, "text_pane_width": 400}), encoding="utf-8")
            editor = SimpleNamespace(buf="retained", max_len=2000, clipboard=Mock())
            with patch.object(mud_client_ui_module, "TextInput", return_value=editor), patch.object(mud_client_ui_module, "MudClientApp", return_value=Mock()) as app_factory:
                ui = MudClientUI(install_dir=directory)
            arguments = app_factory.call_args.kwargs
            self.assertIs(arguments["terminals"]["human"], ui.human_terminal)
            self.assertIs(ui.text_input, editor)
            self.assertEqual(ui.human_terminal.chars_per_line, 80)
            ui.display_settings._last_ctx = SimpleNamespace(apply_display_settings=arguments["apply_display_settings"])
            ui.display_settings.f_chars.value = "60"
            ui.display_settings._apply_settings()
            self.assertEqual(ui.human_terminal.chars_per_line, 60)
            ui.app.run.assert_called_once()

    def test_agent_mode_has_two_terminals_and_one_divider_with_no_graphics(self):
        ui = self._build_ui()
        human, agent = ui.human_terminal, ui.agent_terminal
        ui.set_display_mode(DisplayMode.HUMAN_AGENT)
        panes = [component for component in ui.app.components if type(component).__name__ == "TextPane"]
        commands = [component for component in ui.app.components if type(component).__name__ == "InputCommand"]
        self.assertEqual(len(panes), 2)
        self.assertEqual(len(commands), 2)
        self.assertFalse(any(type(component).__name__ == "GameWorld" for component in ui.app.components))
        self.assertEqual(sum(type(component).__name__ == "Divider" for component in ui.app.components), 1)
        self.assertEqual(ui.layout.w, 657)
        self.assertEqual((ui.agent_bounds.w, ui.human_bounds.w), (328, 328))
        self.assertIs(panes[0].terminal, human)
        self.assertIs(panes[1].terminal, agent)
        ui.terminal_focus.focused = "agent"
        ui.set_display_mode(DisplayMode.HUMAN_TEXT)
        self.assertEqual(ui.terminal_focus.focused, "human")
        ui.set_display_mode(DisplayMode.HUMAN_AGENT)
        self.assertIs(ui.human_terminal, human)
        self.assertIs(ui.agent_terminal, agent)
        self.assertEqual(ui.agent_terminal.text_input.buf, "agent draft")
        ui.set_display_mode(DisplayMode.HUMAN_GRAPHICS)
        self.assertEqual((ui.layout.game_w, ui.layout.ui_w, ui.layout.w), (256, 400, 657))

    def test_disconnected_agent_commands_stay_out_of_human_transcript(self):
        ui = self._build_ui()
        ui._handle_agent_command("play")
        self.assertEqual(tuple(ui.agent_terminal.scrollback), ("> play", "Start an agent runtime before submitting commands."))
        self.assertFalse(ui.human_terminal.scrollback)
        self.assertFalse(ui.logged)

