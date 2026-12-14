"""Greedy baseline agent for the courier environment."""

from __future__ import annotations

from src.courier_env import CourierEnv
from src.environment import CUSTOMER_POSITIONS, GRID_SIZE, PIZZERIA_POSITION
from src.pathfinding import astar_search


class GreedyCourierAgent:
    """Choose the active customer with the highest tip-to-distance ratio."""

    def select_action(self, env: CourierEnv) -> int:
        best_action = len(CUSTOMER_POSITIONS)
        best_score = -1.0

        for index, status in enumerate(env.order_status):
            if status != 0:
                continue

            path = astar_search(
                env.grid.position,
                CUSTOMER_POSITIONS[index],
                GRID_SIZE,
                env.grid.blocked_cells,
            )
            if path is None:
                continue

            score = float(env.tips[index]) / (len(path) + 1)
            if score > best_score:
                best_score = score
                best_action = index

        return best_action

    def act(self, env: CourierEnv) -> int:
        """Compatibility alias for select_action."""
        return self.select_action(env)


def evaluate_baseline(n_episodes: int = 100, seed: int = 42) -> dict[str, float]:
    """Evaluate the greedy agent and return aggregate episode metrics."""
    if n_episodes <= 0:
        raise ValueError("n_episodes must be positive")

    env = CourierEnv()
    agent = GreedyCourierAgent()
    episode_rewards: list[float] = []
    delivery_rates: list[float] = []
    return_rates: list[float] = []
    episode_steps: list[int] = []

    for episode in range(n_episodes):
        env.reset(seed=seed + episode)
        episode_reward = 0.0
        terminated = False
        truncated = False
        info = {}

        while not terminated and not truncated:
            _, reward, terminated, truncated, info = env.step(
                agent.select_action(env)
            )
            episode_reward += reward

        delivered = sum(status == 1 for status in info["order_status"])
        episode_rewards.append(episode_reward)
        delivery_rates.append(delivered / len(CUSTOMER_POSITIONS))
        return_rates.append(
            float(
                terminated
                and delivered > 0
                and info["position"] == PIZZERIA_POSITION
                and info["energy"] > 0
            )
        )
        episode_steps.append(info["steps"])

    count = float(n_episodes)
    return {
        "mean_reward": sum(episode_rewards) / count,
        "delivery_rate": sum(delivery_rates) / count,
        "return_rate": sum(return_rates) / count,
        "mean_steps": sum(episode_steps) / count,
    }
