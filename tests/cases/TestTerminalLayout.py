import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from component.app.Divider import Divider
from component.app.GameWorld import GameWorld
from tests.mocks import MockGraphics
from ui.layout.DisplayMode import DisplayMode
from ui.layout.Layout import Layout



class TestTerminalLayout(unittest.TestCase):
    def test_all_modes_preserve_canvas_and_restore_graphics_dimensions(self):
        layout = Layout()
        for mode in (DisplayMode.HUMAN_GRAPHICS, DisplayMode.HUMAN_AGENT, DisplayMode.AGENT_AGENT, DisplayMode.HUMAN_TEXT, DisplayMode.HUMAN_GRAPHICS):
            with self.subTest(mode=mode):
                layout.configure(mode, total_width=657, graphics_width=256)
                self.assertEqual(layout.w, 657)
                self.assertEqual(layout.human_bounds.x + layout.human_bounds.w, 657)
                self.assertEqual(layout.graphics_bounds.w > 0, mode == DisplayMode.HUMAN_GRAPHICS)
                self.assertEqual(layout.agent_bounds.w > 0, mode in (DisplayMode.HUMAN_AGENT, DisplayMode.AGENT_AGENT))
                self.assertEqual(layout.gutter > 0, mode != DisplayMode.HUMAN_TEXT)
        self.assertEqual((layout.game_w, layout.ui_w), (256, 400))

    def test_odd_split_gutter_minimum_and_invalid_transition(self):
        layout = Layout()
        layout.configure(DisplayMode.HUMAN_AGENT, total_width=658, graphics_width=256)
        self.assertEqual((layout.agent_w, layout.ui_w, layout.ui_x), (328, 329, 329))
        layout.configure(DisplayMode.HUMAN_AGENT, total_width=161, graphics_width=100)
        self.assertEqual((layout.agent_w, layout.ui_w), (80, 80))
        before = (layout.mode, layout.w, layout.agent_w, layout.ui_w)
        with self.assertRaises(ValueError):
            layout.configure(DisplayMode.HUMAN_AGENT, total_width=160, graphics_width=100)
        self.assertEqual((layout.mode, layout.w, layout.agent_w, layout.ui_w), before)
        layout.configure(DisplayMode.HUMAN_TEXT, total_width=80, graphics_width=100)
        self.assertEqual(layout.human_bounds.bounds(), (0, 10, 80, 390))

    def test_two_agent_geometry_obeys_split_minimum_and_preserves_odd_pixel(self):
        layout = Layout()
        for fraction in (0.4, 0.5, 0.6):
            layout.configure(DisplayMode.AGENT_AGENT, total_width=658, graphics_width=256, agent_fraction=fraction)
            self.assertEqual(layout.agent_w + layout.gutter + layout.ui_w, 658)
            self.assertEqual(layout.agent_w, int(657 * fraction))
            self.assertEqual(layout.game_w, 0)
        layout.configure(DisplayMode.AGENT_AGENT, total_width=161, graphics_width=100, agent_fraction=0.4)
        self.assertEqual((layout.agent_w, layout.ui_w), (80, 80))
        with self.assertRaises(ValueError):
            layout.configure(DisplayMode.AGENT_AGENT, total_width=160, graphics_width=100)
        self.assertEqual((layout.agent_w, layout.ui_w), (80, 80))

    def test_divider_and_graphics_draw_only_in_their_own_bounds(self):
        layout = Layout()
        layout.configure(DisplayMode.HUMAN_AGENT, total_width=657, graphics_width=256)
        ctx = SimpleNamespace(layout=layout, gfx=MockGraphics())
        Divider().draw(ctx)
        ctx.gfx.assert_called_with("rect", 328, 10, 1, 390, 5)
        layout.configure(DisplayMode.HUMAN_GRAPHICS, total_width=657, graphics_width=256)
        GameWorld().draw(ctx)
        ctx.gfx.assert_called_with("clip", 0, 10, 256, 390)

