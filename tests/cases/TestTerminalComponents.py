import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.InputCommand import InputCommand
from component.app.ModalGate import ModalGate
from component.app.TerminalState import TerminalState
from component.app.TextPane import TextPane
from component.geometry.Rect import Rect
from component.render.TextRenderer import TextRenderer
from tests.mocks import MockGraphics


def editor(draft=""):
    return SimpleNamespace(buf=draft, cursor=len(draft), selection_start=None, selection_end=None, has_selection=lambda: False, update=Mock(return_value=None))



class TestTerminalComponents(unittest.TestCase):
    def setUp(self):
        self.human = TerminalState(text_input=editor("human draft"), chars_per_line=100, visible_lines=10)
        self.agent = TerminalState(text_input=editor("agent draft"), chars_per_line=100, visible_lines=10)
        self.human_pane = TextPane(self.human, Rect(0, 10, 88, 180), TextRenderer(), title="Human")
        self.agent_pane = TextPane(self.agent, Rect(89, 10, 88, 180), TextRenderer(), title="Agent")
        self.ctx = SimpleNamespace(input=SimpleNamespace(mx=1, my=20, wheel=1, frame_count=0), gfx=MockGraphics())

    def test_wheel_uses_bound_terminal_and_rectangle_without_global_context_state(self):
        self.human.append_text("one\ntwo\nthree\nfour\nfive")
        self.agent.append_text("agent output")
        self.human_pane.update(self.ctx)
        self.agent_pane.update(self.ctx)
        self.assertEqual(self.human.scroll_offset, 3)
        self.assertEqual(self.agent.scroll_offset, 0)
        self.ctx.input.mx, self.ctx.input.wheel = 90, -1
        self.agent_pane.update(self.ctx)
        self.assertEqual(self.human.scroll_offset, 3)

    def test_rendering_uses_each_transcript_input_and_explicit_bounds(self):
        self.human.append_text("human only")
        self.agent.append_text("agent only")
        self.human_pane.draw(self.ctx)
        human_calls = list(self.ctx.gfx.get_calls("text"))
        self.assertTrue(any("human only" == call[1][2] for call in human_calls))
        self.assertFalse(any("agent only" == call[1][2] for call in human_calls))
        self.assertTrue(any("human draft" == call[1][2] for call in human_calls))
        self.ctx.gfx.clear_calls()
        self.agent_pane.draw(self.ctx)
        self.ctx.gfx.assert_called_with("clip", 89, 10, 88, 180)
        texts = [call[1][2] for call in self.ctx.gfx.get_calls("text")]
        self.assertIn("agent only", texts)
        self.assertIn("agent draft", texts)
        self.assertNotIn("human only", texts)

    def test_rect_resize_reflows_existing_text_and_scrolls_visual_rows(self):
        self.human.append_text("abcdefgh")
        self.assertEqual(self.human_pane.visual_lines(), ("abcdefgh",))
        self.human_pane.rect.w = 16
        self.assertEqual(self.human_pane.visual_lines(), ("ab", "cd", "ef", "gh"))
        self.human_pane.update(self.ctx)
        self.assertEqual(self.human.scroll_offset, 3)
        self.human_pane.rect.w = 88
        self.assertEqual(self.human_pane.visual_lines(), ("abcdefgh",))
        self.assertEqual(tuple(self.human.scrollback), ("abcdefgh",))

    def test_submission_only_resets_bound_terminal_and_modal_blocks_editor(self):
        commands = []
        modal = SimpleNamespace(visible=False)
        command = InputCommand(self.agent, ModalGate([modal]), commands.append)
        self.human.scroll_offset = 5
        self.agent.scroll_offset = 3
        self.agent.text_input.update.return_value = "idle"
        command.update(self.ctx)
        self.assertEqual(commands, ["idle"])
        self.assertEqual(self.agent.scroll_offset, 0)
        self.assertEqual(self.human.scroll_offset, 5)
        self.human.text_input.update.assert_not_called()
        modal.visible = True
        command.update(self.ctx)
        self.agent.text_input.update.assert_called_once()

    def test_none_does_not_submit_but_empty_human_commands_are_preserved(self):
        commands = []
        command = InputCommand(self.human, ModalGate([]), commands.append)
        command.update(self.ctx)
        self.assertEqual(commands, [])
        self.human.text_input.update.return_value = ""
        command.update(self.ctx)
        self.assertEqual(commands, [""])

