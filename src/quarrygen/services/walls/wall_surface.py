from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    CREST_NOISE_WAVELENGTH,
    GEOMETRY_EPSILON,
    LAYOUT_CREST_BREAK_KEY,
    LAYOUT_CREST_DROP_KEY,
    LAYOUT_END_TUCK_KEY,
    LAYOUT_FOOT_DEPTH_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_WALLS_KEY,
    WALL_ACCENT_STYLES,
    WALL_CREST_BREAK_REACH,
    WALL_CREST_CLEARANCE,
    WALL_CREST_REACH,
    WALL_MAX_HEIGHT,
    WALL_MIN_HEIGHT,
    WALL_MIN_THICKNESS,
    WALL_NORMAL_WINDOW,
)
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import MovingAverage
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import NoiseLayer
from quarrygen.services.layout.wall_layout import QuarryWalls
from quarrygen.services.walls.broken_crest import BrokenCrest
from quarrygen.services.walls.wall_noise import WallNoise
from quarrygen.services.walls.wall_relief import WallRelief
from quarrygen.services.walls.wall_runs import WallRun, WallSpan
from quarrygen.services.walls.wall_styles import WallStyles


@dataclass(frozen=True, eq=False)
class WallSurface:
    points: FloatArray
    normals: FloatArray
    outward: FloatArray
    along: FloatArray
    back: FloatArray
    uvs: FloatArray
    styles: FloatArray
    crest_depths: FloatArray


@dataclass(frozen=True, eq=False)
class WallFoot:
    points: FloatArray
    outward: FloatArray


class WallSurfaceBuilder:
    def __init__(self, walls: QuarryWalls, line: FaceLine, relief: WallRelief, styles: WallStyles) -> None:
        self._walls = walls
        self._line = line
        self._relief = relief
        self._styles = styles
        self._loop = line.length()
        turned = self._turned_steps(line.toe)
        self._side = float(np.sign(np.sum(turned * line.inward)))
        self._outward = MovingAverage(WALL_NORMAL_WINDOW).closed(self._side * turned)
        self._crest = WallNoise(NoiseLayer(walls.seed, walls.crest_noise, CREST_NOISE_WAVELENGTH), self._loop)
        self._broken = BrokenCrest(walls.seed, walls.crest_break, walls.crest_block, self._loop)

    def build(self, span: WallSpan, rows: int, columns: int) -> WallSurface:
        start, end = span.start, span.end
        inner = np.linspace(start, end, columns + 1)
        step = (end - start) / columns
        stations = np.concatenate([[start - step], inner, [end + step]])
        toe, lip = self._line.along(self._line.toe, stations), self._line.along(self._line.lip, stations)
        outward = self._outward_at(stations)
        toe_heights = self._line.along(self._line.toe_heights, stations)
        rise = self._line.along(self._line.lip_heights, stations) - toe_heights
        self._check_rise(rise)
        fade = span.run.fade(stations, self._walls.end_taper)
        shares = np.linspace(0.0, 1.0, rows + 1)[:, np.newaxis]
        low, high = (
            toe_heights - self._walls.foot_depth,
            toe_heights + rise + self._faded(self._crest_rise(stations), fade),
        )
        falls = self._walls.crest_drop + fade * self._walls.crest_break
        self._check_body(high - low, falls, stations)
        whole = low + shares * (high - low)
        drops = self._level_at_seams(fade * self._broken.drops(stations))
        heights = whole - drops * self._crest_share(whole, high, high - low)
        base, back_base = (
            toe + np.minimum((level - toe_heights) / rise, 1.0)[..., np.newaxis] * (lip - toe)
            for level in (heights, whole)
        )
        depths = self._faded(self.depths(np.broadcast_to(stations, heights.shape), heights), fade)
        back_top = whole[-1] - falls
        depths[-1] = np.minimum(depths[-1], self._crest_limit(depths[:-1], heights, back_top))
        points = np.concatenate([base + outward * depths[..., np.newaxis], heights[..., np.newaxis]], axis=-1)
        self._check_unfolded(points, toe, stations)
        back = np.concatenate(
            [back_base - outward * self._walls.back_depth, (whole - shares * falls)[..., np.newaxis]], axis=-1
        )
        return WallSurface(
            points[:, 1:-1],
            self._normals(points, outward)[:, 1:-1],
            outward[1:-1],
            -self._side * self._turned(outward)[1:-1],
            back[:, 1:-1],
            np.stack([np.broadcast_to(stations - start, heights.shape), heights], axis=-1)[:, 1:-1],
            np.broadcast_to(self._styles.weights(stations), (*heights.shape, len(WALL_ACCENT_STYLES)))[:, 1:-1],
            (high - heights)[:, 1:-1],
        )

    def foot(self, run: WallRun, stations: FloatArray) -> WallFoot:
        fade = run.fade(stations, self._walls.end_taper)
        outward = self._outward_at(stations)
        depths = self._faded(self.depths(stations, self._line.along(self._line.toe_heights, stations)), fade)
        return WallFoot(self._line.along(self._line.toe, stations) + outward * depths[:, np.newaxis], outward)

    def _outward_at(self, stations: FloatArray) -> FloatArray:
        outward = self._line.along(self._outward, stations)
        return np.asarray(outward / np.linalg.norm(outward, axis=1, keepdims=True), dtype=np.float64)

    def _crest_share(self, heights: FloatArray, high: FloatArray, body: FloatArray) -> FloatArray:
        reach = np.minimum(WALL_CREST_BREAK_REACH * self._walls.crest_break, body)
        return np.clip(1.0 - (high - heights) / np.maximum(reach, GEOMETRY_EPSILON), 0.0, 1.0)

    def _faded(self, values: FloatArray, fade: FloatArray) -> FloatArray:
        return np.asarray(fade * values - (1.0 - fade) * self._walls.end_tuck, dtype=np.float64)

    def depths(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        depth = self._walls.depth
        relief = np.clip(depth + self._relief.evaluate(stations, heights), 0.0, 2.0 * depth)
        return np.asarray(self._walls.stand_off + relief, dtype=np.float64)

    def _crest_limit(self, depths: FloatArray, heights: FloatArray, back_top: FloatArray) -> FloatArray:
        top = self._lowest_nearby(heights[-1])
        falls = np.maximum(top - back_top, 0.0)
        below = np.maximum(top - heights[:-1], 0.0)
        left = falls - below
        spare = below * (depths + self._walls.back_depth) - falls * WALL_CREST_CLEARANCE
        limits = depths + spare / np.where(left > 0.0, left, np.inf)
        return self._lowest_nearby(np.min(np.where(left > 0.0, limits, np.inf), axis=0))

    @staticmethod
    def _level_at_seams(drops: FloatArray) -> FloatArray:
        level = np.array(drops, dtype=np.float64)
        reach = WALL_CREST_REACH + 2
        level[:reach], level[-reach:] = drops[1], drops[-2]
        return level

    @staticmethod
    def _lowest_nearby(limits: FloatArray) -> FloatArray:
        steps = range(-WALL_CREST_REACH, WALL_CREST_REACH + 1)
        lowest = np.min(np.stack([np.roll(limits, step) for step in steps]), axis=0)
        shared = WALL_CREST_REACH + 1
        lowest[:shared], lowest[-shared:] = limits[:shared], limits[-shared:]
        return np.asarray(lowest, dtype=np.float64)

    @classmethod
    def _turned_steps(cls, toe: FloatArray) -> FloatArray:
        along = toe[1:] - toe[:-1]
        turned = cls._turned(np.concatenate([along[-1:], along]) + np.concatenate([along, along[:1]]))
        return turned / np.maximum(np.linalg.norm(turned, axis=1, keepdims=True), GEOMETRY_EPSILON)

    @staticmethod
    def _turned(vectors: FloatArray) -> FloatArray:
        return np.stack([-vectors[:, 1], vectors[:, 0]], axis=-1)

    def _crest_rise(self, stations: FloatArray) -> FloatArray:
        noise = self._crest.evaluate(stations, np.zeros(stations.shape))
        return np.asarray(self._walls.crest_noise + noise, dtype=np.float64)

    @staticmethod
    def _check_rise(rise: FloatArray) -> None:
        if not np.all((rise >= WALL_MIN_HEIGHT) & (rise <= WALL_MAX_HEIGHT)):
            raise LayoutFormatError(
                f"{LAYOUT_ROOT_NAME}.{LAYOUT_WALLS_KEY}",
                f"a wall must be {WALL_MIN_HEIGHT} to {WALL_MAX_HEIGHT} m high, "
                f"is {np.min(rise):.2f} to {np.max(rise):.2f} m",
            )

    def _check_body(self, body: FloatArray, falls: FloatArray, stations: FloatArray) -> None:
        spare = body - falls - WALL_MIN_THICKNESS
        if np.any(spare < 0.0):
            worst = int(np.argmin(spare))
            raise LayoutFormatError(
                f"{LAYOUT_ROOT_NAME}.{LAYOUT_WALLS_KEY}",
                f"the wall is {body[worst]:.2f} m high from foot to top at station {stations[worst]:.1f} m, "
                f"must be at least {falls[worst] + WALL_MIN_THICKNESS:.2f} m: raise {LAYOUT_FOOT_DEPTH_KEY}, "
                f"or lower {LAYOUT_END_TUCK_KEY}, {LAYOUT_CREST_DROP_KEY} or {LAYOUT_CREST_BREAK_KEY}",
            )

    @staticmethod
    def _check_unfolded(points: FloatArray, toe: FloatArray, stations: FloatArray) -> None:
        steps = np.diff(points[..., :2], axis=1)
        along = np.diff(toe, axis=0)
        folded = np.any(np.sum(steps * along, axis=-1) <= 0.0, axis=0)
        if np.any(folded):
            raise LayoutFormatError(
                f"{LAYOUT_ROOT_NAME}.{LAYOUT_WALLS_KEY}",
                f"the wall folds over itself at station {stations[int(np.argmax(folded))]:.1f} m: "
                "the edge bends too tightly for the relief depth",
            )

    @staticmethod
    def _normals(points: FloatArray, outward: FloatArray) -> FloatArray:
        normals = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
        facing = np.sum(normals[..., :2] * outward, axis=-1, keepdims=True)
        normals = np.where(facing < 0.0, -normals, normals)
        return np.asarray(normals / np.linalg.norm(normals, axis=-1, keepdims=True), dtype=np.float64)
