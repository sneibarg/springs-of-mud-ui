"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestShake(unittest.TestCase):
    """Tests for shake animation."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_shake(self):
        """Test shake animation."""
        frames = self.gen.generate_shake(self.base_frame, shake_amount=3, frame_count=10)

        self.assertEqual(len(frames), 10)

        # All offsets should be within shake amount
        for frame in frames:
            self.assertLessEqual(abs(frame.offset_x), 3)
            self.assertLessEqual(abs(frame.offset_y), 3)

        # Should have variation
        offsets_x = [f.offset_x for f in frames]
        offsets_y = [f.offset_y for f in frames]
        self.assertGreater(len(set(offsets_x)), 1)
        self.assertGreater(len(set(offsets_y)), 1)

