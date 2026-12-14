"""Hierarchical Gymnasium environment for the pizza courier."""

import math
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces
from numpy.typing import NDArray

from src.environment import (
    CUSTOMER_POSITIONS,
    GATE_POSITIONS,
    GRID_SIZE,
    PIZZERIA_POSITION,
    Action,
    GridEnvironment,
    Position,
)
from src.pathfinding import astar_search

STEP_PENALTY = -0.1
DELIVERY_REWARD = 20.0
ORDER_CANCELLATION_PENALTY = -10.0
ENERGY_DEPLETION_PENALTY = -20.0
INVALID_ACTION_PENALTY = -5.0

_MOVEMENT_ACTIONS: dict[Position, Action] = {
    (-1, 0): Action.UP,
    (1, 0): Action.DOWN,
    (0, -1): Action.LEFT,
    (0, 1): Action.RIGHT,
}


class CourierEnv(gym.Env[NDArray[np.float32], int]):
    """RL selects a customer; A* executes the route one grid cell at a time."""

    metadata = {"render_modes": ["ansi"], "render_fps": 4}

    def __init__(
        self,
        max_energy: int = 55,
        max_steps: int = 150,
        tip_decay: float = 0.25,
        initial_tip: float | None = None,
        render_mode: str | None = None,
    ) -> None:
        super().__init__()
        if max_energy <= 0:
            raise ValueError("max_energy must be positive")
        if max_steps <= 0:
            raise ValueError("max_steps must be positive")
        if not math.isfinite(tip_decay) or tip_decay < 0:
            raise ValueError("tip_decay must be a finite, non-negative number")
        if initial_tip is not None and (
            not math.isfinite(initial_tip) or initial_tip < 0
        ):
            raise ValueError("initial_tip must be a finite, non-negative number")
        if render_mode not in (None, "ansi"):
            raise ValueError("render_mode must be None or 'ansi'")

        self.max_energy = max_energy
        self.max_steps = max_steps
        self.tip_decay = tip_decay
        self.render_mode = render_mode
        self.grid = GridEnvironment()
        self.action_space = spaces.Discrete(len(CUSTOMER_POSITIONS) + 1)

        default_tips = [
            4.0
            + 1.5
            * (
                abs(PIZZERIA_POSITION[0] - customer[0])
                + abs(PIZZERIA_POSITION[1] - customer[1])
            )
            for customer in CUSTOMER_POSITIONS
        ]
        if initial_tip is not None:
            default_tips = [initial_tip] * len(CUSTOMER_POSITIONS)
        self.initial_tips = np.asarray(default_tips, dtype=np.float32)
        self.order_status = np.zeros(len(CUSTOMER_POSITIONS), dtype=np.int8)
        self.tips = self.initial_tips.copy()
        self.energy = max_energy
        self.steps = 0
        self.decision_steps = 0

        observation_size = (
            2
            + 2
            + len(CUSTOMER_POSITIONS) * 2
            + len(GATE_POSITIONS)
            + len(CUSTOMER_POSITIONS)
            + 1
        )
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(observation_size,),
            dtype=np.float32,
        )

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[NDArray[np.float32], dict[str, Any]]:
        super().reset(seed=seed)
        self.grid.reset()
        self.order_status.fill(0)
        self.tips = self.initial_tips.copy()
        self.energy = self.max_energy
        self.steps = 0
        self.decision_steps = 0
        return self._get_observation(), self._get_info()

    def step(
        self,
        action: int,
    ) -> tuple[NDArray[np.float32], float, bool, bool, dict[str, Any]]:
        self.decision_steps += 1
        reward = 0.0
        target: Position | None = None
        customer_index: int | None = None

        if self.action_space.contains(action):
            action_index = int(action)
            if action_index < len(CUSTOMER_POSITIONS):
                if self.order_status[action_index] == 0:
                    customer_index = action_index
                    target = CUSTOMER_POSITIONS[action_index]
            else:
                target = PIZZERIA_POSITION

        if target is None:
            reward += INVALID_ACTION_PENALTY
        else:
            path = astar_search(
                self.grid.position,
                target,
                GRID_SIZE,
                self.grid.blocked_cells,
            )
            if path is None:
                reward += INVALID_ACTION_PENALTY
            else:
                for next_position in path:
                    if self.steps >= self.max_steps or self.energy <= 0:
                        break

                    current = self.grid.position
                    delta = (
                        next_position[0] - current[0],
                        next_position[1] - current[1],
                    )
                    movement = _MOVEMENT_ACTIONS[delta]
                    if not self.grid.step(movement):
                        reward += INVALID_ACTION_PENALTY
                        break

                    self.steps += 1
                    self.energy -= 1
                    reward += STEP_PENALTY + self._decay_tips()

                    if self.energy <= 0 or self.steps >= self.max_steps:
                        break

                if (
                    customer_index is not None
                    and self.grid.position == target
                    and self.order_status[customer_index] == 0
                ):
                    reward += DELIVERY_REWARD + float(self.tips[customer_index])
                    self.order_status[customer_index] = 1

        terminated, successful = self._termination_state()
        if self.energy <= 0 and not successful:
            reward += ENERGY_DEPLETION_PENALTY
            terminated = True

        truncated = not terminated and (
            self.steps >= self.max_steps
            or self.decision_steps >= self.max_steps
        )
        return (
            self._get_observation(),
            reward,
            terminated,
            truncated,
            self._get_info(),
        )

    def render(self) -> str | None:
        if self.render_mode == "ansi":
            return self.grid.render()
        return None

    def _decay_tips(self) -> float:
        cancellations = 0
        for index, status in enumerate(self.order_status):
            if status != 0:
                continue
            self.tips[index] -= self.tip_decay
            if self.tips[index] < 0:
                self.order_status[index] = 2
                cancellations += 1
        return cancellations * ORDER_CANCELLATION_PENALTY

    def _termination_state(self) -> tuple[bool, bool]:
        no_active_orders = not np.any(self.order_status == 0)
        any_delivered = bool(np.any(self.order_status == 1))
        returned_to_base = self.grid.position == PIZZERIA_POSITION

        successful = no_active_orders and any_delivered and returned_to_base
        all_cancelled = no_active_orders and not any_delivered
        return successful or all_cancelled, successful

    def _get_observation(self) -> NDArray[np.float32]:
        row, column = self.grid.position
        max_tip = max(float(np.max(self.initial_tips)), 1.0)
        observation = [
            row / (GRID_SIZE - 1),
            column / (GRID_SIZE - 1),
            self.energy / self.max_energy,
            min(self.steps / self.max_steps, 1.0),
            *(float(status) / 2.0 for status in self.order_status),
            *(
                min(max(float(tip), 0.0) / max_tip, 1.0)
                for tip in self.tips
            ),
            *(
                1.0 if self.grid.gate_status[position] == "open" else 0.0
                for position in GATE_POSITIONS
            ),
            *self._normalized_distances(),
        ]
        return np.asarray(observation, dtype=np.float32)

    def _normalized_distances(self) -> list[float]:
        goals = (*CUSTOMER_POSITIONS, PIZZERIA_POSITION)
        max_distance = GRID_SIZE * GRID_SIZE
        distances: list[float] = []
        for goal in goals:
            path = astar_search(
                self.grid.position,
                goal,
                GRID_SIZE,
                self.grid.blocked_cells,
            )
            distances.append(
                1.0 if path is None else min(len(path) / max_distance, 1.0)
            )
        return distances

    def _get_info(self) -> dict[str, Any]:
        return {
            "position": self.grid.position,
            "energy": self.energy,
            "steps": self.steps,
            "decision_steps": self.decision_steps,
            "order_status": tuple(int(status) for status in self.order_status),
            "tips": tuple(float(tip) for tip in self.tips),
            "gate_usage": dict(self.grid.gate_usage),
            "gate_status": dict(self.grid.gate_status),
        }