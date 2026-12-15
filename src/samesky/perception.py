"""What a player notices. People see "small and dark", not "size 8, shade 61"."""
import random
from dataclasses import dataclass

from .boards import CENTER, RADIUS, Dot

SIZES = [(8, "small"), (10, "medium"), (11, "large"), (99, "very large")]
SHADES = [(78, "black"), (115, "dark gray"), (153, "medium gray"), (999, "light gray")]


@dataclass(frozen=True)
class Eyes:
    """Noise is applied separately for each player, so the same dot can look different to each."""

    size_noise: float = 0.0
    shade_noise: float = 0.0
    place_noise: float = 0.0  # in percent of the circle's radius


def _word(value: float, scale) -> str:
    return next(word for limit, word in scale if value <= limit)


def describe(view: tuple[Dot, ...], eyes: Eyes, rng: random.Random) -> str:
    lines = []
    for i, d in enumerate(view, 1):
        x = (d.x - CENTER) / RADIUS * 100 + rng.gauss(0, eyes.place_noise)
        y = (CENTER - d.y) / RADIUS * 100 + rng.gauss(0, eyes.place_noise)
        size = _word(round(d.size + rng.gauss(0, eyes.size_noise)), SIZES)
        shade = _word(d.shade + rng.gauss(0, eyes.shade_noise), SHADES)
        lines.append(f"[{i}] {size}, {shade}, at ({5 * round(x / 5):+d}, {5 * round(y / 5):+d})")
    return "\n".join(lines)
