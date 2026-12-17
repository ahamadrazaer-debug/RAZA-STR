import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR - BUILD 12
# STRUCTURAL DESIGN CHECK ENGINE
# BUILD 11 FEATURES PRESERVED
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

# =========================================================
# DEFAULT DATA
# =========================================================

DEFAULT_MATERIAL_DATA = {
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
    "concrete_unit_weight": 25.0,
    "steel_unit_weight": 78.5,
}

DEFAULT_SOIL_DATA = {
    "soil_type": "Medium Dense Soil",
    "safe_bearing_capacity": 150.0,
    "depth_of_foundation": 1.5,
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
    "number_of_floors": 1,
}

# =========================================================
# BUILD 12 STATE
# =========================================================

def init_state():

    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": DEFAULT_MATERIAL_DATA.copy(),
        "soil_data": DEFAULT_SOIL_DATA.copy(),

        "architecture_files": [],

        "dxf_analysis_result": None,
        "architecture_detection_result": None,

        "structural_model": None,
        "grid_model": None,
        "column_model": None,
        "beam_model": None,

        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "load_model": None,
        "load_combination_model": None,
        "slab_model": None,
        "beam_design_model": None,
        "column_design_model": None,
        "design_summary": None,

        # BUILD 12
        "beam_check_model": None,
        "column_check_model": None,
        "slab_check_model": None,
        "foundation_model": None,
        "foundation_check_model": None,
        "overall_check_model": None,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():

    if not isinstance(
        st.session_state.get("projects"),
        list,
    ):
        st.session_state.projects = []

    if not isinstance(
        st.session_state.get("architecture_files"),
        list,
    ):
        st.session_state.architecture_files = []

    dictionary_states = [
        "dxf_analysis_result",
        "architecture_detection_result",
        "structural_model",
        "grid_model",
        "column_model",
        "beam_model",
        "design_inputs",
        "load_model",
        "load_combination_model",
        "slab_model",
        "beam_design_model",
        "column_design_model",
        "design_summary",
        "beam_check_model",
        "column_check_model",
        "slab_check_model",
        "foundation_model",
        "foundation_check_model",
        "overall_check_model",
    ]

    for key in dictionary_states:

        value = st.session_state.get(key)

        if value is not None and not isinstance(value, dict):
            st.session_state[key] = None

    if not isinstance(
        st.session_state.get("material_data"),
        dict,
    ):
        st.session_state.material_data = (
            DEFAULT_MATERIAL_DATA.copy()
        )

    if not isinstance(
        st.session_state.get("soil_data"),
        dict,
    ):
        st.session_state.soil_data = (
            DEFAULT_SOIL_DATA.copy()
        )

    if not isinstance(
        st.session_state.get("design_inputs"),
        dict,
    ):
        st.session_state.design_inputs = (
            DEFAULT_DESIGN_INPUTS.copy()
        )


init_state()
sanitize_state()

# =========================================================
# BASIC HELPERS
# =========================================================

def make_project_id():

    return "PRJ-" + datetime.now().strftime(
        "%Y%m%d%H%M%S"
    )


def get_current_project():

    project_id = st.session_state.get(
        "current_project"
    )

    if not project_id:
        return None

    for project in st.session_state.projects:

        if not isinstance(project, dict):
            continue

        if project.get("id") == project_id:
            return project

    return None


def create_project(name):

    project = {
        "id": make_project_id(),
        "name": (
            name.strip()
            if name
            else "Untitled Project"
        ),
        "created_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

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

    return temp.name


def latest_architecture_file():

    files = st.session_state.get(
        "architecture_files",
        [],
    )

    if not files:
        return None

    for item in reversed(files):

        if isinstance(item, dict):

            path = item.get("path")

            if path and os.path.exists(path):
                return item

    return None


def safe_float(value, default=0.0):

    try:
        return float(value)
    except Exception:
        return default


# =========================================================
# GRID LABEL
# =========================================================

def grid_label(index):

    try:
        n = int(index)
    except (TypeError, ValueError):
        n = 0

    if n < 0:
        n = 0

    result = ""

    while True:

        n, remainder = divmod(n, 26)

        result = chr(
            65 + remainder
        ) + result

        if n == 0:
            break

        n -= 1

    return result


def create_grid_axis(
    start,
    end,
    spacing,
):

    try:

        start = float(start)
        end = float(end)
        spacing = float(spacing)

    except Exception:

        return []

    if spacing <= 0:
        spacing = 5.0

    if end < start:
        start, end = end, start

    positions = []

    current = start
    safety = 0

    while (
        current <= end + 0.0001
        and safety < 1000
    ):

        positions.append(
            round(current, 3)
        )

        current += spacing
        safety += 1

    if (
        not positions
        or positions[-1] < end - 0.0001
    ):

        positions.append(
            round(end, 3)
        )

    return positions


# =========================================================
# DXF PROCESSING
# =========================================================

def process_dxf(uploaded_file):

    try:

        import ezdxf

        path = save_uploaded_file(
            uploaded_file
        )

        doc = ezdxf.readfile(path)
        modelspace = doc.modelspace()

        counts = {}
        total_entities = 0

        for entity in modelspace:

            entity_type = entity.dxftype()

            counts[entity_type] = (
                counts.get(
                    entity_type,
                    0,
                )
                + 1
            )

            total_entities += 1

        return {
            "success": True,
            "path": path,
            "filename": uploaded_file.name,
            "total_entities": total_entities,
            "entity_counts": counts,
        }

    except Exception as exc:

        return {
            "success": False,
            "error": str(exc),
        }


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(
    dxf_path
):

    result = {
        "lines": 0,
        "polylines": 0,
        "circles": 0,
        "arcs": 0,
        "text": 0,
        "dimensions": 0,
        "hatches": 0,
        "blocks": 0,
    }

    if (
        not dxf_path
        or not os.path.exists(dxf_path)
    ):
        return result

    try:

        import ezdxf

        doc = ezdxf.readfile(
            dxf_path
        )

        msp = doc.modelspace()

        mapping = {
            "LINE": "lines",
            "LWPOLYLINE": "polylines",
            "POLYLINE": "polylines",
            "CIRCLE": "circles",
            "ARC": "arcs",
            "TEXT": "text",
            "MTEXT": "text",
            "DIMENSION": "dimensions",
            "HATCH": "hatches",
            "INSERT": "blocks",
        }

        for entity in msp:

            entity_type = entity.dxftype()

            key = mapping.get(
                entity_type
            )

            if key:
                result[key] += 1

        return result

    except Exception:

        return result


# =========================================================
# MODEL EXTENTS
# =========================================================

def get_model_extents(
    dxf_path
):

    if (
        not dxf_path
        or not os.path.exists(dxf_path)
    ):

        return {
            "min_x": 0,
            "max_x": 20,
            "min_y": 0,
            "max_y": 15,
            "width": 20,
            "height": 15,
        }

    try:

        import ezdxf

        doc = ezdxf.readfile(
            dxf_path
        )

        msp = doc.modelspace()

        xs = []
        ys = []

        for entity in msp:

            try:

                if entity.dxftype() == "LINE":

                    xs.extend(
                        [
                            entity.dxf.start.x,
                            entity.dxf.end.x,
                        ]
                    )

                    ys.extend(
                        [
                            entity.dxf.start.y,
                            entity.dxf.end.y,
                        ]
                    )

                elif entity.dxftype() == "LWPOLYLINE":

                    for point in entity.get_points():

                        xs.append(point[0])
                        ys.append(point[1])

            except Exception:

                continue

        if not xs or not ys:

            return {
                "min_x": 0,
                "max_x": 20,
                "min_y": 0,
                "max_y": 15,
                "width": 20,
                "height": 15,
            }

        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)

        return {
            "min_x": min_x,
            "max_x": max_x,
            "min_y": min_y,
            "max_y": max_y,
            "width": max_x - min_x,
            "height": max_y - min_y,
        }

    except Exception:

        return {
            "min_x": 0,
            "max_x": 20,
            "min_y": 0,
            "max_y": 15,
            "width": 20,
            "height": 15,
        }


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def build_structural_model():

    detection = (
        st.session_state.get(
            "architecture_detection_result"
        )
        or {}
    )

    extents = get_model_extents(
        (
            st.session_state.get(
                "dxf_analysis_result"
            )
            or {}
        ).get("path")
    )

    width = max(
        safe_float(
            extents.get(
                "width",
                20,
            ),
            20,
        ),
        1.0,
    )

    height = max(
        safe_float(
            extents.get(
                "height",
                15,
            ),
            15,
        ),
        1.0,
    )

    model = {
        "building_width": width,
        "building_length": height,
        "estimated_floors": 1,
        "architecture_elements": detection,
        "status": "Preliminary structural model",
    }

    st.session_state.structural_model = model

    return model


# =========================================================
# GRID ENGINE
# =========================================================

def build_grid_model(
    structural_model,
    x_spacing=5.0,
    y_spacing=5.0,
):

    if not isinstance(
        structural_model,
        dict,
    ):
        structural_model = {}

    width = safe_float(
        structural_model.get(
            "building_width",
            20,
        ),
        20,
    )

    length = safe_float(
        structural_model.get(
            "building_length",
            15,
        ),
        15,
    )

    x_positions = create_grid_axis(
        0,
        width,
        x_spacing,
    )

    y_positions = create_grid_axis(
        0,
        length,
        y_spacing,
    )

    x_labels = [
        grid_label(i)
        for i in range(
            len(x_positions)
        )
    ]

    y_labels = [
        str(i + 1)
        for i in range(
            len(y_positions)
        )
    ]

    x_axis = [
        {
            "label": x_labels[i],
            "position": x_positions[i],
        }
        for i in range(
            len(x_positions)
        )
    ]

    y_axis = [
        {
            "label": y_labels[i],
            "position": y_positions[i],
        }
        for i in range(
            len(y_positions)
        )
    ]

    panels = []

    for i in range(
        len(x_positions) - 1
    ):

        for j in range(
            len(y_positions) - 1
        ):

            x_span = (
                x_positions[i + 1]
                - x_positions[i]
            )

            y_span = (
                y_positions[j + 1]
                - y_positions[j]
            )

            panel_id = (
                f"{x_labels[i]}"
                f"{y_labels[j]}-"
                f"{x_labels[i + 1]}"
                f"{y_labels[j]}-"
                f"{x_labels[i + 1]}"
                f"{y_labels[j + 1]}-"
                f"{x_labels[i]}"
                f"{y_labels[j + 1]}"
            )

            panels.append(
                {
                    "id": panel_id,
                    "x1": x_positions[i],
                    "x2": x_positions[i + 1],
                    "y1": y_positions[j],
                    "y2": y_positions[j + 1],
                    "x_span": round(
                        x_span,
                        3,
                    ),
                    "y_span": round(
                        y_span,
                        3,
                    ),
                    "short_span": round(
                        min(
                            x_span,
                            y_span,
                        ),
                        3,
                    ),
                    "long_span": round(
                        max(
                            x_span,
                            y_span,
                        ),
                        3,
                    ),
                }
            )

    return {
        "x_axis": x_axis,
        "y_axis": y_axis,
        "panels": panels,
        "x_spacing": x_spacing,
        "y_spacing": y_spacing,
        "x_count": len(x_positions),
        "y_count": len(y_positions),
    }


# =========================================================
# COLUMN ENGINE
# =========================================================

def calculate_column_type(
    position_type
):

    if position_type == "corner":
        return "Corner Column"

    if position_type == "edge":
        return "Edge Column"

    return "Interior Column"


def build_column_model(
    grid_model
):

    if not isinstance(
        grid_model,
        dict,
    ):

        return {
            "columns": [],
            "count": 0,
        }

    x_axis = grid_model.get(
        "x_axis",
        [],
    )

    y_axis = grid_model.get(
        "y_axis",
        [],
    )

    columns = []

    x_count = len(x_axis)
    y_count = len(y_axis)

    for i, x in enumerate(x_axis):

        for j, y in enumerate(y_axis):

            if (
                i in (
                    0,
                    x_count - 1,
                )
                and j in (
                    0,
                    y_count - 1,
                )
            ):

                position_type = "corner"

            elif (
                i in (
                    0,
                    x_count - 1,
                )
                or j in (
                    0,
                    y_count - 1,
                )
            ):

                position_type = "edge"

            else:

                position_type = "interior"

            columns.append(
                {
                    "id": (
                        f"C-{x['label']}"
                        f"{y['label']}"
                    ),
                    "grid": (
                        f"{x['label']}"
                        f"{y['label']}"
                    ),
                    "x": x["position"],
                    "y": y["position"],
                    "type": calculate_column_type(
                        position_type
                    ),
                    "width": 0.30,
                    "depth": 0.30,
                }
            )

    return {
        "columns": columns,
        "count": len(columns),
    }


# =========================================================
# BEAM ENGINE
# =========================================================

def build_beam_model(
    grid_model
):

    if not isinstance(
        grid_model,
        dict,
    ):

        return {
            "beams": [],
            "count": 0,
        }

    x_axis = grid_model.get(
        "x_axis",
        [],
    )

    y_axis = grid_model.get(
        "y_axis",
        [],
    )

    beams = []

    for j, y in enumerate(y_axis):

        for i in range(
            len(x_axis) - 1
        ):

            start = x_axis[i]
            end = x_axis[i + 1]

            span = abs(
                end["position"]
                - start["position"]
            )

            beams.append(
                {
                    "id": (
                        f"BX-"
                        f"{start['label']}"
                        f"{y['label']}-"
                        f"{end['label']}"
                        f"{y['label']}"
                    ),
                    "direction": "X",
                    "start": (
                        f"{start['label']}"
                        f"{y['label']}"
                    ),
                    "end": (
                        f"{end['label']}"
                        f"{y['label']}"
                    ),
                    "span": round(
                        span,
                        3,
                    ),
                    "width": 0.23,
                    "depth": 0.45,
                }
            )

    for i, x in enumerate(x_axis):

        for j in range(
            len(y_axis) - 1
        ):

            start = y_axis[j]
            end = y_axis[j + 1]

            span = abs(
                end["position"]
                - start["position"]
            )

            beams.append(
                {
                    "id": (
                        f"BY-"
                        f"{x['label']}"
                        f"{start['label']}-"
                        f"{x['label']}"
                        f"{end['label']}"
                    ),
                    "direction": "Y",
                    "start": (
                        f"{x['label']}"
                        f"{start['label']}"
                    ),
                    "end": (
                        f"{x['label']}"
                        f"{end['label']}"
                    ),
                    "span": round(
                        span,
                        3,
                    ),
                    "width": 0.23,
                    "depth": 0.45,
                }
            )

    return {
        "beams": beams,
        "count": len(beams),
    }


# =========================================================
# MATERIAL HELPERS
# =========================================================

def get_concrete_unit_weight():

    material = st.session_state.get(
        "material_data",
        {},
    )

    return safe_float(
        material.get(
            "concrete_unit_weight",
            25.0,
        ),
        25.0,
    )


def get_concrete_grade_value():

    grade = (
        st.session_state.get(
            "material_data",
            {},
        ).get(
            "concrete_grade",
            "M25",
        )
    )

    try:

        return float(
            str(grade)
            .upper()
            .replace(
                "M",
                "",
            )
        )

    except Exception:

        return 25.0


def get_steel_grade_value():

    grade = (
        st.session_state.get(
            "material_data",
            {},
        ).get(
            "steel_grade",
            "Fe500",
        )
    )

    try:

        return float(
            str(grade)
            .upper()
            .replace(
                "FE",
                "",
            )
        )

    except Exception:

        return 500.0


# =========================================================
# BUILD 11 LOAD ENGINE
# =========================================================

def calculate_slab_loads():

    inputs = (
        st.session_state.design_inputs
    )

    unit_weight = (
        get_concrete_unit_weight()
    )

    thickness = safe_float(
        inputs.get(
            "cover_slab_thickness",
            0.125,
        ),
        0.125,
    )

    self_weight = (
        thickness
        * unit_weight
    )

    floor_finish = safe_float(
        inputs.get(
            "floor_finish_load",
            1.0,
        ),
        1.0,
    )

    ceiling = safe_float(
        inputs.get(
            "ceiling_services_load",
            0.25,
        ),
        0.25,
    )

    live = safe_float(
        inputs.get(
            "live_load",
            2.0,
        ),
        2.0,
    )

    dead_load = (
        self_weight
        + floor_finish
        + ceiling
    )

    service_load = (
        dead_load
        + live
    )

    factored_load = (
        1.5
        * service_load
    )

    return {
        "slab_self_weight": round(
            self_weight,
            3,
        ),
        "floor_finish": round(
            floor_finish,
            3,
        ),
        "ceiling_services": round(
            ceiling,
            3,
        ),
        "dead_load": round(
            dead_load,
            3,
        ),
        "live_load": round(
            live,
            3,
        ),
        "service_load": round(
            service_load,
            3,
        ),
        "factored_gravity_load": round(
            factored_load,
            3,
        ),
    }


def build_load_model():

    slab_loads = (
        calculate_slab_loads()
    )

    inputs = (
        st.session_state.design_inputs
    )

    number_of_floors = max(
        1,
        int(
            safe_float(
                inputs.get(
                    "number_of_floors",
                    1,
                ),
                1,
            )
        ),
    )

    structural = (
        st.session_state.get(
            "structural_model"
        )
        or {}
    )

    width = safe_float(
        structural.get(
            "building_width",
            20,
        ),
        20,
    )

    length = safe_float(
        structural.get(
            "building_length",
            15,
        ),
        15,
    )

    floor_area = (
        width * length
    )

    total_service_load = (
        slab_loads["service_load"]
        * floor_area
        * number_of_floors
    )

    total_factored_load = (
        slab_loads[
            "factored_gravity_load"
        ]
        * floor_area
        * number_of_floors
    )

    load_model = {
        "slab": slab_loads,
        "number_of_floors": number_of_floors,
        "floor_area": round(
            floor_area,
            3,
        ),
        "total_service_gravity_load": round(
            total_service_load,
            3,
        ),
        "total_factored_gravity_load": round(
            total_factored_load,
            3,
        ),
        "wall_load": safe_float(
            inputs.get(
                "wall_load",
                8.0,
            ),
            8.0,
        ),
    }

    combinations = {
        "1.5(DL + LL)": round(
            1.5
            * (
                slab_loads[
                    "dead_load"
                ]
                + slab_loads[
                    "live_load"
                ]
            ),
            3,
        ),
        "1.2(DL + LL)": round(
            1.2
            * (
                slab_loads[
                    "dead_load"
                ]
                + slab_loads[
                    "live_load"
                ]
            ),
            3,
        ),
        "1.5DL": round(
            1.5
            * slab_loads[
                "dead_load"
            ],
            3,
        ),
        "DL + LL": round(
            slab_loads[
                "dead_load"
            ]
            + slab_loads[
                "live_load"
            ],
            3,
        ),
    }

    st.session_state.load_model = (
        load_model
    )

    st.session_state.load_combination_model = {
        "combinations": combinations,
        "note": (
            "Preliminary gravity combinations. "
            "Verify applicable IS code and project-specific combinations."
        ),
    }

    return load_model


# =========================================================
# BUILD 11 SLAB ENGINE
# =========================================================

def build_slab_model():

    grid = (
        st.session_state.get(
            "grid_model"
        )
    )

    if not isinstance(
        grid,
        dict,
    ):

        return {
            "panels": [],
            "count": 0,
        }

    panels = []

    for panel in grid.get(
        "panels",
        [],
    ):

        short_span = safe_float(
            panel.get(
                "short_span",
                0,
            )
        )

        long_span = safe_float(
            panel.get(
                "long_span",
                0,
            )
        )

        if short_span <= 0:
            continue

        ratio = (
            long_span
            / short_span
        )

        slab_type = (
            "One-Way Slab"
            if ratio >= 2.0
            else "Two-Way Slab"
        )

        preliminary_thickness = max(
            0.100,
            min(
                0.200,
                short_span / 30.0,
            ),
        )

        panels.append(
            {
                "panel_id": panel.get(
                    "id",
                    "Panel",
                ),
                "short_span": round(
                    short_span,
                    3,
                ),
                "long_span": round(
                    long_span,
                    3,
                ),
                "aspect_ratio": round(
                    ratio,
                    3,
                ),
                "type": slab_type,
                "preliminary_thickness": round(
                    preliminary_thickness,
                    3,
                ),
                "status": "Preliminary screening",
            }
        )

    result = {
        "panels": panels,
        "count": len(panels),
        "note": (
            "Slab type and thickness are preliminary. "
            "Verify deflection, shear, reinforcement and detailing."
        ),
    }

    st.session_state.slab_model = result

    return result


# =========================================================
# BUILD 11 BEAM DESIGN
# =========================================================

def get_beam_tributary_width(
    beam
):

    grid = (
        st.session_state.get(
            "grid_model"
        )
        or {}
    )

    x_axis = grid.get(
        "x_axis",
        [],
    )

    y_axis = grid.get(
        "y_axis",
        [],
    )

    direction = beam.get(
        "direction",
        "X",
    )

    spacing_values = []

    if direction == "X":

        for i in range(
            len(y_axis) - 1
        ):

            spacing_values.append(
                abs(
                    y_axis[i + 1][
                        "position"
                    ]
                    - y_axis[i][
                        "position"
                    ]
                )
            )

    else:

        for i in range(
            len(x_axis) - 1
        ):

            spacing_values.append(
                abs(
                    x_axis[i + 1][
                        "position"
                    ]
                    - x_axis[i][
                        "position"
                    ]
                )
            )

    if not spacing_values:
        return 5.0

    return (
        sum(spacing_values)
        / len(spacing_values)
    )


def build_beam_design_model():

    beam_model = (
        st.session_state.get(
            "beam_model"
        )
        or {}
    )

    load_model = (
        st.session_state.get(
            "load_model"
        )
        or {}
    )

    inputs = (
        st.session_state.design_inputs
    )

    slab_load = (
        load_model
        .get(
            "slab",
            {},
        )
        .get(
            "factored_gravity_load",
            4.875,
        )
    )

    wall_load = safe_float(
        inputs.get(
            "wall_load",
            8.0,
        ),
        8.0,
    )

    unit_weight = (
        get_concrete_unit_weight()
    )

    beam_width = safe_float(
        inputs.get(
            "beam_width",
            0.23,
        ),
        0.23,
    )

    beam_depth = safe_float(
        inputs.get(
            "beam_depth",
            0.45,
        ),
        0.45,
    )

    beam_self_weight = (
        beam_width
        * beam_depth
        * unit_weight
        * 1.5
    )

    results = []

    for beam in beam_model.get(
        "beams",
        [],
    ):

        span = max(
            safe_float(
                beam.get(
                    "span",
                    5.0,
                ),
                5.0,
            ),
            0.1,
        )

        tributary_width = (
            get_beam_tributary_width(
                beam
            )
        )

        slab_line_load = (
            slab_load
            * tributary_width
        )

        total_line_load = (
            slab_line_load
            + wall_load
            + beam_self_weight
        )

        moment = (
            total_line_load
            * span
            * span
            / 8.0
        )

        shear = (
            total_line_load
            * span
            / 2.0
        )

        results.append(
            {
                "beam_id": beam.get(
                    "id",
                    "Beam",
                ),
                "direction": beam.get(
                    "direction",
                    "",
                ),
                "span": round(
                    span,
                    3,
                ),
                "tributary_width": round(
                    tributary_width,
                    3,
                ),
                "factored_line_load": round(
                    total_line_load,
                    3,
                ),
                "preliminary_moment": round(
                    moment,
                    3,
                ),
                "preliminary_shear": round(
                    shear,
                    3,
                ),
                "section": (
                    f"{beam_width:.2f} m x "
                    f"{beam_depth:.2f} m"
                ),
                "status": "Preliminary screening",
            }
        )

    result = {
        "beams": results,
        "count": len(results),
        "method": (
            "Preliminary simply-supported gravity "
            "screening using M = wL²/8 and V = wL/2."
        ),
        "warning": (
            "Continuous frame action, seismic action, torsion, "
            "redistribution and actual structural analysis are not included."
        ),
    }

    st.session_state.beam_design_model = (
        result
    )

    return result


# =========================================================
# BUILD 11 COLUMN DESIGN
# =========================================================

def get_column_tributary_area(
    column
):

    grid = (
        st.session_state.get(
            "grid_model"
        )
        or {}
    )

    x_axis = grid.get(
        "x_axis",
        [],
    )

    y_axis = grid.get(
        "y_axis",
        [],
    )

    grid_name = column.get(
        "grid",
        "",
    )

    if len(grid_name) < 2:
        return 25.0

    x_label = grid_name[0]
    y_label = grid_name[1:]

    x_index = None
    y_index = None

    for i, item in enumerate(
        x_axis
    ):

        if item.get(
            "label"
        ) == x_label:

            x_index = i
            break

    for i, item in enumerate(
        y_axis
    ):

        if str(
            item.get("label")
        ) == str(y_label):

            y_index = i
            break

    if (
        x_index is None
        or y_index is None
    ):
        return 25.0

    if len(x_axis) == 1:

        x_tributary = 5.0

    elif x_index == 0:

        x_tributary = (
            x_axis[1]["position"]
            - x_axis[0]["position"]
        ) / 2.0

    elif x_index == (
        len(x_axis) - 1
    ):

        x_tributary = (
            x_axis[-1]["position"]
            - x_axis[-2]["position"]
        ) / 2.0

    else:

        x_tributary = (
            x_axis[x_index + 1][
                "position"
            ]
            - x_axis[x_index - 1][
                "position"
            ]
        ) / 2.0

    if len(y_axis) == 1:

        y_tributary = 5.0

    elif y_index == 0:

        y_tributary = (
            y_axis[1]["position"]
            - y_axis[0]["position"]
        ) / 2.0

    elif y_index == (
        len(y_axis) - 1
    ):

        y_tributary = (
            y_axis[-1]["position"]
            - y_axis[-2]["position"]
        ) / 2.0

    else:

        y_tributary = (
            y_axis[y_index + 1][
                "position"
            ]
            - y_axis[y_index - 1][
                "position"
            ]
        ) / 2.0

    return max(
        x_tributary
        * y_tributary,
        1.0,
    )


def build_column_design_model():

    column_model = (
        st.session_state.get(
            "column_model"
        )
        or {}
    )

    load_model = (
        st.session_state.get(
            "load_model"
        )
        or {}
    )

    inputs = (
        st.session_state.design_inputs
    )

    factored_area_load = (
        load_model
        .get(
            "slab",
            {},
        )
        .get(
            "factored_gravity_load",
            4.875,
        )
    )

    number_of_floors = max(
        1,
        int(
            safe_float(
                inputs.get(
                    "number_of_floors",
                    1,
                ),
                1,
            )
        ),
    )

    results = []

    for column in column_model.get(
        "columns",
        [],
    ):

        tributary_area = (
            get_column_tributary_area(
                column
            )
        )

        axial_load = (
            factored_area_load
            * tributary_area
            * number_of_floors
        )

        results.append(
            {
                "column_id": column.get(
                    "id",
                    "Column",
                ),
                "grid": column.get(
                    "grid",
                    "",
                ),
                "type": column.get(
                    "type",
                    "",
                ),
                "tributary_area": round(
                    tributary_area,
                    3,
                ),
                "floors_considered": number_of_floors,
                "preliminary_axial_load": round(
                    axial_load,
                    3,
                ),
                "section": (
                    f"{safe_float(inputs.get('column_width', 0.30), 0.30):.2f} m x "
                    f"{safe_float(inputs.get('column_depth', 0.30), 0.30):.2f} m"
                ),
                "status": (
                    "Preliminary axial screening"
                ),
            }
        )

    result = {
        "columns": results,
        "count": len(results),
        "warning": (
            "Axial-load screening only. Final column design must "
            "include moments, slenderness, biaxial interaction, "
            "seismic requirements and frame analysis."
        ),
    }

    st.session_state.column_design_model = (
        result
    )

    return result


# =========================================================
# BUILD 12 — BEAM DESIGN CHECK
# =========================================================

def beam_design_check():

    beam_design = (
        st.session_state.get(
            "beam_design_model"
        )
        or {}
    )

    inputs = (
        st.session_state.design_inputs
    )

    fck = get_concrete_grade_value()
    fy = get_steel_grade_value()

    bw = safe_float(
        inputs.get(
            "beam_width",
            0.23,
        ),
        0.23,
    )

    overall_depth = safe_float(
        inputs.get(
            "beam_depth",
            0.45,
        ),
        0.45,
    )

    cover = 0.040

    effective_depth = max(
        overall_depth
        - cover
        - 0.012,
        0.10,
    )

    results = []

    for beam in beam_design.get(
        "beams",
        [],
    ):

        Mu_kNm = safe_float(
            beam.get(
                "preliminary_moment",
                0,
            )
        )

        Vu_kN = safe_float(
            beam.get(
                "preliminary_shear",
                0,
            )
        )

        Mu_Nmm = (
            Mu_kNm
            * 1_000_000
        )

        d_mm = (
            effective_depth
            * 1000
        )

        bw_mm = (
            bw
            * 1000
        )

        # Simplified singly reinforced
        # rectangular section screening.
        denom = (
            0.87
            * fy
            * max(
                0.9 * d_mm,
                1.0,
            )
        )

        Ast_required = (
            Mu_Nmm / denom
            if denom > 0
            else 0
        )

        Ast_min = (
            0.85
            * bw_mm
            * overall_depth
            * 1000
            / fy
        )

        Ast_provided = max(
            Ast_required,
            Ast_min,
        )

        Mu_capacity = (
            0.87
            * fy
            * Ast_provided
            * 0.9
            * d_mm
            / 1_000_000
        )

        shear_stress = (
            Vu_kN
            * 1000
            / (
                bw_mm
                * d_mm
            )
        )

        concrete_shear_screen = (
            0.62
            * math.sqrt(
                max(fck, 1)
            )
        )

        flexure_status = (
            "PASS"
            if Mu_capacity >= Mu_kNm
            else "REVIEW"
        )

        shear_status = (
            "PASS"
            if shear_stress
            <= concrete_shear_screen
            else "REVIEW"
        )

        overall_status = (
            "PASS"
            if (
                flexure_status == "PASS"
                and shear_status == "PASS"
            )
            else "REVIEW"
        )

        results.append(
            {
                "beam_id": beam.get(
                    "beam_id",
                    "Beam",
                ),
                "span_m": round(
                    safe_float(
                        beam.get(
                            "span",
                            0,
                        )
                    ),
                    3,
                ),
                "Mu_kNm": round(
                    Mu_kNm,
                    3,
                ),
                "Vu_kN": round(
                    Vu_kN,
                    3,
                ),
                "effective_depth_mm": round(
                    d_mm,
                    1,
                ),
                "Ast_required_mm2": round(
                    Ast_required,
                    1,
                ),
                "Ast_min_mm2": round(
                    Ast_min,
                    1,
                ),
                "Ast_screening_mm2": round(
                    Ast_provided,
                    1,
                ),
                "Mu_capacity_kNm": round(
                    Mu_capacity,
                    3,
                ),
                "shear_stress_Nmm2": round(
                    shear_stress,
                    3,
                ),
                "shear_screen_limit_Nmm2": round(
                    concrete_shear_screen,
                    3,
                ),
                "flexure_status": flexure_status,
                "shear_status": shear_status,
                "overall_status": overall_status,
            }
        )

    result = {
        "beams": results,
        "count": len(results),
        "method": (
            "Preliminary RCC flexural/shear screening."
        ),
        "warning": (
            "This is not a final IS 456 beam design. "
            "Development length, anchorage, curtailment, "
            "torsion, crack control, ductility and seismic "
            "detailing require detailed engineer verification."
        ),
    }

    st.session_state.beam_check_model = (
        result
    )

    return result


# =========================================================
# BUILD 12 — COLUMN DESIGN CHECK
# =========================================================

def column_design_check():

    column_design = (
        st.session_state.get(
            "column_design_model"
        )
        or {}
    )

    inputs = (
        st.session_state.design_inputs
    )

    fck = get_concrete_grade_value()
    fy = get_steel_grade_value()

    width = safe_float(
        inputs.get(
            "column_width",
            0.30,
        ),
        0.30,
    )

    depth = safe_float(
        inputs.get(
            "column_depth",
            0.30,
        ),
        0.30,
    )

    gross_area = (
        width
        * depth
        * 1_000_000
    )

    # Preliminary reinforcement range
    Ast_min = (
        0.008
        * gross_area
    )

    Ast_max = (
        0.060
        * gross_area
    )

    # Approximate axial capacity screening.
    # Not a substitute for full interaction design.
    axial_capacity = (
        0.4
        * fck
        * (
            gross_area
            - Ast_min
        )
        + 0.67
        * fy
        * Ast_min
    ) / 1000.0

    results = []

    for column in column_design.get(
        "columns",
        [],
    ):

        Pu = safe_float(
            column.get(
                "preliminary_axial_load",
                0,
            )
        )

        utilization = (
            Pu / axial_capacity
            if axial_capacity > 0
            else 999
        )

        if utilization <= 0.75:
            status = "PASS"

        elif utilization <= 1.0:
            status = "REVIEW"

        else:
            status = "FAIL"

        results.append(
            {
                "column_id": column.get(
                    "column_id",
                    "Column",
                ),
                "grid": column.get(
                    "grid",
                    "",
                ),
                "Pu_kN": round(
                    Pu,
                    3,
                ),
                "gross_area_mm2": round(
                    gross_area,
                    0,
                ),
                "Ast_min_mm2": round(
                    Ast_min,
                    0,
                ),
                "Ast_max_mm2": round(
                    Ast_max,
                    0,
                ),
                "axial_capacity_screen_kN": round(
                    axial_capacity,
                    3,
                ),
                "utilization": round(
                    utilization,
                    3,
                ),
                "status": status,
            }
        )

    result = {
        "columns": results,
        "count": len(results),
        "method": (
            "Preliminary axial capacity screening "
            "with minimum reinforcement range."
        ),
        "warning": (
            "Final column design requires effective length, "
            "slenderness, minimum eccentricity, biaxial moments, "
            "P-M interaction and seismic detailing."
        ),
    }

    st.session_state.column_check_model = (
        result
    )

    return result


# =========================================================
# BUILD 12 — SLAB CHECK
# =========================================================

def slab_design_check():

    slab_model = (
        st.session_state.get(
            "slab_model"
        )
        or {}
    )

    results = []

    for panel in slab_model.get(
        "panels",
        [],
    ):

        short_span = safe_float(
            panel.get(
                "short_span",
                0,
            )
        )

        long_span = safe_float(
            panel.get(
                "long_span",
                0,
            )
        )

        thickness = safe_float(
            panel.get(
                "preliminary_thickness",
                0.125,
            ),
            0.125,
        )

        span_depth_ratio = (
            short_span
            / thickness
            if thickness > 0
            else 999
        )

        # Preliminary screening threshold only.
        status = (
            "PASS"
            if span_depth_ratio <= 30
            else "REVIEW"
        )

        results.append(
            {
                "panel_id": panel.get(
                    "panel_id",
                    "Panel",
                ),
                "type": panel.get(
                    "type",
                    "",
                ),
                "short_span_m": round(
                    short_span,
                    3,
                ),
                "long_span_m": round(
                    long_span,
                    3,
                ),
                "thickness_m": round(
                    thickness,
                    3,
                ),
                "span_depth_ratio": round(
                    span_depth_ratio,
                    2,
                ),
                "status": status,
            }
        )

    result = {
        "panels": results,
        "count": len(results),
        "warning": (
            "Slab check is a span/depth screening only. "
            "Final design must verify bending, shear, "
            "deflection, crack control and reinforcement."
        ),
    }

    st.session_state.slab_check_model = (
        result
    )

    return result


# =========================================================
# BUILD 12 — FOUNDATION ENGINE
# =========================================================

def build_foundation_model():

    column_design = (
        st.session_state.get(
            "column_design_model"
        )
        or {}
    )

    soil = (
        st.session_state.get(
            "soil_data"
        )
        or {}
    )

    sbc = safe_float(
        soil.get(
            "safe_bearing_capacity",
            150,
        ),
        150,
    )

    results = []

    for column in column_design.get(
        "columns",
        [],
    ):

        Pu = safe_float(
            column.get(
                "preliminary_axial_load",
                0,
            )
        )

        if sbc <= 0:
            required_area = 999
        else:
            required_area = (
                Pu / sbc
            )

        side = math.sqrt(
            max(
                required_area,
                0.01,
            )
        )

        side = math.ceil(
            side * 20
        ) / 20

        provided_area = (
            side * side
        )

        soil_pressure = (
            Pu / provided_area
            if provided_area > 0
            else 999
        )

        pressure_status = (
            "PASS"
            if soil_pressure <= sbc
            else "FAIL"
        )

        results.append(
            {
                "column_id": column.get(
                    "column_id",
                    "Column",
                ),
                "grid": column.get(
                    "grid",
                    "",
                ),
                "Pu_kN": round(
                    Pu,
                    3,
                ),
                "SBC_kN_m2": round(
                    sbc,
                    3,
                ),
                "required_area_m2": round(
                    required_area,
                    3,
                ),
                "preliminary_side_m": round(
                    side,
                    3,
                ),
                "provided_area_m2": round(
                    provided_area,
                    3,
                ),
                "soil_pressure_kN_m2": round(
                    soil_pressure,
                    3,
                ),
                "status": pressure_status,
            }
        )

    result = {
        "foundations": results,
        "count": len(results),
        "method": (
            "Preliminary isolated footing area "
            "screening using Pu/SBC."
        ),
        "warning": (
            "Foundation dimensions are preliminary only. "
            "Final footing design requires soil report, "
            "eccentricity, punching shear, one-way shear, "
            "bending, settlement and detailing checks."
        ),
    }

    st.session_state.foundation_model = (
        result
    )

    return result


# =========================================================
# BUILD 12 — FOUNDATION CHECK
# =========================================================

def foundation_check():

    foundation = (
        st.session_state.get(
            "foundation_model"
        )
        or {}
    )

    results = []

    for footing in foundation.get(
        "foundations",
        [],
    ):

        pressure = safe_float(
            footing.get(
                "soil_pressure_kN_m2",
                0,
            )
        )

        sbc = safe_float(
            footing.get(
                "SBC_kN_m2",
                0,
            )
        )

        utilization = (
            pressure / sbc
            if sbc > 0
            else 999
        )

        if utilization <= 0.75:
            status = "PASS"

        elif utilization <= 1.0:
            status = "REVIEW"

        else:
            status = "FAIL"

        results.append(
            {
                "column_id": footing.get(
                    "column_id",
                    "",
                ),
                "grid": footing.get(
                    "grid",
                    "",
                ),
                "soil_pressure_kN_m2": round(
                    pressure,
                    3,
                ),
                "SBC_kN_m2": round(
                    sbc,
                    3,
                ),
                "utilization": round(
                    utilization,
                    3,
                ),
                "status": status,
            }
        )

    result = {
        "foundations": results,
        "count": len(results),
        "warning": (
            "Bearing pressure check only. "
            "Settlement and structural footing checks are pending."
        ),
    }

    st.session_state.foundation_check_model = (
        result
    )

    return result


# =========================================================
# BUILD 12 — OVERALL CHECK
# =========================================================

def build_overall_check():

    beam_check = (
        st.session_state.get(
            "beam_check_model"
        )
        or {}
    )

    column_check = (
        st.session_state.get(
            "column_check_model"
        )
        or {}
    )

    slab_check = (
        st.session_state.get(
            "slab_check_model"
        )
        or {}
    )

    foundation_check_model = (
        st.session_state.get(
            "foundation_check_model"
        )
        or {}
    )

    beam_rows = beam_check.get(
        "beams",
        [],
    )

    column_rows = column_check.get(
        "columns",
        [],
    )

    slab_rows = slab_check.get(
        "panels",
        [],
    )

    foundation_rows = (
        foundation_check_model.get(
            "foundations",
            [],
        )
    )

    all_rows = (
        beam_rows
        + column_rows
        + slab_rows
        + foundation_rows
    )

    pass_count = 0
    review_count = 0
    fail_count = 0

    for row in all_rows:

        status = row.get(
            "overall_status",
            row.get(
                "status",
                "REVIEW",
            ),
        )

        if status == "PASS":
            pass_count += 1

        elif status == "FAIL":
            fail_count += 1

        else:
            review_count += 1

    if fail_count > 0:
        overall_status = "FAIL"

    elif review_count > 0:
        overall_status = "REVIEW"

    elif pass_count > 0:
        overall_status = "PASS"

    else:
        overall_status = "REVIEW"

    result = {
        "overall_status": overall_status,
        "pass_count": pass_count,
        "review_count": review_count,
        "fail_count": fail_count,
        "total_checks": len(all_rows),
        "engineer_approval": "REQUIRED",
        "timestamp": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }

    st.session_state.overall_check_model = (
        result
    )

    return result


# =========================================================
# BUILD 11 DESIGN SUMMARY
# =========================================================

def build_design_summary():

    load_model = (
        st.session_state.get(
            "load_model"
        )
        or {}
    )

    slab_model = (
        st.session_state.get(
            "slab_model"
        )
        or {}
    )

    beam_model = (
        st.session_state.get(
            "beam_design_model"
        )
        or {}
    )

    column_model = (
        st.session_state.get(
            "column_design_model"
        )
        or {}
    )

    grid_model = (
        st.session_state.get(
            "grid_model"
        )
        or {}
    )

    summary = {
        "grid_count": (
            len(
                grid_model.get(
                    "x_axis",
                    [],
                )
            ),
            len(
                grid_model.get(
                    "y_axis",
                    [],
                )
            ),
        ),
        "slab_panels": slab_model.get(
            "count",
            0,
        ),
        "beams": beam_model.get(
            "count",
            0,
        ),
        "columns": column_model.get(
            "count",
            0,
        ),
        "floor_area": load_model.get(
            "floor_area",
            0,
        ),
        "service_load": (
            load_model
            .get(
                "slab",
                {},
            )
            .get(
                "service_load",
                0,
            )
        ),
        "factored_load": (
            load_model
            .get(
                "slab",
                {},
            )
            .get(
                "factored_gravity_load",
                0,
            )
        ),
        "engine_status": (
            "PRELIMINARY - "
            "ENGINEER VERIFICATION REQUIRED"
        ),
    }

    st.session_state.design_summary = (
        summary
    )

    return summary


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title(
    "🏗️ RAZASTR"
)

st.sidebar.caption(
    "BUILD 12 — Structural Design Check Engine"
)

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Projects",
        "Materials",
        "Soil",
        "Architecture Upload",
        "DXF Analysis",
        "Architecture Detection",
        "Structural Model",
        "Grid Engine",
        "Column Engine",
        "Beam Engine",
        "Design Inputs",
        "Load Model",
        "Slab Engine",
        "Beam Design",
        "Column Design",
        "Preliminary Design",
        "Beam Check",
        "Column Check",
        "Slab Check",
        "Foundation Engine",
        "Foundation Check",
        "Overall Design Check",
        "Engineer Review",
        "Reports",
    ],
    key="build12_navigation",
)

st.sidebar.divider()

if st.sidebar.button(
    "Reset Session",
    key="build12_reset",
):

    for key in list(
        st.session_state.keys()
    ):
        del st.session_state[key]

    st.rerun()


# =========================================================
# DASHBOARD
# =========================================================

if menu == "Dashboard":

    st.title(
        "🏗️ RAZASTR"
    )

    st.subheader(
        "Structural Engineering Automation Platform"
    )

    st.info(
        "BUILD 12 — Structural Design Check Engine"
    )

    cols = st.columns(5)

    cols[0].metric(
        "Projects",
        len(
            st.session_state.projects
        ),
    )

    grid = (
        st.session_state.get(
            "grid_model"
        )
        or {}
    )

    cols[1].metric(
        "Grid Nodes",
        len(
            grid.get(
                "x_axis",
                [],
            )
        )
        * len(
            grid.get(
                "y_axis",
                [],
            )
        ),
    )

    cols[2].metric(
        "Beams",
        (
            st.session_state.get(
                "beam_model"
            )
            or {}
        ).get(
            "count",
            0,
        ),
    )

    cols[3].metric(
        "Columns",
        (
            st.session_state.get(
                "column_model"
            )
            or {}
        ).get(
            "count",
            0,
        ),
    )

    overall = (
        st.session_state.get(
            "overall_check_model"
        )
        or {}
    )

    cols[4].metric(
        "Design Status",
        overall.get(
            "overall_status",
            "NOT RUN",
        ),
    )

    st.markdown(
        "### BUILD 12 Pipeline"
    )

    st.write(
        "Architecture → Structural Model → Grid → "
        "Columns → Beams → Loads → Slabs → "
        "Beam Design → Column Design → "
        "Beam Check → Column Check → Slab Check → "
        "Foundation → Overall Check → Engineer Approval"
    )

    st.warning(
        "BUILD 12 outputs are preliminary engineering checks. "
        "PASS does not mean final structural approval."
    )


# =========================================================
# PROJECTS
# =========================================================

elif menu == "Projects":

    st.title(
        "📁 Projects"
    )

    project_name = st.text_input(
        "New Project Name",
        key="build12_project_name",
    )

    if st.button(
        "Create Project",
        key="build12_create_project",
    ):

        if project_name.strip():

            project = create_project(
                project_name
            )

            st.success(
                f"Project created: "
                f"{project['name']}"
            )

        else:

            st.warning(
                "Please enter project name."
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

        st.write(
            f"**{project.get('name', 'Untitled')}** "
            f"— {project.get('id', '')}"
        )

        if st.button(
            f"Open {project.get('name', 'Project')}",
            key=(
                f"build12_open_"
                f"{project.get('id', 'x')}"
            ),
        ):

            st.session_state.current_project = (
                project.get("id")
            )

            st.rerun()


# =========================================================
# MATERIALS
# =========================================================

elif menu == "Materials":

    st.title(
        "🧱 Material Database"
    )

    material = (
        st.session_state.material_data
    )

    concrete = st.text_input(
        "Concrete Grade",
        value=material.get(
            "concrete_grade",
            "M25",
        ),
        key="build12_concrete_grade",
    )

    steel = st.text_input(
        "Steel Grade",
        value=material.get(
            "steel_grade",
            "Fe500",
        ),
        key="build12_steel_grade",
    )

    concrete_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=safe_float(
            material.get(
                "concrete_unit_weight",
                25.0,
            ),
            25.0,
        ),
        step=0.5,
        key="build12_concrete_weight",
    )

    if st.button(
        "Save Material Data",
        key="build12_save_material",
    ):

        st.session_state.material_data = {
            "concrete_grade": concrete,
            "steel_grade": steel,
            "concrete_unit_weight": concrete_weight,
            "steel_unit_weight": 78.5,
        }

        st.success(
            "Material data saved."
        )


# =========================================================
# SOIL
# =========================================================

elif menu == "Soil":

    st.title(
        "🌍 Soil Database"
    )

    soil = (
        st.session_state.soil_data
    )

    soil_type = st.text_input(
        "Soil Type",
        value=soil.get(
            "soil_type",
            "Medium Dense Soil",
        ),
        key="build12_soil_type",
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            soil.get(
                "safe_bearing_capacity",
                150.0,
            ),
            150.0,
        ),
        step=5.0,
        key="build12_sbc",
    )

    foundation_depth = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        max_value=10.0,
        value=safe_float(
            soil.get(
                "depth_of_foundation",
                1.5,
            ),
            1.5,
        ),
        step=0.1,
        key="build12_foundation_depth",
    )

    if st.button(
        "Save Soil Data",
        key="build12_save_soil",
    ):

        st.session_state.soil_data = {
            "soil_type": soil_type,
            "safe_bearing_capacity": sbc,
            "depth_of_foundation": foundation_depth,
        }

        st.success(
            "Soil data saved."
        )


# =========================================================
# ARCHITECTURE UPLOAD
# =========================================================

elif menu == "Architecture Upload":

    st.title(
        "📐 Architecture Plan Upload"
    )

    uploaded = st.file_uploader(
        "Upload Architecture DXF",
        type=["dxf"],
        key="build12_architecture_upload",
    )

    if uploaded is not None:

        if st.button(
            "Process DXF",
            key="build12_process_dxf",
        ):

            result = process_dxf(
                uploaded
            )

            if result.get(
                "success"
            ):

                st.session_state.dxf_analysis_result = result

                st.session_state.architecture_files.append(
                    {
                        "filename": uploaded.name,
                        "path": result.get(
                            "path"
                        ),
                        "uploaded_at": datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                    }
                )

                st.success(
                    "DXF uploaded and processed successfully."
                )

            else:

                st.error(
                    result.get(
                        "error",
                        "DXF processing failed.",
                    )
                )

    latest = (
        latest_architecture_file()
    )

    if latest:

        st.write(
            f"Current file: "
            f"**{latest.get('filename')}**"
        )


# =========================================================
# DXF ANALYSIS
# =========================================================

elif menu == "DXF Analysis":

    st.title(
        "🔍 DXF Analysis"
    )

    result = (
        st.session_state.get(
            "dxf_analysis_result"
        )
    )

    if not result:

        st.info(
            "Upload and process a DXF first."
        )

    elif result.get(
        "success"
    ):

        st.success(
            f"DXF: "
            f"{result.get('filename', '')}"
        )

        st.metric(
            "Total Entities",
            result.get(
                "total_entities",
                0,
            ),
        )

        counts = result.get(
            "entity_counts",
            {},
        )

        if counts:

            st.dataframe(
                [
                    {
                        "Entity": key,
                        "Count": value,
                    }
                    for key, value
                    in counts.items()
                ],
                width="stretch",
            )

    else:

        st.error(
            result.get(
                "error",
                "DXF analysis failed.",
            )
        )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

elif menu == "Architecture Detection":

    st.title(
        "🧠 Architecture Detection"
    )

    latest = (
        latest_architecture_file()
    )

    if not latest:

        st.info(
            "Upload a DXF first."
        )

    else:

        if st.button(
            "Detect Architecture",
            key="build12_detect_architecture",
        ):

            detection = (
                detect_architecture_elements(
                    latest.get("path")
                )
            )

            st.session_state.architecture_detection_result = (
                detection
            )

            st.success(
                "Architecture detection completed."
            )

        result = (
            st.session_state.get(
                "architecture_detection_result"
            )
        )

        if result:

            st.dataframe(
                [
                    {
                        "Element": key,
                        "Count": value,
                    }
                    for key, value
                    in result.items()
                ],
                width="stretch",
            )


# =========================================================
# STRUCTURAL MODEL
# =========================================================

elif menu == "Structural Model":

    st.title(
        "🏢 Structural Model"
    )

    if st.button(
        "Build Structural Model",
        key="build12_structural_model",
    ):

        model = (
            build_structural_model()
        )

        st.success(
            "Structural model created."
        )

    model = (
        st.session_state.get(
            "structural_model"
        )
    )

    if model:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Building Width",
            f"{model.get('building_width', 0):.2f} m",
        )

        c2.metric(
            "Building Length",
            f"{model.get('building_length', 0):.2f} m",
        )

        c3.metric(
            "Estimated Floors",
            model.get(
                "estimated_floors",
                1,
            ),
        )


# =========================================================
# GRID ENGINE
# =========================================================

elif menu == "Grid Engine":

    st.title(
        "📏 Grid Engine"
    )

    structural = (
        st.session_state.get(
            "structural_model"
        )
    )

    if not structural:

        st.warning(
            "Build Structural Model first."
        )

    else:

        c1, c2 = st.columns(2)

        x_spacing = c1.number_input(
            "X Grid Spacing (m)",
            min_value=1.0,
            max_value=20.0,
            value=5.0,
            step=0.5,
            key="build12_x_spacing",
        )

        y_spacing = c2.number_input(
            "Y Grid Spacing (m)",
            min_value=1.0,
            max_value=20.0,
            value=5.0,
            step=0.5,
            key="build12_y_spacing",
        )

        if st.button(
            "Generate Grid",
            key="build12_generate_grid",
        ):

            st.session_state.grid_model = (
                build_grid_model(
                    structural,
                    x_spacing,
                    y_spacing,
                )
            )

            st.success(
                "Grid generated."
            )

        grid = (
            st.session_state.get(
                "grid_model"
            )
        )

        if grid:

            st.write(
                f"X grids: "
                f"{grid.get('x_count', 0)}"
            )

            st.write(
                f"Y grids: "
                f"{grid.get('y_count', 0)}"
            )

            st.dataframe(
                grid.get(
                    "x_axis",
                    [],
                ),
                width="stretch",
            )

            st.dataframe(
                grid.get(
                    "y_axis",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# COLUMN ENGINE
# =========================================================

elif menu == "Column Engine":

    st.title(
        "🧱 Column Engine"
    )

    grid = (
        st.session_state.get(
            "grid_model"
        )
    )

    if not grid:

        st.warning(
            "Generate Grid first."
        )

    else:

        if st.button(
            "Generate Columns",
            key="build12_generate_columns",
        ):

            st.session_state.column_model = (
                build_column_model(
                    grid
                )
            )

            st.success(
                "Columns generated."
            )

        model = (
            st.session_state.get(
                "column_model"
            )
        )

        if model:

            st.metric(
                "Column Count",
                model.get(
                    "count",
                    0,
                ),
            )

            st.dataframe(
                model.get(
                    "columns",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# BEAM ENGINE
# =========================================================

elif menu == "Beam Engine":

    st.title(
        "🔩 Beam Engine"
    )

    grid = (
        st.session_state.get(
            "grid_model"
        )
    )

    if not grid:

        st.warning(
            "Generate Grid first."
        )

    else:

        if st.button(
            "Generate Beams",
            key="build12_generate_beams",
        ):

            st.session_state.beam_model = (
                build_beam_model(
                    grid
                )
            )

            st.success(
                "Beams generated."
            )

        model = (
            st.session_state.get(
                "beam_model"
            )
        )

        if model:

            st.metric(
                "Beam Count",
                model.get(
                    "count",
                    0,
                ),
            )

            st.dataframe(
                model.get(
                    "beams",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# DESIGN INPUTS
# =========================================================

elif menu == "Design Inputs":

    st.title(
        "⚙️ Design Inputs"
    )

    st.info(
        "Project-specific loading and member sizes must be verified "
        "against actual architectural and structural requirements."
    )

    inputs = (
        st.session_state.design_inputs
    )

    c1, c2 = st.columns(2)

    floor_finish = c1.number_input(
        "Floor Finish Load (kN/m²)",
        min_value=0.0,
        max_value=10.0,
        value=safe_float(
            inputs.get(
                "floor_finish_load",
                1.0,
            ),
            1.0,
        ),
        step=0.05,
        key="build12_floor_finish",
    )

    ceiling_services = c2.number_input(
        "Ceiling + Services Load (kN/m²)",
        min_value=0.0,
        max_value=5.0,
        value=safe_float(
            inputs.get(
                "ceiling_services_load",
                0.25,
            ),
            0.25,
        ),
        step=0.05,
        key="build12_ceiling_services",
    )

    live_load = c1.number_input(
        "Live Load (kN/m²)",
        min_value=0.0,
        max_value=20.0,
        value=safe_float(
            inputs.get(
                "live_load",
                2.0,
            ),
            2.0,
        ),
        step=0.25,
        key="build12_live_load",
    )

    wall_load = c2.number_input(
        "Wall Load (kN/m)",
        min_value=0.0,
        max_value=30.0,
        value=safe_float(
            inputs.get(
                "wall_load",
                8.0,
            ),
            8.0,
        ),
        step=0.5,
        key="build12_wall_load",
    )

    slab_thickness = c1.number_input(
        "Initial Slab Thickness (m)",
        min_value=0.075,
        max_value=0.300,
        value=safe_float(
            inputs.get(
                "cover_slab_thickness",
                0.125,
            ),
            0.125,
        ),
        step=0.005,
        key="build12_slab_thickness",
    )

    roof_live_load = c2.number_input(
        "Roof Live Load (kN/m²)",
        min_value=0.0,
        max_value=10.0,
        value=safe_float(
            inputs.get(
                "roof_live_load",
                1.5,
            ),
            1.5,
        ),
        step=0.25,
        key="build12_roof_live",
    )

    st.subheader(
        "Preliminary Member Sizes"
    )

    beam_width = c1.number_input(
        "Beam Width (m)",
        min_value=0.15,
        max_value=0.60,
        value=safe_float(
            inputs.get(
                "beam_width",
                0.23,
            ),
            0.23,
        ),
        step=0.01,
        key="build12_beam_width",
    )

    beam_depth = c2.number_input(
        "Beam Depth (m)",
        min_value=0.20,
        max_value=1.00,
        value=safe_float(
            inputs.get(
                "beam_depth",
                0.45,
            ),
            0.45,
        ),
        step=0.025,
        key="build12_beam_depth",
    )

    column_width = c1.number_input(
        "Column Width (m)",
        min_value=0.20,
        max_value=1.00,
        value=safe_float(
            inputs.get(
                "column_width",
                0.30,
            ),
            0.30,
        ),
        step=0.025,
        key="build12_column_width",
    )

    column_depth = c2.number_input(
        "Column Depth (m)",
        min_value=0.20,
        max_value=1.00,
        value=safe_float(
            inputs.get(
                "column_depth",
                0.30,
            ),
            0.30,
        ),
        step=0.025,
        key="build12_column_depth",
    )

    floors = st.number_input(
        "Number of Floors",
        min_value=1,
        max_value=50,
        value=int(
            safe_float(
                inputs.get(
                    "number_of_floors",
                    1,
                ),
                1,
            )
        ),
        step=1,
        key="build12_number_of_floors",
    )

    if st.button(
        "Save Design Inputs",
        key="build12_design_inputs_save",
    ):

        st.session_state.design_inputs = {
            "floor_finish_load": floor_finish,
            "ceiling_services_load": (
                ceiling_services
            ),
            "live_load": live_load,
            "wall_load": wall_load,
            "roof_live_load": roof_live_load,
            "cover_slab_thickness": (
                slab_thickness
            ),
            "beam_width": beam_width,
            "beam_depth": beam_depth,
            "column_width": column_width,
            "column_depth": column_depth,
            "unit_weight_rc": (
                get_concrete_unit_weight()
            ),
            "number_of_floors": floors,
        }

        st.success(
            "Design inputs saved."
        )


# =========================================================
# LOAD MODEL
# =========================================================

elif menu == "Load Model":

    st.title(
        "⚖️ Load Model"
    )

    if not st.session_state.get(
        "structural_model"
    ):

        st.warning(
            "Build Structural Model first."
        )

    else:

        if st.button(
            "Generate Load Model",
            key="build12_generate_loads",
        ):

            build_load_model()

            st.success(
                "Load model generated."
            )

        load_model = (
            st.session_state.get(
                "load_model"
            )
        )

        if load_model:

            slab = load_model.get(
                "slab",
                {},
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Slab Self Weight",
                f"{slab.get('slab_self_weight', 0):.3f} kN/m²",
            )

            c2.metric(
                "Dead Load",
                f"{slab.get('dead_load', 0):.3f} kN/m²",
            )

            c3.metric(
                "Service Load",
                f"{slab.get('service_load', 0):.3f} kN/m²",
            )

            st.metric(
                "Factored Gravity Load",
                f"{slab.get('factored_gravity_load', 0):.3f} kN/m²",
            )

            combinations = (
                st.session_state.get(
                    "load_combination_model"
                )
            )

            if combinations:

                st.subheader(
                    "Load Combinations"
                )

                st.dataframe(
                    [
                        {
                            "Combination": key,
                            "Load": value,
                        }
                        for key, value
                        in combinations.get(
                            "combinations",
                            {},
                        ).items()
                    ],
                    width="stretch",
                )


# =========================================================
# SLAB ENGINE
# =========================================================

elif menu == "Slab Engine":

    st.title(
        "🧮 Slab Engine"
    )

    if not st.session_state.get(
        "grid_model"
    ):

        st.warning(
            "Generate Grid first."
        )

    else:

        if st.button(
            "Generate Slab System",
            key="build12_generate_slabs",
        ):

            build_slab_model()

            st.success(
                "Slab system generated."
            )

        model = (
            st.session_state.get(
                "slab_model"
            )
        )

        if model:

            st.metric(
                "Slab Panels",
                model.get(
                    "count",
                    0,
                ),
            )

            st.dataframe(
                model.get(
                    "panels",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# BEAM DESIGN
# =========================================================

elif menu == "Beam Design":

    st.title(
        "🔩 Preliminary Beam Design"
    )

    if not st.session_state.get(
        "beam_model"
    ):

        st.warning(
            "Generate Beam Model first."
        )

    elif not st.session_state.get(
        "load_model"
    ):

        st.warning(
            "Generate Load Model first."
        )

    else:

        if st.button(
            "Run Beam Preliminary Design",
            key="build12_generate_beam_design",
        ):

            build_beam_design_model()

            st.success(
                "Beam preliminary design completed."
            )

        result = (
            st.session_state.get(
                "beam_design_model"
            )
        )

        if result:

            st.dataframe(
                result.get(
                    "beams",
                    [],
                ),
                width="stretch",
            )

            st.warning(
                result.get(
                    "warning",
                    "",
                )
            )


# =========================================================
# COLUMN DESIGN
# =========================================================

elif menu == "Column Design":

    st.title(
        "🧱 Preliminary Column Design"
    )

    if not st.session_state.get(
        "column_model"
    ):

        st.warning(
            "Generate Column Model first."
        )

    elif not st.session_state.get(
        "load_model"
    ):

        st.warning(
            "Generate Load Model first."
        )

    else:

        if st.button(
            "Run Column Preliminary Design",
            key="build12_generate_column_design",
        ):

            build_column_design_model()

            st.success(
                "Column preliminary design completed."
            )

        result = (
            st.session_state.get(
                "column_design_model"
            )
        )

        if result:

            st.dataframe(
                result.get(
                    "columns",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# PRELIMINARY DESIGN
# =========================================================

elif menu == "Preliminary Design":

    st.title(
        "📊 Preliminary Structural Design"
    )

    if st.button(
        "Generate Complete Preliminary Design",
        key="build12_generate_summary",
    ):

        if not st.session_state.get(
            "structural_model"
        ):

            build_structural_model()

        if not st.session_state.get(
            "grid_model"
        ):

            st.session_state.grid_model = (
                build_grid_model(
                    st.session_state.structural_model,
                    5.0,
                    5.0,
                )
            )

        if not st.session_state.get(
            "column_model"
        ):

            st.session_state.column_model = (
                build_column_model(
                    st.session_state.grid_model
                )
            )

        if not st.session_state.get(
            "beam_model"
        ):

            st.session_state.beam_model = (
                build_beam_model(
                    st.session_state.grid_model
                )
            )

        build_load_model()
        build_slab_model()
        build_beam_design_model()
        build_column_design_model()
        build_design_summary()

        st.success(
            "BUILD 11 preliminary design generated."
        )

    summary = (
        st.session_state.get(
            "design_summary"
        )
    )

    if summary:

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Slab Panels",
            summary.get(
                "slab_panels",
                0,
            ),
        )

        c2.metric(
            "Beams",
            summary.get(
                "beams",
                0,
            ),
        )

        c3.metric(
            "Columns",
            summary.get(
                "columns",
                0,
            ),
        )

        c4.metric(
            "Floor Area",
            f"{summary.get('floor_area', 0):.2f} m²",
        )


# =========================================================
# BEAM CHECK
# =========================================================

elif menu == "Beam Check":

    st.title(
        "✅ RCC Beam Design Check"
    )

    if not st.session_state.get(
        "beam_design_model"
    ):

        st.warning(
            "Run Preliminary Beam Design first."
        )

    else:

        if st.button(
            "Run Beam Design Check",
            key="build12_beam_check",
        ):

            beam_design_check()

            st.success(
                "Beam check completed."
            )

        result = (
            st.session_state.get(
                "beam_check_model"
            )
        )

        if result:

            rows = result.get(
                "beams",
                [],
            )

            pass_count = sum(
                1
                for row in rows
                if row.get(
                    "overall_status"
                ) == "PASS"
            )

            review_count = sum(
                1
                for row in rows
                if row.get(
                    "overall_status"
                ) == "REVIEW"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Total Beams",
                len(rows),
            )

            c2.metric(
                "PASS",
                pass_count,
            )

            c3.metric(
                "REVIEW",
                review_count,
            )

            st.dataframe(
                rows,
                width="stretch",
            )

            st.warning(
                result.get(
                    "warning",
                    "",
                )
            )


# =========================================================
# COLUMN CHECK
# =========================================================

elif menu == "Column Check":

    st.title(
        "✅ RCC Column Design Check"
    )

    if not st.session_state.get(
        "column_design_model"
    ):

        st.warning(
            "Run Preliminary Column Design first."
        )

    else:

        if st.button(
            "Run Column Design Check",
            key="build12_column_check",
        ):

            column_design_check()

            st.success(
                "Column check completed."
            )

        result = (
            st.session_state.get(
                "column_check_model"
            )
        )

        if result:

            rows = result.get(
                "columns",
                [],
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Columns",
                len(rows),
            )

            c2.metric(
                "PASS",
                sum(
                    1
                    for row in rows
                    if row.get(
                        "status"
                    ) == "PASS"
                ),
            )

            c3.metric(
                "FAIL",
                sum(
                    1
                    for row in rows
                    if row.get(
                        "status"
                    ) == "FAIL"
                ),
            )

            st.dataframe(
                rows,
                width="stretch",
            )

            st.warning(
                result.get(
                    "warning",
                    "",
                )
            )


# =========================================================
# SLAB CHECK
# =========================================================

elif menu == "Slab Check":

    st.title(
        "✅ Slab Design Check"
    )

    if not st.session_state.get(
        "slab_model"
    ):

        st.warning(
            "Generate Slab System first."
        )

    else:

        if st.button(
            "Run Slab Check",
            key="build12_slab_check",
        ):

            slab_design_check()

            st.success(
                "Slab check completed."
            )

        result = (
            st.session_state.get(
                "slab_check_model"
            )
        )

        if result:

            rows = result.get(
                "panels",
                [],
            )

            st.dataframe(
                rows,
                width="stretch",
            )

            st.warning(
                result.get(
                    "warning",
                    "",
                )
            )


# =========================================================
# FOUNDATION ENGINE
# =========================================================

elif menu == "Foundation Engine":

    st.title(
        "🏗️ Preliminary Foundation Engine"
    )

    if not st.session_state.get(
        "column_design_model"
    ):

        st.warning(
            "Run Preliminary Column Design first."
        )

    else:

        if st.button(
            "Generate Preliminary Foundations",
            key="build12_generate_foundations",
        ):

            build_foundation_model()

            st.success(
                "Preliminary foundation sizing completed."
            )

        result = (
            st.session_state.get(
                "foundation_model"
            )
        )

        if result:

            st.dataframe(
                result.get(
                    "foundations",
                    [],
                ),
                width="stretch",
            )

            st.warning(
                result.get(
                    "warning",
                    "",
                )
            )


# =========================================================
# FOUNDATION CHECK
# =========================================================

elif menu == "Foundation Check":

    st.title(
        "✅ Foundation Bearing Check"
    )

    if not st.session_state.get(
        "foundation_model"
    ):

        st.warning(
            "Generate Preliminary Foundations first."
        )

    else:

        if st.button(
            "Run Foundation Check",
            key="build12_foundation_check",
        ):

            foundation_check()

            st.success(
                "Foundation check completed."
            )

        result = (
            st.session_state.get(
                "foundation_check_model"
            )
        )

        if result:

            rows = result.get(
                "foundations",
                [],
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Footings",
                len(rows),
            )

            c2.metric(
                "PASS",
                sum(
                    1
                    for row in rows
                    if row.get(
                        "status"
                    ) == "PASS"
                ),
            )

            c3.metric(
                "REVIEW",
                sum(
                    1
                    for row in rows
                    if row.get(
                        "status"
                    ) == "REVIEW"
                ),
            )

            st.dataframe(
                rows,
                width="stretch",
            )

            st.warning(
                result.get(
                    "warning",
                    "",
                )
            )


# =========================================================
# OVERALL DESIGN CHECK
# =========================================================

elif menu == "Overall Design Check":

    st.title(
        "📊 BUILD 12 — Overall Design Check"
    )

    st.info(
        "This screen combines the preliminary checks. "
        "It does not replace complete structural analysis."
    )

    if st.button(
        "RUN COMPLETE BUILD 12 CHECK",
        key="build12_run_all_checks",
    ):

        # Structural model
        if not st.session_state.get(
            "structural_model"
        ):
            build_structural_model()

        # Grid
        if not st.session_state.get(
            "grid_model"
        ):

            st.session_state.grid_model = (
                build_grid_model(
                    st.session_state.structural_model,
                    5.0,
                    5.0,
                )
            )

        # Columns
        if not st.session_state.get(
            "column_model"
        ):

            st.session_state.column_model = (
                build_column_model(
                    st.session_state.grid_model
                )
            )

        # Beams
        if not st.session_state.get(
            "beam_model"
        ):

            st.session_state.beam_model = (
                build_beam_model(
                    st.session_state.grid_model
                )
            )

        # Loads
        build_load_model()

        # Slabs
        build_slab_model()

        # Beam preliminary design
        build_beam_design_model()

        # Column preliminary design
        build_column_design_model()

        # BUILD 12 checks
        beam_design_check()
        column_design_check()
        slab_design_check()
        build_foundation_model()
        foundation_check()

        build_design_summary()
        overall = build_overall_check()

        st.success(
            "COMPLETE BUILD 12 CHECK FINISHED."
        )

    overall = (
        st.session_state.get(
            "overall_check_model"
        )
    )

    if overall:

        status = overall.get(
            "overall_status",
            "REVIEW",
        )

        if status == "PASS":

            st.success(
                "PRELIMINARY CHECK STATUS: PASS"
            )

        elif status == "FAIL":

            st.error(
                "PRELIMINARY CHECK STATUS: FAIL"
            )

        else:

            st.warning(
                "PRELIMINARY CHECK STATUS: REVIEW"
            )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total Checks",
            overall.get(
                "total_checks",
                0,
            ),
        )

        c2.metric(
            "PASS",
            overall.get(
                "pass_count",
                0,
            ),
        )

        c3.metric(
            "REVIEW",
            overall.get(
                "review_count",
                0,
            ),
        )

        c4.metric(
            "FAIL",
            overall.get(
                "fail_count",
                0,
            ),
        )

        st.divider()

        st.subheader(
            "BUILD 12 Engineering Status"
        )

        st.write(
            "Beam → Flexure + Shear Screening"
        )

        st.write(
            "Column → Axial Capacity Screening"
        )

        st.write(
            "Slab → Span/Depth Screening"
        )

        st.write(
            "Foundation → Bearing Pressure Screening"
        )

        st.error(
            "ENGINEER APPROVAL REQUIRED BEFORE USING "
            "ANY OUTPUT FOR CONSTRUCTION."
        )


# =========================================================
# ENGINEER REVIEW
# =========================================================

elif menu == "Engineer Review":

    st.title(
        "👷 Engineer Review"
    )

    st.warning(
        "AUTOMATED OUTPUT IS PRELIMINARY. "
        "ENGINEER VERIFICATION AND APPROVAL REQUIRED."
    )

    overall = (
        st.session_state.get(
            "overall_check_model"
        )
        or {}
    )

    if overall:

        st.subheader(
            "Automated Check Status"
        )

        st.write(
            f"Overall Status: "
            f"**{overall.get('overall_status', 'REVIEW')}**"
        )

        st.write(
            f"PASS: "
            f"{overall.get('pass_count', 0)}"
        )

        st.write(
            f"REVIEW: "
            f"{overall.get('review_count', 0)}"
        )

        st.write(
            f"FAIL: "
            f"{overall.get('fail_count', 0)}"
        )

    st.divider()

    checks = [
        "Architecture plan verified",
        "Grid alignment verified",
        "Column locations verified",
        "Beam spans verified",
        "Slab classification verified",
        "Dead loads verified",
        "Live loads verified",
        "Load combinations verified",
        "Beam flexure verified",
        "Beam shear verified",
        "Column axial capacity verified",
        "Column slenderness verified",
        "Column biaxial interaction verified",
        "Slab bending verified",
        "Slab shear verified",
        "Slab deflection verified",
        "Foundation bearing verified",
        "Foundation punching shear verified",
        "Foundation settlement verified",
        "Seismic requirements verified",
        "Ductile detailing verified",
        "Final structural drawings reviewed",
    ]

    for item in checks:

        st.checkbox(
            item,
            key=(
                "build12_review_"
                + str(
                    abs(
                        hash(item)
                    )
                )
            ),
        )

    st.divider()

    st.subheader(
        "Applicable Verification References"
    )

    st.write(
        "• IS 456 — Plain and Reinforced Concrete"
    )

    st.write(
        "• IS 875 — Design Loads"
    )

    st.write(
        "• IS 1893 — Earthquake Resistant Design"
    )

    st.write(
        "• IS 13920 — Ductile Detailing"
    )

    st.write(
        "• IS 800 — Structural Steel, where applicable"
    )

    st.write(
        "• Geotechnical Investigation Report"
    )

    st.write(
        "• Actual Structural Analysis Model"
    )


# =========================================================
# REPORTS
# =========================================================

elif menu == "Reports":

    st.title(
        "📄 BUILD 12 Reports"
    )

    report = {
        "application": "RAZASTR",
        "build": "BUILD 12",
        "generated_at": datetime.now().isoformat(),
        "status": "PRELIMINARY",
        "engineer_verification_required": True,

        "materials": (
            st.session_state.material_data
        ),

        "soil": (
            st.session_state.soil_data
        ),

        "design_inputs": (
            st.session_state.design_inputs
        ),

        "structural_model": (
            st.session_state.structural_model
        ),

        "grid_model": (
            st.session_state.grid_model
        ),

        "column_model": (
            st.session_state.column_model
        ),

        "beam_model": (
            st.session_state.beam_model
        ),

        "load_model": (
            st.session_state.load_model
        ),

        "load_combinations": (
            st.session_state.load_combination_model
        ),

        "slab_model": (
            st.session_state.slab_model
        ),

        "beam_design": (
            st.session_state.beam_design_model
        ),

        "column_design": (
            st.session_state.column_design_model
        ),

        "beam_check": (
            st.session_state.beam_check_model
        ),

        "column_check": (
            st.session_state.column_check_model
        ),

        "slab_check": (
            st.session_state.slab_check_model
        ),

        "foundation_model": (
            st.session_state.foundation_model
        ),

        "foundation_check": (
            st.session_state.foundation_check_model
        ),

        "overall_check": (
            st.session_state.overall_check_model
        ),

        "design_summary": (
            st.session_state.design_summary
        ),
    }

    overall = (
        st.session_state.get(
            "overall_check_model"
        )
        or {}
    )

    status = overall.get(
        "overall_status",
        "NOT RUN",
    )

    st.metric(
        "Overall Preliminary Status",
        status,
    )

    st.json(report)

    report_text = json.dumps(
        report,
        indent=2,
        default=str,
    )

    st.download_button(
        "Download BUILD 12 JSON Report",
        data=report_text,
        file_name=(
            "RAZASTR_BUILD12_"
            "Structural_Check_Report.json"
        ),
        mime="application/json",
        key="build12_download_report",
    )

    st.warning(
        "This report is a preliminary engineering output. "
        "It must not be treated as final structural approval."
    )


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "RAZASTR BUILD 12 | Structural Design Check Engine | "
    "Preliminary engineering automation — Engineer Verification Required"
)
