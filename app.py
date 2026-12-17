import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import csv
import io


# =========================================================
# RAZASTR - BUILD 16
# BBS + BOQ ENGINE
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

APP_VERSION = "BUILD 16 - BBS + BOQ ENGINE"


# =========================================================
# DEFAULT DATA
# =========================================================

DEFAULT_MATERIAL_DATA = {
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
    "unit_weight_rc": 25.0,
}

DEFAULT_SOIL_DATA = {
    "soil_type": "Medium Dense Soil",
    "sbc": 150.0,
    "foundation_depth": 1.50,
}

DEFAULT_DESIGN_INPUTS = {
    "floor_finish_load": 1.0,
    "ceiling_services_load": 0.25,
    "live_load": 2.0,
    "wall_load": 8.0,
    "roof_live_load": 1.5,
    "cover_slab_thickness": 0.125,
    "beam_width": 0.23,
    "beam_depth": 0.45,
    "column_width": 0.30,
    "column_depth": 0.30,
    "unit_weight_rc": 25.0,
    "number_of_floors": 2,
}

DEFAULT_FOUNDATION_INPUTS = {
    "sbc": 150.0,
    "foundation_depth": 1.50,
    "load_factor": 1.50,
    "footing_type": "Isolated Footing",
    "min_footing_size": 1.00,
    "max_footing_size": 3.50,
    "initial_thickness": 0.45,
    "clear_cover": 0.050,
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
}


# =========================================================
# SESSION STATE
# =========================================================

def init_state():

    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": DEFAULT_MATERIAL_DATA.copy(),
        "soil_data": DEFAULT_SOIL_DATA.copy(),
        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),

        "architecture_files": [],
        "dxf_analysis_result": None,
        "architecture_detection_result": None,

        "structural_model": None,
        "grid_model": None,
        "column_model": None,
        "beam_model": None,

        "load_model": None,
        "slab_model": None,
        "beam_design_model": None,
        "column_design_model": None,

        "stair_model": None,
        "foundation_model": None,

        "structural_drawing_model": None,
        "dxf_drawing_result": None,

        "bbs_model": None,
        "boq_model": None,

        "engineer_review": [],
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():

    if not isinstance(
        st.session_state.projects,
        list,
    ):
        st.session_state.projects = []

    st.session_state.projects = [
        p
        for p in st.session_state.projects
        if isinstance(p, dict)
    ]

    if not isinstance(
        st.session_state.architecture_files,
        list,
    ):
        st.session_state.architecture_files = []

    st.session_state.architecture_files = [
        f
        for f in st.session_state.architecture_files
        if isinstance(f, dict)
    ]

    if not isinstance(
        st.session_state.engineer_review,
        list,
    ):
        st.session_state.engineer_review = []

    if not isinstance(
        st.session_state.material_data,
        dict,
    ):
        st.session_state.material_data = (
            DEFAULT_MATERIAL_DATA.copy()
        )

    if not isinstance(
        st.session_state.soil_data,
        dict,
    ):
        st.session_state.soil_data = (
            DEFAULT_SOIL_DATA.copy()
        )

    if not isinstance(
        st.session_state.design_inputs,
        dict,
    ):
        st.session_state.design_inputs = (
            DEFAULT_DESIGN_INPUTS.copy()
        )

    if not isinstance(
        st.session_state.foundation_inputs,
        dict,
    ):
        st.session_state.foundation_inputs = (
            DEFAULT_FOUNDATION_INPUTS.copy()
        )


init_state()
sanitize_state()


# =========================================================
# GENERAL HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime(
        "%d-%m-%Y %H:%M:%S"
    )


def make_project_id():
    return datetime.now().strftime(
        "RAZA-%Y%m%d-%H%M%S"
    )


def safe_float(value, default=0.0):

    try:
        return float(value)

    except (TypeError, ValueError):
        return default


def safe_int(value, default=0):

    try:
        return int(value)

    except (TypeError, ValueError):
        return default


def round_up(value, step=0.1):

    if step <= 0:
        return value

    return math.ceil(
        value / step
    ) * step


def grid_label(index):

    try:
        n = int(index)

    except (TypeError, ValueError):
        n = 0

    if n < 0:
        n = 0

    result = ""

    while True:

        n, remainder = divmod(
            n,
            26,
        )

        result = (
            chr(65 + remainder)
            + result
        )

        if n == 0:
            break

        n -= 1

    return result


def get_current_project():

    project = (
        st.session_state.current_project
    )

    if isinstance(project, dict):
        return project

    if st.session_state.projects:

        for item in st.session_state.projects:

            if isinstance(item, dict):

                st.session_state.current_project = item

                return item

    return None


def create_project(
    name="RAZASTR PROJECT",
):

    project = {
        "id": make_project_id(),
        "name": name,
        "created": now_string(),
        "updated": now_string(),
    }

    st.session_state.projects.append(
        project
    )

    st.session_state.current_project = project

    return project


def save_uploaded_file(
    uploaded_file,
):

    if uploaded_file is None:
        return None

    try:

        suffix = os.path.splitext(
            uploaded_file.name
        )[1]

        temp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        )

        temp.write(
            uploaded_file.getbuffer()
        )

        temp.close()

        metadata = {
            "name": uploaded_file.name,
            "type": uploaded_file.type,
            "size": uploaded_file.size,
            "path": temp.name,
            "uploaded_at": now_string(),
        }

        st.session_state.architecture_files.append(
            metadata
        )

        return metadata

    except Exception as exc:

        st.error(
            f"File save error: {exc}"
        )

        return None


def latest_architecture_file():

    files = (
        st.session_state.architecture_files
    )

    if not isinstance(files, list):
        return None

    valid = [
        f
        for f in files
        if isinstance(f, dict)
    ]

    if not valid:
        return None

    return valid[-1]


def get_grid_spacing():

    grid = (
        st.session_state.grid_model
    )

    if not isinstance(grid, dict):
        return 5.0, 5.0

    sx = safe_float(
        grid.get(
            "spacing_x_m",
            grid.get(
                "spacing_x",
                5.0,
            ),
        ),
        5.0,
    )

    sy = safe_float(
        grid.get(
            "spacing_y_m",
            grid.get(
                "spacing_y",
                5.0,
            ),
        ),
        5.0,
    )

    return (
        max(sx, 0.5),
        max(sy, 0.5),
    )


# =========================================================
# STEEL UNIT WEIGHT
# =========================================================

def bar_unit_weight(
    diameter_mm,
):

    d = safe_float(
        diameter_mm,
        12.0,
    )

    return (
        d * d / 162.0
    )


# =========================================================
# BAR LENGTH
# =========================================================

def calculate_straight_bar_length(
    clear_span_m,
    anchorage_m=0.0,
):

    span = safe_float(
        clear_span_m,
        0.0,
    )

    anchorage = safe_float(
        anchorage_m,
        0.0,
    )

    return max(
        span + anchorage,
        0.0,
    )


# =========================================================
# BBS MODEL
# =========================================================

def build_bbs_model():

    grid = (
        st.session_state.grid_model
        or {}
    )

    columns = (
        st.session_state.column_model
        or {}
    )

    beams = (
        st.session_state.beam_model
        or {}
    )

    slabs = (
        st.session_state.slab_model
        or {}
    )

    stairs = (
        st.session_state.stair_model
        or {}
    )

    foundation = (
        st.session_state.foundation_model
        or {}
    )

    design = (
        st.session_state.design_inputs
        or {}
    )

    foundation_inputs = (
        st.session_state.foundation_inputs
        or {}
    )

    rows = []

    bar_mark_counter = 1

    # -----------------------------------------------------
    # COLUMN BBS
    # -----------------------------------------------------

    column_list = columns.get(
        "columns",
        [],
    )

    column_width = safe_float(
        columns.get(
            "width",
            design.get(
                "column_width",
                0.30,
            ),
        ),
        0.30,
    )

    column_depth = safe_float(
        columns.get(
            "depth",
            design.get(
                "column_depth",
                0.30,
            ),
        ),
        0.30,
    )

    floors = max(
        safe_int(
            design.get(
                "number_of_floors",
                2,
            ),
            2,
        ),
        1,
    )

    column_height = 3.0

    if isinstance(
        column_list,
        list,
    ):

        for index, column in enumerate(
            column_list
        ):

            if not isinstance(
                column,
                dict,
            ):
                continue

            qty = 4

            diameter = 16

            length_each = (
                column_height
                + 0.60
            )

            total_length = (
                qty
                * length_each
                * floors
            )

            weight = (
                total_length
                * bar_unit_weight(
                    diameter
                )
            )

            rows.append(
                {
                    "bar_mark": (
                        f"B{bar_mark_counter:03d}"
                    ),
                    "member_type": "COLUMN",
                    "member_id": column.get(
                        "id",
                        f"C{index + 1}",
                    ),
                    "bar_type": "Main Vertical",
                    "diameter_mm": diameter,
                    "quantity": qty * floors,
                    "length_each_m": round(
                        length_each,
                        3,
                    ),
                    "total_length_m": round(
                        total_length,
                        3,
                    ),
                    "unit_weight_kg_m": round(
                        bar_unit_weight(
                            diameter
                        ),
                        3,
                    ),
                    "total_weight_kg": round(
                        weight,
                        2,
                    ),
                    "remarks": (
                        "Preliminary column "
                        "longitudinal reinforcement"
                    ),
                }
            )

            bar_mark_counter += 1

            tie_diameter = 8

            tie_size_x = max(
                column_width
                - 0.10,
                0.10,
            )

            tie_size_y = max(
                column_depth
                - 0.10,
                0.10,
            )

            tie_length = (
                2
                * (
                    tie_size_x
                    + tie_size_y
                )
                + 0.20
            )

            tie_spacing = 0.15

            tie_count = max(
                1,
                math.ceil(
                    column_height
                    / tie_spacing
                )
                + 1,
            )

            total_tie_length = (
                tie_count
                * tie_length
                * floors
            )

            tie_weight = (
                total_tie_length
                * bar_unit_weight(
                    tie_diameter
                )
            )

            rows.append(
                {
                    "bar_mark": (
                        f"B{bar_mark_counter:03d}"
                    ),
                    "member_type": "COLUMN",
                    "member_id": column.get(
                        "id",
                        f"C{index + 1}",
                    ),
                    "bar_type": "Tie / Stirrup",
                    "diameter_mm": tie_diameter,
                    "quantity": tie_count * floors,
                    "length_each_m": round(
                        tie_length,
                        3,
                    ),
                    "total_length_m": round(
                        total_tie_length,
                        3,
                    ),
                    "unit_weight_kg_m": round(
                        bar_unit_weight(
                            tie_diameter
                        ),
                        3,
                    ),
                    "total_weight_kg": round(
                        tie_weight,
                        2,
                    ),
                    "remarks": (
                        "Preliminary column ties"
                    ),
                }
            )

            bar_mark_counter += 1

    # -----------------------------------------------------
    # BEAM BBS
    # -----------------------------------------------------

    beam_list = beams.get(
        "beams",
        [],
    )

    if isinstance(
        beam_list,
        list,
    ):

        for index, beam in enumerate(
            beam_list
        ):

            if not isinstance(
                beam,
                dict,
            ):
                continue

            span = safe_float(
                beam.get(
                    "span",
                    get_grid_spacing()[0],
                ),
                get_grid_spacing()[0],
            )

            member_id = beam.get(
                "id",
                f"B{index + 1}",
            )

            # Bottom main bars
            diameter = 16
            qty = 2

            length_each = (
                span
                + 0.60
            )

            total_length = (
                qty
                * length_each
            )

            weight = (
                total_length
                * bar_unit_weight(
                    diameter
                )
            )

            rows.append(
                {
                    "bar_mark": (
                        f"B{bar_mark_counter:03d}"
                    ),
                    "member_type": "BEAM",
                    "member_id": member_id,
                    "bar_type": "Bottom Main",
                    "diameter_mm": diameter,
                    "quantity": qty,
                    "length_each_m": round(
                        length_each,
                        3,
                    ),
                    "total_length_m": round(
                        total_length,
                        3,
                    ),
                    "unit_weight_kg_m": round(
                        bar_unit_weight(
                            diameter
                        ),
                        3,
                    ),
                    "total_weight_kg": round(
                        weight,
                        2,
                    ),
                    "remarks": (
                        "Preliminary beam bottom bars"
                    ),
                }
            )

            bar_mark_counter += 1

            # Top bars
            diameter = 16
            qty = 2

            total_length = (
                qty
                * length_each
            )

            weight = (
                total_length
                * bar_unit_weight(
                    diameter
                )
            )

            rows.append(
                {
                    "bar_mark": (
                        f"B{bar_mark_counter:03d}"
                    ),
                    "member_type": "BEAM",
                    "member_id": member_id,
                    "bar_type": "Top Main",
                    "diameter_mm": diameter,
                    "quantity": qty,
                    "length_each_m": round(
                        length_each,
                        3,
                    ),
                    "total_length_m": round(
                        total_length,
                        3,
                    ),
                    "unit_weight_kg_m": round(
                        bar_unit_weight(
                            diameter
                        ),
                        3,
                    ),
                    "total_weight_kg": round(
                        weight,
                        2,
                    ),
                    "remarks": (
                        "Preliminary beam top bars"
                    ),
                }
            )

            bar_mark_counter += 1

            # Beam stirrups
            diameter = 8

            beam_width = safe_float(
                beam.get(
                    "width",
                    0.23,
                ),
                0.23,
            )

            beam_depth = safe_float(
                beam.get(
                    "depth",
                    0.45,
                ),
                0.45,
            )

            stirrup_length = (
                2
                * (
                    max(
                        beam_width - 0.10,
                        0.10,
                    )
                    + max(
                        beam_depth - 0.10,
                        0.10,
                    )
                )
                + 0.20
            )

            spacing = 0.15

            stirrup_count = max(
                1,
                math.ceil(
                    span / spacing
                ) + 1,
            )

            total_length = (
                stirrup_count
                * stirrup_length
            )

            weight = (
                total_length
                * bar_unit_weight(
                    diameter
                )
            )

            rows.append(
                {
                    "bar_mark": (
                        f"B{bar_mark_counter:03d}"
                    ),
                    "member_type": "BEAM",
                    "member_id": member_id,
                    "bar_type": "Stirrup",
                    "diameter_mm": diameter,
                    "quantity": stirrup_count,
                    "length_each_m": round(
                        stirrup_length,
                        3,
                    ),
                    "total_length_m": round(
                        total_length,
                        3,
                    ),
                    "unit_weight_kg_m": round(
                        bar_unit_weight(
                            diameter
                        ),
                        3,
                    ),
                    "total_weight_kg": round(
                        weight,
                        2,
                    ),
                    "remarks": (
                        "Preliminary beam stirrups"
                    ),
                }
            )

            bar_mark_counter += 1

    # -----------------------------------------------------
    # SLAB BBS
    # -----------------------------------------------------

    slab_type = slabs.get(
        "overall_type",
        "Two-Way",
    )

    slab_thickness = safe_float(
        slabs.get(
            "thickness",
            0.125,
        ),
        0.125,
    )

    sx, sy = get_grid_spacing()

    grid_x = max(
        safe_int(
            grid.get(
                "grid_count_x",
                4,
            ),
            4,
        ),
        2,
    )

    grid_y = max(
        safe_int(
            grid.get(
                "grid_count_y",
                4,
            ),
            4,
        ),
        2,
    )

    panel_count = (
        (grid_x - 1)
        * (grid_y - 1)
    )

    # Preliminary slab main reinforcement
    slab_dia = 10

    if slab_type == "One-Way":

        quantity = max(
            1,
            math.ceil(
                (grid_x - 1)
                * sx
                / 0.150
            ),
        )

        length_each = sy

        total_length = (
            quantity
            * length_each
            * panel_count
        )

        weight = (
            total_length
            * bar_unit_weight(
                slab_dia
            )
        )

        rows.append(
            {
                "bar_mark": (
                    f"B{bar_mark_counter:03d}"
                ),
                "member_type": "SLAB",
                "member_id": "SLAB-ALL",
                "bar_type": "Main",
                "diameter_mm": slab_dia,
                "quantity": quantity * panel_count,
                "length_each_m": round(
                    length_each,
                    3,
                ),
                "total_length_m": round(
                    total_length,
                    3,
                ),
                "unit_weight_kg_m": round(
                    bar_unit_weight(
                        slab_dia
                    ),
                    3,
                ),
                "total_weight_kg": round(
                    weight,
                    2,
                ),
                "remarks": (
                    "Preliminary one-way slab main steel"
                ),
            }
        )

        bar_mark_counter += 1

    else:

        qty_x = max(
            1,
            math.ceil(
                sx / 0.150
            ),
        )

        qty_y = max(
            1,
            math.ceil(
                sy / 0.150
            ),
        )

        total_x = (
            qty_x
            * sy
            * panel_count
        )

        total_y = (
            qty_y
            * sx
            * panel_count
        )

        total_length = (
            total_x
            + total_y
        )

        weight = (
            total_length
            * bar_unit_weight(
                slab_dia
            )
        )

        rows.append(
            {
                "bar_mark": (
                    f"B{bar_mark_counter:03d}"
                ),
                "member_type": "SLAB",
                "member_id": "SLAB-ALL",
                "bar_type": "Two-Way Main",
                "diameter_mm": slab_dia,
                "quantity": (
                    qty_x
                    + qty_y
                )
                * panel_count,
                "length_each_m": round(
                    (sx + sy) / 2.0,
                    3,
                ),
                "total_length_m": round(
                    total_length,
                    3,
                ),
                "unit_weight_kg_m": round(
                    bar_unit_weight(
                        slab_dia
                    ),
                    3,
                ),
                "total_weight_kg": round(
                    weight,
                    2,
                ),
                "remarks": (
                    "Preliminary two-way slab reinforcement"
                ),
            }
        )

        bar_mark_counter += 1

    # -----------------------------------------------------
    # FOUNDATION BBS
    # -----------------------------------------------------

    footings = foundation.get(
        "footings",
        [],
    )

    if isinstance(
        footings,
        list,
    ):

        for index, footing in enumerate(
            footings
        ):

            if not isinstance(
                footing,
                dict,
            ):
                continue

            size = safe_float(
                footing.get(
                    "size",
                    1.5,
                ),
                1.5,
            )

            diameter = 12

            cover = safe_float(
                foundation_inputs.get(
                    "clear_cover",
                    0.05,
                ),
                0.05,
            )

            length_each = max(
                size - 2 * cover,
                0.20,
            )

            qty = max(
                1,
                math.ceil(
                    length_each / 0.150
                ) + 1,
            )

            total_length = (
                qty
                * length_each
            )

            weight = (
                total_length
                * bar_unit_weight(
                    diameter
                )
            )

            rows.append(
                {
                    "bar_mark": (
                        f"B{bar_mark_counter:03d}"
                    ),
                    "member_type": "FOOTING",
                    "member_id": footing.get(
                        "id",
                        f"F{index + 1}",
                    ),
                    "bar_type": "Bottom Mesh",
                    "diameter_mm": diameter,
                    "quantity": qty,
                    "length_each_m": round(
                        length_each,
                        3,
                    ),
                    "total_length_m": round(
                        total_length,
                        3,
                    ),
                    "unit_weight_kg_m": round(
                        bar_unit_weight(
                            diameter
                        ),
                        3,
                    ),
                    "total_weight_kg": round(
                        weight,
                        2,
                    ),
                    "remarks": (
                        "Preliminary footing reinforcement"
                    ),
                }
            )

            bar_mark_counter += 1

    # -----------------------------------------------------
    # STAIR BBS
    # -----------------------------------------------------

    stair_list = stairs.get(
        "stairs",
        [],
    )

    if isinstance(
        stair_list,
        list,
    ) and stair_list:

        stair_length = safe_float(
            stairs.get(
                "total_run_m",
                3.5,
            ),
            3.5,
        )

        diameter = 12
        qty = max(
            1,
            math.ceil(
                1.5 / 0.150
            ),
        )

        total_length = (
            qty
            * stair_length
        )

        weight = (
            total_length
            * bar_unit_weight(
                diameter
            )
        )

        rows.append(
            {
                "bar_mark": (
                    f"B{bar_mark_counter:03d}"
                ),
                "member_type": "STAIR",
                "member_id": "ST-01",
                "bar_type": "Main Flight",
                "diameter_mm": diameter,
                "quantity": qty,
                "length_each_m": round(
                    stair_length,
                    3,
                ),
                "total_length_m": round(
                    total_length,
                    3,
                ),
                "unit_weight_kg_m": round(
                    bar_unit_weight(
                        diameter
                    ),
                    3,
                ),
                "total_weight_kg": round(
                    weight,
                    2,
                ),
                "remarks": (
                    "Preliminary stair reinforcement"
                ),
            }
        )

    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    total_weight = sum(
        safe_float(
            row.get(
                "total_weight_kg",
                0.0,
            ),
            0.0,
        )
        for row in rows
        if isinstance(row, dict)
    )

    total_length = sum(
        safe_float(
            row.get(
                "total_length_m",
                0.0,
            ),
            0.0,
        )
        for row in rows
        if isinstance(row, dict)
    )

    model = {
        "success": True,
        "version": APP_VERSION,
        "generated": now_string(),
        "rows": rows,
        "summary": {
            "bar_items": len(rows),
            "total_length_m": round(
                total_length,
                2,
            ),
            "total_steel_weight_kg": round(
                total_weight,
                2,
            ),
            "total_steel_weight_tonnes": round(
                total_weight / 1000.0,
                3,
            ),
        },
        "status": "Preliminary",
    }

    st.session_state.bbs_model = model

    return model


# =========================================================
# CONCRETE QUANTITY HELPERS
# =========================================================

def calculate_concrete_quantities():

    grid = (
        st.session_state.grid_model
        or {}
    )

    columns = (
        st.session_state.column_model
        or {}
    )

    beams = (
        st.session_state.beam_model
        or {}
    )

    slabs = (
        st.session_state.slab_model
        or {}
    )

    foundation = (
        st.session_state.foundation_model
        or {}
    )

    stairs = (
        st.session_state.stair_model
        or {}
    )

    sx, sy = get_grid_spacing()

    grid_x = max(
        safe_int(
            grid.get(
                "grid_count_x",
                4,
            ),
            4,
        ),
        2,
    )

    grid_y = max(
        safe_int(
            grid.get(
                "grid_count_y",
                4,
            ),
            4,
        ),
        2,
    )

    floors = max(
        safe_int(
            st.session_state.design_inputs.get(
                "number_of_floors",
                2,
            ),
            2,
        ),
        1,
    )

    # -----------------------------------------------------
    # COLUMNS
    # -----------------------------------------------------

    column_count = len(
        columns.get(
            "columns",
            [],
        )
    )

    cw = safe_float(
        columns.get(
            "width",
            0.30,
        ),
        0.30,
    )

    cd = safe_float(
        columns.get(
            "depth",
            0.30,
        ),
        0.30,
    )

    column_height = 3.0

    column_volume = (
        column_count
        * cw
        * cd
        * column_height
        * floors
    )

    # -----------------------------------------------------
    # BEAMS
    # -----------------------------------------------------

    beam_list = beams.get(
        "beams",
        [],
    )

    beam_width = safe_float(
        beams.get(
            "width",
            0.23,
        ),
        0.23,
    )

    beam_depth = safe_float(
        beams.get(
            "depth",
            0.45,
        ),
        0.45,
    )

    beam_volume = 0.0

    if isinstance(
        beam_list,
        list,
    ):

        for beam in beam_list:

            if not isinstance(
                beam,
                dict,
            ):
                continue

            span = safe_float(
                beam.get(
                    "span",
                    sx,
                ),
                sx,
            )

            beam_volume += (
                beam_width
                * beam_depth
                * span
                * floors
            )

    # -----------------------------------------------------
    # SLABS
    # -----------------------------------------------------

    panel_count = (
        (grid_x - 1)
        * (grid_y - 1)
    )

    slab_thickness = safe_float(
        slabs.get(
            "thickness",
            0.125,
        ),
        0.125,
    )

    slab_area = (
        (grid_x - 1)
        * sx
        * (grid_y - 1)
        * sy
    )

    slab_volume = (
        slab_area
        * slab_thickness
        * floors
    )

    # -----------------------------------------------------
    # FOUNDATION
    # -----------------------------------------------------

    footings = foundation.get(
        "footings",
        [],
    )

    footing_volume = 0.0

    if isinstance(
        footings,
        list,
    ):

        for footing in footings:

            if not isinstance(
                footing,
                dict,
            ):
                continue

            size = safe_float(
                footing.get(
                    "size",
                    1.5,
                ),
                1.5,
            )

            thickness = safe_float(
                footing.get(
                    "thickness",
                    0.45,
                ),
                0.45,
            )

            footing_volume += (
                size
                * size
                * thickness
            )

    # -----------------------------------------------------
    # STAIR
    # -----------------------------------------------------

    stair_volume = 0.0

    stair_list = stairs.get(
        "stairs",
        [],
    )

    if isinstance(
        stair_list,
        list,
    ) and stair_list:

        stair_run = safe_float(
            stairs.get(
                "total_run_m",
                3.5,
            ),
            3.5,
        )

        stair_width = 1.20
        stair_thickness = 0.15

        stair_volume = (
            stair_run
            * stair_width
            * stair_thickness
        )

    total_concrete = (
        column_volume
        + beam_volume
        + slab_volume
        + footing_volume
        + stair_volume
    )

    return {
        "columns_m3": round(
            column_volume,
            3,
        ),
        "beams_m3": round(
            beam_volume,
            3,
        ),
        "slabs_m3": round(
            slab_volume,
            3,
        ),
        "footings_m3": round(
            footing_volume,
            3,
        ),
        "stairs_m3": round(
            stair_volume,
            3,
        ),
        "total_concrete_m3": round(
            total_concrete,
            3,
        ),
        "status": "Preliminary",
    }


# =========================================================
# FORMWORK QUANTITY
# =========================================================

def calculate_formwork_quantities():

    grid = (
        st.session_state.grid_model
        or {}
    )

    columns = (
        st.session_state.column_model
        or {}
    )

    beams = (
        st.session_state.beam_model
        or {}
    )

    slabs = (
        st.session_state.slab_model
        or {}
    )

    foundation = (
        st.session_state.foundation_model
        or {}
    )

    sx, sy = get_grid_spacing()

    floors = max(
        safe_int(
            st.session_state.design_inputs.get(
                "number_of_floors",
                2,
            ),
            2,
        ),
        1,
    )

    # Columns
    column_count = len(
        columns.get(
            "columns",
            [],
        )
    )

    cw = safe_float(
        columns.get(
            "width",
            0.30,
        ),
        0.30,
    )

    cd = safe_float(
        columns.get(
            "depth",
            0.30,
        ),
        0.30,
    )

    column_height = 3.0

    column_formwork = (
        column_count
        * 2
        * (
            cw + cd
        )
        * column_height
        * floors
    )

    # Beams
    beam_list = beams.get(
        "beams",
        [],
    )

    bw = safe_float(
        beams.get(
            "width",
            0.23,
        ),
        0.23,
    )

    bd = safe_float(
        beams.get(
            "depth",
            0.45,
        ),
        0.45,
    )

    beam_formwork = 0.0

    if isinstance(
        beam_list,
        list,
    ):

        for beam in beam_list:

            if not isinstance(
                beam,
                dict,
            ):
                continue

            span = safe_float(
                beam.get(
                    "span",
                    sx,
                ),
                sx,
            )

            # Two sides + soffit
            beam_formwork += (
                (
                    2 * bd
                    + bw
                )
                * span
                * floors
            )

    # Slab soffit
    grid_x = max(
        safe_int(
            grid.get(
                "grid_count_x",
                4,
            ),
            4,
        ),
        2,
    )

    grid_y = max(
        safe_int(
            grid.get(
                "grid_count_y",
                4,
            ),
            4,
        ),
        2,
    )

    slab_area = (
        (grid_x - 1)
        * sx
        * (grid_y - 1)
        * sy
    )

    slab_formwork = (
        slab_area
        * floors
    )

    # Footings
    footings = foundation.get(
        "footings",
        [],
    )

    footing_formwork = 0.0

    if isinstance(
        footings,
        list,
    ):

        for footing in footings:

            if not isinstance(
                footing,
                dict,
            ):
                continue

            size = safe_float(
                footing.get(
                    "size",
                    1.5,
                ),
                1.5,
            )

            thickness = safe_float(
                footing.get(
                    "thickness",
                    0.45,
                ),
                0.45,
            )

            footing_formwork += (
                4
                * size
                * thickness
            )

    total_formwork = (
        column_formwork
        + beam_formwork
        + slab_formwork
        + footing_formwork
    )

    return {
        "columns_m2": round(
            column_formwork,
            2,
        ),
        "beams_m2": round(
            beam_formwork,
            2,
        ),
        "slabs_m2": round(
            slab_formwork,
            2,
        ),
        "footings_m2": round(
            footing_formwork,
            2,
        ),
        "total_formwork_m2": round(
            total_formwork,
            2,
        ),
        "status": "Preliminary",
    }


# =========================================================
# BOQ MODEL
# =========================================================

def build_boq_model():

    bbs = st.session_state.bbs_model

    if not isinstance(
        bbs,
        dict,
    ):
        bbs = build_bbs_model()

    concrete = calculate_concrete_quantities()

    formwork = calculate_formwork_quantities()

    rows = []

    # -----------------------------------------------------
    # CONCRETE
    # -----------------------------------------------------

    concrete_items = [
        (
            "CON-01",
            "RCC Concrete - Columns",
            concrete.get(
                "columns_m3",
                0.0,
            ),
            "m3",
        ),
        (
            "CON-02",
            "RCC Concrete - Beams",
            concrete.get(
                "beams_m3",
                0.0,
            ),
            "m3",
        ),
        (
            "CON-03",
            "RCC Concrete - Slabs",
            concrete.get(
                "slabs_m3",
                0.0,
            ),
            "m3",
        ),
        (
            "CON-04",
            "RCC Concrete - Footings",
            concrete.get(
                "footings_m3",
                0.0,
            ),
            "m3",
        ),
        (
            "CON-05",
            "RCC Concrete - Stair",
            concrete.get(
                "stairs_m3",
                0.0,
            ),
            "m3",
        ),
    ]

    for code, description, qty, unit in (
        concrete_items
    ):

        rows.append(
            {
                "item_code": code,
                "category": "CONCRETE",
                "description": description,
                "quantity": round(
                    safe_float(
                        qty,
                        0.0,
                    ),
                    3,
                ),
                "unit": unit,
                "rate": 0.0,
                "amount": 0.0,
                "remarks": (
                    "Rate to be entered "
                    "for project BOQ"
                ),
            }
        )

    # -----------------------------------------------------
    # STEEL
    # -----------------------------------------------------

    steel_weight = safe_float(
        bbs.get(
            "summary",
            {},
        ).get(
            "total_steel_weight_kg",
            0.0,
        ),
        0.0,
    )

    rows.append(
        {
            "item_code": "STL-01",
            "category": "REINFORCEMENT",
            "description": (
                "Reinforcement Steel"
            ),
            "quantity": round(
                steel_weight / 1000.0,
                3,
            ),
            "unit": "tonne",
            "rate": 0.0,
            "amount": 0.0,
            "remarks": (
                "Derived from preliminary BBS"
            ),
        }
    )

    # -----------------------------------------------------
    # FORMWORK
    # -----------------------------------------------------

    rows.extend(
        [
            {
                "item_code": "FRM-01",
                "category": "FORMWORK",
                "description": (
                    "Column Formwork"
                ),
                "quantity": formwork.get(
                    "columns_m2",
                    0.0,
                ),
                "unit": "m2",
                "rate": 0.0,
                "amount": 0.0,
                "remarks": "",
            },
            {
                "item_code": "FRM-02",
                "category": "FORMWORK",
                "description": (
                    "Beam Formwork"
                ),
                "quantity": formwork.get(
                    "beams_m2",
                    0.0,
                ),
                "unit": "m2",
                "rate": 0.0,
                "amount": 0.0,
                "remarks": "",
            },
            {
                "item_code": "FRM-03",
                "category": "FORMWORK",
                "description": (
                    "Slab Formwork"
                ),
                "quantity": formwork.get(
                    "slabs_m2",
                    0.0,
                ),
                "unit": "m2",
                "rate": 0.0,
                "amount": 0.0,
                "remarks": "",
            },
            {
                "item_code": "FRM-04",
                "category": "FORMWORK",
                "description": (
                    "Footing Formwork"
                ),
                "quantity": formwork.get(
                    "footings_m2",
                    0.0,
                ),
                "unit": "m2",
                "rate": 0.0,
                "amount": 0.0,
                "remarks": "",
            },
        ]
    )

    total_amount = sum(
        safe_float(
            row.get(
                "amount",
                0.0,
            ),
            0.0,
        )
        for row in rows
    )

    model = {
        "success": True,
        "version": APP_VERSION,
        "generated": now_string(),
        "rows": rows,
        "concrete_summary": concrete,
        "formwork_summary": formwork,
        "steel_summary": {
            "weight_kg": round(
                steel_weight,
                2,
            ),
            "weight_tonne": round(
                steel_weight / 1000.0,
                3,
            ),
        },
        "total_amount": total_amount,
        "status": "Preliminary",
    }

    st.session_state.boq_model = model

    return model


# =========================================================
# CSV EXPORT
# =========================================================

def rows_to_csv(
    rows,
):

    if not isinstance(
        rows,
        list,
    ):
        return ""

    if not rows:
        return ""

    output = io.StringIO()

    fieldnames = list(
        rows[0].keys()
    )

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
    )

    writer.writeheader()

    for row in rows:

        if isinstance(
            row,
            dict,
        ):

            writer.writerow(
                row
            )

    return output.getvalue()


# =========================================================
# PAGE - DASHBOARD
# =========================================================

def page_dashboard():

    st.title("🏗️ RAZASTR")

    st.caption(APP_VERSION)

    st.info(
        "Architecture → Structural Model → Design → "
        "Foundation → DXF → BBS → BOQ"
    )

    project = get_current_project()

    if project:

        st.success(
            f"Current Project: "
            f"{project.get('name', 'Unnamed Project')}"
        )

    else:

        st.warning(
            "No active project."
        )

    bbs = st.session_state.bbs_model

    boq = st.session_state.boq_model

    st.divider()

    if isinstance(
        bbs,
        dict,
    ):

        summary = bbs.get(
            "summary",
            {},
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "BBS Items",
            summary.get(
                "bar_items",
                0,
            ),
        )

        c2.metric(
            "Steel Length",
            f"{safe_float(summary.get('total_length_m', 0)):.1f} m",
        )

        c3.metric(
            "Steel Weight",
            f"{safe_float(summary.get('total_steel_weight_kg', 0)):.1f} kg",
        )

    if isinstance(
        boq,
        dict,
    ):

        concrete = boq.get(
            "concrete_summary",
            {},
        )

        formwork = boq.get(
            "formwork_summary",
            {},
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Concrete",
            f"{safe_float(concrete.get('total_concrete_m3', 0)):.2f} m³",
        )

        c5.metric(
            "Formwork",
            f"{safe_float(formwork.get('total_formwork_m2', 0)):.2f} m²",
        )

        c6.metric(
            "BOQ Items",
            len(
                boq.get(
                    "rows",
                    [],
                )
            ),
        )

    st.divider()

    st.warning(
        "BBS and BOQ are preliminary automated quantities. "
        "Final reinforcement detailing and construction "
        "quantities require engineer verification."
    )


# =========================================================
# PAGE - PROJECTS
# =========================================================

def page_projects():

    st.title("📁 Projects")

    name = st.text_input(
        "Project Name",
        value="RAZASTR PROJECT",
        key="build16_project_name",
    )

    if st.button(
        "Create New Project",
        key="build16_create_project",
        width="stretch",
    ):

        project = create_project(
            name.strip()
            or "RAZASTR PROJECT"
        )

        st.success(
            f"Project created: "
            f"{project.get('name')}"
        )

    st.divider()

    for project in (
        st.session_state.projects
    ):

        if not isinstance(
            project,
            dict,
        ):
            continue

        pid = project.get(
            "id",
            make_project_id(),
        )

        pname = project.get(
            "name",
            "Unnamed",
        )

        if st.button(
            f"Open: {pname}",
            key=f"build16_open_project_{pid}",
            width="stretch",
        ):

            st.session_state.current_project = project

            st.success(
                "Project selected."
            )


# =========================================================
# PAGE - MATERIALS
# =========================================================

def page_materials():

    st.title("🧱 Materials")

    data = (
        st.session_state.material_data
    )

    concrete_options = [
        "M20",
        "M25",
        "M30",
        "M35",
        "M40",
    ]

    current_concrete = data.get(
        "concrete_grade",
        "M25",
    )

    if current_concrete not in (
        concrete_options
    ):
        current_concrete = "M25"

    concrete = st.selectbox(
        "Concrete Grade",
        concrete_options,
        index=concrete_options.index(
            current_concrete
        ),
        key="build16_concrete",
    )

    steel_options = [
        "Fe415",
        "Fe500",
        "Fe550",
    ]

    current_steel = data.get(
        "steel_grade",
        "Fe500",
    )

    if current_steel not in steel_options:
        current_steel = "Fe500"

    steel = st.selectbox(
        "Steel Grade",
        steel_options,
        index=steel_options.index(
            current_steel
        ),
        key="build16_steel",
    )

    if st.button(
        "Save Materials",
        key="build16_save_materials",
        width="stretch",
    ):

        data["concrete_grade"] = concrete
        data["steel_grade"] = steel

        st.success(
            "Material data saved."
        )


# =========================================================
# PAGE - SOIL
# =========================================================

def page_soil():

    st.title("🌍 Soil Data")

    data = st.session_state.soil_data

    soil_type = st.text_input(
        "Soil Type",
        value=data.get(
            "soil_type",
            "Medium Dense Soil",
        ),
        key="build16_soil_type",
    )

    sbc = st.number_input(
        "Allowable SBC (kN/m²)",
        min_value=50.0,
        max_value=1000.0,
        value=safe_float(
            data.get(
                "sbc",
                150.0,
            ),
            150.0,
        ),
        key="build16_sbc",
    )

    depth = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        max_value=10.0,
        value=safe_float(
            data.get(
                "foundation_depth",
                1.5,
            ),
            1.5,
        ),
        key="build16_foundation_depth",
    )

    if st.button(
        "Save Soil Data",
        key="build16_save_soil",
        width="stretch",
    ):

        data["soil_type"] = soil_type
        data["sbc"] = sbc
        data["foundation_depth"] = depth

        st.success(
            "Soil data saved."
        )


# =========================================================
# PAGE - ARCHITECTURE
# =========================================================

def page_architecture():

    st.title("🏠 Architecture Plan")

    uploaded = st.file_uploader(
        "Upload Architecture Plan",
        type=[
            "dxf",
            "dwg",
            "pdf",
            "png",
            "jpg",
            "jpeg",
        ],
        key="build16_architecture_upload",
    )

    if st.button(
        "Save Architecture File",
        key="build16_save_architecture",
        width="stretch",
    ):

        if uploaded:

            result = save_uploaded_file(
                uploaded
            )

            if result:

                st.success(
                    f"Saved: "
                    f"{result.get('name')}"
                )

        else:

            st.warning(
                "Upload a file first."
            )

    st.divider()

    for item in (
        st.session_state.architecture_files
    ):

        st.write(
            f"📄 "
            f"{item.get('name', 'Unknown')} "
            f"| "
            f"{item.get('size', 0)} bytes"
        )


# =========================================================
# PAGE - DXF ANALYSIS
# =========================================================

def page_dxf_analysis():

    st.title("📐 DXF Analysis")

    file_info = (
        latest_architecture_file()
    )

    if not file_info:

        st.warning(
            "Upload a DXF architecture file first."
        )

        return

    path = file_info.get(
        "path"
    )

    if not path or not os.path.exists(
        path
    ):

        st.error(
            "DXF file path unavailable."
        )

        return

    try:
        import ezdxf

    except ImportError:

        st.error(
            "ezdxf is not installed."
        )

        return

    if st.button(
        "Analyze DXF",
        key="build16_analyze_dxf",
        width="stretch",
    ):

        try:

            doc = ezdxf.readfile(
                path
            )

            msp = doc.modelspace()

            lines = 0
            circles = 0
            arcs = 0
            polylines = 0
            texts = 0

            for entity in msp:

                dxftype = entity.dxftype()

                if dxftype == "LINE":
                    lines += 1

                elif dxftype == "CIRCLE":
                    circles += 1

                elif dxftype == "ARC":
                    arcs += 1

                elif dxftype in (
                    "LWPOLYLINE",
                    "POLYLINE",
                ):
                    polylines += 1

                elif dxftype in (
                    "TEXT",
                    "MTEXT",
                ):
                    texts += 1

            result = {
                "success": True,
                "filename": file_info.get(
                    "name",
                    "DXF",
                ),
                "lines": lines,
                "circles": circles,
                "arcs": arcs,
                "polylines": polylines,
                "texts": texts,
                "entities": (
                    lines
                    + circles
                    + arcs
                    + polylines
                    + texts
                ),
            }

            st.session_state.dxf_analysis_result = result

        except Exception as exc:

            st.session_state.dxf_analysis_result = {
                "success": False,
                "error": str(exc),
            }

    result = (
        st.session_state.dxf_analysis_result
    )

    if isinstance(
        result,
        dict,
    ):

        if result.get(
            "success"
        ):

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Lines",
                result.get(
                    "lines",
                    0,
                ),
            )

            c2.metric(
                "Polylines",
                result.get(
                    "polylines",
                    0,
                ),
            )

            c3.metric(
                "Entities",
                result.get(
                    "entities",
                    0,
                ),
            )

            st.json(result)

        else:

            st.error(
                result.get(
                    "error",
                    "DXF analysis failed.",
                )
            )


# =========================================================
# PAGE - ARCHITECTURE DETECTION
# =========================================================

def page_architecture_detection():

    st.title(
        "🔍 Architecture Detection"
    )

    if st.button(
        "Run Architecture Detection",
        key="build16_arch_detection",
        width="stretch",
    ):

        dxf = (
            st.session_state.dxf_analysis_result
        )

        if not isinstance(
            dxf,
            dict,
        ):

            st.warning(
                "Run DXF Analysis first."
            )

            return

        result = {
            "success": True,
            "walls_detected": safe_int(
                dxf.get(
                    "lines",
                    0,
                )
            ),
            "openings_detected": safe_int(
                dxf.get(
                    "arcs",
                    0,
                )
            ),
            "text_entities": safe_int(
                dxf.get(
                    "texts",
                    0,
                )
            ),
            "status": "Preliminary detection",
        }

        st.session_state.architecture_detection_result = (
            result
        )

    result = (
        st.session_state.architecture_detection_result
    )

    if isinstance(
        result,
        dict,
    ):

        st.json(result)


# =========================================================
# PAGE - STRUCTURAL MODEL
# =========================================================

def page_structural_model():

    st.title("🏗️ Structural Model")

    if st.button(
        "Build Structural Model",
        key="build16_structural_model",
        width="stretch",
    ):

        result = {
            "success": True,
            "floors": safe_int(
                st.session_state.design_inputs.get(
                    "number_of_floors",
                    2,
                ),
                2,
            ),
            "structural_system": (
                "RCC Framed Structure"
            ),
            "status": "Preliminary",
        }

        st.session_state.structural_model = (
            result
        )

    if st.session_state.structural_model:

        st.json(
            st.session_state.structural_model
        )


# =========================================================
# PAGE - GRID ENGINE
# =========================================================

def page_grid_engine():

    st.title("📏 Grid Engine")

    spacing_x = st.number_input(
        "Grid Spacing X (m)",
        min_value=2.0,
        max_value=20.0,
        value=5.0,
        key="build16_grid_x",
    )

    spacing_y = st.number_input(
        "Grid Spacing Y (m)",
        min_value=2.0,
        max_value=20.0,
        value=5.0,
        key="build16_grid_y",
    )

    count_x = st.number_input(
        "Number of X Grid Lines",
        min_value=2,
        max_value=30,
        value=4,
        key="build16_grid_count_x",
    )

    count_y = st.number_input(
        "Number of Y Grid Lines",
        min_value=2,
        max_value=30,
        value=4,
        key="build16_grid_count_y",
    )

    if st.button(
        "Generate Grid",
        key="build16_generate_grid",
        width="stretch",
    ):

        st.session_state.grid_model = {
            "success": True,
            "spacing_x": spacing_x,
            "spacing_y": spacing_y,
            "spacing_x_m": spacing_x,
            "spacing_y_m": spacing_y,
            "grid_count_x": int(count_x),
            "grid_count_y": int(count_y),
        }

        st.success(
            "Grid model generated."
        )


# =========================================================
# PAGE - COLUMN ENGINE
# =========================================================

def page_column_engine():

    st.title("🧱 Column Engine")

    grid = (
        st.session_state.grid_model
    )

    if not grid:

        st.warning(
            "Generate Grid first."
        )

        return

    width = st.number_input(
        "Column Width (m)",
        min_value=0.20,
        max_value=1.00,
        value=0.30,
        key="build16_column_width",
    )

    depth = st.number_input(
        "Column Depth (m)",
        min_value=0.20,
        max_value=1.00,
        value=0.30,
        key="build16_column_depth",
    )

    if st.button(
        "Generate Columns",
        key="build16_generate_columns",
        width="stretch",
    ):

        columns = []

        count_x = safe_int(
            grid.get(
                "grid_count_x",
                4,
            ),
            4,
        )

        count_y = safe_int(
            grid.get(
                "grid_count_y",
                4,
            ),
            4,
        )

        for j in range(count_y):

            for i in range(count_x):

                columns.append(
                    {
                        "id": (
                            f"C{len(columns) + 1}"
                        ),
                        "grid": (
                            grid_label(i),
                            j + 1,
                        ),
                        "width": width,
                        "depth": depth,
                    }
                )

        st.session_state.column_model = {
            "success": True,
            "width": width,
            "depth": depth,
            "columns": columns,
        }

        st.success(
            f"{len(columns)} columns generated."
        )


# =========================================================
# PAGE - BEAM ENGINE
# =========================================================

def page_beam_engine():

    st.title("🔩 Beam Engine")

    grid = (
        st.session_state.grid_model
    )

    if not grid:

        st.warning(
            "Generate Grid first."
        )

        return

    width = st.number_input(
        "Beam Width (m)",
        min_value=0.15,
        max_value=0.60,
        value=0.23,
        key="build16_beam_width",
    )

    depth = st.number_input(
        "Beam Depth (m)",
        min_value=0.25,
        max_value=1.00,
        value=0.45,
        key="build16_beam_depth",
    )

    if st.button(
        "Generate Beams",
        key="build16_generate_beams",
        width="stretch",
    ):

        count_x = safe_int(
            grid.get(
                "grid_count_x",
                4,
            ),
            4,
        )

        count_y = safe_int(
            grid.get(
                "grid_count_y",
                4,
            ),
            4,
        )

        beams = []

        for i in range(
            count_x
        ):

            for j in range(
                count_y
            ):

                if i < count_x - 1:

                    beams.append(
                        {
                            "id": (
                                f"BX{len(beams) + 1}"
                            ),
                            "type": "X",
                            "span": safe_float(
                                grid.get(
                                    "spacing_x_m",
                                    5.0,
                                ),
                                5.0,
                            ),
                            "width": width,
                            "depth": depth,
                        }
                    )

                if j < count_y - 1:

                    beams.append(
                        {
                            "id": (
                                f"BY{len(beams) + 1}"
                            ),
                            "type": "Y",
                            "span": safe_float(
                                grid.get(
                                    "spacing_y_m",
                                    5.0,
                                ),
                                5.0,
                            ),
                            "width": width,
                            "depth": depth,
                        }
                    )

        st.session_state.beam_model = {
            "success": True,
            "width": width,
            "depth": depth,
            "beams": beams,
        }

        st.success(
            f"{len(beams)} beams generated."
        )


# =========================================================
# PAGE - DESIGN INPUTS
# =========================================================

def page_design_inputs():

    st.title("⚙️ Design Inputs")

    data = (
        st.session_state.design_inputs
    )

    data["floor_finish_load"] = st.number_input(
        "Floor Finish Load (kN/m²)",
        value=safe_float(
            data.get(
                "floor_finish_load",
                1.0,
            ),
            1.0,
        ),
        key="build16_finish_load",
    )

    data["ceiling_services_load"] = st.number_input(
        "Ceiling / Services Load (kN/m²)",
        value=safe_float(
            data.get(
                "ceiling_services_load",
                0.25,
            ),
            0.25,
        ),
        key="build16_services_load",
    )

    data["live_load"] = st.number_input(
        "Live Load (kN/m²)",
        value=safe_float(
            data.get(
                "live_load",
                2.0,
            ),
            2.0,
        ),
        key="build16_live_load",
    )

    data["wall_load"] = st.number_input(
        "Wall Load (kN/m)",
        value=safe_float(
            data.get(
                "wall_load",
                8.0,
            ),
            8.0,
        ),
        key="build16_wall_load",
    )

    data["number_of_floors"] = st.number_input(
        "Number of Floors",
        min_value=1,
        max_value=30,
        value=safe_int(
            data.get(
                "number_of_floors",
                2,
            ),
            2,
        ),
        key="build16_floors",
    )

    st.success(
        "Design inputs updated."
    )


# =========================================================
# PAGE - LOAD ENGINE
# =========================================================

def page_load_engine():

    st.title("📊 Load Engine")

    data = (
        st.session_state.design_inputs
    )

    thickness = safe_float(
        data.get(
            "cover_slab_thickness",
            0.125,
        ),
        0.125,
    )

    unit_weight = safe_float(
        data.get(
            "unit_weight_rc",
            25.0,
        ),
        25.0,
    )

    slab_self_weight = (
        thickness
        * unit_weight
    )

    dl = (
        slab_self_weight
        + safe_float(
            data.get(
                "floor_finish_load",
                1.0,
            ),
            1.0,
        )
        + safe_float(
            data.get(
                "ceiling_services_load",
                0.25,
            ),
            0.25,
        )
    )

    ll = safe_float(
        data.get(
            "live_load",
            2.0,
        ),
        2.0,
    )

    service = dl + ll

    factored = (
        1.5 * service
    )

    result = {
        "slab_self_weight": slab_self_weight,
        "dead_load": dl,
        "live_load": ll,
        "service_load": service,
        "factored_gravity_load": factored,
        "combination_1": (
            "1.5(DL + LL)"
        ),
        "combination_2": (
            "1.2(DL + LL)"
        ),
        "combination_3": (
            "1.5DL + 1.5LL"
        ),
    }

    st.session_state.load_model = (
        result
    )

    st.json(result)


# =========================================================
# PAGE - SLAB ENGINE
# =========================================================

def page_slab_engine():

    st.title("⬛ Slab Engine")

    sx, sy = get_grid_spacing()

    short = min(
        sx,
        sy,
    )

    long = max(
        sx,
        sy,
    )

    ratio = (
        long / short
        if short > 0
        else 1.0
    )

    slab_type = (
        "One-Way"
        if ratio >= 2.0
        else "Two-Way"
    )

    thickness = max(
        0.100,
        round_up(
            short / 30.0,
            0.005,
        ),
    )

    model = {
        "success": True,
        "short_span": short,
        "long_span": long,
        "aspect_ratio": ratio,
        "overall_type": slab_type,
        "thickness": thickness,
        "status": "Preliminary",
    }

    st.session_state.slab_model = (
        model
    )

    st.metric(
        "Slab System",
        slab_type,
    )

    st.metric(
        "Preliminary Thickness",
        f"{thickness * 1000:.0f} mm",
    )

    st.json(model)


# =========================================================
# PAGE - BEAM DESIGN
# =========================================================

def page_beam_design():

    st.title("🔧 Beam Design")

    beam_model = (
        st.session_state.beam_model
    )

    load_model = (
        st.session_state.load_model
    )

    if not beam_model:

        st.warning(
            "Generate beams first."
        )

        return

    if not load_model:

        st.warning(
            "Run Load Engine first."
        )

        return

    sx, sy = get_grid_spacing()

    tributary_width = sy

    line_load = (
        safe_float(
            load_model.get(
                "service_load",
                0.0,
            ),
            0.0,
        )
        * tributary_width
        + safe_float(
            st.session_state.design_inputs.get(
                "wall_load",
                8.0,
            ),
            8.0,
        )
    )

    beam_depth = safe_float(
        beam_model.get(
            "depth",
            0.45,
        ),
        0.45,
    )

    beam_width = safe_float(
        beam_model.get(
            "width",
            0.23,
        ),
        0.23,
    )

    line_load += (
        beam_width
        * beam_depth
        * 25.0
    )

    span = sx

    moment = (
        line_load
        * span ** 2
        / 8.0
    )

    shear = (
        line_load
        * span
        / 2.0
    )

    result = {
        "status": "Preliminary",
        "line_load_kn_m": line_load,
        "span_m": span,
        "moment_kn_m": moment,
        "shear_kn": shear,
    }

    st.session_state.beam_design_model = (
        result
    )

    st.json(result)


# =========================================================
# PAGE - COLUMN DESIGN
# =========================================================

def page_column_design():

    st.title("🏢 Column Design")

    column_model = (
        st.session_state.column_model
    )

    load_model = (
        st.session_state.load_model
    )

    if not column_model:

        st.warning(
            "Generate columns first."
        )

        return

    if not load_model:

        st.warning(
            "Run Load Engine first."
        )

        return

    sx, sy = get_grid_spacing()

    tributary_area = (
        sx * sy
    )

    floors = max(
        safe_int(
            st.session_state.design_inputs.get(
                "number_of_floors",
                2,
            ),
            2,
        ),
        1,
    )

    service_load = safe_float(
        load_model.get(
            "service_load",
            0.0,
        ),
        0.0,
    )

    axial = (
        service_load
        * tributary_area
        * floors
    )

    result = {
        "status": "Preliminary",
        "tributary_area_m2": (
            tributary_area
        ),
        "floors": floors,
        "preliminary_axial_load_kn": (
            axial
        ),
    }

    st.session_state.column_design_model = (
        result
    )

    st.json(result)


# =========================================================
# PAGE - STAIR ENGINE
# =========================================================

def page_stair_engine():

    st.title("🪜 Stair Engine")

    floor_height = st.number_input(
        "Floor Height (m)",
        min_value=2.5,
        max_value=5.0,
        value=3.0,
        key="build16_floor_height",
    )

    riser = st.number_input(
        "Riser (mm)",
        min_value=120,
        max_value=200,
        value=150,
        key="build16_riser",
    )

    tread = st.number_input(
        "Tread (mm)",
        min_value=220,
        max_value=350,
        value=300,
        key="build16_tread",
    )

    risers = math.ceil(
        floor_height
        * 1000
        / riser
    )

    actual_riser = (
        floor_height
        * 1000
        / risers
    )

    going = max(
        1,
        risers - 1,
    )

    total_run = (
        going
        * tread
        / 1000
    )

    model = {
        "success": True,
        "floor_height_m": floor_height,
        "riser_count": risers,
        "actual_riser_mm": (
            actual_riser
        ),
        "tread_mm": tread,
        "total_run_m": total_run,
        "stairs": [
            {
                "id": "ST-01",
                "type": "RCC Stair",
            }
        ],
        "status": "Preliminary",
    }

    st.session_state.stair_model = (
        model
    )

    st.json(model)


# =========================================================
# PAGE - FOUNDATION INPUTS
# =========================================================

def page_foundation_inputs():

    st.title("🧱 Foundation Inputs")

    data = (
        st.session_state.foundation_inputs
    )

    data["sbc"] = st.number_input(
        "Allowable SBC (kN/m²)",
        min_value=50.0,
        max_value=1000.0,
        value=safe_float(
            data.get(
                "sbc",
                150.0,
            ),
            150.0,
        ),
        key="build16_found_sbc",
    )

    data["initial_thickness"] = st.number_input(
        "Initial Footing Thickness (m)",
        min_value=0.25,
        max_value=1.00,
        value=safe_float(
            data.get(
                "initial_thickness",
                0.45,
            ),
            0.45,
        ),
        key="build16_found_thickness",
    )

    data["min_footing_size"] = st.number_input(
        "Minimum Footing Size (m)",
        min_value=0.60,
        max_value=3.0,
        value=safe_float(
            data.get(
                "min_footing_size",
                1.0,
            ),
            1.0,
        ),
        key="build16_found_min",
    )

    data["max_footing_size"] = st.number_input(
        "Maximum Footing Size (m)",
        min_value=1.5,
        max_value=5.0,
        value=safe_float(
            data.get(
                "max_footing_size",
                3.5,
            ),
            3.5,
        ),
        key="build16_found_max",
    )


# =========================================================
# PAGE - FOUNDATION ENGINE
# =========================================================

def page_foundation_engine():

    st.title("🏗️ Foundation Engine")

    column_design = (
        st.session_state.column_design_model
    )

    if not column_design:

        st.warning(
            "Run Column Design first."
        )

        return

    axial = safe_float(
        column_design.get(
            "preliminary_axial_load_kn",
            0.0,
        ),
        0.0,
    )

    data = (
        st.session_state.foundation_inputs
    )

    sbc = safe_float(
        data.get(
            "sbc",
            150.0,
        ),
        150.0,
    )

    design_load = (
        axial * 1.10
    )

    area = (
        design_load / sbc
        if sbc > 0
        else 0.0
    )

    side = math.sqrt(
        max(
            area,
            0.01,
        )
    )

    side = round_up(
        side,
        0.1,
    )

    side = max(
        side,
        safe_float(
            data.get(
                "min_footing_size",
                1.0,
            ),
            1.0,
        ),
    )

    side = min(
        side,
        safe_float(
            data.get(
                "max_footing_size",
                3.5,
            ),
            3.5,
        ),
    )

    footing_area = (
        side * side
    )

    soil_pressure = (
        design_load
        / footing_area
        if footing_area > 0
        else 0.0
    )

    footings = []

    count = 0

    if st.session_state.grid_model:

        gx = safe_int(
            st.session_state.grid_model.get(
                "grid_count_x",
                4,
            ),
            4,
        )

        gy = safe_int(
            st.session_state.grid_model.get(
                "grid_count_y",
                4,
            ),
            4,
        )

        count = gx * gy

    for i in range(count):

        footings.append(
            {
                "id": f"F{i + 1}",
                "size": side,
                "width": side,
                "depth": side,
                "area": footing_area,
                "design_load": design_load,
                "soil_pressure": soil_pressure,
                "sbc": sbc,
                "sbc_check": (
                    soil_pressure <= sbc
                ),
                "thickness": safe_float(
                    data.get(
                        "initial_thickness",
                        0.45,
                    ),
                    0.45,
                ),
            }
        )

    result = {
        "success": True,
        "status": "Preliminary",
        "design_load_kn": design_load,
        "footing_size_m": side,
        "footing_area_m2": footing_area,
        "soil_pressure_kn_m2": soil_pressure,
        "sbc_kn_m2": sbc,
        "sbc_check": (
            soil_pressure <= sbc
        ),
        "footings": footings,
    }

    st.session_state.foundation_model = (
        result
    )

    st.metric(
        "Preliminary Footing Size",
        f"{side:.2f} m × {side:.2f} m",
    )

    st.metric(
        "Soil Pressure",
        f"{soil_pressure:.1f} kN/m²",
    )

    st.json(result)


# =========================================================
# PAGE - FOUNDATION SUMMARY
# =========================================================

def page_foundation_summary():

    st.title("📋 Foundation Summary")

    model = (
        st.session_state.foundation_model
    )

    if not model:

        st.warning(
            "Run Foundation Engine first."
        )

        return

    st.metric(
        "Footings",
        len(
            model.get(
                "footings",
                [],
            )
        ),
    )

    st.metric(
        "Footing Size",
        f"{safe_float(model.get('footing_size_m', 0)):.2f} m",
    )

    if model.get(
        "sbc_check"
    ):

        st.success(
            "SBC screening PASS."
        )

    else:

        st.error(
            "SBC screening FAIL."
        )

    st.warning(
        "Punching shear, bending, one-way shear, "
        "settlement, seismic effects and reinforcement "
        "must be independently verified."
    )


# =========================================================
# DXF SUPPORT
# =========================================================

def load_ezdxf():

    try:

        import ezdxf

        return ezdxf

    except ImportError:

        return None


def dxf_add_text(
    msp,
    text,
    x,
    y,
    height=150,
    layer="TEXT",
):

    msp.add_text(
        str(text),
        dxfattribs={
            "height": height,
            "layer": layer,
        },
    ).set_placement(
        (
            x,
            y,
        )
    )


def dxf_add_line(
    msp,
    x1,
    y1,
    x2,
    y2,
    layer="STRUCTURAL",
):

    msp.add_line(
        (
            x1,
            y1,
        ),
        (
            x2,
            y2,
        ),
        dxfattribs={
            "layer": layer,
        },
    )


def dxf_add_rect(
    msp,
    x1,
    y1,
    x2,
    y2,
    layer="STRUCTURAL",
):

    dxf_add_line(
        msp,
        x1,
        y1,
        x2,
        y1,
        layer,
    )

    dxf_add_line(
        msp,
        x2,
        y1,
        x2,
        y2,
        layer,
    )

    dxf_add_line(
        msp,
        x2,
        y2,
        x1,
        y2,
        layer,
    )

    dxf_add_line(
        msp,
        x1,
        y2,
        x1,
        y1,
        layer,
    )


def dxf_add_circle(
    msp,
    x,
    y,
    radius=100,
    layer="COLUMN",
):

    msp.add_circle(
        (
            x,
            y,
        ),
        radius,
        dxfattribs={
            "layer": layer,
        },
    )


def create_dxf_layers(doc):

    layer_data = {
        "GRID": 2,
        "COLUMN": 1,
        "BEAM": 3,
        "SLAB": 4,
        "FOUNDATION": 5,
        "STAIR": 6,
        "TEXT": 7,
        "DIMENSION": 8,
        "TITLE": 9,
        "WALL": 10,
        "CENTER": 11,
    }

    for name, color in (
        layer_data.items()
    ):

        if name not in doc.layers:

            doc.layers.add(
                name=name,
                color=color,
            )


def draw_title_block(
    msp,
    x,
    y,
    width,
    height,
    title,
):

    dxf_add_rect(
        msp,
        x,
        y,
        x + width,
        y + height,
        "TITLE",
    )

    dxf_add_text(
        msp,
        "RAZASTR",
        x + 150,
        y + height - 250,
        180,
        "TITLE",
    )

    dxf_add_text(
        msp,
        title,
        x + 150,
        y + height - 500,
        140,
        "TITLE",
    )

    dxf_add_text(
        msp,
        f"Generated: {now_string()}",
        x + 150,
        y + 150,
        90,
        "TITLE",
    )


def draw_grid_sheet(
    msp,
    model,
    origin_x=0,
    origin_y=0,
    scale=1000,
):

    grid = model.get(
        "grid",
        {},
    )

    count_x = max(
        safe_int(
            grid.get(
                "count_x",
                4,
            ),
            4,
        ),
        2,
    )

    count_y = max(
        safe_int(
            grid.get(
                "count_y",
                4,
            ),
            4,
        ),
        2,
    )

    sx = (
        safe_float(
            grid.get(
                "spacing_x_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    sy = (
        safe_float(
            grid.get(
                "spacing_y_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    for i in range(
        count_x
    ):

        x = (
            origin_x
            + i * sx
        )

        dxf_add_line(
            msp,
            x,
            origin_y,
            x,
            origin_y
            + (count_y - 1)
            * sy,
            "GRID",
        )

        dxf_add_circle(
            msp,
            x,
            origin_y - 350,
            180,
            "GRID",
        )

        dxf_add_text(
            msp,
            grid_label(i),
            x - 50,
            origin_y - 400,
            120,
            "GRID",
        )

    for j in range(
        count_y
    ):

        y = (
            origin_y
            + j * sy
        )

        dxf_add_line(
            msp,
            origin_x,
            y,
            origin_x
            + (count_x - 1)
            * sx,
            y,
            "GRID",
        )

        dxf_add_circle(
            msp,
            origin_x - 350,
            y,
            180,
            "GRID",
        )

        dxf_add_text(
            msp,
            str(j + 1),
            origin_x - 390,
            y - 50,
            120,
            "GRID",
        )


def draw_columns(
    msp,
    model,
    origin_x,
    origin_y,
    scale=1000,
):

    grid = model.get(
        "grid",
        {},
    )

    count_x = max(
        safe_int(
            grid.get(
                "count_x",
                4,
            ),
            4,
        ),
        2,
    )

    count_y = max(
        safe_int(
            grid.get(
                "count_y",
                4,
            ),
            4,
        ),
        2,
    )

    sx = (
        safe_float(
            grid.get(
                "spacing_x_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    sy = (
        safe_float(
            grid.get(
                "spacing_y_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    column_model = model.get(
        "columns",
        {},
    )

    width = (
        safe_float(
            column_model.get(
                "width",
                0.30,
            ),
            0.30,
        )
        * scale
    )

    depth = (
        safe_float(
            column_model.get(
                "depth",
                0.30,
            ),
            0.30,
        )
        * scale
    )

    columns = column_model.get(
        "columns",
        [],
    )

    for i in range(
        count_x
    ):

        for j in range(
            count_y
        ):

            x = (
                origin_x
                + i * sx
            )

            y = (
                origin_y
                + j * sy
            )

            dxf_add_rect(
                msp,
                x - width / 2,
                y - depth / 2,
                x + width / 2,
                y + depth / 2,
                "COLUMN",
            )

            index = (
                j * count_x
                + i
            )

            label = (
                f"C{index + 1}"
            )

            if (
                isinstance(
                    columns,
                    list,
                )
                and index < len(
                    columns
                )
            ):

                item = columns[
                    index
                ]

                if isinstance(
                    item,
                    dict,
                ):

                    label = str(
                        item.get(
                            "id",
                            label,
                        )
                    )

            dxf_add_text(
                msp,
                label,
                x + width / 2 + 80,
                y + depth / 2 + 80,
                90,
                "TEXT",
            )


def draw_beams(
    msp,
    model,
    origin_x,
    origin_y,
    scale=1000,
):

    grid = model.get(
        "grid",
        {},
    )

    count_x = max(
        safe_int(
            grid.get(
                "count_x",
                4,
            ),
            4,
        ),
        2,
    )

    count_y = max(
        safe_int(
            grid.get(
                "count_y",
                4,
            ),
            4,
        ),
        2,
    )

    sx = (
        safe_float(
            grid.get(
                "spacing_x_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    sy = (
        safe_float(
            grid.get(
                "spacing_y_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    for i in range(
        count_x
    ):

        for j in range(
            count_y
        ):

            x = (
                origin_x
                + i * sx
            )

            y = (
                origin_y
                + j * sy
            )

            if i < count_x - 1:

                x2 = x + sx

                dxf_add_line(
                    msp,
                    x,
                    y,
                    x2,
                    y,
                    "BEAM",
                )

                dxf_add_text(
                    msp,
                    f"BX{i + 1}-{j + 1}",
                    (
                        x + x2
                    ) / 2,
                    y + 120,
                    80,
                    "TEXT",
                )

            if j < count_y - 1:

                y2 = y + sy

                dxf_add_line(
                    msp,
                    x,
                    y,
                    x,
                    y2,
                    "BEAM",
                )

                dxf_add_text(
                    msp,
                    f"BY{i + 1}-{j + 1}",
                    x + 120,
                    (
                        y + y2
                    ) / 2,
                    80,
                    "TEXT",
                )


def draw_slabs(
    msp,
    model,
    origin_x,
    origin_y,
    scale=1000,
):

    grid = model.get(
        "grid",
        {},
    )

    count_x = max(
        safe_int(
            grid.get(
                "count_x",
                4,
            ),
            4,
        ),
        2,
    )

    count_y = max(
        safe_int(
            grid.get(
                "count_y",
                4,
            ),
            4,
        ),
        2,
    )

    sx = (
        safe_float(
            grid.get(
                "spacing_x_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    sy = (
        safe_float(
            grid.get(
                "spacing_y_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    slab_model = model.get(
        "slabs",
        {},
    )

    slab_type = slab_model.get(
        "overall_type",
        "Two-Way",
    )

    slab_thickness = safe_float(
        slab_model.get(
            "thickness",
            0.125,
        ),
        0.125,
    )

    for i in range(
        count_x - 1
    ):

        for j in range(
            count_y - 1
        ):

            x1 = (
                origin_x
                + i * sx
            )

            y1 = (
                origin_y
                + j * sy
            )

            x2 = x1 + sx
            y2 = y1 + sy

            dxf_add_rect(
                msp,
                x1,
                y1,
                x2,
                y2,
                "SLAB",
            )

            dxf_add_text(
                msp,
                (
                    f"S{i + 1}-{j + 1} "
                    f"{slab_type} "
                    f"{slab_thickness * 1000:.0f}mm"
                ),
                (
                    x1 + x2
                ) / 2 - 300,
                (
                    y1 + y2
                ) / 2,
                75,
                "TEXT",
            )


def draw_foundations(
    msp,
    model,
    origin_x,
    origin_y,
    scale=1000,
):

    grid = model.get(
        "grid",
        {},
    )

    count_x = max(
        safe_int(
            grid.get(
                "count_x",
                4,
            ),
            4,
        ),
        2,
    )

    count_y = max(
        safe_int(
            grid.get(
                "count_y",
                4,
            ),
            4,
        ),
        2,
    )

    sx = (
        safe_float(
            grid.get(
                "spacing_x_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    sy = (
        safe_float(
            grid.get(
                "spacing_y_m",
                5.0,
            ),
            5.0,
        )
        * scale
    )

    foundation = model.get(
        "foundation",
        {},
    )

    footings = foundation.get(
        "footings",
        [],
    )

    for i in range(
        count_x
    ):

        for j in range(
            count_y
        ):

            x = (
                origin_x
                + i * sx
            )

            y = (
                origin_y
                + j * sy
            )

            index = (
                j * count_x
                + i
            )

            footing_size = 1.5

            if (
                isinstance(
                    footings,
                    list,
                )
                and index < len(
                    footings
                )
            ):

                footing = footings[
                    index
                ]

                if isinstance(
                    footing,
                    dict,
                ):

                    footing_size = safe_float(
                        footing.get(
                            "size",
                            footing.get(
                                "width",
                                1.5,
                            ),
                        ),
                        1.5,
                    )

            size = (
                footing_size
                * scale
            )

            dxf_add_rect(
                msp,
                x - size / 2,
                y - size / 2,
                x + size / 2,
                y + size / 2,
                "FOUNDATION",
            )

            dxf_add_text(
                msp,
                f"F{index + 1}",
                x - 100,
                y - 50,
                90,
                "TEXT",
            )


def draw_stairs(
    msp,
    model,
    origin_x,
    origin_y,
    scale=1000,
):

    stairs = model.get(
        "stairs",
        [],
    )

    if not isinstance(
        stairs,
        list,
    ):
        stairs = []

    if not stairs:
        return

    x = (
        origin_x
        + 1000
    )

    y = (
        origin_y
        + 1000
    )

    width = 1500
    length = 3500
    risers = 12

    dxf_add_rect(
        msp,
        x,
        y,
        x + width,
        y + length,
        "STAIR",
    )

    step_spacing = (
        length / risers
    )

    for i in range(
        1,
        risers,
    ):

        yy = (
            y
            + i * step_spacing
        )

        dxf_add_line(
            msp,
            x,
            yy,
            x + width,
            yy,
            "STAIR",
        )

    dxf_add_text(
        msp,
        "STAIR",
        x + 300,
        y + length / 2,
        120,
        "TEXT",
    )


def generate_structural_dxf(
    model,
):

    ezdxf = load_ezdxf()

    if ezdxf is None:

        return (
            None,
            "ezdxf library is not installed.",
        )

    try:

        doc = ezdxf.new(
            "R2018",
            setup=True,
        )

        doc.units = ezdxf.units.MM

        create_dxf_layers(
            doc
        )

        msp = doc.modelspace()

        origin_x = 1000
        origin_y = 1000

        draw_grid_sheet(
            msp,
            model,
            origin_x,
            origin_y,
        )

        draw_columns(
            msp,
            model,
            origin_x,
            origin_y,
        )

        draw_beams(
            msp,
            model,
            origin_x,
            origin_y,
        )

        draw_slabs(
            msp,
            model,
            origin_x,
            origin_y,
        )

        foundation_origin_x = 25000
        foundation_origin_y = 1000

        draw_grid_sheet(
            msp,
            model,
            foundation_origin_x,
            foundation_origin_y,
        )

        draw_foundations(
            msp,
            model,
            foundation_origin_x,
            foundation_origin_y,
        )

        draw_stairs(
            msp,
            model,
            1000,
            15000,
        )

        draw_title_block(
            msp,
            1000,
            8000,
            8000,
            1200,
            "S-01 COLUMN & GRID LAYOUT",
        )

        draw_title_block(
            msp,
            11000,
            8000,
            8000,
            1200,
            "S-02 BEAM LAYOUT",
        )

        draw_title_block(
            msp,
            21000,
            8000,
            8000,
            1200,
            "S-03 SLAB LAYOUT",
        )

        draw_title_block(
            msp,
            31000,
            8000,
            8000,
            1200,
            "S-04 FOUNDATION LAYOUT",
        )

        draw_title_block(
            msp,
            41000,
            8000,
            8000,
            1200,
            "S-05 STAIR STRUCTURAL LAYOUT",
        )

        notes_x = 1000
        notes_y = 11000

        dxf_add_text(
            msp,
            "RAZASTR - GENERAL STRUCTURAL NOTES",
            notes_x,
            notes_y,
            180,
            "TITLE",
        )

        notes = model.get(
            "notes",
            [],
        )

        for index, note in enumerate(
            notes
        ):

            dxf_add_text(
                msp,
                f"{index + 1}. {note}",
                notes_x,
                notes_y
                - 350
                - index * 220,
                90,
                "TEXT",
            )

        output_path = os.path.join(
            tempfile.gettempdir(),
            (
                "RAZASTR_BUILD16_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf"
            ),
        )

        doc.saveas(
            output_path
        )

        result = {
            "success": True,
            "path": output_path,
            "filename": os.path.basename(
                output_path
            ),
            "generated_at": now_string(),
            "format": "DXF",
        }

        st.session_state.dxf_drawing_result = (
            result
        )

        return (
            result,
            None,
        )

    except Exception as exc:

        return (
            None,
            str(exc),
        )


# =========================================================
# PAGE - STRUCTURAL DRAWING ENGINE
# =========================================================

def build_structural_drawing_model():

    grid = (
        st.session_state.grid_model
        or {}
    )

    columns = (
        st.session_state.column_model
        or {}
    )

    beams = (
        st.session_state.beam_model
        or {}
    )

    slabs = (
        st.session_state.slab_model
        or {}
    )

    stairs = (
        st.session_state.stair_model
        or {}
    )

    foundation = (
        st.session_state.foundation_model
        or {}
    )

    drawing = {

        "version": APP_VERSION,

        "created": now_string(),

        "units": "METRIC",

        "unit_system": "mm",

        "grid": {
            "count_x": safe_int(
                grid.get(
                    "grid_count_x",
                    4,
                ),
                4,
            ),
            "count_y": safe_int(
                grid.get(
                    "grid_count_y",
                    4,
                ),
                4,
            ),
            "spacing_x_m": safe_float(
                grid.get(
                    "spacing_x_m",
                    5.0,
                ),
                5.0,
            ),
            "spacing_y_m": safe_float(
                grid.get(
                    "spacing_y_m",
                    5.0,
                ),
                5.0,
            ),
        },

        "columns": columns,

        "beams": beams,

        "slabs": slabs,

        "stairs": stairs,

        "foundation": foundation,

        "sheets": [
            {
                "number": "S-01",
                "name": (
                    "COLUMN & GRID LAYOUT"
                ),
            },
            {
                "number": "S-02",
                "name": "BEAM LAYOUT",
            },
            {
                "number": "S-03",
                "name": "SLAB LAYOUT",
            },
            {
                "number": "S-04",
                "name": (
                    "FOUNDATION LAYOUT"
                ),
            },
            {
                "number": "S-05",
                "name": (
                    "STAIR STRUCTURAL LAYOUT"
                ),
            },
        ],

        "notes": [
            "ALL DIMENSIONS ARE IN mm UNLESS NOTED OTHERWISE.",
            "THIS DRAWING IS A PRELIMINARY AUTOMATED STRUCTURAL OUTPUT.",
            "FINAL STRUCTURAL DESIGN SHALL BE VERIFIED BY A QUALIFIED STRUCTURAL ENGINEER.",
            "VERIFY ARCHITECTURAL DIMENSIONS BEFORE CONSTRUCTION.",
            "VERIFY SOIL BEARING CAPACITY FROM ACTUAL GEOTECHNICAL REPORT.",
            "CHECK LOADS, SERVICEABILITY, SEISMIC EFFECTS AND DUCTILE DETAILING.",
            "REFER TO APPLICABLE IS CODES AND PROJECT SPECIFICATIONS.",
        ],

        "references": [
            "IS 456",
            "IS 875",
            "IS 1893 WHERE APPLICABLE",
            "IS 13920 WHERE APPLICABLE",
            "IS 1904",
            "APPLICABLE GEOTECHNICAL PROVISIONS",
        ],
    }

    st.session_state.structural_drawing_model = (
        drawing
    )

    return drawing


def drawing_statistics(
    model,
):

    if not isinstance(
        model,
        dict,
    ):

        return {
            "grids": 0,
            "columns": 0,
            "beams": 0,
            "slabs": 0,
            "footings": 0,
            "stairs": 0,
        }

    grid = model.get(
        "grid",
        {},
    )

    columns = model.get(
        "columns",
        {},
    )

    beams = model.get(
        "beams",
        {},
    )

    slabs = model.get(
        "slabs",
        {},
    )

    foundation = model.get(
        "foundation",
        {},
    )

    stairs = model.get(
        "stairs",
        {},
    )

    return {
        "grids": (
            safe_int(
                grid.get(
                    "count_x",
                    0,
                )
            )
            + safe_int(
                grid.get(
                    "count_y",
                    0,
                )
            )
        ),
        "columns": len(
            columns.get(
                "columns",
                [],
            )
        )
        if isinstance(
            columns,
            dict,
        )
        else 0,
        "beams": len(
            beams.get(
                "beams",
                [],
            )
        )
        if isinstance(
            beams,
            dict,
        )
        else 0,
        "slabs": len(
            slabs.get(
                "slabs",
                [],
            )
        )
        if isinstance(
            slabs,
            dict,
        )
        else 0,
        "footings": len(
            foundation.get(
                "footings",
                [],
            )
        )
        if isinstance(
            foundation,
            dict,
        )
        else 0,
        "stairs": len(
            stairs.get(
                "stairs",
                [],
            )
        )
        if isinstance(
            stairs,
            dict,
        )
        else 0,
    }


# =========================================================
# PAGE - BBS ENGINE
# =========================================================

def page_bbs_engine():

    st.title("🔩 BBS ENGINE")

    st.info(
        "BUILD 16 generates a preliminary "
        "Bar Bending Schedule from the "
        "structural model."
    )

    if st.button(
        "GENERATE BBS",
        key="build16_generate_bbs",
        width="stretch",
    ):

        model = build_bbs_model()

        st.success(
            "BBS generated successfully."
        )

    model = (
        st.session_state.bbs_model
    )

    if not isinstance(
        model,
        dict,
    ):

        st.warning(
            "Click GENERATE BBS first."
        )

        return

    summary = model.get(
        "summary",
        {},
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Bar Items",
        summary.get(
            "bar_items",
            0,
        ),
    )

    c2.metric(
        "Total Length",
        f"{safe_float(summary.get('total_length_m', 0)):.2f} m",
    )

    c3.metric(
        "Steel Weight",
        f"{safe_float(summary.get('total_steel_weight_kg', 0)):.2f} kg",
    )

    st.divider()

    rows = model.get(
        "rows",
        [],
    )

    if rows:

        st.dataframe(
            rows,
            width="stretch",
            hide_index=True,
        )

        csv_data = rows_to_csv(
            rows
        )

        st.download_button(
            "⬇️ DOWNLOAD BBS CSV",
            data=csv_data,
            file_name="RAZASTR_BBS.csv",
            mime="text/csv",
            key="build16_download_bbs_csv",
            width="stretch",
        )

    json_data = json.dumps(
        model,
        indent=2,
        default=str,
    )

    st.download_button(
        "⬇️ DOWNLOAD BBS JSON",
        data=json_data,
        file_name="RAZASTR_BBS.json",
        mime="application/json",
        key="build16_download_bbs_json",
        width="stretch",
    )

    st.warning(
        "BBS is preliminary. Actual lap lengths, "
        "anchorage, hooks, bends, curtailment, "
        "seismic detailing and construction bar "
        "shapes require engineering verification."
    )


# =========================================================
# PAGE - BOQ ENGINE
# =========================================================

def page_boq_engine():

    st.title("📦 BOQ ENGINE")

    st.info(
        "BUILD 16 generates preliminary "
        "concrete, reinforcement and "
        "formwork quantities."
    )

    if st.button(
        "GENERATE BOQ",
        key="build16_generate_boq",
        width="stretch",
    ):

        model = build_boq_model()

        st.success(
            "BOQ generated successfully."
        )

    model = (
        st.session_state.boq_model
    )

    if not isinstance(
        model,
        dict,
    ):

        st.warning(
            "Click GENERATE BOQ first."
        )

        return

    concrete = model.get(
        "concrete_summary",
        {},
    )

    formwork = model.get(
        "formwork_summary",
        {},
    )

    steel = model.get(
        "steel_summary",
        {},
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Concrete",
        f"{safe_float(concrete.get('total_concrete_m3', 0)):.2f} m³",
    )

    c2.metric(
        "Steel",
        f"{safe_float(steel.get('weight_tonne', 0)):.3f} tonne",
    )

    c3.metric(
        "Formwork",
        f"{safe_float(formwork.get('total_formwork_m2', 0)):.2f} m²",
    )

    st.divider()

    rows = model.get(
        "rows",
        [],
    )

    if rows:

        st.dataframe(
            rows,
            width="stretch",
            hide_index=True,
        )

        csv_data = rows_to_csv(
            rows
        )

        st.download_button(
            "⬇️ DOWNLOAD BOQ CSV",
            data=csv_data,
            file_name="RAZASTR_BOQ.csv",
            mime="text/csv",
            key="build16_download_boq_csv",
            width="stretch",
        )

    json_data = json.dumps(
        model,
        indent=2,
        default=str,
    )

    st.download_button(
        "⬇️ DOWNLOAD BOQ JSON",
        data=json_data,
        file_name="RAZASTR_BOQ.json",
        mime="application/json",
        key="build16_download_boq_json",
        width="stretch",
    )

    st.warning(
        "BOQ rates are intentionally not assumed. "
        "Enter project-specific rates before using "
        "the BOQ for cost estimation."
    )


# =========================================================
# PAGE - STRUCTURAL DRAWING
# =========================================================

def page_structural_drawing_engine():

    st.title(
        "📐 Structural Drawing Engine"
    )

    st.info(
        "BUILD 15 DXF generation remains "
        "available in BUILD 16."
    )

    if st.button(
        "Build Structural Drawing Model",
        key="build16_make_drawing_model",
        width="stretch",
    ):

        model = (
            build_structural_drawing_model()
        )

        st.success(
            "Structural drawing model generated."
        )

    model = (
        st.session_state.structural_drawing_model
    )

    if not model:

        st.warning(
            "Generate drawing model first."
        )

        return

    stats = drawing_statistics(
        model
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Grid Lines",
        stats["grids"],
    )

    c2.metric(
        "Columns",
        stats["columns"],
    )

    c3.metric(
        "Beams",
        stats["beams"],
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Slabs",
        stats["slabs"],
    )

    c5.metric(
        "Footings",
        stats["footings"],
    )

    c6.metric(
        "Stairs",
        stats["stairs"],
    )

    st.divider()

    if st.button(
        "GENERATE ACTUAL DXF",
        key="build16_generate_dxf",
        width="stretch",
    ):

        result, error = (
            generate_structural_dxf(
                model
            )
        )

        if error:

            st.error(
                f"DXF generation failed: "
                f"{error}"
            )

        else:

            st.session_state.dxf_drawing_result = (
                result
            )

            st.success(
                "Actual DXF generated."
            )

    result = (
        st.session_state.dxf_drawing_result
    )

    if (
        isinstance(
            result,
            dict,
        )
        and result.get(
            "success"
        )
    ):

        path = result.get(
            "path"
        )

        if (
            path
            and os.path.exists(
                path
            )
        ):

            with open(
                path,
                "rb",
            ) as file:

                st.download_button(
                    "⬇️ DOWNLOAD STRUCTURAL DXF",
                    data=file.read(),
                    file_name=result.get(
                        "filename",
                        "RAZASTR_STRUCTURAL.dxf",
                    ),
                    mime="application/dxf",
                    key="build16_download_dxf",
                    width="stretch",
                )


# =========================================================
# PAGE - ENGINEER REVIEW
# =========================================================

def page_review():

    st.title("👷 Engineer Review")

    checks = []

    if not st.session_state.grid_model:
        checks.append(
            "Grid model not generated."
        )

    if not st.session_state.column_model:
        checks.append(
            "Column model not generated."
        )

    if not st.session_state.beam_model:
        checks.append(
            "Beam model not generated."
        )

    if not st.session_state.slab_model:
        checks.append(
            "Slab model not generated."
        )

    if not st.session_state.foundation_model:
        checks.append(
            "Foundation model not generated."
        )

    if not st.session_state.structural_drawing_model:
        checks.append(
            "Structural drawing model not generated."
        )

    if not st.session_state.bbs_model:
        checks.append(
            "BBS not generated."
        )

    if not st.session_state.boq_model:
        checks.append(
            "BOQ not generated."
        )

    if checks:

        st.warning(
            "Items requiring attention:"
        )

        for item in checks:

            st.write(
                f"• {item}"
            )

    else:

        st.success(
            "Automated pre-review checks completed."
        )

    st.divider()

    remarks = st.text_area(
        "Engineer / Reviewer Remarks",
        key="build16_review_remarks",
    )

    if st.button(
        "Save Review",
        key="build16_save_review",
        width="stretch",
    ):

        st.session_state.engineer_review.append(
            {
                "date": now_string(),
                "remarks": remarks,
                "status": "Engineer Review",
            }
        )

        st.success(
            "Review remarks saved."
        )

    st.warning(
        "RAZASTR does not automatically provide "
        "final structural approval."
    )


# =========================================================
# PAGE - REPORT
# =========================================================

def page_report():

    st.title("📄 Structural Report")

    project = get_current_project()

    report = {

        "application": "RAZASTR",

        "version": APP_VERSION,

        "generated": now_string(),

        "project": project,

        "materials": (
            st.session_state.material_data
        ),

        "soil": (
            st.session_state.soil_data
        ),

        "design_inputs": (
            st.session_state.design_inputs
        ),

        "foundation_inputs": (
            st.session_state.foundation_inputs
        ),

        "drawing_statistics": drawing_statistics(
            st.session_state.structural_drawing_model
        ),

        "structural_drawing_model": (
            st.session_state.structural_drawing_model
        ),

        "bbs_model": (
            st.session_state.bbs_model
        ),

        "boq_model": (
            st.session_state.boq_model
        ),

        "engineer_review": (
            st.session_state.engineer_review
        ),

        "disclaimer": (
            "Preliminary automated engineering output. "
            "Final structural design and construction "
            "documents require qualified structural "
            "engineer verification and approval."
        ),
    }

    st.json(report)

    st.download_button(
        "⬇️ DOWNLOAD COMPLETE REPORT JSON",
        data=json.dumps(
            report,
            indent=2,
            default=str,
        ),
        file_name=(
            "RAZASTR_BUILD16_REPORT.json"
        ),
        mime="application/json",
        key="build16_download_report",
        width="stretch",
    )


# =========================================================
# PAGE - ABOUT
# =========================================================

def page_about():

    st.title("ℹ️ About RAZASTR")

    st.write(
        "RAZASTR is an automated structural "
        "engineering workflow platform."
    )

    st.write(
        "Architecture → Grid → Columns → Beams "
        "→ Slabs → Loads → Design → Stairs "
        "→ Foundation → DXF → BBS → BOQ"
    )

    st.divider()

    st.write(
        f"Current Version: "
        f"**{APP_VERSION}**"
    )

    st.warning(
        "Automated outputs are preliminary engineering "
        "assistance and are not a substitute for "
        "qualified structural engineering review."
    )


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(
    APP_VERSION
)

menu = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Projects",
        "Materials",
        "Soil",
        "Architecture",
        "DXF Analysis",
        "Architecture Detection",
        "Structural Model",
        "Grid Engine",
        "Column Engine",
        "Beam Engine",
        "Design Inputs",
        "Load Engine",
        "Slab Engine",
        "Beam Design",
        "Column Design",
        "Stair Engine",
        "Foundation Inputs",
        "Foundation Engine",
        "Foundation Summary",
        "Structural Drawing Engine",
        "BBS Engine",
        "BOQ Engine",
        "Engineer Review",
        "Report",
        "About",
    ],
    key="build16_navigation",
)


# =========================================================
# ROUTER
# =========================================================

if menu == "Dashboard":
    page_dashboard()

elif menu == "Projects":
    page_projects()

elif menu == "Materials":
    page_materials()

elif menu == "Soil":
    page_soil()

elif menu == "Architecture":
    page_architecture()

elif menu == "DXF Analysis":
    page_dxf_analysis()

elif menu == "Architecture Detection":
    page_architecture_detection()

elif menu == "Structural Model":
    page_structural_model()

elif menu == "Grid Engine":
    page_grid_engine()

elif menu == "Column Engine":
    page_column_engine()

elif menu == "Beam Engine":
    page_beam_engine()

elif menu == "Design Inputs":
    page_design_inputs()

elif menu == "Load Engine":
    page_load_engine()

elif menu == "Slab Engine":
    page_slab_engine()

elif menu == "Beam Design":
    page_beam_design()

elif menu == "Column Design":
    page_column_design()

elif menu == "Stair Engine":
    page_stair_engine()

elif menu == "Foundation Inputs":
    page_foundation_inputs()

elif menu == "Foundation Engine":
    page_foundation_engine()

elif menu == "Foundation Summary":
    page_foundation_summary()

elif menu == "Structural Drawing Engine":
    page_structural_drawing_engine()

elif menu == "BBS Engine":
    page_bbs_engine()

elif menu == "BOQ Engine":
    page_boq_engine()

elif menu == "Engineer Review":
    page_review()

elif menu == "Report":
    page_report()

elif menu == "About":
    page_about()
