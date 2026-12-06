"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestWalkCycle(unittest.TestCase):
    """Tests for walk cycle generation."""

    def setUp(self):
        self.gen = ProceduralGenerator()

    def test_walk_cycle_basic(self):
        """Test basic walk cycle generation."""
        frames = self.gen.generate_walk_cycle(frame_count=4, frame_width=32, frame_height=32)

        self.assertEqual(len(frames), 4)
        for i, frame in enumerate(frames):
            self.assertEqual(frame.sprite_x, i * 32)
            self.assertEqual(frame.sprite_y, 0)
            self.assertEqual(frame.width, 32)
            self.assertEqual(frame.height, 32)
            self.assertEqual(frame.duration, 0.1)
            self.assertEqual(frame.metadata["step"], i)

    def test_walk_cycle_custom_params(self):
        """Test walk cycle with custom parameters."""
        frames = self.gen.generate_walk_cycle( start_x=100, start_y=50, frame_count=6, frame_width=16, frame_height=24, frame_duration=0.2 )

        self.assertEqual(len(frames), 6)
        self.assertEqual(frames[0].sprite_x, 100)
        self.assertEqual(frames[0].sprite_y, 50)
        self.assertEqual(frames[0].width, 16)
        self.assertEqual(frames[0].height, 24)
        self.assertEqual(frames[0].duration, 0.2)
        self.assertEqual(frames[5].sprite_x, 100 + 5 * 16)

