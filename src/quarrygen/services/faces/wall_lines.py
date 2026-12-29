from quarrygen.constants import (
    LAYOUT_ROADS_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_TERRACE_KEY,
    LOWER_FACE_INDEX,
    UPPER_FACE_INDEX,
)
from quarrygen.services.faces.bench_edges import BenchEdgeFinder
from quarrygen.services.faces.face_lines import FaceLine, FaceLineSurveyor
from quarrygen.services.faces.ramp_face_lines import CutLip, RampFaceLines
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, RampBench, Roads
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road_network import RoadNetwork


def wall_lines(layout: QuarryLayout, terrain: PitHeightField, network: RoadNetwork) -> tuple[FaceLine, ...]:
    surveyor = _surveyor(layout, terrain)
    lines = {face: surveyor.survey(face) for face in (UPPER_FACE_INDEX, LOWER_FACE_INDEX)}
    if network.benches:
        ramp_lines = _ramp_lines(layout)
        lines |= {bench.face: ramp_lines.spiral(lines[bench.face], bench) for bench in network.benches}
    return lines[UPPER_FACE_INDEX], lines[LOWER_FACE_INDEX]


def cut_lips(layout: QuarryLayout, terrain: PitHeightField, network: RoadNetwork) -> tuple[CutLip, ...]:
    if not network.benches:
        return ()
    surveyor, ramp_lines = _surveyor(layout, terrain), _ramp_lines(layout)
    lips = (ramp_lines.cut_lip(surveyor.survey(bench.face), bench) for bench in network.benches)
    return tuple(lip for lip in lips if len(lip.points) > 1)


def _surveyor(layout: QuarryLayout, terrain: PitHeightField) -> FaceLineSurveyor:
    if layout.terrace is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_TERRACE_KEY}", "missing")
    lines = NormalLines(sample_outline(layout.outline))
    return FaceLineSurveyor(terrain, lines, NormalLineSearch(lines), layout.terrace.face_rounding)


def _ramp_lines(layout: QuarryLayout) -> RampFaceLines:
    roads, bench = _benched(layout)
    lines = NormalLines(sample_outline(layout.outline))
    return RampFaceLines(lines, BenchEdgeFinder(lines), roads.shoulder.steepest_cut(), bench.fill_slope)


def _benched(layout: QuarryLayout) -> tuple[Roads, RampBench]:
    if layout.roads is None or layout.roads.ramp_bench is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_ROADS_KEY}", "missing")
    return layout.roads, layout.roads.ramp_bench
