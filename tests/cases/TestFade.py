"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestFade(unittest.TestCase):
    """Tests for fade animations."""

    def setUp(self):
        self.gen = ProceduralGenerator()
        self.base_frame = Frame(sprite_x=0, sprite_y=0, width=16, height=16, duration=0.1)

    def test_fade_in(self):
        """Test fade in animation."""
        frames = self.gen.generate_fade_in(self.base_frame, frame_count=10)

        self.assertEqual(len(frames), 10)

        # First frame should be fully transparent
        self.assertEqual(frames[0].metadata["alpha"], 0.0)

        # Last frame should be fully opaque
        self.assertEqual(frames[-1].metadata["alpha"], 1.0)

        # Alpha should increase monotonically
        alphas = [f.metadata["alpha"] for f in frames]
        self.assertEqual(alphas, sorted(alphas))

    def test_fade_out(self):
        """Test fade out animation."""
        frames = self.gen.generate_fade_out(self.base_frame, frame_count=10)

        self.assertEqual(len(frames), 10)

        # First frame should be fully opaque
        self.assertEqual(frames[0].metadata["alpha"], 1.0)

        # Last frame should be fully transparent
        self.assertEqual(frames[-1].metadata["alpha"], 0.0)

        # Alpha should decrease monotonically
        alphas = [f.metadata["alpha"] for f in frames]
        self.assertEqual(alphas, sorted(alphas, reverse=True))

