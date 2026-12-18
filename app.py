from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Iterable

import ezdxf

from razastr.detailing.bbs import (
    DXF_LAYER_SPEC,
    BarShape,
    RebarItem,
    development_length_mm,
)


class MemberRole(str, Enum):
    PRIMARY = "PRIMARY"
    SECONDARY = "SECONDARY"
    TRANSFER = "TRANSFER"
    CANTILEVER = "CANTILEVER"


@dataclass(frozen=True)
class GridAxis:
    label: str
    coord_mm: float
    orientation: str  # "X" (vertical grid line) or "Y" (horizontal grid line)


@dataclass(frozen=True)
class RectZone:
    name: str
    x_min_mm: float
    y_min_mm: float
    x_max_mm: float
    y_max_mm: float
    is_core_wall: bool = False


@dataclass(frozen=True)
class ColumnSpec:
    mark: str
    x_mm: float
    y_mm: float
    width_mm: float = 300.0
    depth_mm: float = 450.0
    rotation_deg: float = 0.0
    notes: str = ""


@dataclass(frozen=True)
class BeamSpec:
    mark: str
    start_xy_mm: tuple[float, float]
    end_xy_mm: tuple[float, float]
    width_mm: float = 230.0
    depth_mm: float = 450.0
    role: MemberRole = MemberRole.PRIMARY
    notes: str = ""

    @property
    def span_mm(self) -> float:
        return math.hypot(
            self.end_xy_mm[0] - self.start_xy_mm[0],
            self.end_xy_mm[1] - self.start_xy_mm[1],
        )


@dataclass
class FramingLayout:
    x_axes: list[GridAxis]
    y_axes: list[GridAxis]
    columns: list[ColumnSpec]
    beams: list[BeamSpec]
    core_zones: list[RectZone] = field(default_factory=list)
    wall_segments: list[tuple[tuple[float, float], tuple[float, float]]] = field(default_factory=list)


def generate_framing_from_grid(
    x_spacings_mm: list[float],
    y_spacings_mm: list[float],
    *,
    col_width_mm: float = 300.0,
    col_depth_mm: float = 450.0,
    beam_width_mm: float = 230.0,
    beam_depth_mm: float = 450.0,
    transfer_span_threshold_mm: float = 6500.0,
    core_zones: Iterable[RectZone] = (),
    cantilever_bay_indices_x: set[int] | None = None,
    cantilever_bay_indices_y: set[int] | None = None,
) -> FramingLayout:
    """Build column & beam framing from bay spacings while flagging lift/stair/wide-span zones."""
    if not x_spacings_mm or not y_spacings_mm:
        raise ValueError("x_spacings_mm and y_spacings_mm must be non-empty.")

    cantilever_x = cantilever_bay_indices_x or set()
    cantilever_y = cantilever_bay_indices_y or set()
    zones = list(core_zones)

    x_coords = [0.0]
    for dx in x_spacings_mm:
        x_coords.append(x_coords[-1] + float(dx))

    y_coords = [0.0]
    for dy in y_spacings_mm:
        y_coords.append(y_coords[-1] + float(dy))

    x_axes = [GridAxis(label=chr(65 + i), coord_mm=x, orientation="X") for i, x in enumerate(x_coords)]
    y_axes = [GridAxis(label=str(i + 1), coord_mm=y, orientation="Y") for i, y in enumerate(y_coords)]

    def _inside_core(x: float, y: float) -> bool:
        return any(
            z.x_min_mm < x < z.x_max_mm and z.y_min_mm < y < z.y_max_mm
            for z in zones
        )

    columns: list[ColumnSpec] = []
    c_idx = 1
    for xi, gx in enumerate(x_axes):
        for yi, gy in enumerate(y_axes):
            if _inside_core(gx.coord_mm, gy.coord_mm):
                continue
            is_perimeter = xi in (0, len(x_axes) - 1) or yi in (0, len(y_axes) - 1)
            w = col_width_mm if is_perimeter else max(col_width_mm, 300.0)
            d = col_depth_mm if is_perimeter else max(col_depth_mm, 450.0)
            note = "Perimeter/Corner" if is_perimeter else "Interior Grid"
            columns.append(
                ColumnSpec(
                    mark=f"C{c_idx}",
                    x_mm=gx.coord_mm,
                    y_mm=gy.coord_mm,
                    width_mm=w,
                    depth_mm=d,
                    notes=note,
                )
            )
            c_idx += 1

    beams: list[BeamSpec] = []
    b_idx = 1

    # Horizontal beams along Y grid lines
    for yi, gy in enumerate(y_axes):
        for xi in range(len(x_axes) - 1):
            x0, x1 = x_axes[xi].coord_mm, x_axes[xi + 1].coord_mm
            span = abs(x1 - x0)
            if xi in cantilever_x:
                role = MemberRole.CANTILEVER
                depth = max(beam_depth_mm, 500.0)
                note = "Cantilever/Projection bay"
            elif span >= transfer_span_threshold_mm:
                role = MemberRole.TRANSFER
                depth = max(beam_depth_mm, 600.0)
                note = "Wide/Transfer span — check shear & deflection"
            else:
                role = MemberRole.PRIMARY
                depth = beam_depth_mm
                note = f"Grid {x_axes[xi].label}-{x_axes[xi+1].label} @ {gy.label}"

            beams.append(
                BeamSpec(
                    mark=f"BX{b_idx}",
                    start_xy_mm=(x0, gy.coord_mm),
                    end_xy_mm=(x1, gy.coord_mm),
                    width_mm=beam_width_mm,
                    depth_mm=depth,
                    role=role,
                    notes=note,
                )
            )
            b_idx += 1

    # Vertical beams along X grid lines
    for xi, gx in enumerate(x_axes):
        for yi in range(len(y_axes) - 1):
            y0, y1 = y_axes[yi].coord_mm, y_axes[yi + 1].coord_mm
            span = abs(y1 - y0)
            if yi in cantilever_y:
                role = MemberRole.CANTILEVER
                depth = max(beam_depth_mm, 500.0)
                note = "Cantilever/Projection bay"
            elif span >= transfer_span_threshold_mm:
                role = MemberRole.TRANSFER
                depth = max(beam_depth_mm, 600.0)
                note = "Wide/Transfer span — check shear & deflection"
            else:
                role = MemberRole.PRIMARY
                depth = beam_depth_mm
                note = f"Grid {gx.label} @ {y_axes[yi].label}-{y_axes[yi+1].label}"

            beams.append(
                BeamSpec(
                    mark=f"BY{b_idx}",
                    start_xy_mm=(gx.coord_mm, y0),
                    end_xy_mm=(gx.coord_mm, y1),
                    width_mm=beam_width_mm,
                    depth_mm=depth,
                    role=role,
                    notes=note,
                )
            )
            b_idx += 1

    return FramingLayout(
        x_axes=x_axes,
        y_axes=y_axes,
        columns=columns,
        beams=beams,
        core_zones=zones,
    )


def starter_bbs_from_framing(
    layout: FramingLayout,
    *,
    concrete_grade: str = "M25",
    fy_mpa: float = 500.0,
    main_dia_mm: int = 16,
    link_dia_mm: int = 8,
    cover_mm: float = 30.0,
) -> list[RebarItem]:
    """Generate preliminary beam main + stirrup RebarItems from a FramingLayout."""
    ld_mm = development_length_mm(main_dia_mm, fy_mpa, concrete_grade)
    items: list[RebarItem] = []

    for beam in layout.beams:
        span_with_anchorage = beam.span_mm + (2.0 * ld_mm)
        items.append(
            RebarItem(
                bar_mark=f"{beam.mark}-T1",
                member_id=beam.mark,
                shape=BarShape.STRAIGHT,
                dia_mm=main_dia_mm,
                count_per_member=3,
                num_members=1,
                a_mm=span_with_anchorage,
                cover_mm=cover_mm,
            )
        )
        link_count = max(int(math.ceil(beam.span_mm / 150.0)) + 1, 2)
        items.append(
            RebarItem(
                bar_mark=f"{beam.mark}-L1",
                member_id=beam.mark,
                shape=BarShape.STIRRUP,
                dia_mm=link_dia_mm,
                count_per_member=link_count,
                num_members=1,
                a_mm=beam.width_mm,
                b_mm=beam.depth_mm,
                cover_mm=25.0,
                seismic_hooks=True,
            )
        )

    return items


def export_framing_to_dxf(
    layout: FramingLayout,
    title_block: dict[str, str],
    output_path: str,
    *,
    scale_to_meters_for_plot: bool = False,
) -> str:
    """Export column/beam framing plan to DXF using RAZASTR layer standards."""
    doc = ezdxf.new(setup=True)
    msp = doc.modelspace()

    for name, (color, linetype) in DXF_LAYER_SPEC.items():
        if name not in doc.layers:
            layer = doc.layers.add(name)
            layer.color = color
            if linetype in doc.linetypes:
                layer.linetype = linetype

    if "ARCH-REF" not in doc.layers:
        arch_layer = doc.layers.add("ARCH-REF")
        arch_layer.color = 1  # red wall reference matching wall plan conventions

    factor = 0.001 if scale_to_meters_for_plot else 1.0
    ext = 800.0 * factor

    min_x = min((a.coord_mm for a in layout.x_axes), default=0.0) * factor
    max_x = max((a.coord_mm for a in layout.x_axes), default=1000.0) * factor
    min_y = min((a.coord_mm for a in layout.y_axes), default=0.0) * factor
    max_y = max((a.coord_mm for a in layout.y_axes), default=1000.0) * factor

    # Grid lines
    for gx in layout.x_axes:
        x = gx.coord_mm * factor
        msp.add_line((x, min_y - ext), (x, max_y + ext), dxfattribs={"layer": "STR-GRID-AXIS"})
        msp.add_text(
            gx.label,
            dxfattribs={"layer": "STR-DIM-TEXT", "height": 220 * factor if not scale_to_meters_for_plot else 0.25},
        ).set_placement((x, max_y + ext + (120 * factor if not scale_to_meters_for_plot else 0.15)))

    for gy in layout.y_axes:
        y = gy.coord_mm * factor
        msp.add_line((min_x - ext, y), (max_x + ext, y), dxfattribs={"layer": "STR-GRID-AXIS"})
        msp.add_text(
            gy.label,
            dxfattribs={"layer": "STR-DIM-TEXT", "height": 220 * factor if not scale_to_meters_for_plot else 0.25},
        ).set_placement((min_x - ext - (260 * factor if not scale_to_meters_for_plot else 0.35), y))

    # Optional architectural wall reference segments
    for (x0, y0), (x1, y1) in layout.wall_segments:
        msp.add_line((x0 * factor, y0 * factor), (x1 * factor, y1 * factor), dxfattribs={"layer": "ARCH-REF"})

    # Lift / stair core zones
    for z in layout.core_zones:
        pts = [
            (z.x_min_mm * factor, z.y_min_mm * factor),
            (z.x_max_mm * factor, z.y_min_mm * factor),
            (z.x_max_mm * factor, z.y_max_mm * factor),
            (z.x_min_mm * factor, z.y_max_mm * factor),
        ]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "STR-CONC-HIDDEN"})
        msp.add_text(
            z.name,
            dxfattribs={"layer": "STR-DIM-TEXT", "height": 180 * factor if not scale_to_meters_for_plot else 0.2},
        ).set_placement(((z.x_min_mm + z.x_max_mm) * 0.5 * factor, (z.y_min_mm + z.y_max_mm) * 0.5 * factor))

    # Beams
    for beam in layout.beams:
        p0 = (beam.start_xy_mm[0] * factor, beam.start_xy_mm[1] * factor)
        p1 = (beam.end_xy_mm[0] * factor, beam.end_xy_mm[1] * factor)
        layer = "STR-REBAR-MAIN" if beam.role != MemberRole.TRANSFER else "STR-REBAR-LINK"
        msp.add_line(p0, p1, dxfattribs={"layer": layer})
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        msp.add_text(
            f"{beam.mark} ({beam.width_mm:.0f}x{beam.depth_mm:.0f})",
            dxfattribs={"layer": "STR-REBAR-BARMARK", "height": 140 * factor if not scale_to_meters_for_plot else 0.16},
        ).set_placement(mid)

    # Columns
    for col in layout.columns:
        hw = (col.width_mm * 0.5) * factor
        hd = (col.depth_mm * 0.5) * factor
        cx, cy = col.x_mm * factor, col.y_mm * factor
        rect = [(cx - hw, cy - hd), (cx + hw, cy - hd), (cx + hw, cy + hd), (cx - hw, cy + hd)]
        msp.add_lwpolyline(rect, close=True, dxfattribs={"layer": "STR-CONC-OUTLINE"})
        msp.add_text(
            col.mark,
            dxfattribs={"layer": "STR-REBAR-BARMARK", "height": 150 * factor if not scale_to_meters_for_plot else 0.18},
        ).set_placement((cx + hw + (40 * factor if not scale_to_meters_for_plot else 0.05), cy))

    # Header & draft stamp
    stamp_y = max_y + ext + (550 * factor if not scale_to_meters_for_plot else 0.65)
    msp.add_text(
        f"{title_block.get('consultancy_name', 'Raza Consultancy Associates')} | "
        f"{title_block.get('drawing_number', 'STR-FR-01')} | "
        f"{title_block.get('status', 'PRELIMINARY — NOT FOR CONSTRUCTION')}",
        dxfattribs={"layer": "STAMP-DRAFT", "height": 240 * factor if not scale_to_meters_for_plot else 0.28},
    ).set_placement((min_x, stamp_y))

    doc.saveas(output_path)
    return output_path
