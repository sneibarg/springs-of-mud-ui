"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestSpin(unittest.TestCase):
    """Tests for spin animation."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_spin_clockwise(self):
        """Test clockwise spin animation."""
        frames = self.gen.generate_spin(self.base_frame, frame_count=8, clockwise=True)

        self.assertEqual(len(frames), 8)
        self.assertTrue(all(isinstance(f, Frame) for f in frames))

        # Check that flips change throughout animation
        flip_states = [(f.flip_h, f.flip_v) for f in frames]
        self.assertGreater(len(set(flip_states)), 1)  # Should have different flip states
        self.assertTrue(all(f.metadata["clockwise"] for f in frames))

    def test_spin_counter_clockwise(self):
        """Test counter-clockwise spin animation."""
        frames = self.gen.generate_spin(self.base_frame, frame_count=8, clockwise=False)

        self.assertEqual(len(frames), 8)
        self.assertTrue(all(not f.metadata["clockwise"] for f in frames))

    def test_spin_minimum_frames(self):
        """Test spin with less than minimum frames."""
        frames = self.gen.generate_spin(self.base_frame, frame_count=2)

        # Should be clamped to 4
        self.assertEqual(len(frames), 4)

