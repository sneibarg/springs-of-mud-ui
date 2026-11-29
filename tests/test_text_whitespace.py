import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

sys.modules.setdefault(
    "pyxel",
    SimpleNamespace(
        init=lambda *args, **kwargs: None,
        mouse=lambda *args, **kwargs: None,
        btn=lambda *args, **kwargs: False,
        btnp=lambda *args, **kwargs: False,
        cls=lambda *args, **kwargs: None,
        run=lambda *args, **kwargs: None,
        quit=lambda *args, **kwargs: None,
        rect=lambda *args, **kwargs: None,
        rectb=lambda *args, **kwargs: None,
        text=lambda *args, **kwargs: None,
        blt=lambda *args, **kwargs: None,
        clip=lambda *args, **kwargs: None,
        mouse_x=0,
        mouse_y=0,
        mouse_wheel=0,
        frame_count=0,
        MOUSE_BUTTON_LEFT=0,
    ),
)

from component.render.TextField import TextField
from component.render.TextLayout import expand_tabs, split_terminal_lines, wrap_visual_line
from net.telnet import TelnetClient, TelnetConfig
from tests.mocks import MockGraphics


class TestTextWhitespace(unittest.TestCase):
    def test_split_terminal_lines_preserves_blank_lines_and_mixed_endings(self):
        text = "Room\r\n\t\tBody\r\n\rNorth\nSouth"

        self.assertEqual(
            split_terminal_lines(text),
            ["Room", "\t\tBody", "", "North", "South"],
        )

    def test_wrap_visual_line_uses_tab_stops(self):
        self.assertEqual(wrap_visual_line("1234\tABCD", 8), ["1234\t", "ABCD"])

    def test_expand_tabs_for_renderer_output(self):
        self.assertEqual(expand_tabs("\t\tBody"), "        Body")

        gfx = MockGraphics()
        ctx = SimpleNamespace(gfx=gfx)
        field = TextField()
        field.draw_lines(ctx, x=4, y=8, lines=["\t\tBody"], line_h=6, col=7)

        gfx.assert_text_drawn(4, 8, "        Body", 7)

    def test_telnet_client_preserves_blank_lines_and_tabs(self):
        client = TelnetClient(TelnetConfig(host="example.com", port=23))

        client._feed(b"Room\r\n\t\tBody\r\n\rNorth\n")

        lines = []
        while True:
            line = client.poll_line()
            if line is None:
                break
            lines.append(line)

        self.assertEqual(lines, ["Room", "\t\tBody", "", "North"])


if __name__ == "__main__":
    unittest.main()
