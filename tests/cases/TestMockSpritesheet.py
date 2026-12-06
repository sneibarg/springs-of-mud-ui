from component.animation.core import Frame, Animation
from tests.mocks import MockSpritesheet

import sys
import unittest

sys.path.insert(0, ".")



class TestMockSpritesheet(unittest.TestCase):
    # =============================================================================
    # Integration Tests with MockSpritesheet
    # =============================================================================

    def test_mock_spritesheet_basic(self):
        spritesheet = MockSpritesheet(width=256, height=256)
        frame = spritesheet.get_frame(0, 0, 32, 32)

        self.assertEqual(frame.sprite_x, 0)
        self.assertEqual(frame.sprite_y, 0)
        self.assertEqual(frame.width, 32)
        self.assertEqual(frame.height, 32)

        print("[PASS] test_mock_spritesheet_basic passed")

    def test_mock_spritesheet_draw_tracking(self):
        spritesheet = MockSpritesheet()
        frame = Frame(0, 0, 32, 32, 0.1)

        self.assertEqual(spritesheet.get_draw_count(), 0)
        spritesheet.draw_frame(None, frame, 100, 200)
        self.assertEqual(spritesheet.get_draw_count(), 1)

        last_draw = spritesheet.get_last_draw()
        self.assertEqual(last_draw["x"], 100)
        self.assertEqual(last_draw["y"], 200)
        self.assertEqual(last_draw["frame"], frame)

        print("[PASS] test_mock_spritesheet_draw_tracking passed")

    def test_mock_spritesheet_create_test_frames(self):
        spritesheet = MockSpritesheet(width=256, height=256)
        frames = spritesheet.create_test_frames(count=4, duration=0.15)

        self.assertEqual(len(frames), 4)
        self.assertEqual(frames[0].sprite_x, 0)
        self.assertEqual(frames[1].sprite_x, 64)  # 256 / 4 = 64
        self.assertEqual(frames[2].sprite_x, 128)
        self.assertEqual(frames[3].sprite_x, 192)

        for frame in frames:
            self.assertEqual(frame.duration, 0.15)
            self.assertIs(frame.metadata["test"], True)

        print("[PASS] test_mock_spritesheet_create_test_frames passed")

    def test_animation_with_mock_spritesheet(self):
        """Integration test: Animation with MockSpritesheet."""
        spritesheet = MockSpritesheet()

        frames = spritesheet.create_test_frames(count=3, duration=0.1)
        animation = Animation(name="walk", frames=frames, loop=True)

        self.assertEqual(animation.frame_count(), 3)
        self.assertLess(abs(animation.duration() - 0.3), 0.001)

        frame_at_0 = animation.get_frame_at(0.05)
        frame_at_1 = animation.get_frame_at(0.15)
        frame_at_2 = animation.get_frame_at(0.25)

        self.assertEqual(frame_at_0, frames[0])
        self.assertEqual(frame_at_1, frames[1])
        self.assertEqual(frame_at_2, frames[2])
        for i, frame in enumerate(frames):
            spritesheet.draw_frame(None, frame, i * 40, 100)

        self.assertEqual(spritesheet.get_draw_count(), 3)

        print("[PASS] test_animation_with_mock_spritesheet passed")

