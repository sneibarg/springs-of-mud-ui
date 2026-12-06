import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from ui.layout.DisplayMode import DisplayMode
from ui.layout.DisplayPreferences import DisplayPreferences
from ui.layout.Layout import Layout



class TestDisplayPreferences(unittest.TestCase):
    def test_old_settings_default_to_graphics_and_mode_save_keeps_metrics(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            path = DisplayPreferences.path(directory)
            path.parent.mkdir()
            path.write_text(json.dumps({"game_pane_width": 300, "text_pane_width": 400}), encoding="utf-8")
            preferences = DisplayPreferences.load(directory)
            self.assertEqual(preferences.display_mode, DisplayMode.HUMAN_GRAPHICS)
            preferences.display_mode, preferences.agent_fraction = DisplayMode.HUMAN_AGENT, 0.6
            preferences.save(directory)
            restored = DisplayPreferences.load(directory)
            self.assertEqual(restored, preferences)
            self.assertEqual(json.loads(path.read_text())["game_pane_width"], 300)

    def test_split_is_clamped_to_usable_inputs_in_small_windows(self):
        layout = Layout()
        layout.configure(DisplayMode.HUMAN_AGENT, total_width=161, graphics_width=100, agent_fraction=0.8)
        self.assertEqual((layout.agent_w, layout.ui_w), (80, 80))
        layout.configure(DisplayMode.HUMAN_AGENT, total_width=657, graphics_width=256, agent_fraction=0.6)
        self.assertEqual((layout.agent_w, layout.ui_w, layout.w), (393, 263, 657))

    def test_corrupt_or_invalid_preferences_are_rejected_without_replacing_file(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            path = DisplayPreferences.path(directory)
            path.parent.mkdir()
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValueError):
                DisplayPreferences.load(directory)
            with self.assertRaises(ValueError):
                DisplayPreferences().save(directory)
            self.assertEqual(path.read_text(), "{broken")
            for fraction in (True, 0.1, float("nan"), 1):
                with self.subTest(fraction=fraction), self.assertRaises(ValueError):
                    DisplayPreferences(agent_fraction=fraction).validate()

