"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestSlide(unittest.TestCase):
    """Tests for slide animations."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_slide_linear(self):
        """Test slide animation with linear easing."""
        frames = self.gen.generate_slide( self.base_frame, start_x=-100, start_y=0, end_x=0, end_y=0, frame_count=11, easing="linear" )

        self.assertEqual(len(frames), 11)

        # First frame at start position
        self.assertEqual(frames[0].offset_x, -100)
        self.assertEqual(frames[0].offset_y, 0)

        # Last frame at end position
        self.assertEqual(frames[-1].offset_x, 0)
        self.assertEqual(frames[-1].offset_y, 0)

        # Linear interpolation
        self.assertEqual(frames[5].offset_x, -50)

    def test_slide_ease_in(self):
        """Test slide animation with ease_in."""
        frames = self.gen.generate_slide( self.base_frame, start_x=0, start_y=0, end_x=100, end_y=0, frame_count=10, easing="ease_in" )

        self.assertEqual(len(frames), 10)
        self.assertEqual(frames[0].offset_x, 0)
        self.assertEqual(frames[-1].offset_x, 100)
        self.assertEqual(frames[0].metadata["easing"], "ease_in")

    def test_slide_ease_out(self):
        """Test slide animation with ease_out."""
        frames = self.gen.generate_slide( self.base_frame, start_x=0, start_y=0, end_x=100, end_y=0, frame_count=10, easing="ease_out" )

        self.assertEqual(len(frames), 10)
        self.assertEqual(frames[0].offset_x, 0)
        self.assertEqual(frames[-1].offset_x, 100)
        self.assertEqual(frames[0].metadata["easing"], "ease_out")

    def test_slide_ease_in_out(self):
        """Test slide animation with ease_in_out."""
        frames = self.gen.generate_slide( self.base_frame, start_x=0, start_y=0, end_x=100, end_y=0, frame_count=10, easing="ease_in_out" )

        self.assertEqual(len(frames), 10)
        self.assertEqual(frames[0].offset_x, 0)
        self.assertEqual(frames[-1].offset_x, 100)
        self.assertEqual(frames[0].metadata["easing"], "ease_in_out")

    def test_slide_vertical(self):
        """Test vertical slide animation."""
        frames = self.gen.generate_slide( self.base_frame, start_x=0, start_y=-50, end_x=0, end_y=50, frame_count=11, easing="linear" )

        self.assertEqual(len(frames), 11)
        self.assertEqual(frames[0].offset_y, -50)
        self.assertEqual(frames[-1].offset_y, 50)
        self.assertEqual(frames[5].offset_y, 0)

    def test_slide_diagonal(self):
        """Test diagonal slide animation."""
        frames = self.gen.generate_slide( self.base_frame, start_x=-100, start_y=-100, end_x=100, end_y=100, frame_count=11, easing="linear" )

        self.assertEqual(len(frames), 11)
        self.assertEqual(frames[0].offset_x, -100)
        self.assertEqual(frames[0].offset_y, -100)
        self.assertEqual(frames[-1].offset_x, 100)
        self.assertEqual(frames[-1].offset_y, 100)

