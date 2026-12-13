"""A* pathfinding on a four-directional square grid."""

from heapq import heappop, heappush
from itertools import count

from src.environment import Position


def astar_search(
    start: Position,
    goal: Position,
    grid_size: int,
    blocked_cells: frozenset[Position] | set[Position],
) -> list[Position] | None:
    """Find a shortest path, excluding start and including goal."""
    if grid_size <= 0:
        raise ValueError("grid_size must be positive")

    def in_bounds(position: Position) -> bool:
        row, column = position
        return 0 <= row < grid_size and 0 <= column < grid_size

    if not in_bounds(start) or not in_bounds(goal):
        return None
    if start == goal:
        return []
    if goal in blocked_cells:
        return None

    def heuristic(position: Position) -> int:
        return abs(position[0] - goal[0]) + abs(position[1] - goal[1])

    frontier: list[tuple[int, int, int, Position]] = []
    order = count()
    heappush(frontier, (heuristic(start), 0, next(order), start))
    came_from: dict[Position, Position] = {}
    cost_so_far = {start: 0}
    neighbors = ((-1, 0), (1, 0), (0, -1), (0, 1))

    while frontier:
        _, current_cost, _, current = heappop(frontier)
        if current_cost != cost_so_far.get(current):
            continue
        if current == goal:
            path: list[Position] = []
            while current != start:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path

        for row_delta, column_delta in neighbors:
            neighbor = (
                current[0] + row_delta,
                current[1] + column_delta,
            )
            if not in_bounds(neighbor) or neighbor in blocked_cells:
                continue

            new_cost = current_cost + 1
            if new_cost >= cost_so_far.get(neighbor, grid_size * grid_size + 1):
                continue

            cost_so_far[neighbor] = new_cost
            came_from[neighbor] = current
            heappush(
                frontier,
                (
                    new_cost + heuristic(neighbor),
                    new_cost,
                    next(order),
                    neighbor,
                ),
            )

    return None
