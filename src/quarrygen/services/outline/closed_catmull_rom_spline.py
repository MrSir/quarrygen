from quarrygen.services.outline.catmull_rom_spline import CatmullRomSpline, SegmentPoints


class ClosedCatmullRomSpline(CatmullRomSpline):
    @property
    def segment_count(self) -> int:
        return len(self._control_points)

    def _segment_points(self, segment: int) -> SegmentPoints:
        count = self.segment_count
        return (
            self._control_points[(segment - 1) % count],
            self._control_points[segment % count],
            self._control_points[(segment + 1) % count],
            self._control_points[(segment + 2) % count],
        )
