"""
Comprehensive tests for Tile and Tilemap.
"""
import sys
import unittest

sys.path.insert(0, ".")

from component.animation.core import Tile, Tilemap, Animation
from tests.mocks import MockSpritesheet



class TestTile(unittest.TestCase):
    # =============================================================================
    # Tile Tests
    # =============================================================================

    def test_tile_creation(self):
        """Test creating a basic tile."""
        tile = Tile(tile_id=5)

        self.assertEqual(tile.tile_id, 5)
        self.assertIsNone(tile.animation)
        self.assertIs(tile.collision, False)
        self.assertEqual(tile.metadata, {})
        self.assertIs(tile.is_animated(), False)
        print("[PASS] test_tile_creation passed")

    def test_tile_with_collision(self):
        """Test tile with collision."""
        tile = Tile(tile_id=10, collision=True)

        self.assertEqual(tile.tile_id, 10)
        self.assertIs(tile.collision, True)
        print("[PASS] test_tile_with_collision passed")

    def test_tile_with_metadata(self):
        """Test tile with metadata."""
        tile = Tile(tile_id=3, metadata={"type": "water", "damage": 5})

        self.assertEqual(tile.metadata["type"], "water")
        self.assertEqual(tile.metadata["damage"], 5)
        print("[PASS] test_tile_with_metadata passed")

    def test_tile_with_animation(self):
        """Test animated tile."""
        sheet = MockSpritesheet()
        frames = sheet.create_test_frames(count=4, duration=0.1)
        animation = Animation("water", frames, loop=True)

        tile = Tile(tile_id=0, animation=animation)

        self.assertIs(tile.is_animated(), True)
        self.assertIs(tile.animation, animation)
        print("[PASS] test_tile_with_animation passed")

    def test_tile_validation(self):
        """Test tile ID validation."""
        # Valid tile
        Tile(tile_id=0)
        Tile(tile_id=100)

        # Invalid tile ID
        with self.assertRaises(ValueError) as cm:
            Tile(tile_id=-1)
        self.assertIn("non-negative", str(cm.exception))

        print("[PASS] test_tile_validation passed")

    def test_tile_with_metadata_method(self):
        """Test with_metadata method."""
        tile = Tile(tile_id=5, metadata={"a": 1})

        new_tile = tile.with_metadata(b=2, c=3)

        # Original unchanged
        self.assertEqual(tile.metadata, {"a": 1})

        # New tile has merged metadata
        self.assertEqual(new_tile.metadata, {"a": 1, "b": 2, "c": 3})
        self.assertEqual(new_tile.tile_id, 5)
        print("[PASS] test_tile_with_metadata_method passed")

    def test_tile_with_collision_method(self):
        """Test with_collision method."""
        tile = Tile(tile_id=7, collision=False)

        new_tile = tile.with_collision(True)

        # Original unchanged
        self.assertIs(tile.collision, False)

        # New tile has updated collision
        self.assertIs(new_tile.collision, True)
        self.assertEqual(new_tile.tile_id, 7)
        print("[PASS] test_tile_with_collision_method passed")

