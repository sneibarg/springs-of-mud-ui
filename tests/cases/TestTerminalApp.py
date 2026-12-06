import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.TerminalState import TerminalState
from engine.MudClientApp import MudClientApp
from ui.layout.Layout import Layout



class TestTerminalApp(unittest.TestCase):
    def test_app_context_shares_terminals_without_copying_one_panes_state_over_another(self):
        human = TerminalState(text_input=SimpleNamespace())
        agent = TerminalState(text_input=SimpleNamespace(), scroll_offset=4)
        apply_settings = Mock()
        driver = Mock()
        driver.sample_input.return_value = SimpleNamespace()
        with patch("engine.MudClientApp.PyxelDriver", return_value=driver):
            app = MudClientApp(title="Test", layout=Layout(), terminals={"human": human, "agent": agent}, apply_display_settings=apply_settings)
        component = Mock(z_index=0)
        component.update.side_effect = lambda ctx: setattr(ctx.terminals["agent"], "scroll_offset", 9)
        app.add(component)
        app.log("human\nonly")
        app.update()
        app.update()
        self.assertIs(app._ctx.terminals["human"], human)
        self.assertIs(app._ctx.terminals["agent"], agent)
        self.assertEqual(agent.scroll_offset, 9)
        self.assertEqual(human.scroll_offset, 0)
        self.assertEqual(tuple(human.scrollback), ("human", "only"))
        self.assertFalse(agent.scrollback)
        app._ctx.apply_display_settings(80, 20, 1, 7)
        apply_settings.assert_called_once_with(80, 20, 1, 7)

    def test_human_compatibility_methods_mutate_shared_terminal_only(self):
        human = TerminalState(text_input=SimpleNamespace())
        agent = TerminalState(text_input=SimpleNamespace())
        with patch("engine.MudClientApp.PyxelDriver"):
            app = MudClientApp(title="Test", layout=Layout(), terminals={"human": human, "agent": agent}, apply_display_settings=Mock())
        app.set_scroll_offset(7)
        app.set_text_metrics(visible_lines=12, line_spacing=9, font_scale=2)
        self.assertEqual((human.scroll_offset, human.visible_lines, human.line_spacing, human.font_scale), (7, 12, 9, 2))
        self.assertEqual((agent.scroll_offset, agent.visible_lines, agent.line_spacing, agent.font_scale), (0, 20, 7, 1))

    def test_escape_requests_close_and_suspends_input_while_polling_continues(self):
        closing = {"value": False}
        request = Mock(side_effect=lambda: closing.update(value=True))
        poll = Mock()
        driver = Mock()
        driver.sample_input.return_value = SimpleNamespace(close_requested=True)
        with patch("engine.MudClientApp.PyxelDriver", return_value=driver):
            app = MudClientApp(title="Test", layout=Layout(), terminals={"human": TerminalState(SimpleNamespace())}, apply_display_settings=Mock(), poll_callback=poll, request_close=request, suspend_input=lambda: closing["value"])
        component = Mock(z_index=0, update_priority=0)
        app.add(component)
        app.update()
        driver.sample_input.return_value.close_requested = False
        app.update()
        request.assert_called_once()
        self.assertEqual(poll.call_count, 2)
        component.update.assert_not_called()
        driver.quit.assert_not_called()

