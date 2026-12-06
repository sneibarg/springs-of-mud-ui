"""
Tests for ProceduralGenerator animation generation.
"""
import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from component.animation.core import Frame, ProceduralGenerator



class TestProceduralGeneratorProtocol(unittest.TestCase):
    """Tests for the FrameGenerator protocol implementation."""

    def setUp(self):
        self.gen = ProceduralGenerator()

    def test_generator_protocol_walk_cycle(self):
        """Test generate() with walk_cycle description."""
        frames = self.gen.generate("walk_cycle", frame_count=4, frame_width=16, frame_height=16)

        self.assertEqual(len(frames), 4)
        self.assertTrue(all(isinstance(f, Frame) for f in frames))
        self.assertEqual(frames[0].metadata["frame_type"], "walk")
        self.assertEqual(frames[0].sprite_x, 0)
        self.assertEqual(frames[1].sprite_x, 16)
        self.assertEqual(frames[2].sprite_x, 32)

    def test_generator_protocol_invalid(self):
        """Test generate() with invalid description."""
        with self.assertRaises(ValueError) as context:
            self.gen.generate("invalid_animation_type")
        self.assertIn("Unknown animation type", str(context.exception))

