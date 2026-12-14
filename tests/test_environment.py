import unittest

from src.environment import (
    Action,
    BUILDING_POSITIONS,
    CUSTOMER_POSITIONS,
    GATE_MAX_USES,
    GATE_POSITIONS,
    GRID_SIZE,
    PIZZERIA_POSITION,
    GridEnvironment,
)
from src.courier_env import CourierEnv
from src.baseline_agent import GreedyCourierAgent
from src.pathfinding import astar_search
from src.visualize import render_environment_svg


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

    def test_gate_closes_after_usage_exceeds_limit_and_reset_reopens_it(self) -> None:
        gate = GATE_POSITIONS[0]
        self.assertEqual(GATE_MAX_USES[gate], 1)

        self.assertTrue(self.environment.step(Action.UP))
        self.assertEqual(self.environment.gate_usage[gate], 1)
        self.assertEqual(self.environment.gate_status[gate], "open")
        self.assertTrue(self.environment.step(Action.DOWN))

        self.assertTrue(self.environment.step(Action.UP))
        self.assertEqual(self.environment.gate_usage[gate], 2)
        self.assertEqual(self.environment.gate_status[gate], "closed")
        self.assertTrue(self.environment.step(Action.DOWN))
        self.assertFalse(self.environment.step(Action.UP))

        self.environment.reset()
        self.assertEqual(self.environment.gate_usage[gate], 0)
        self.assertEqual(self.environment.gate_status[gate], "open")
        self.assertTrue(self.environment.step(Action.UP))

    def test_render_has_fifteen_rows_and_columns(self) -> None:
        rows = self.environment.render().splitlines()
        self.assertEqual(len(rows), GRID_SIZE)
        self.assertTrue(all(len(row.split()) == GRID_SIZE for row in rows))
        self.assertEqual(rows[7].split()[7], "A")

    def test_step_rejects_non_action_input(self) -> None:
        with self.assertRaises(TypeError):
            self.environment.step("up")  # type: ignore[arg-type]

    def test_astar_returns_shortest_path_around_buildings_and_closed_gates(self) -> None:
        blocked = BUILDING_POSITIONS | {GATE_POSITIONS[0]}
        path = astar_search(
            PIZZERIA_POSITION,
            CUSTOMER_POSITIONS[0],
            GRID_SIZE,
            blocked,
        )
        unblocked_path = astar_search(
            PIZZERIA_POSITION,
            CUSTOMER_POSITIONS[0],
            GRID_SIZE,
            BUILDING_POSITIONS,
        )

        self.assertIsNotNone(path)
        self.assertIsNotNone(unblocked_path)
        assert path is not None
        assert unblocked_path is not None
        self.assertEqual(path[-1], CUSTOMER_POSITIONS[0])
        self.assertNotIn(GATE_POSITIONS[0], path)
        self.assertTrue(all(position not in blocked for position in path))
        self.assertGreaterEqual(len(path), len(unblocked_path))

    def test_astar_handles_equal_endpoints_and_unreachable_goals(self) -> None:
        self.assertEqual(astar_search((0, 0), (0, 0), 3, set()), [])
        self.assertIsNone(astar_search((0, 0), (0, 2), 3, {(0, 1), (1, 0)}))

    def test_courier_delivery_tip_decay_and_reset(self) -> None:
        courier = CourierEnv(tip_decay=0.5)
        observation, _ = courier.reset(seed=7)
        self.assertTrue(courier.observation_space.contains(observation))

        observation, reward, terminated, truncated, info = courier.step(0)

        self.assertFalse(terminated)
        self.assertFalse(truncated)
        self.assertEqual(info["order_status"][0], 1)
        self.assertLess(info["tips"][0], float(courier.initial_tips[0]))
        self.assertGreater(reward, 20.0)
        self.assertTrue(courier.observation_space.contains(observation))

        reset_observation, reset_info = courier.reset()
        self.assertEqual(reset_info["position"], PIZZERIA_POSITION)
        self.assertEqual(reset_info["order_status"], (0, 0, 0, 0))
        self.assertEqual(reset_info["steps"], 0)
        self.assertEqual(reset_info["energy"], courier.max_energy)
        self.assertTrue(all(usage == 0 for usage in reset_info["gate_usage"].values()))
        self.assertTrue(courier.observation_space.contains(reset_observation))

    def test_courier_cancels_orders_when_tips_drop_below_zero(self) -> None:
        courier = CourierEnv(initial_tip=0.5, tip_decay=1.0)
        courier.reset()

        _, reward, terminated, truncated, info = courier.step(0)

        self.assertTrue(terminated)
        self.assertFalse(truncated)
        self.assertEqual(info["order_status"], (2, 2, 2, 2))
        self.assertLess(reward, -40.0)

    def test_courier_energy_depletion_ends_episode_and_reset_restores_energy(self) -> None:
        courier = CourierEnv(max_energy=2)
        courier.reset()

        _, reward, terminated, truncated, info = courier.step(0)

        self.assertTrue(terminated)
        self.assertFalse(truncated)
        self.assertEqual(info["energy"], 0)
        self.assertEqual(info["steps"], 2)
        self.assertLessEqual(reward, -20.0)

        _, reset_info = courier.reset()
        self.assertEqual(reset_info["energy"], 2)
        self.assertEqual(reset_info["position"], PIZZERIA_POSITION)

    def test_courier_delivers_all_orders_and_returns_to_pizzeria(self) -> None:
        courier = CourierEnv(max_energy=100, tip_decay=0.1)
        courier.reset(seed=11)

        for action in (0, 1, 2, 3):
            _, _, terminated, truncated, _ = courier.step(action)
            self.assertFalse(terminated)
            self.assertFalse(truncated)

        _, reward, terminated, truncated, info = courier.step(4)

        self.assertTrue(terminated)
        self.assertFalse(truncated)
        self.assertEqual(info["position"], PIZZERIA_POSITION)
        self.assertEqual(info["order_status"], (1, 1, 1, 1))
        self.assertLess(reward, 0)

    def test_courier_penalizes_inactive_targets_and_unreachable_routes(self) -> None:
        courier = CourierEnv()
        courier.reset()
        courier.step(0)
        position_before_invalid_action = courier.grid.position

        _, reward, terminated, _, info = courier.step(0)

        self.assertEqual(reward, -5.0)
        self.assertFalse(terminated)
        self.assertEqual(info["position"], position_before_invalid_action)

        courier.reset()
        for gate in GATE_POSITIONS:
            courier.grid.gate_status[gate] = "closed"
        _, reward, _, _, info = courier.step(1)
        self.assertEqual(reward, -5.0)
        self.assertEqual(info["position"], PIZZERIA_POSITION)

    def test_courier_truncates_at_step_limit(self) -> None:
        courier = CourierEnv(max_steps=1)
        courier.reset()

        _, _, terminated, truncated, info = courier.step(0)

        self.assertFalse(terminated)
        self.assertTrue(truncated)
        self.assertEqual(info["steps"], 1)

    def test_greedy_agent_completes_courier_episode(self) -> None:
        courier = CourierEnv(max_energy=100, tip_decay=0.1)
        agent = GreedyCourierAgent()
        courier.reset(seed=11)

        terminated = False
        truncated = False
        info = {}
        for _ in range(20):
            _, _, terminated, truncated, info = courier.step(
                agent.select_action(courier)
            )
            if terminated or truncated:
                break

        self.assertTrue(terminated)
        self.assertFalse(truncated)
        self.assertEqual(info["position"], PIZZERIA_POSITION)
        self.assertEqual(info["order_status"], (1, 1, 1, 1))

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
        self.assertIn(">G</text>", svg)
        self.assertIn("brama (G otwarta, X zamknięta)", svg)


if __name__ == "__main__":
    unittest.main()