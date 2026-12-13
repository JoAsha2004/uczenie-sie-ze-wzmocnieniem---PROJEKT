"""Generate a dependency-free SVG overview of the courier grid."""

import argparse
from pathlib import Path

if __package__ in (None, ""):
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.environment import GATE_POSITIONS, GRID_SIZE, GridEnvironment

CELL_SIZE = 42
GRID_LEFT = 76
GRID_TOP = 100
SVG_WIDTH = 820
SVG_HEIGHT = 810


def render_environment_svg(environment: GridEnvironment) -> str:
    """Render the current environment state as a self-contained SVG image."""
    parts = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{SVG_WIDTH}" height="{SVG_HEIGHT}" '
            f'viewBox="0 0 {SVG_WIDTH} {SVG_HEIGHT}">'
        ),
        "<title>Środowisko kuriera — plansza 15 × 15</title>",
        "<style>\n"
        'text { font-family: "Segoe UI", Arial, sans-serif; }\n'
        ".axis { fill: #667085; font-size: 12px; }\n"
        ".legend { fill: #344054; font-size: 14px; }\n"
        ".marker { fill: #ffffff; font-size: 12px; font-weight: 700;\n"
        "  text-anchor: middle; dominant-baseline: central; }\n"
        "</style>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="76" y="38" fill="#101828" font-size="24" '
        'font-weight="700">Środowisko kuriera — plansza 15 × 15</text>',
        '<text x="76" y="63" fill="#667085" font-size="14">'
        "Pola w układzie (wiersz, kolumna); kurier rozpoczyna przy pizzerii."
        "</text>",
    ]

    for column in range(GRID_SIZE):
        x = GRID_LEFT + column * CELL_SIZE + CELL_SIZE / 2
        parts.append(
            f'<text class="axis" x="{x:g}" y="{GRID_TOP - 10}" '
            f'text-anchor="middle">{column}</text>'
        )

    for row in range(GRID_SIZE):
        y = GRID_TOP + row * CELL_SIZE + CELL_SIZE / 2 + 4
        parts.append(
            f'<text class="axis" x="{GRID_LEFT - 16}" y="{y:g}" '
            f'text-anchor="end">{row}</text>'
        )
        for column in range(GRID_SIZE):
            position = (row, column)
            x = GRID_LEFT + column * CELL_SIZE
            y = GRID_TOP + row * CELL_SIZE
            is_building = position in environment.buildings
            fill = "#475467" if is_building else "#f2f7fa"
            parts.append(
                f'<rect x="{x}" y="{y}" width="{CELL_SIZE}" '
                f'height="{CELL_SIZE}" fill="{fill}" stroke="#cbd5e1" '
                f'stroke-width="1"/>'
            )
            if is_building:
                parts.append(
                    f'<path d="M{x + 8} {y + 8}l{CELL_SIZE - 16} '
                    f'{CELL_SIZE - 16}m0 -{CELL_SIZE - 16}l-{CELL_SIZE - 16} '
                    f'{CELL_SIZE - 16}" stroke="#667085" stroke-width="1"/>'
                )

            center_x = x + CELL_SIZE / 2
            center_y = y + CELL_SIZE / 2
            if position in GATE_POSITIONS:
                is_open = environment.gate_status[position] == "open"
                gate_fill = "#12b76a" if is_open else "#d92d20"
                gate_symbol = "G" if is_open else "X"
                parts.extend(
                    [
                        f'<circle cx="{center_x:g}" cy="{center_y:g}" r="11" '
                        f'fill="{gate_fill}"/>',
                        f'<text class="marker" x="{center_x:g}" '
                        f'y="{center_y:g}">{gate_symbol}</text>',
                    ]
                )

            if position in environment.customers:
                customer_number = environment.customers.index(position) + 1
                parts.extend(
                    [
                        f'<circle cx="{center_x:g}" cy="{center_y:g}" r="14" '
                        'fill="#1570ef"/>',
                        f'<text class="marker" x="{center_x:g}" '
                        f'y="{center_y:g}">C{customer_number}</text>',
                    ]
                )

            if position == environment.pizzeria:
                marker_x = center_x - 8 if position == environment.position else center_x
                parts.extend(
                    [
                        f'<circle cx="{marker_x:g}" cy="{center_y:g}" r="11" '
                        'fill="#d92d20"/>',
                        f'<text class="marker" x="{marker_x:g}" '
                        f'y="{center_y:g}">P</text>',
                    ]
                )

            if position == environment.position:
                marker_x = center_x + 8 if position == environment.pizzeria else center_x
                parts.extend(
                    [
                        f'<circle cx="{marker_x:g}" cy="{center_y:g}" r="11" '
                        'fill="#f79009"/>',
                        f'<text class="marker" x="{marker_x:g}" '
                        f'y="{center_y:g}">K</text>',
                    ]
                )

    legend_y = GRID_TOP + GRID_SIZE * CELL_SIZE + 38
    parts.extend(
        [
            f'<rect x="{GRID_LEFT}" y="{legend_y}" width="18" height="18" '
            'rx="3" fill="#475467"/>',
            f'<text class="legend" x="{GRID_LEFT + 27}" y="{legend_y + 14}">'
            "budynek</text>",
            f'<circle cx="{GRID_LEFT + 138}" cy="{legend_y + 9}" r="9" '
            'fill="#1570ef"/>',
            f'<text class="legend" x="{GRID_LEFT + 155}" y="{legend_y + 14}">'
            "klient</text>",
            f'<circle cx="{GRID_LEFT + 248}" cy="{legend_y + 9}" r="9" '
            'fill="#d92d20"/>',
            f'<text class="legend" x="{GRID_LEFT + 265}" y="{legend_y + 14}">'
            "pizzeria</text>",
            f'<circle cx="{GRID_LEFT + 366}" cy="{legend_y + 9}" r="9" '
            'fill="#f79009"/>',
            f'<text class="legend" x="{GRID_LEFT + 383}" y="{legend_y + 14}">'
            "kurier</text>",
            f'<circle cx="{GRID_LEFT + 475}" cy="{legend_y + 9}" r="9" '
            'fill="#12b76a"/>',
            f'<text class="legend" x="{GRID_LEFT + 492}" y="{legend_y + 14}">'
            "brama (G otwarta, X zamknięta)</text>",
            "</svg>",
        ]
    )
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    default_output = Path(__file__).resolve().parents[1] / "results" / "grid_environment.svg"
    parser.add_argument(
        "--output",
        type=Path,
        default=default_output,
        help="Ścieżka pliku SVG (domyślnie results/grid_environment.svg)",
    )
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        render_environment_svg(GridEnvironment()),
        encoding="utf-8",
    )
    print(f"Zapisano wizualizację: {args.output}")


if __name__ == "__main__":
    main()
