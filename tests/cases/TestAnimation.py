from component.animation.core import Frame, Animation
from tests.mocks import MockSpritesheet

import sys
import unittest

sys.path.insert(0, ".")



class TestAnimation(unittest.TestCase):
    def test_animation_creation(self):
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.1), Frame(64, 0, 32, 32, 0.1) ]

        animation = Animation(name="walk", frames=frames)

        self.assertEqual(animation.name, "walk")
        self.assertEqual(len(animation.frames), 3)
        self.assertIs(animation.loop, True)
        self.assertEqual(animation.speed, 1.0)
        print("[PASS] test_animation_creation passed")

    def test_animation_duration(self):
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.2), Frame(64, 0, 32, 32, 0.15) ]

        animation = Animation(name="test", frames=frames)

        self.assertLess(abs(animation.duration() - 0.45), 0.001)
        print("[PASS] test_animation_duration passed")

    def test_animation_duration_with_speed(self):
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.1) ]

        anim1 = Animation(name="normal", frames=frames, speed=1.0)
        self.assertLess(abs(anim1.duration() - 0.2), 0.001)

        anim2 = Animation(name="fast", frames=frames, speed=2.0)
        self.assertLess(abs(anim2.duration() - 0.1), 0.001)

        anim3 = Animation(name="slow", frames=frames, speed=0.5)
        self.assertLess(abs(anim3.duration() - 0.4), 0.001)
        print("[PASS] test_animation_duration_with_speed passed")

    def test_animation_get_frame_at(self):
        # 0.0 - 0.1
        # 0.1 - 0.3
        # 0.3 - 0.4
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.2), Frame(64, 0, 32, 32, 0.1) ]

        animation = Animation(name="test", frames=frames, loop=True)

        self.assertEqual(animation.get_frame_at(0.05), frames[0])
        self.assertEqual(animation.get_frame_at(0.15), frames[1])
        self.assertEqual(animation.get_frame_at(0.35), frames[2])

        print("[PASS] test_animation_get_frame_at passed")

    def test_animation_looping(self):
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.1) ]

        animation = Animation(name="test", frames=frames, loop=True)

        # Duration is 0.2 seconds
        self.assertLess(abs(animation.duration() - 0.2), 0.001)

        frame_at_025 = animation.get_frame_at(0.25)
        self.assertEqual(frame_at_025, frames[0])

        frame_at_05 = animation.get_frame_at(0.5)
        self.assertEqual(frame_at_05, frames[0])

        print("[PASS] test_animation_looping passed")

    def test_animation_non_looping(self):
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.1) ]

        animation = Animation(name="test", frames=frames, loop=False)

        self.assertEqual(animation.get_frame_at(0.05), frames[0])
        self.assertEqual(animation.get_frame_at(0.15), frames[1])
        self.assertEqual(animation.get_frame_at(0.3), frames[1])
        self.assertEqual(animation.get_frame_at(1.0), frames[1])

        print("[PASS] test_animation_non_looping passed")

    def test_animation_get_frame_index_at(self):
        frames = [ Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.1), Frame(64, 0, 32, 32, 0.1) ]

        animation = Animation(name="test", frames=frames, loop=True)

        self.assertEqual(animation.get_frame_index_at(0.05), 0)
        self.assertEqual(animation.get_frame_index_at(0.15), 1)
        self.assertEqual(animation.get_frame_index_at(0.25), 2)
        self.assertEqual(animation.get_frame_index_at(0.35), 0)

        print("[PASS] test_animation_get_frame_index_at passed")

    def test_animation_frame_count(self):
        frames = [Frame(i * 32, 0, 32, 32, 0.1) for i in range(5)]
        animation = Animation(name="test", frames=frames)

        self.assertEqual(animation.frame_count(), 5)
        print("[PASS] test_animation_frame_count passed")

    def test_animation_with_speed(self):
        frames = [Frame(0, 0, 32, 32, 0.1), Frame(32, 0, 32, 32, 0.1)]
        animation = Animation(name="original", frames=frames, speed=1.0)
        fast_animation = animation.with_speed(2.0)

        self.assertEqual(animation.speed, 1.0)
        self.assertLess(abs(animation.duration() - 0.2), 0.001)
        self.assertEqual(fast_animation.speed, 2.0)
        self.assertLess(abs(fast_animation.duration() - 0.1), 0.001)
        self.assertEqual(fast_animation.name, "original")  # Name copied

        print("[PASS] test_animation_with_speed passed")

    def test_animation_reversed(self):
        frames = [ Frame(0, 0, 32, 32, 0.1, metadata={"index": 0}), Frame(32, 0, 32, 32, 0.1, metadata={"index": 1}), Frame(64, 0, 32, 32, 0.1, metadata={"index": 2}) ]

        animation = Animation(name="forward", frames=frames)
        reversed_anim = animation.reversed()

        self.assertEqual(reversed_anim.name, "forward_reversed")
        self.assertEqual(reversed_anim.frames[0].metadata["index"], 2)
        self.assertEqual(reversed_anim.frames[1].metadata["index"], 1)
        self.assertEqual(reversed_anim.frames[2].metadata["index"], 0)
        self.assertEqual(animation.frames[0].metadata["index"], 0)

        print("[PASS] test_animation_reversed passed")

    def test_animation_validation(self):
        with self.assertRaises(ValueError):
            Animation(name="empty", frames=[])

        with self.assertRaises(ValueError):
            frames = [Frame(0, 0, 32, 32, 0.1)]
            Animation(name="invalid_speed", frames=frames, speed=0)

        print("[PASS] test_animation_validation passed")

