from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    CREST_NOISE_WAVELENGTH,
    GEOMETRY_EPSILON,
    LAYOUT_ROOT_NAME,
    LAYOUT_WALLS_KEY,
    WALL_ACCENT_STYLES,
    WALL_MAX_HEIGHT,
    WALL_MIN_HEIGHT,
    WALL_NORMAL_WINDOW,
)
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import MovingAverage
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import NoiseLayer, QuarryWalls
from quarrygen.services.walls.wall_noise import WallNoise
from quarrygen.services.walls.wall_relief import WallRelief
from quarrygen.services.walls.wall_runs import WallSpan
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

    def build(self, span: WallSpan, rows: int, columns: int) -> WallSurface:
        start, end = span.start, span.end
        inner = np.linspace(start, end, columns + 1)
        step = (end - start) / columns
        stations = np.concatenate([[start - step], inner, [end + step]])
        toe, lip = self._line.along(self._line.toe, stations), self._line.along(self._line.lip, stations)
        outward = self._line.along(self._outward, stations)
        outward /= np.linalg.norm(outward, axis=1, keepdims=True)
        toe_heights = self._line.along(self._line.toe_heights, stations)
        rise = self._line.along(self._line.lip_heights, stations) - toe_heights
        self._check_rise(rise)
        fade = span.run.fade(stations, self._walls.end_taper)
        shares = np.linspace(0.0, 1.0, rows + 1)[:, np.newaxis]
        low, high = (
            toe_heights - self._walls.foot_depth,
            toe_heights + rise + self._faded(self._crest_rise(stations), fade),
        )
        heights = low + shares * (high - low)
        climbed = np.minimum((heights - toe_heights) / rise, 1.0)[..., np.newaxis]
        base = toe + climbed * (lip - toe)
        depths = self._faded(self.depths(np.broadcast_to(stations, heights.shape), heights), fade)
        points = np.concatenate([base + outward * depths[..., np.newaxis], heights[..., np.newaxis]], axis=-1)
        self._check_unfolded(points, toe, stations)
        back = np.concatenate([base - outward * self._walls.back_depth, heights[..., np.newaxis]], axis=-1)
        back[..., 2] -= shares * self._walls.crest_drop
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

    def _faded(self, values: FloatArray, fade: FloatArray) -> FloatArray:
        return np.asarray(fade * values - (1.0 - fade) * self._walls.end_tuck, dtype=np.float64)

    def depths(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        depth = self._walls.depth
        relief = np.clip(depth + self._relief.evaluate(stations, heights), 0.0, 2.0 * depth)
        return np.asarray(self._walls.stand_off + relief, dtype=np.float64)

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
