"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestScale(unittest.TestCase):
    """Tests for scale animations."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_scale(self):
        """Test scale animation."""
        frames = self.gen.generate_scale(self.base_frame, start_scale=0.5, end_scale=1.5, frame_count=10)

        self.assertEqual(len(frames), 10)

        # First frame should be at start scale
        self.assertAlmostEqual(frames[0].metadata["scale"], 0.5, places=2)

        # Last frame should be at end scale
        self.assertAlmostEqual(frames[-1].metadata["scale"], 1.5, places=2)

        # Scale should increase monotonically
        scales = [f.metadata["scale"] for f in frames]
        self.assertEqual(scales, sorted(scales))

