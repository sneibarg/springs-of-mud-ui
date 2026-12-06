import unittest

from component.app.TerminalState import TerminalState
from component.geometry.Rect import Rect
from component.render.BuildingRenderer import BuildingRenderer
from domain.Building import Building
from engine.context.EngineContext import EngineContext
from engine.context.InputState import InputState
from tests.mocks import MockGraphics
from ui.layout.Layout import Layout


class TestBuildingRenderer(unittest.TestCase):
    def test_building_uses_graphics_capability_on_engine_context(self):
        graphics = MockGraphics()
        context = EngineContext(layout=Layout(), input=InputState(0, 0, False, 0, 0), terminals={"human": TerminalState(None)}, log=lambda message: None, quit=lambda: None, gfx=graphics, apply_display_settings=lambda **kwargs: None)
        renderer = BuildingRenderer()
        renderer.set_buildings([Building(Rect(10, 20, 40, 40))])
        renderer.draw(context)
        self.assertEqual(graphics.calls[:4], [("rect", (12, 22, 40, 40, 1)), ("rect", (10, 20, 40, 40, 6)), ("rectb", (10, 20, 40, 40, 5)), ("tri", (30, 12, 9, 20, 50, 20, 8))])
        graphics.assert_called_with("pset", 31, 55, 7)
        self.assertEqual(len(graphics.get_calls("line")), 15)
