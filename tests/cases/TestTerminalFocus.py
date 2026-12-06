import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.InputCommand import InputCommand
from component.app.ModalGate import ModalGate
from component.app.TerminalFocus import TerminalFocus
from component.app.TerminalState import TerminalState
from component.app.TextPane import TextPane
from component.app.UIOverlay import UIOverlay
from component.geometry.Rect import Rect
from component.input import Keys
from component.input.TextInput import TextInput
from component.menu.MenuBar import MenuBar
from component.render.TextRenderer import TextRenderer
from engine.MudClientApp import MudClientApp
from tests.mocks import MockGraphics, MockKeySource
from ui.layout.Layout import Layout



class TestTerminalFocus(unittest.TestCase):
    def setUp(self):
        self.keys = MockKeySource()
        self.clipboard = Mock()
        self.clipboard.paste.return_value = "pasted"
        self.human = TerminalState(TextInput(clipboard=self.clipboard, keys=self.keys))
        self.agent = TerminalState(TextInput(clipboard=self.clipboard, keys=self.keys))
        self.human_rect, self.agent_rect = Rect(201, 10, 199, 190), Rect(0, 10, 200, 190)
        self.focus = TerminalFocus(keys=self.keys)
        self.focus.configure({"human": (self.human, self.human_rect), "agent": (self.agent, self.agent_rect)})
        self.menu = MenuBar(width=400)
        self.modals = [SimpleNamespace(visible=False, update=Mock(), draw=Mock()) for _ in range(3)]
        self.gate = ModalGate(self.modals)
        self.commands = {"human": [], "agent": []}
        self.input = SimpleNamespace(mx=-1, my=-1, click=False, wheel=0, frame_count=0)
        self.driver = Mock()
        self.driver.sample_input.side_effect = lambda: self.input
        with patch("engine.MudClientApp.PyxelDriver", return_value=self.driver):
            self.app = MudClientApp(title="Focus test", layout=Layout(), terminals={"human": self.human, "agent": self.agent}, apply_display_settings=Mock())
        self.app.add(InputCommand(self.human, self.gate, self.commands["human"].append, focus=self.focus))
        self.app.add(InputCommand(self.agent, self.gate, self.commands["agent"].append, focus=self.focus))
        self.app.add(self.focus)
        self.app.add(UIOverlay(self.menu, *self.modals))

    def frame(self, *pressed):
        self.keys.clear_all()
        for key in pressed:
            self.keys.press_key(key)
        self.app.update()

    def test_only_focused_editor_types_and_submits_when_click_changes_focus_in_same_frame(self):
        self.frame(Keys.KEY_A)
        self.assertEqual((self.human.text_input.buf, self.agent.text_input.buf), ("a", ""))
        self.input.mx, self.input.my, self.input.click = 5, 190, True
        self.frame(Keys.KEY_B)
        self.input.click = False
        self.frame(Keys.KEY_RETURN)
        self.assertEqual(self.commands, {"human": [], "agent": ["b"]})
        self.assertEqual(self.human.text_input.buf, "a")
        self.assertEqual(list(self.agent.text_input.history), ["b"])
        self.assertFalse(self.human.text_input.history)

    def test_tab_cycles_visible_inputs_and_hiding_agent_returns_focus_to_human(self):
        self.frame(Keys.KEY_TAB, Keys.KEY_RETURN)
        self.assertEqual(self.focus.focused, "agent")
        self.assertEqual(self.commands, {"human": [], "agent": []})
        self.frame(Keys.KEY_TAB)
        self.assertEqual(self.focus.focused, "human")
        self.frame(Keys.KEY_LSHIFT, Keys.KEY_TAB)
        self.assertEqual(self.focus.focused, "agent")
        self.agent.text_input.set_buffer("draft")
        self.focus.configure({"human": (self.human, self.human_rect)})
        self.assertEqual(self.focus.focused, "human")
        self.frame(Keys.KEY_C)
        self.assertEqual(self.agent.text_input.buf, "draft")

    def test_clipboard_selection_history_and_edits_belong_to_focused_editor(self):
        self.human.text_input.set_buffer("human")
        self.agent.text_input.set_buffer("agent")
        self.focus.focused = "agent"
        self.frame(Keys.KEY_LCTRL, Keys.KEY_A)
        self.assertTrue(self.agent.text_input.has_selection())
        self.assertFalse(self.human.text_input.has_selection())
        self.frame(Keys.KEY_LCTRL, Keys.KEY_X)
        self.clipboard.copy.assert_called_once_with("agent")
        self.frame(Keys.KEY_LCTRL, Keys.KEY_V)
        self.assertEqual(self.agent.text_input.buf, "pasted")
        self.frame(Keys.KEY_RETURN)
        self.frame(Keys.KEY_UP)
        self.assertEqual(self.agent.text_input.buf, "pasted")
        self.frame(Keys.KEY_BACKSPACE)
        self.assertEqual(self.agent.text_input.buf, "paste")
        self.assertEqual(self.human.text_input.buf, "human")

    def test_modal_open_close_frames_do_not_reach_terminal(self):
        menu = self.menu.add_menu("Settings")
        menu.add_item("Open", lambda: setattr(self.modals[2], "visible", True))
        self.input.mx, self.input.my, self.input.click = 5, 5, True
        self.frame(Keys.KEY_A, Keys.KEY_RETURN)
        self.assertFalse(self.human.text_input.history)
        self.assertEqual(self.commands["human"], [])
        self.input.my = 12
        self.frame(Keys.KEY_B, Keys.KEY_RETURN)
        self.assertTrue(self.modals[2].visible)
        self.assertEqual(self.commands["human"], [])
        self.modals[2].update.side_effect = lambda ctx: setattr(self.modals[2], "visible", False)
        self.frame(Keys.KEY_C, Keys.KEY_RETURN)
        self.assertFalse(self.modals[2].visible)
        self.assertEqual(self.commands["human"], [])
        self.input.click = False
        self.frame(Keys.KEY_D)
        self.assertEqual(self.human.text_input.buf, "d")

    def test_open_menu_dismissal_cannot_focus_or_submit_underlying_input(self):
        self.menu.add_menu("File")
        self.input.mx, self.input.my, self.input.click = 5, 5, True
        self.frame()
        self.input.my = 190
        self.frame(Keys.KEY_RETURN)
        self.assertEqual(self.focus.focused, "human")
        self.assertEqual(self.commands, {"human": [], "agent": []})

    def test_only_focused_terminal_draws_caret_and_active_border(self):
        gfx = MockGraphics()
        ctx = SimpleNamespace(gfx=gfx, input=self.input, input_consumed=False)
        TextPane(self.human, self.human_rect, TextRenderer(), focus=self.focus).draw(ctx)
        gfx.assert_called_with("rectb", 202, 185, 197, 14, 11)
        self.assertTrue(any(arguments[2:4] == (3, 1) for method, arguments in gfx.get_calls("rect")))
        gfx.clear_calls()
        TextPane(self.agent, self.agent_rect, TextRenderer(), focus=self.focus).draw(ctx)
        gfx.assert_called_with("rectb", 1, 185, 198, 14, 5)
        self.assertFalse(any(arguments[2:4] == (3, 1) for method, arguments in gfx.get_calls("rect")))

