from component.animation.core import Frame, Animation
from tests.mocks import MockSpritesheet

import sys
import unittest

sys.path.insert(0, ".")



class TestFrame(unittest.TestCase):
    def test_frame_creation(self):
        frame = Frame( sprite_x=0, sprite_y=0, width=32, height=32, duration=0.1 )

        self.assertEqual(frame.sprite_x, 0)
        self.assertEqual(frame.sprite_y, 0)
        self.assertEqual(frame.width, 32)
        self.assertEqual(frame.height, 32)
        self.assertEqual(frame.duration, 0.1)
        self.assertEqual(frame.offset_x, 0)
        self.assertEqual(frame.offset_y, 0)
        self.assertIs(frame.flip_h, False)
        self.assertIs(frame.flip_v, False)
        self.assertEqual(frame.metadata, {})
        print("[PASS] test_frame_creation passed")

    def test_frame_with_offsets(self):
        frame = Frame( sprite_x=32, sprite_y=64, width=16, height=24, duration=0.15, offset_x=-2, offset_y=3 )

        self.assertEqual(frame.offset_x, -2)
        self.assertEqual(frame.offset_y, 3)
        print("[PASS] test_frame_with_offsets passed")

    def test_frame_with_flips(self):
        frame = Frame( sprite_x=0, sprite_y=0, width=32, height=32, duration=0.1, flip_h=True, flip_v=True )

        self.assertIs(frame.flip_h, True)
        self.assertIs(frame.flip_v, True)
        print("[PASS] test_frame_with_flips passed")

    def test_frame_with_metadata(self):
        frame = Frame( sprite_x=0, sprite_y=0, width=32, height=32, duration=0.1, metadata={"type": "walk", "step": 1, "description": "left foot forward"} )

        self.assertEqual(frame.metadata["type"], "walk")
        self.assertEqual(frame.metadata["step"], 1)
        self.assertEqual(frame.metadata["description"], "left foot forward")
        print("[PASS] test_frame_with_metadata passed")

    def test_frame_validation(self):
        with self.assertRaises(ValueError):
            Frame(0, 0, 0, 32, 0.1)

        with self.assertRaises(ValueError):
            Frame(0, 0, 32, -1, 0.1)

        with self.assertRaises(ValueError):
            Frame(0, 0, 32, 32, 0)

        print("[PASS] test_frame_validation passed")

    def test_frame_bounds(self):
        frame = Frame( sprite_x=64, sprite_y=128, width=48, height=64, duration=0.1 )

        bounds = frame.bounds()
        self.assertEqual(bounds, (64, 128, 48, 64))
        print("[PASS] test_frame_bounds passed")

    def test_frame_with_metadata_method(self):
        frame = Frame( sprite_x=0, sprite_y=0, width=32, height=32, duration=0.1, metadata={"type": "walk"} )

        new_frame = frame.with_metadata(step=2, direction="right")

        self.assertNotIn("step", frame.metadata)
        self.assertNotIn("direction", frame.metadata)
        self.assertEqual(new_frame.metadata["type"], "walk")
        self.assertEqual(new_frame.metadata["step"], 2)
        self.assertEqual(new_frame.metadata["direction"], "right")
        self.assertEqual(new_frame.sprite_x, frame.sprite_x)
        self.assertEqual(new_frame.width, frame.width)
        print("[PASS] test_frame_with_metadata_method passed")

