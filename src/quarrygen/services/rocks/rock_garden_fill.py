import math
import random
from collections.abc import Callable, Iterator

import numpy as np

from quarrygen.constants import (
    BOULDER_CHINK_ATTEMPTS,
    BOULDER_COVERAGE,
    BOULDER_GRID_SPACING,
    BOULDER_LARGE_MISSES,
    BOULDER_LARGE_SHARE,
    BOULDER_LARGE_SPACING,
    BOULDER_LARGE_STREAM,
    BOULDER_LEVEL_STEP,
    BOULDER_MEDIUM_ATTEMPTS,
    BOULDER_MEDIUM_SHARE,
    BOULDER_MEDIUM_STREAM,
    BOULDER_OPEN_SHARES,
    BOULDER_SEARCH_STEP_SHARE,
    BOULDER_SHUFFLE_BITS,
    BOULDER_SMALL_ATTEMPTS,
    BOULDER_SMALL_COUNT_SHARE,
    BOULDER_SMALL_STREAM,
    FULL_TURN_DEGREES,
    GEOMETRY_EPSILON,
    LAYOUT_BOULDERS_KEY,
    LAYOUT_FEATURES_KEY,
    LAYOUT_ROCK_GARDEN_KEY,
    LAYOUT_ROOT_NAME,
    POINT_DIMENSIONS,
    ROCK_GARDEN_RIM_MARGIN,
    WHEEL_PROBE_CLEARANCE,
    WHEEL_PROBE_RADIUS,
)
from quarrygen.services.features.rock_garden_frame import RockGardenFrame
from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import BoulderFill, RockGarden
from quarrygen.services.rocks.boulder_pile import Boulder, BoulderPile, Footprint
from quarrygen.services.rocks.rock_piles import RockPlacement
from quarrygen.services.rocks.rock_spacing import RockSpacing
from quarrygen.services.rocks.wheel_probe import WheelProbe
from quarrygen.services.selection.weighted_pick import pick_weighted

SettleRule = Callable[[Boulder, Footprint, float, random.Random], float | None]


class BoulderSettler:
    def __init__(self, fill: BoulderFill, pile: BoulderPile) -> None:
        self._fill = fill
        self._pile = pile

    def on_dirt(self, boulder: Boulder, footprint: Footprint, lowest: float, generator: random.Random) -> float | None:
        half_height = boulder.height / 2.0
        top = footprint.rest(self._pile.dirt) + half_height
        return self._centre(half_height, top, max(lowest, self._fill.top[0]), generator)

    def on_pile(self, boulder: Boulder, footprint: Footprint, lowest: float, generator: random.Random) -> float | None:
        half_height = boulder.height / 2.0
        on_rocks = footprint.rest(self._pile.rocks) + half_height
        top = max(on_rocks, footprint.rest(self._pile.dirt) + half_height) - generator.uniform(
            0.0, self._fill.overlap * boulder.height
        )
        deepest = boulder.height * math.sqrt(1.0 - (1.0 - self._fill.overlap) ** 2)
        return self._centre(half_height, top, max(lowest, self._fill.top[0], on_rocks - deepest), generator)

    def _centre(self, half_height: float, top: float, lowest: float, generator: random.Random) -> float | None:
        highest = self._fill.top[1]
        if lowest >= highest:
            return None
        middle = (lowest + highest) / 2.0
        if top < lowest:
            return generator.uniform(lowest, middle) - half_height
        if top > highest:
            return generator.uniform(middle, highest) - half_height
        return top - half_height


class RockGardenFill:
    def __init__(
        self, garden: RockGarden, fill: BoulderFill, heights: FloatArray, level: float, spacing: float
    ) -> None:
        self._garden = garden
        self._fill = fill
        self._frame = RockGardenFrame(garden)
        self._level = level
        self._local = self._grid()
        insets = self._frame.local_insets(self._local)
        dirt = GridSampler(heights, spacing).sample(self._frame.to_map(self._local)) - self._level
        self._pile = BoulderPile(dirt, insets > GEOMETRY_EPSILON, BOULDER_GRID_SPACING)
        self._probe = WheelProbe(dirt, insets > ROCK_GARDEN_RIM_MARGIN + GEOMETRY_EPSILON, BOULDER_GRID_SPACING)
        self._settler = BoulderSettler(fill, self._pile)
        self._placed: list[RockPlacement] = []

    def place(self) -> tuple[RockPlacement, ...]:
        smallest, largest = self._fill.size
        medium = smallest + (largest - smallest) * BOULDER_MEDIUM_SHARE
        large = smallest + (largest - smallest) * BOULDER_LARGE_SHARE
        self._place_large((large, largest), self._stream(BOULDER_LARGE_STREAM))
        self._place_medium((medium, large), self._stream(BOULDER_MEDIUM_STREAM))
        small = self._stream(BOULDER_SMALL_STREAM)
        self._fill_chinks((smallest, medium), self._close_gaps((smallest, medium), small), small)
        return tuple(self._placed)

    def _place_large(self, sizes: tuple[float, float], generator: random.Random) -> None:
        spacing = RockSpacing(sizes[1] * BOULDER_LARGE_SPACING, BOULDER_GRID_SPACING)
        nodes = np.flatnonzero(self._pile.inside)
        misses = 0
        while misses < BOULDER_LARGE_MISSES and not self._full():
            misses += 1
            node = int(nodes[generator.randrange(len(nodes))])
            boulder = self._pick(sizes, generator)
            point = self._local.reshape(-1, POINT_DIMENSIONS)[node]
            if not spacing.allows(point, boulder.size * BOULDER_LARGE_SPACING):
                continue
            if self._settle(self._settler.on_dirt, boulder, node, self._visible(node), generator) is None:
                continue
            spacing.add(point, boulder.size * BOULDER_LARGE_SPACING)
            misses = 0

    def _place_medium(self, sizes: tuple[float, float], generator: random.Random) -> None:
        refused = np.zeros_like(self._pile.inside)
        step = sizes[0] * BOULDER_SEARCH_STEP_SHARE
        for share in BOULDER_OPEN_SHARES:
            for node in self._lowest_first(np.flatnonzero(self._pile.bare_every(step) & ~refused), generator):
                if self._full() or self._pile.coverage() >= BOULDER_COVERAGE:
                    return
                if self._pile.covers(node) or self._pile.openness(node, sizes[0]) < share:
                    continue
                if self._try_sizes(sizes, node, self._visible(node), BOULDER_MEDIUM_ATTEMPTS, generator) is None:
                    refused.flat[node] = True

    def _close_gaps(self, sizes: tuple[float, float], generator: random.Random) -> int:
        before = len(self._placed)
        gaps = self._probe.gaps(self._pile.rocks)
        numbers = {int(self._probe.nodes[number]): int(number) for number in np.flatnonzero(gaps)}
        for node in self._lowest_first(self._probe.nodes[gaps], generator):
            if self._full():
                break
            number = numbers[node]
            if not gaps[number]:
                continue
            closing = self._probe.closing_height(number) + GEOMETRY_EPSILON
            footprint = self._try_sizes(sizes, node, closing, BOULDER_SMALL_ATTEMPTS, generator) or self._settle(
                self._settler.on_dirt, self._pick(sizes, generator), node, closing, generator
            )
            if footprint is not None:
                near = self._probe.near(footprint.rows, footprint.columns)
                gaps[near] = self._probe.gaps_at(self._pile.rocks, near)
        self._check_closed(int(np.count_nonzero(gaps)))
        return len(self._placed) - before

    def _fill_chinks(self, sizes: tuple[float, float], placed: int, generator: random.Random) -> None:
        for node in self._lowest_first(np.flatnonzero(self._pile.bare()), generator):
            if self._full() or placed >= BOULDER_SMALL_COUNT_SHARE * len(self._placed):
                return
            if self._pile.covers(node):
                continue
            if self._try_sizes(sizes, node, self._visible(node), BOULDER_CHINK_ATTEMPTS, generator) is not None:
                placed += 1

    def _check_closed(self, gaps: int) -> None:
        if gaps:
            path = f"{LAYOUT_ROOT_NAME}.{LAYOUT_FEATURES_KEY}.{LAYOUT_ROCK_GARDEN_KEY}.{LAYOUT_BOULDERS_KEY}"
            raise ValueError(f"{path}: {len(self._placed)} boulders leave {gaps} gaps where a wheel reaches the dirt")

    def _try_sizes(
        self, sizes: tuple[float, float], node: int, lowest: float, attempts: int, generator: random.Random
    ) -> Footprint | None:
        if lowest >= self._fill.top[1]:
            return None
        smallest, largest = sizes
        for attempt in range(attempts):
            boulder = self._pick((smallest, largest - (largest - smallest) * attempt / attempts), generator)
            footprint = self._settle(self._settler.on_pile, boulder, node, lowest, generator)
            if footprint is not None:
                return footprint
        return None

    def _settle(
        self, settle: SettleRule, boulder: Boulder, node: int, lowest: float, generator: random.Random
    ) -> Footprint | None:
        footprint = self._pile.footprint(boulder, node)
        centre = settle(boulder, footprint, lowest, generator)
        if centre is None:
            return None
        self._pile.add(footprint, centre)
        x, y = self._frame.to_map(self._local.reshape(-1, POINT_DIMENSIONS)[node])
        self._placed.append(
            RockPlacement(
                boulder.piece,
                float(x),
                float(y),
                self._level + centre - boulder.height / 2.0,
                (boulder.yaw_degrees + self._garden.angle_degrees) % FULL_TURN_DEGREES,
                0.0,
                0.0,
                boulder.scale,
            )
        )
        return footprint

    def _lowest_first(self, nodes: Int64Array, generator: random.Random) -> Iterator[int]:
        shuffled = np.random.default_rng(generator.getrandbits(BOULDER_SHUFFLE_BITS)).permutation(nodes)
        levels = np.floor(self._pile.dirt.ravel()[shuffled] / BOULDER_LEVEL_STEP)
        return iter(shuffled[np.argsort(levels, kind="stable")].tolist())

    def _pick(self, sizes: tuple[float, float], generator: random.Random) -> Boulder:
        piece = pick_weighted(generator, self._fill.pieces)
        return Boulder.of_size(piece, generator.uniform(*sizes), generator.uniform(0.0, FULL_TURN_DEGREES))

    def _visible(self, node: int) -> float:
        return float(self._pile.dirt.flat[node]) + WHEEL_PROBE_CLEARANCE

    def _full(self) -> bool:
        return len(self._placed) >= self._fill.max_count

    def _stream(self, name: str) -> random.Random:
        return random.Random(f"{self._fill.seed}:{name}")

    def _grid(self) -> FloatArray:
        along, across = (
            np.arange(-count, count + 1) * BOULDER_GRID_SPACING
            for count in np.ceil((self._frame.half_size + WHEEL_PROBE_RADIUS) / BOULDER_GRID_SPACING).astype(int)
        )
        return np.stack(np.meshgrid(along, across), axis=-1)
