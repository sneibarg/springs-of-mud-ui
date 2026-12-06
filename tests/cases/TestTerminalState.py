import sys
import unittest
from collections import deque
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.TerminalState import TerminalState



class TestTerminalState(unittest.TestCase):
    def test_logical_lines_preserve_whitespace_and_reflow_without_rewriting_transcript(self):
        terminal = TerminalState(text_input=SimpleNamespace(), chars_per_line=100)
        terminal.append_text("Room\r\n\t\tBody\r\n\rNorth\nSouth")
        original = ("Room", "\t\tBody", "", "North", "South")
        self.assertEqual(tuple(terminal.scrollback), original)
        self.assertEqual(terminal.visual_lines(8), ("Room", "\t\t", "Body", "", "North", "South"))
        self.assertEqual(terminal.visual_lines(80), original)
        self.assertEqual(tuple(terminal.scrollback), original)
        terminal.append_text(None)
        terminal.append_text("")
        self.assertEqual(tuple(terminal.scrollback)[-2:], ("", ""))

    def test_terminals_have_independent_buffers_metrics_editors_and_scroll_positions(self):
        first = TerminalState(text_input=SimpleNamespace(buf="human draft"), scroll_offset=1)
        second = TerminalState(text_input=SimpleNamespace(buf="agent draft"), chars_per_line=3)
        first.append_text("one\ntwo\nthree")
        second.append_text("abcdef")
        self.assertEqual(second.visual_lines(80), ("abc", "def"))
        self.assertEqual(first.scroll_offset, 1)
        self.assertEqual(second.scroll_offset, 0)
        self.assertEqual(first.text_input.buf, "human draft")
        self.assertEqual(second.text_input.buf, "agent draft")
        self.assertIsNot(first.scrollback, second.scrollback)

    def test_capacity_evicts_logical_lines_instead_of_visual_fragments(self):
        terminal = TerminalState(text_input=SimpleNamespace(), scrollback=deque(maxlen=2))
        terminal.append_text("abcdefgh\nsecond\nthird")
        self.assertEqual(tuple(terminal.scrollback), ("second", "third"))
        terminal.resize_buffer(1)
        self.assertEqual(tuple(terminal.scrollback), ("third",))
        self.assertEqual(terminal.visual_lines(2), ("th", "ir", "d"))
        terminal.resize_buffer(4)
        self.assertEqual(tuple(terminal.scrollback), ("third",))
        self.assertEqual(terminal.scrollback.maxlen, 4)

    def test_legacy_buffer_mutations_and_setting_changes_invalidate_visual_cache(self):
        terminal = TerminalState(text_input=SimpleNamespace(), chars_per_line=10)
        terminal.append_text("abcdefgh")
        self.assertEqual(terminal.visual_lines(4), ("abcd", "efgh"))
        terminal.scrollback[-1] = "123456"
        self.assertEqual(terminal.visual_lines(4), ("1234", "56"))
        terminal.chars_per_line = 2
        self.assertEqual(terminal.visual_lines(4), ("12", "34", "56"))
        terminal.scrollback = deque(["replacement"])
        self.assertEqual(terminal.visual_lines(40), ("re", "pl", "ac", "em", "en", "t"))

    def test_reflow_clamps_scroll_offset_to_visual_rows_and_handles_empty_history(self):
        terminal = TerminalState(text_input=SimpleNamespace(), scroll_offset=100)
        terminal.append_text("abcdefgh")
        terminal.visual_lines(2)
        self.assertEqual(terminal.scroll_offset, 3)
        terminal.visual_lines(80)
        self.assertEqual(terminal.scroll_offset, 0)
        terminal.scrollback.clear()
        self.assertEqual(terminal.visual_lines(80), ())
        self.assertEqual(terminal.scroll_offset, 0)

