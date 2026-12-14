"""Static 15x15 city grid for the pizza courier environment."""

from enum import Enum
from typing import Literal

Position = tuple[int, int]
GateStatus = Literal["open", "closed"]

GRID_SIZE = 15
PIZZERIA_POSITION: Position = (7, 7)
CUSTOMER_POSITIONS: tuple[Position, ...] = (
    (4, 7),   # dystans Manhattan = 3 (bliski)
    (7, 13),  # dystans Manhattan = 6 (średni)
    (14, 3),  # dystans Manhattan = 11 (daleki)
    (0, 14),  # dystans Manhattan = 14 (bardzo daleki)
)
GATE_POSITIONS: tuple[Position, ...] = ((6, 7), (7, 8), (8, 7), (7, 6))
GATE_MAX_USES: dict[Position, int] = {position: 1 for position in GATE_POSITIONS}

BUILDING_POSITIONS = frozenset(
    (row, column)
    for row in range(GRID_SIZE)
    for column in range(GRID_SIZE)
    if row % 4 in (1, 2) and column % 4 in (1, 2)
)


class Action(Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


_ACTION_DELTAS: dict[Action, Position] = {
    Action.UP: (-1, 0),
    Action.DOWN: (1, 0),
    Action.LEFT: (0, -1),
    Action.RIGHT: (0, 1),
}


class GridEnvironment:
    """A deterministic grid with fixed landmarks, buildings, and episode gates."""

    def __init__(self) -> None:
        self._position = PIZZERIA_POSITION
        self.gate_usage = {position: 0 for position in GATE_POSITIONS}
        self.gate_status: dict[Position, GateStatus] = {
            position: "open" for position in GATE_POSITIONS
        }

    @property
    def position(self) -> Position:
        return self._position

    @property
    def buildings(self) -> frozenset[Position]:
        return BUILDING_POSITIONS

    @property
    def customers(self) -> tuple[Position, ...]:
        return CUSTOMER_POSITIONS

    @property
    def pizzeria(self) -> Position:
        return PIZZERIA_POSITION

    @property
    def gates(self) -> tuple[Position, ...]:
        return GATE_POSITIONS

    @property
    def blocked_cells(self) -> frozenset[Position]:
        closed_gates = {
            position
            for position, status in self.gate_status.items()
            if status == "closed"
        }
        return BUILDING_POSITIONS | closed_gates

    def reset(self) -> Position:
        """Start a new episode and return the courier to the pizzeria."""
        self._position = PIZZERIA_POSITION
        for position in GATE_POSITIONS:
            self.gate_usage[position] = 0
            self.gate_status[position] = "open"
        return self._position

    def step(self, action: Action) -> bool:
        """Move one cell; return False when blocked by a wall, building, or gate."""
        if not isinstance(action, Action):
            raise TypeError("action must be an Action")

        row_delta, column_delta = _ACTION_DELTAS[action]
        row, column = self._position
        destination = (row + row_delta, column + column_delta)

        if (
            not self._is_in_bounds(destination)
            or destination in BUILDING_POSITIONS
            or self.gate_status.get(destination) == "closed"
        ):
            return False

        self._position = destination
        if destination in self.gate_usage:
            self.gate_usage[destination] += 1
            if self.gate_usage[destination] > GATE_MAX_USES[destination]:
                self.gate_status[destination] = "closed"
        return True

    def render(self) -> str:
        """Return a text map: A courier, P pizzeria, C customer, G/X gate."""
        rows: list[str] = []
        for row in range(GRID_SIZE):
            symbols: list[str] = []
            for column in range(GRID_SIZE):
                position = (row, column)
                if position == self._position:
                    symbol = "A"
                elif position == PIZZERIA_POSITION:
                    symbol = "P"
                elif position in CUSTOMER_POSITIONS:
                    symbol = "C"
                elif position in BUILDING_POSITIONS:
                    symbol = "#"
                elif position in self.gate_usage:
                    symbol = "G" if self.gate_status[position] == "open" else "X"
                else:
                    symbol = "."
                symbols.append(symbol)
            rows.append(" ".join(symbols))
        return "\n".join(rows)

    @staticmethod
    def _is_in_bounds(position: Position) -> bool:
        row, column = position
        return 0 <= row < GRID_SIZE and 0 <= column < GRID_SIZE