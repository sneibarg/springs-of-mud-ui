"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestBounce(unittest.TestCase):
    """Tests for bounce animation."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_bounce_basic(self):
        """Test basic bounce animation."""
        frames = self.gen.generate_bounce(self.base_frame, bounce_height=10, frame_count=8)

        self.assertEqual(len(frames), 8)
        self.assertTrue(all(f.width == 16 for f in frames))
        self.assertTrue(all(f.height == 16 for f in frames))

        # First and last frames should be at ground level
        self.assertEqual(frames[0].offset_y, 0)
        self.assertEqual(frames[-1].offset_y, 0)

        # Check that there's a peak somewhere in the middle (negative offset means up)
        offsets = [f.offset_y for f in frames]
        min_offset = min(offsets)
        self.assertLess(min_offset, 0)  # Should go up
        self.assertGreaterEqual(abs(min_offset), 9)  # Should be close to bounce_height (allowing for rounding)

