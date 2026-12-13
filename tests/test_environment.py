from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from environment import (
    Action,
    BUILDING_POSITIONS,
    CUSTOMER_POSITIONS,
    GRID_SIZE,
    PIZZERIA_POSITION,
    GridEnvironment,
)
from visualize import render_environment_svg


class GridEnvironmentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.environment = GridEnvironment()

    def test_map_has_fixed_landmarks_and_non_overlapping_buildings(self) -> None:
        self.assertEqual(self.environment.position, (7, 7))
        self.assertEqual(PIZZERIA_POSITION, (7, 7))
        self.assertEqual(len(CUSTOMER_POSITIONS), 4)
        self.assertTrue(set(CUSTOMER_POSITIONS).isdisjoint(BUILDING_POSITIONS))
        self.assertNotIn(PIZZERIA_POSITION, BUILDING_POSITIONS)

    def test_valid_move_changes_position(self) -> None:
        self.assertTrue(self.environment.step(Action.RIGHT))
        self.assertEqual(self.environment.position, (7, 8))

    def test_building_and_map_edge_block_movement(self) -> None:
        for _ in range(5):
            self.assertTrue(self.environment.step(Action.LEFT))
        self.assertEqual(self.environment.position, (7, 2))
        self.assertFalse(self.environment.step(Action.UP))
        self.assertEqual(self.environment.position, (7, 2))

        self.environment.reset()
        for _ in range(7):
            self.assertTrue(self.environment.step(Action.UP))
        self.assertEqual(self.environment.position, (0, 7))
        self.assertFalse(self.environment.step(Action.UP))
        self.assertEqual(self.environment.position, (0, 7))

    def test_reset_returns_courier_to_pizzeria(self) -> None:
        self.environment.step(Action.RIGHT)
        self.assertEqual(self.environment.reset(), PIZZERIA_POSITION)

    def test_render_has_fifteen_rows_and_columns(self) -> None:
        rows = self.environment.render().splitlines()
        self.assertEqual(len(rows), GRID_SIZE)
        self.assertTrue(all(len(row.split()) == GRID_SIZE for row in rows))
        self.assertEqual(rows[7].split()[7], "A")

    def test_step_rejects_non_action_input(self) -> None:
        with self.assertRaises(TypeError):
            self.environment.step("up")  # type: ignore[arg-type]

    def test_svg_visualization_is_valid_and_contains_grid_landmarks(self) -> None:
        import xml.etree.ElementTree as ET

        svg = render_environment_svg(self.environment)
        root = ET.fromstring(svg)

        self.assertEqual(root.attrib["width"], "820")
        self.assertEqual(root.attrib["height"], "810")
        grid_cells = [
            element
            for element in root.iter("{http://www.w3.org/2000/svg}rect")
            if element.attrib.get("width") == "42"
            and element.attrib.get("height") == "42"
        ]
        self.assertEqual(len(grid_cells), GRID_SIZE * GRID_SIZE)
        self.assertIn(">C1</text>", svg)
        self.assertIn(">C4</text>", svg)
        self.assertIn(">P</text>", svg)
        self.assertIn(">K</text>", svg)


if __name__ == "__main__":
    unittest.main()
