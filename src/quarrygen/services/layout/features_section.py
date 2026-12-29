import math
from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BLEND_KEY,
    LAYOUT_CENTRE_KEY,
    LAYOUT_CURVE_LENGTH_KEY,
    LAYOUT_DEPTH_KEY,
    LAYOUT_FACE_KEY,
    LAYOUT_FACE_NAMES,
    LAYOUT_FAN_SPREAD_KEY,
    LAYOUT_GAP_TAPER_KEY,
    LAYOUT_HEAPS_KEY,
    LAYOUT_HEIGHT_KEY,
    LAYOUT_LIP_OFFSET_KEY,
    LAYOUT_LOBE_HOLLOW_KEY,
    LAYOUT_LONG_SIDE_KEY,
    LAYOUT_MAX_SLOPE_KEY,
    LAYOUT_MUD_SURFACE_KEY,
    LAYOUT_MUD_WIDTH_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_OUTER_BERM_KEY,
    LAYOUT_RADIUS_KEY,
    LAYOUT_RAMP_TAPER_KEY,
    LAYOUT_RIM_OFFSET_KEY,
    LAYOUT_ROCK_GARDEN_KEY,
    LAYOUT_ROUNDING_KEY,
    LAYOUT_RUBBLE_SLOPES_KEY,
    LAYOUT_SAFETY_BERM_KEY,
    LAYOUT_SCREE_COLLAPSE_KEY,
    LAYOUT_SLOPE_KEY,
    LAYOUT_SPOIL_HEAPS_KEY,
    LAYOUT_SPREAD_DEGREES_KEY,
    LAYOUT_START_PAD_KEY,
    LAYOUT_SURFACE_KEY,
    LAYOUT_SURFACES_KEY,
    LAYOUT_TOP_RADIUS_KEY,
    LAYOUT_TOP_WIDTH_KEY,
    LAYOUT_WATER_RADIUS_KEY,
    LAYOUT_WATER_SURFACE_KEY,
    LAYOUT_WIDTH_KEY,
    MAX_SPREAD_DEGREES,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Features,
    LobeHollow,
    LongSide,
    OuterBerm,
    RockGarden,
    SafetyBerm,
    ScreeCollapse,
    SpoilHeap,
    SpoilHeaps,
    StartPad,
)
from quarrygen.services.layout.rock_garden_section import RockGardenReader, RockGardenWriter
from quarrygen.services.layout.rubble_slopes_section import RubbleSlopesReader, RubbleSlopesWriter


class FeaturesReader:
    def read(self, fields: LayoutFields) -> Features:
        return Features(
            self._safety_berm(fields.section(LAYOUT_SAFETY_BERM_KEY)),
            self._lobe_hollow(fields.section(LAYOUT_LOBE_HOLLOW_KEY)),
            self._scree_collapse(fields.section(LAYOUT_SCREE_COLLAPSE_KEY)),
            self._spoil_heaps(fields.section(LAYOUT_SPOIL_HEAPS_KEY)),
            self._start_pad(fields.section(LAYOUT_START_PAD_KEY)),
            self._outer_berm(fields.section(LAYOUT_OUTER_BERM_KEY)),
            RubbleSlopesReader().read(fields),
            self._rock_garden(fields),
        )

    @staticmethod
    def _rock_garden(fields: LayoutFields) -> RockGarden | None:
        if not fields.has(LAYOUT_ROCK_GARDEN_KEY):
            return None
        return RockGardenReader().read(fields.section(LAYOUT_ROCK_GARDEN_KEY))

    def _safety_berm(self, fields: LayoutFields) -> SafetyBerm:
        berm = SafetyBerm(
            fields.positive_number(LAYOUT_HEIGHT_KEY),
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.positive_number(LAYOUT_MAX_SLOPE_KEY),
            fields.number(LAYOUT_RIM_OFFSET_KEY),
            fields.number(LAYOUT_LIP_OFFSET_KEY),
            fields.positive_number(LAYOUT_GAP_TAPER_KEY),
            fields.text(LAYOUT_SURFACE_KEY),
            fields.positive_number(
                LAYOUT_RAMP_TAPER_KEY if fields.has(LAYOUT_RAMP_TAPER_KEY) else LAYOUT_GAP_TAPER_KEY
            ),
        )
        self._check_berm_is_rideable(fields, berm)
        return berm

    @staticmethod
    def _check_berm_is_rideable(fields: LayoutFields, berm: SafetyBerm) -> None:
        steepest = math.pi * berm.height / berm.width
        if steepest > berm.max_slope:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_WIDTH_KEY),
                f"gives a steepest slope of {steepest:.3f}, more than {LAYOUT_MAX_SLOPE_KEY} {berm.max_slope}",
            )

    def _lobe_hollow(self, fields: LayoutFields) -> LobeHollow:
        surfaces = fields.section(LAYOUT_SURFACES_KEY)
        hollow = LobeHollow(
            fields.pair(LAYOUT_CENTRE_KEY),
            fields.positive_number(LAYOUT_RADIUS_KEY),
            fields.positive_number(LAYOUT_DEPTH_KEY),
            fields.positive_number(LAYOUT_WATER_RADIUS_KEY),
            fields.positive_number(LAYOUT_MUD_WIDTH_KEY),
            surfaces.text(LAYOUT_WATER_SURFACE_KEY),
            surfaces.text(LAYOUT_MUD_SURFACE_KEY),
        )
        self._check_water_inside_hollow(fields, hollow)
        return hollow

    @staticmethod
    def _check_water_inside_hollow(fields: LayoutFields, hollow: LobeHollow) -> None:
        if hollow.water_radius >= hollow.radius:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_WATER_RADIUS_KEY),
                f"must be less than {LAYOUT_RADIUS_KEY} ({hollow.radius}), is {hollow.water_radius}",
            )

    @staticmethod
    def _scree_collapse(fields: LayoutFields) -> ScreeCollapse:
        return ScreeCollapse(
            fields.number(LAYOUT_ANGLE_DEGREES_KEY),
            LAYOUT_FACE_NAMES[fields.choice(LAYOUT_FACE_KEY, tuple(LAYOUT_FACE_NAMES))],
            fields.positive_number(LAYOUT_TOP_WIDTH_KEY),
            fields.positive_number(LAYOUT_SLOPE_KEY),
            fields.non_negative_number(LAYOUT_FAN_SPREAD_KEY),
            fields.positive_number(LAYOUT_BLEND_KEY),
            fields.text(LAYOUT_SURFACE_KEY),
        )

    def _spoil_heaps(self, fields: LayoutFields) -> SpoilHeaps:
        heaps = tuple(self._spoil_heap(heap) for heap in fields.sections(LAYOUT_HEAPS_KEY))
        if not heaps:
            raise LayoutFormatError(fields.child_path(LAYOUT_HEAPS_KEY), "needs at least 1 heap")
        return SpoilHeaps(fields.text(LAYOUT_SURFACE_KEY), fields.non_negative_number(LAYOUT_ROUNDING_KEY), heaps)

    def _spoil_heap(self, fields: LayoutFields) -> SpoilHeap:
        return SpoilHeap(
            fields.text(LAYOUT_NAME_KEY),
            fields.pair(LAYOUT_CENTRE_KEY),
            fields.positive_number(LAYOUT_HEIGHT_KEY),
            fields.non_negative_number(LAYOUT_TOP_RADIUS_KEY),
            fields.positive_number(LAYOUT_SLOPE_KEY),
            self._long_side(fields),
        )

    @staticmethod
    def _long_side(fields: LayoutFields) -> LongSide | None:
        if not fields.has(LAYOUT_LONG_SIDE_KEY):
            return None
        side = fields.section(LAYOUT_LONG_SIDE_KEY)
        return LongSide(
            side.number(LAYOUT_ANGLE_DEGREES_KEY),
            side.number_strictly_between(LAYOUT_SPREAD_DEGREES_KEY, 0.0, MAX_SPREAD_DEGREES),
            side.positive_number(LAYOUT_SLOPE_KEY),
        )

    @staticmethod
    def _start_pad(fields: LayoutFields) -> StartPad:
        return StartPad(
            fields.pair(LAYOUT_CENTRE_KEY),
            fields.positive_number(LAYOUT_RADIUS_KEY),
            fields.positive_number(LAYOUT_BLEND_KEY),
            fields.text(LAYOUT_SURFACE_KEY),
        )

    def _outer_berm(self, fields: LayoutFields) -> OuterBerm:
        berm = OuterBerm(
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.positive_number(LAYOUT_CURVE_LENGTH_KEY),
            fields.positive_number(LAYOUT_SLOPE_KEY),
            fields.positive_number(LAYOUT_GAP_TAPER_KEY),
            fields.text(LAYOUT_SURFACE_KEY),
        )
        self._check_curve_fits_width(fields, berm)
        return berm

    @staticmethod
    def _check_curve_fits_width(fields: LayoutFields, berm: OuterBerm) -> None:
        if berm.curve_length > berm.width:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_CURVE_LENGTH_KEY),
                f"must be at most {LAYOUT_WIDTH_KEY} ({berm.width}), is {berm.curve_length}",
            )


class FeaturesWriter:
    def write(self, features: Features) -> dict[str, Any]:
        values: dict[str, Any] = {
            LAYOUT_SAFETY_BERM_KEY: self._safety_berm(features.safety_berm),
            LAYOUT_LOBE_HOLLOW_KEY: self._lobe_hollow(features.lobe_hollow),
            LAYOUT_SCREE_COLLAPSE_KEY: self._scree_collapse(features.scree_collapse),
            LAYOUT_SPOIL_HEAPS_KEY: self._spoil_heaps(features.spoil_heaps),
            LAYOUT_START_PAD_KEY: self._start_pad(features.start_pad),
            LAYOUT_OUTER_BERM_KEY: self._outer_berm(features.outer_berm),
        }
        if features.rubble_slopes:
            values[LAYOUT_RUBBLE_SLOPES_KEY] = RubbleSlopesWriter().write(features.rubble_slopes)
        if features.rock_garden is not None:
            values[LAYOUT_ROCK_GARDEN_KEY] = RockGardenWriter().write(features.rock_garden)
        return values

    @staticmethod
    def _safety_berm(berm: SafetyBerm) -> dict[str, Any]:
        values: dict[str, Any] = {
            LAYOUT_HEIGHT_KEY: berm.height,
            LAYOUT_WIDTH_KEY: berm.width,
            LAYOUT_MAX_SLOPE_KEY: berm.max_slope,
            LAYOUT_RIM_OFFSET_KEY: berm.rim_offset,
            LAYOUT_LIP_OFFSET_KEY: berm.lip_offset,
            LAYOUT_GAP_TAPER_KEY: berm.gap_taper,
            LAYOUT_SURFACE_KEY: berm.surface,
        }
        if berm.ramp_taper != berm.gap_taper:
            values[LAYOUT_RAMP_TAPER_KEY] = berm.ramp_taper
        return values

    @staticmethod
    def _lobe_hollow(hollow: LobeHollow) -> dict[str, Any]:
        return {
            LAYOUT_CENTRE_KEY: list(hollow.centre),
            LAYOUT_RADIUS_KEY: hollow.radius,
            LAYOUT_DEPTH_KEY: hollow.depth,
            LAYOUT_WATER_RADIUS_KEY: hollow.water_radius,
            LAYOUT_MUD_WIDTH_KEY: hollow.mud_width,
            LAYOUT_SURFACES_KEY: {
                LAYOUT_WATER_SURFACE_KEY: hollow.water_surface,
                LAYOUT_MUD_SURFACE_KEY: hollow.mud_surface,
            },
        }

    @staticmethod
    def _scree_collapse(scree: ScreeCollapse) -> dict[str, Any]:
        return {
            LAYOUT_ANGLE_DEGREES_KEY: scree.angle_degrees,
            LAYOUT_FACE_KEY: next(name for name, index in LAYOUT_FACE_NAMES.items() if index == scree.face),
            LAYOUT_TOP_WIDTH_KEY: scree.top_width,
            LAYOUT_SLOPE_KEY: scree.slope,
            LAYOUT_FAN_SPREAD_KEY: scree.fan_spread,
            LAYOUT_BLEND_KEY: scree.blend,
            LAYOUT_SURFACE_KEY: scree.surface,
        }

    def _spoil_heaps(self, heaps: SpoilHeaps) -> dict[str, Any]:
        return {
            LAYOUT_SURFACE_KEY: heaps.surface,
            LAYOUT_ROUNDING_KEY: heaps.rounding,
            LAYOUT_HEAPS_KEY: [self._spoil_heap(heap) for heap in heaps.heaps],
        }

    @staticmethod
    def _spoil_heap(heap: SpoilHeap) -> dict[str, Any]:
        values: dict[str, Any] = {
            LAYOUT_NAME_KEY: heap.name,
            LAYOUT_CENTRE_KEY: list(heap.centre),
            LAYOUT_HEIGHT_KEY: heap.height,
            LAYOUT_TOP_RADIUS_KEY: heap.top_radius,
            LAYOUT_SLOPE_KEY: heap.slope,
        }
        if heap.long_side is None:
            return values
        values[LAYOUT_LONG_SIDE_KEY] = {
            LAYOUT_ANGLE_DEGREES_KEY: heap.long_side.angle_degrees,
            LAYOUT_SPREAD_DEGREES_KEY: heap.long_side.spread_degrees,
            LAYOUT_SLOPE_KEY: heap.long_side.slope,
        }
        return values

    @staticmethod
    def _start_pad(pad: StartPad) -> dict[str, Any]:
        return {
            LAYOUT_CENTRE_KEY: list(pad.centre),
            LAYOUT_RADIUS_KEY: pad.radius,
            LAYOUT_BLEND_KEY: pad.blend,
            LAYOUT_SURFACE_KEY: pad.surface,
        }

    @staticmethod
    def _outer_berm(berm: OuterBerm) -> dict[str, Any]:
        return {
            LAYOUT_WIDTH_KEY: berm.width,
            LAYOUT_CURVE_LENGTH_KEY: berm.curve_length,
            LAYOUT_SLOPE_KEY: berm.slope,
            LAYOUT_GAP_TAPER_KEY: berm.gap_taper,
            LAYOUT_SURFACE_KEY: berm.surface,
        }
