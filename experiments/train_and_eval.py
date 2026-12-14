"""Train and compare PPO with the greedy courier baseline."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.baseline_agent import evaluate_baseline
from src.courier_env import CourierEnv
from src.environment import CUSTOMER_POSITIONS, PIZZERIA_POSITION


HYPERPARAMETERS: dict[str, float | int] = {
    "learning_rate": 3e-4,
    "gamma": 0.99,
    "n_steps": 1024,
    "batch_size": 64,
    "total_timesteps": 50_000,
    "seed": 42,
}


def _evaluate_ppo(
    model: PPO,
    n_episodes: int = 100,
    seed: int = 42,
) -> dict[str, float]:
    env = CourierEnv()
    episode_rewards: list[float] = []
    delivery_rates: list[float] = []
    return_rates: list[float] = []
    episode_steps: list[int] = []

    for episode in range(n_episodes):
        observation, _ = env.reset(seed=seed + episode)
        episode_reward = 0.0
        terminated = False
        truncated = False
        info: dict[str, Any] = {}

        while not terminated and not truncated:
            action, _ = model.predict(observation, deterministic=True)
            observation, reward, terminated, truncated, info = env.step(
                int(action)
            )
            episode_reward += reward

        delivered = sum(
            status == 1 for status in info["order_status"]
        )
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


def _print_metrics(title: str, metrics: dict[str, float]) -> None:
    print(f"\n{title}")
    print(f"{'Metryka':<18}{'Wartość':>12}")
    print("-" * 30)
    for name, value in metrics.items():
        print(f"{name:<18}{value:>12.4f}")


def _save_learning_curve(log_dir: Path, output_path: Path) -> None:
    monitor_path = log_dir / "monitor.csv"
    with monitor_path.open("r", encoding="utf-8", newline="") as monitor:
        lines = monitor.readlines()

    header_index = next(
        (
            index
            for index, line in enumerate(lines)
            if line.strip() == "r,l,t"
        ),
        None,
    )
    if header_index is None:
        raise RuntimeError("Monitor log does not contain a valid CSV header")

    rows = list(csv.DictReader(lines[header_index:]))
    if not rows:
        raise RuntimeError("Monitor did not record any completed episodes")

    rewards = [float(row["r"]) for row in rows]
    episode_lengths = [int(row["l"]) for row in rows]
    steps: list[int] = []
    total_steps = 0
    for length in episode_lengths:
        total_steps += length
        steps.append(total_steps)

    figure, axis = plt.subplots(figsize=(8, 5))
    axis.plot(steps, rewards)
    axis.set_xlabel("Liczba kroków")
    axis.set_ylabel("Nagroda epizodu")
    axis.set_title("Krzywa uczenia PPO")
    axis.grid(True, alpha=0.3)
    figure.tight_layout()
    figure.savefig(output_path)
    plt.close(figure)


def main() -> None:
    results_dir = Path("results")
    log_dir = results_dir / "monitor_logs"
    results_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    baseline_metrics = evaluate_baseline(n_episodes=100, seed=42)
    _print_metrics("Agent bazowy (GreedyCourierAgent)", baseline_metrics)

    env = CourierEnv()
    monitor = Monitor(env, filename=str(log_dir / "monitor.csv"))
    model = PPO(
        "MlpPolicy",
        monitor,
        learning_rate=float(HYPERPARAMETERS["learning_rate"]),
        gamma=float(HYPERPARAMETERS["gamma"]),
        n_steps=int(HYPERPARAMETERS["n_steps"]),
        batch_size=int(HYPERPARAMETERS["batch_size"]),
        seed=int(HYPERPARAMETERS["seed"]),
        verbose=1,
    )
    model.learn(total_timesteps=int(HYPERPARAMETERS["total_timesteps"]))
    model.save(str(results_dir / "ppo_courier"))

    ppo_metrics = _evaluate_ppo(
        model,
        n_episodes=100,
        seed=int(HYPERPARAMETERS["seed"]),
    )
    _print_metrics("PPO", ppo_metrics)

    print("\nPorównanie agentów")
    print(f"{'Metryka':<18}{'Bazowy':>12}{'PPO':>12}")
    print("-" * 42)
    for name in baseline_metrics:
        print(
            f"{name:<18}"
            f"{baseline_metrics[name]:>12.4f}"
            f"{ppo_metrics[name]:>12.4f}"
        )

    _save_learning_curve(log_dir, results_dir / "learning_curve.png")
    comparison = {
        "baseline": baseline_metrics,
        "ppo": ppo_metrics,
        "hyperparameters": HYPERPARAMETERS,
    }
    with (results_dir / "experiment_baseline_vs_ppo.json").open(
        "w",
        encoding="utf-8",
    ) as output:
        json.dump(comparison, output, indent=2, ensure_ascii=False)
        output.write("\n")


if __name__ == "__main__":
    main()
