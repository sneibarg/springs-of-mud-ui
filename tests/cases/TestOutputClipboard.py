import sys
import unittest
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.InputCommand import InputCommand
from component.app.ModalGate import ModalGate
from component.app.TerminalFocus import TerminalFocus
from component.app.TerminalState import TerminalState
from component.app.TextPane import TextPane
from component.geometry.Rect import Rect
from component.input import Keys
from component.input.TextInput import TextInput
from component.input.PyxelKeySource import PyxelKeySource
from component.render.TextRenderer import TextRenderer
from tests.mocks import MockGraphics, MockKeySource


class TestOutputClipboard(unittest.TestCase):
    def setUp(self):
        self.keys = MockKeySource()
        self.clipboard = Mock()
        self.human = TerminalState(TextInput(clipboard=self.clipboard, keys=self.keys), chars_per_line=100)
        self.agent = TerminalState(TextInput(clipboard=self.clipboard, keys=self.keys), chars_per_line=100)
        self.focus = TerminalFocus(keys=self.keys)
        self.pane = TextPane(self.human, Rect(0, 10, 48, 100), TextRenderer(), focus=self.focus)
        self.other = TextPane(self.agent, Rect(50, 10, 48, 100), TextRenderer(), focus=self.focus)
        self.focus.configure({"human": (self.human, self.pane.rect), "agent": (self.agent, self.other.rect)})
        self.commands = []
        self.command = InputCommand(self.human, ModalGate([]), self.commands.append, focus=self.focus)
        self.ctx = SimpleNamespace(input=SimpleNamespace(mx=-1, my=-1, click=False, wheel=0, frame_count=0), gfx=MockGraphics(), input_consumed=False, log=Mock())

    def frame(self, *keys, mx=None, my=None, click=False):
        self.keys.clear_all()
        for key in keys:
            self.keys.press_key(key)
        if mx is not None:
            self.ctx.input.mx = mx
        if my is not None:
            self.ctx.input.my = my
        self.ctx.input.click = click
        self.ctx.input_consumed = False
        self.focus.update(self.ctx)
        self.pane.update(self.ctx)
        self.other.update(self.ctx)
        self.command.update(self.ctx)

    def drag(self, start, end, pane=None):
        pane = pane or self.pane
        lines = pane.visual_lines()
        rows = pane.text_renderer.scroll_rows(pane.rect, lines, pane.terminal.scroll_offset, pane.terminal.visible_lines, pane.terminal.line_spacing)
        self.frame(Keys.MOUSE_BUTTON_LEFT, mx=pane.rect.x + 4 + start[1] * 4, my=rows[start[0]][2], click=True)
        self.frame(Keys.MOUSE_BUTTON_LEFT, mx=pane.rect.x + 4 + end[1] * 4, my=rows[end[0]][2])
        self.frame()

    def test_drag_copy_joins_soft_wraps_and_preserves_whitespace(self):
        self.human.append_text("  abcdefghijk\n\n\t end ")
        self.drag((0, 0), (3, 9))
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.clipboard.copy.assert_called_once_with("  abcdefghijk\n\n\t end ")
        self.assertFalse(self.commands)
        self.assertEqual(self.human.text_input.buf, "")
        self.pane.draw(self.ctx)
        highlights = [args for _, args in self.ctx.gfx.get_calls("rect") if args[-1] == 12]
        self.assertTrue(highlights)

    def test_reverse_partial_selection_and_paste_into_command_without_submission(self):
        self.human.append_text("abcdefghijk")
        self.drag((1, 1), (0, 2))
        self.frame(Keys.KEY_RCTRL, Keys.KEY_C)
        self.clipboard.copy.assert_called_once_with("cdefghijk")
        self.clipboard.paste.return_value = "cdefghijk\r\nnext command"
        self.frame(Keys.KEY_LCTRL, Keys.KEY_V, mx=5, my=100, click=True)
        self.assertEqual(self.human.text_input.buf, "cdefghijk")
        self.assertFalse(self.commands)
        self.human.text_input.select_all()
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.assertEqual(self.clipboard.copy.call_count, 2)

    def test_copy_other_pane_does_not_change_keyboard_focus_or_copy_editor(self):
        self.human.text_input.set_buffer("draft")
        self.human.text_input.select_all()
        self.agent.append_text("agent text")
        self.drag((0, 0), (0, 5), self.other)
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.clipboard.copy.assert_called_once_with("agent")
        self.assertEqual(self.focus.focused, "human")
        self.assertEqual(self.human.text_input.buf, "draft")

    def test_selection_survives_append_reflow_and_remount_but_clears_on_eviction(self):
        self.human.scrollback = deque(maxlen=2)
        self.human.append_text("abcdefghijk")
        self.drag((0, 2), (1, 1))
        self.human.append_text("new output")
        self.pane.rect.w = 32
        self.pane = TextPane(self.human, self.pane.rect, TextRenderer(), focus=self.focus)
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.clipboard.copy.assert_called_once_with("cdefghijk")
        self.human.append_text("evicts selected line")
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.assertEqual(self.human.selected_output(), "")
        self.assertEqual(self.clipboard.copy.call_count, 1)

    def test_scrolled_selection_uses_displayed_rows(self):
        self.human.append_text("first\nsecond\nthird\nfourth")
        self.human.visible_lines = 2
        self.human.scroll_offset = 2
        self.drag((0, 1), (1, 3))
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.clipboard.copy.assert_called_once_with("irst\nsec")

    def test_modal_blocks_copy_and_interrupts_drag(self):
        self.human.append_text("text")
        self.drag((0, 0), (0, 4))
        self.keys.press_key(Keys.KEY_LCTRL)
        self.keys.press_key(Keys.KEY_C)
        self.ctx.input_consumed = True
        self.pane.update(self.ctx)
        self.clipboard.copy.assert_not_called()

    def test_failed_clipboard_reports_error_without_changing_draft(self):
        self.human.append_text("text")
        self.drag((0, 0), (0, 4))
        self.clipboard.copy.side_effect = RuntimeError("unavailable")
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.ctx.log.assert_called_once_with("Clipboard unavailable; selected text could not be copied.")
        self.assertEqual(self.human.text_input.buf, "")

    def test_carriage_return_paste_only_inserts_first_line(self):
        self.clipboard.paste.return_value = "look\rsay hello"
        self.frame(Keys.KEY_LCTRL, Keys.KEY_V)
        self.assertEqual(self.human.text_input.buf, "look")
        self.assertFalse(self.commands)

    def test_missing_clipboard_reports_unavailable(self):
        self.human.text_input.clipboard = None
        self.human.append_text("text")
        self.drag((0, 0), (0, 4))
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.ctx.log.assert_called_once_with("Clipboard unavailable; selected text could not be copied.")

    def test_drag_outside_clamps_and_header_click_does_not_select(self):
        self.human.append_text("first\nlast")
        self.frame(Keys.MOUSE_BUTTON_LEFT, mx=5, my=12, click=True)
        self.assertIsNone(self.human.output_anchor)
        self.frame(Keys.MOUSE_BUTTON_LEFT, mx=4, my=80, click=True)
        self.frame(Keys.MOUSE_BUTTON_LEFT, mx=500, my=500)
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.clipboard.copy.assert_called_once_with("first\nlast")

    def test_highlight_and_hit_testing_share_rows_at_larger_font_scale(self):
        self.human.font_scale = 2
        self.human.append_text("one\ntwo")
        self.drag((0, 0), (1, 3))
        self.pane.draw(self.ctx)
        self.ctx.gfx.assert_called_with("rect", 4, 80, 12, 7, 12)
        self.ctx.gfx.assert_called_with("rect", 4, 87, 12, 7, 12)
        self.ctx.gfx.assert_called_with("text", 4, 80, "one", 7)
        self.ctx.gfx.assert_called_with("text", 4, 87, "two", 7)

    def test_pyxel_mouse_constants_and_multiframe_drag_through_real_key_adapter(self):
        import pyxel

        for name in ("MOUSE_BUTTON_LEFT", "MOUSE_BUTTON_RIGHT", "MOUSE_BUTTON_MIDDLE"):
            self.assertEqual(getattr(Keys, name), getattr(pyxel, name))
        self.human.text_input.keys = PyxelKeySource()
        self.human.append_text("A room description")
        rows = self.pane.text_renderer.scroll_rows(self.pane.rect, self.pane.visual_lines(), 0, 20, 7)
        self.ctx.input.my = rows[0][2]
        with patch.object(pyxel, "btn", side_effect=lambda button: button == pyxel.MOUSE_BUTTON_LEFT), patch.object(pyxel, "btnp", return_value=False):
            self.ctx.input.mx, self.ctx.input.click = 4, True
            self.pane.update(self.ctx)
            self.ctx.input.click = False
            for x in (8, 12, 16, 20, 24):
                self.ctx.input.mx = x
                self.pane.update(self.ctx)
                self.assertTrue(self.pane._dragging)
            self.assertEqual(self.human.selected_output(), "A roo")
        with patch.object(pyxel, "btn", side_effect=lambda key: key == pyxel.KEY_LCTRL), patch.object(pyxel, "btnp", side_effect=lambda key: key == pyxel.KEY_C):
            self.pane.update(self.ctx)
        self.clipboard.copy.assert_called_once_with("A roo")

    def test_header_shows_selection_hint_and_copy_confirmation(self):
        self.pane.rect.w = 260
        self.human.append_text("room description")
        self.pane.draw(self.ctx)
        self.assertIn("Drag to select", [args[2] for _, args in self.ctx.gfx.get_calls("text")])
        self.drag((0, 0), (0, 4))
        self.ctx.gfx.clear_calls()
        self.pane.draw(self.ctx)
        self.assertIn("Ctrl+C: copy", [args[2] for _, args in self.ctx.gfx.get_calls("text")])
        self.frame(Keys.KEY_LCTRL, Keys.KEY_C)
        self.ctx.gfx.clear_calls()
        self.pane.draw(self.ctx)
        self.assertIn("Copied", [args[2] for _, args in self.ctx.gfx.get_calls("text")])
        self.ctx.input.frame_count += 90
        self.ctx.gfx.clear_calls()
        self.pane.draw(self.ctx)
        self.assertIn("Ctrl+C: copy", [args[2] for _, args in self.ctx.gfx.get_calls("text")])
