import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from tests.mocks import MockGraphics, MockKeySource
from ui.agent.AgentSettings import AgentSettings
from ui.panes.AgentSettingsPane import AgentSettingsPane



class TestAgentSettingsPane(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2])
        self.addCleanup(self.directory.cleanup)
        self.pane = AgentSettingsPane(0, 0, 320, 300, install_dir=self.directory.name, keys=MockKeySource())
        self.context = SimpleNamespace(layout=SimpleNamespace(w=320, h=300), input=SimpleNamespace(mx=-1, my=-1, click=False, frame_count=0), gfx=MockGraphics())

    def test_save_validates_and_persists_all_pages_without_starting_runtime(self):
        self.pane.models["agent_name"].value = "Example Agent"
        self.pane.select_page("Storage")
        self.pane.models["connections_path"].value = "resources/connections.json"
        self.assertTrue(self.pane.save())
        settings = AgentSettings.load(self.directory.name)
        self.assertEqual(settings.agent_name, "Example Agent")
        self.assertEqual(settings.connections_path, "resources/connections.json")
        self.assertIsNone(settings.checkpoint_directory)
        self.assertEqual(self.pane.settings, settings)

    def test_invalid_port_and_missing_agent_do_not_write_settings(self):
        self.assertFalse(self.pane.save())
        self.pane.models["agent_name"].value = "Example"
        self.pane.models["telnet_port"].value = "private invalid text"
        self.assertFalse(self.pane.save())
        self.assertNotIn("private invalid text", self.pane.status_message)
        self.assertFalse(AgentSettings.settings_path(self.directory.name).exists())

    def test_corrupt_file_is_reported_without_overwriting_on_open(self):
        path = AgentSettings.settings_path(self.directory.name)
        path.parent.mkdir()
        path.write_text("{broken", encoding="utf-8")
        pane = AgentSettingsPane(0, 0, 320, 300, install_dir=self.directory.name, keys=MockKeySource())
        pane.show()
        self.assertIn("could not load", pane.status_message)
        self.assertEqual(path.read_text(encoding="utf-8"), "{broken")

    def test_visibility_tabs_and_close_blur_all_fields(self):
        self.pane.draw(self.context)
        self.assertEqual(self.context.gfx.calls, [])
        self.pane.show()
        self.pane.fields["agent_name"].focus()
        self.pane.select_page("Services")
        self.assertFalse(self.pane.models["agent_name"].active)
        self.pane.fields["api_base_url"].focus()
        self.pane.hide()
        self.assertFalse(any(model.active for model in self.pane.models.values()))
        self.pane.show()
        close = self.pane.frame.close_rect
        self.context.input.mx, self.context.input.my, self.context.input.click = close.x + 1, close.y + 1, True
        self.pane.update(self.context)
        self.assertFalse(self.pane.visible)

    def test_all_pages_render_inside_minimum_panel_bounds(self):
        pane = AgentSettingsPane(0, 0, 240, 180, install_dir=self.directory.name, keys=MockKeySource())
        pane.show()
        for page in ("Agent", "Game", "Services", "Storage"):
            with self.subTest(page=page):
                pane.select_page(page)
                self.context.gfx.clear_calls()
                pane.draw(self.context)
                self.assertTrue(self.context.gfx.get_calls("text"))
                for method, arguments in self.context.gfx.get_calls("rect"):
                    x, y, width, height, color = arguments
                    self.assertGreaterEqual(x, 0)
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(x + width, pane.width)
                    self.assertLessEqual(y + height, pane.height)

    def test_shared_ui_catalog_is_displayed_without_editing_or_saving_a_different_path(self):
        shared = str(Path(self.directory.name) / "resources" / "connections.json")
        pane = AgentSettingsPane(0, 0, 240, 180, install_dir=self.directory.name, keys=MockKeySource(), shared_connections_path=shared)
        pane.show()
        pane.select_page("Storage")
        field = pane.fields["connections_path"]
        self.context.input.mx, self.context.input.my, self.context.input.click = field.rect.x + 1, field.rect.y + 1, True
        pane.update(self.context)
        self.assertFalse(pane.models["connections_path"].active)
        self.assertEqual(pane.models["connections_path"].value, shared)
        pane.models["agent_name"].value = "Example"
        pane.models["connections_path"].value = "another/catalog.json"
        self.assertTrue(pane.save())
        self.assertEqual(AgentSettings.load(self.directory.name).connections_path, shared)

