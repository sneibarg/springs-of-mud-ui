"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestPulse(unittest.TestCase):
    """Tests for pulse animations."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_pulse(self):
        """Test pulse animation."""
        frames = self.gen.generate_pulse(self.base_frame, min_scale=0.9, max_scale=1.1, frame_count=10, cycles=1)

        self.assertEqual(len(frames), 10)

        # All scales should be between min and max
        scales = [f.metadata["scale"] for f in frames]
        self.assertTrue(all(0.9 <= s <= 1.1 for s in scales))

        # Should have variation (pulse effect)
        self.assertGreater(len(set(scales)), 1)

    def test_pulse_multiple_cycles(self):
        """Test pulse animation with multiple cycles."""
        frames = self.gen.generate_pulse(self.base_frame, min_scale=0.9, max_scale=1.1, frame_count=20, cycles=2)

        self.assertEqual(len(frames), 20)
        scales = [f.metadata["scale"] for f in frames]
        self.assertTrue(all(0.9 <= s <= 1.1 for s in scales))

