"""Static 15x15 city grid for the pizza courier environment."""

from enum import Enum

Position = tuple[int, int]

GRID_SIZE = 15
PIZZERIA_POSITION: Position = (7, 7)
CUSTOMER_POSITIONS: tuple[Position, ...] = (
    (0, 7),
    (7, 14),
    (14, 7),
    (7, 0),
)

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
    """A deterministic grid with fixed buildings, customers, and pizzeria."""

    def __init__(self) -> None:
        self._position = PIZZERIA_POSITION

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

    def reset(self) -> Position:
        """Return the courier to the pizzeria and return its position."""
        self._position = PIZZERIA_POSITION
        return self._position

    def step(self, action: Action) -> bool:
        """Move one cell; return False when blocked by a wall or building."""
        if not isinstance(action, Action):
            raise TypeError("action must be an Action")

        row_delta, column_delta = _ACTION_DELTAS[action]
        row, column = self._position
        destination = (row + row_delta, column + column_delta)

        if not self._is_in_bounds(destination) or destination in BUILDING_POSITIONS:
            return False

        self._position = destination
        return True

    def render(self) -> str:
        """Return a text map: A courier, P pizzeria, C customer, # building."""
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
                else:
                    symbol = "."
                symbols.append(symbol)
            rows.append(" ".join(symbols))
        return "\n".join(rows)

    @staticmethod
    def _is_in_bounds(position: Position) -> bool:
        row, column = position
        return 0 <= row < GRID_SIZE and 0 <= column < GRID_SIZE
