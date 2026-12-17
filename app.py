import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR - BUILD 11
# STRUCTURAL DESIGN ENGINE
# BUILD 10 FEATURES PRESERVED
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
# SESSION STATE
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

        # BUILD 11
        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "load_model": None,
        "load_combination_model": None,
        "slab_model": None,
        "beam_design_model": None,
        "column_design_model": None,
        "design_summary": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():

    if not isinstance(st.session_state.get("projects"), list):
        st.session_state.projects = []

    if not isinstance(st.session_state.get("architecture_files"), list):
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
    ]

    for key in dictionary_states:
        value = st.session_state.get(key)

        if value is not None and not isinstance(value, dict):
            st.session_state[key] = None

    if not isinstance(st.session_state.get("material_data"), dict):
        st.session_state.material_data = DEFAULT_MATERIAL_DATA.copy()

    if not isinstance(st.session_state.get("soil_data"), dict):
        st.session_state.soil_data = DEFAULT_SOIL_DATA.copy()

    if not isinstance(st.session_state.get("design_inputs"), dict):
        st.session_state.design_inputs = DEFAULT_DESIGN_INPUTS.copy()


init_state()
sanitize_state()

# =========================================================
# BASIC HELPERS
# =========================================================

def make_project_id():
    return "PRJ-" + datetime.now().strftime("%Y%m%d%H%M%S")


def get_current_project():

    project_id = st.session_state.get("current_project")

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
        "name": name.strip() if name else "Untitled Project",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    suffix = os.path.splitext(uploaded_file.name)[1]

    temp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=suffix,
    )

    temp.write(uploaded_file.getbuffer())
    temp.close()

    return temp.name


def latest_architecture_file():

    files = st.session_state.get("architecture_files", [])

    if not files:
        return None

    for item in reversed(files):

        if isinstance(item, dict):

            path = item.get("path")

            if path and os.path.exists(path):
                return item

    return None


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

        result = chr(65 + remainder) + result

        if n == 0:
            break

        n -= 1

    return result


def create_grid_axis(start, end, spacing):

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

    while current <= end + 0.0001 and safety < 1000:

        positions.append(round(current, 3))
        current += spacing
        safety += 1

    if not positions:
        positions = [round(start, 3)]

    if positions[-1] < end - 0.0001:
        positions.append(round(end, 3))

    return positions


# =========================================================
# DXF PROCESSING
# =========================================================

def process_dxf(uploaded_file):

    try:

        import ezdxf

        path = save_uploaded_file(uploaded_file)

        doc = ezdxf.readfile(path)

        modelspace = doc.modelspace()

        counts = {}
        total_entities = 0

        for entity in modelspace:

            entity_type = entity.dxftype()

            counts[entity_type] = counts.get(entity_type, 0) + 1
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

def detect_architecture_elements(dxf_path):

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

    if not dxf_path or not os.path.exists(dxf_path):
        return result

    try:

        import ezdxf

        doc = ezdxf.readfile(dxf_path)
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

            key = mapping.get(entity_type)

            if key:
                result[key] += 1

        return result

    except Exception:
        return result


# =========================================================
# MODEL EXTENTS
# =========================================================

def get_model_extents(dxf_path):

    if not dxf_path or not os.path.exists(dxf_path):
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

        doc = ezdxf.readfile(dxf_path)
        msp = doc.modelspace()

        xs = []
        ys = []

        for entity in msp:

            try:

                if entity.dxftype() == "LINE":

                    xs.extend([
                        entity.dxf.start.x,
                        entity.dxf.end.x,
                    ])

                    ys.extend([
                        entity.dxf.start.y,
                        entity.dxf.end.y,
                    ])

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

    detection = st.session_state.get(
        "architecture_detection_result"
    ) or {}

    extents = get_model_extents(
        (st.session_state.get("dxf_analysis_result") or {}).get("path")
    )

    width = max(float(extents.get("width", 20)), 1.0)
    height = max(float(extents.get("height", 15)), 1.0)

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

def build_grid_model(structural_model, x_spacing=5.0, y_spacing=5.0):

    if not isinstance(structural_model, dict):
        structural_model = {}

    width = float(structural_model.get("building_width", 20))
    length = float(structural_model.get("building_length", 15))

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
        for i in range(len(x_positions))
    ]

    y_labels = [
        str(i + 1)
        for i in range(len(y_positions))
    ]

    x_axis = [
        {
            "label": x_labels[i],
            "position": x_positions[i],
        }
        for i in range(len(x_positions))
    ]

    y_axis = [
        {
            "label": y_labels[i],
            "position": y_positions[i],
        }
        for i in range(len(y_positions))
    ]

    panels = []

    for i in range(len(x_positions) - 1):

        for j in range(len(y_positions) - 1):

            panel_id = (
                f"{x_labels[i]}{y_labels[j]}-"
                f"{x_labels[i+1]}{y_labels[j]}-"
                f"{x_labels[i+1]}{y_labels[j+1]}-"
                f"{x_labels[i]}{y_labels[j+1]}"
            )

            panel = {
                "id": panel_id,
                "x1": x_positions[i],
                "x2": x_positions[i + 1],
                "y1": y_positions[j],
                "y2": y_positions[j + 1],
                "short_span": min(
                    x_positions[i + 1] - x_positions[i],
                    y_positions[j + 1] - y_positions[j],
                ),
                "long_span": max(
                    x_positions[i + 1] - x_positions[i],
                    y_positions[j + 1] - y_positions[j],
                ),
            }

            panels.append(panel)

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

def calculate_column_type(position_type):

    if position_type == "corner":
        return "Corner Column"

    if position_type == "edge":
        return "Edge Column"

    return "Interior Column"


def build_column_model(grid_model):

    if not isinstance(grid_model, dict):
        return {
            "columns": [],
            "count": 0,
        }

    x_axis = grid_model.get("x_axis", [])
    y_axis = grid_model.get("y_axis", [])

    columns = []

    x_count = len(x_axis)
    y_count = len(y_axis)

    for i, x in enumerate(x_axis):

        for j, y in enumerate(y_axis):

            if (
                i in (0, x_count - 1)
                and j in (0, y_count - 1)
            ):
                position_type = "corner"

            elif (
                i in (0, x_count - 1)
                or j in (0, y_count - 1)
            ):
                position_type = "edge"

            else:
                position_type = "interior"

            columns.append({
                "id": f"C-{x['label']}{y['label']}",
                "grid": f"{x['label']}{y['label']}",
                "x": x["position"],
                "y": y["position"],
                "type": calculate_column_type(position_type),
                "width": 0.30,
                "depth": 0.30,
            })

    return {
        "columns": columns,
        "count": len(columns),
    }


def get_column_lookup(column_model):

    lookup = {}

    if not isinstance(column_model, dict):
        return lookup

    for column in column_model.get("columns", []):

        if isinstance(column, dict):

            grid = column.get("grid")

            if grid:
                lookup[grid] = column

    return lookup


# =========================================================
# BEAM ENGINE
# =========================================================

def build_beam_model(grid_model):

    if not isinstance(grid_model, dict):
        return {
            "beams": [],
            "count": 0,
        }

    x_axis = grid_model.get("x_axis", [])
    y_axis = grid_model.get("y_axis", [])

    beams = []

    for j, y in enumerate(y_axis):

        for i in range(len(x_axis) - 1):

            start = x_axis[i]
            end = x_axis[i + 1]

            beams.append({
                "id": f"BX-{start['label']}{y['label']}-{end['label']}{y['label']}",
                "direction": "X",
                "start": f"{start['label']}{y['label']}",
                "end": f"{end['label']}{y['label']}",
                "span": round(
                    abs(end["position"] - start["position"]),
                    3,
                ),
                "width": 0.23,
                "depth": 0.45,
            })

    for i, x in enumerate(x_axis):

        for j in range(len(y_axis) - 1):

            start = y_axis[j]
            end = y_axis[j + 1]

            beams.append({
                "id": f"BY-{x['label']}{start['label']}-{x['label']}{end['label']}",
                "direction": "Y",
                "start": f"{x['label']}{start['label']}",
                "end": f"{x['label']}{end['label']}",
                "span": round(
                    abs(end["position"] - start["position"]),
                    3,
                ),
                "width": 0.23,
                "depth": 0.45,
            })

    return {
        "beams": beams,
        "count": len(beams),
    }


# =========================================================
# BUILD 11
# DESIGN INPUT ENGINE
# =========================================================

def get_concrete_unit_weight():

    material = st.session_state.get(
        "material_data",
        {},
    )

    try:
        return float(
            material.get(
                "concrete_unit_weight",
                25.0,
            )
        )
    except Exception:
        return 25.0


def calculate_slab_loads():

    inputs = st.session_state.design_inputs

    unit_weight = get_concrete_unit_weight()

    thickness = float(
        inputs.get(
            "cover_slab_thickness",
            0.125,
        )
    )

    self_weight = thickness * unit_weight

    floor_finish = float(
        inputs.get(
            "floor_finish_load",
            1.0,
        )
    )

    ceiling = float(
        inputs.get(
            "ceiling_services_load",
            0.25,
        )
    )

    live = float(
        inputs.get(
            "live_load",
            2.0,
        )
    )

    dead_load = (
        self_weight
        + floor_finish
        + ceiling
    )

    service_load = dead_load + live

    factored_load = 1.5 * service_load

    return {
        "slab_self_weight": round(self_weight, 3),
        "floor_finish": round(floor_finish, 3),
        "ceiling_services": round(ceiling, 3),
        "dead_load": round(dead_load, 3),
        "live_load": round(live, 3),
        "service_load": round(service_load, 3),
        "factored_gravity_load": round(factored_load, 3),
    }


def build_load_model():

    slab_loads = calculate_slab_loads()

    inputs = st.session_state.design_inputs

    number_of_floors = max(
        1,
        int(
            float(
                inputs.get(
                    "number_of_floors",
                    1,
                )
            )
        ),
    )

    floor_load = slab_loads["service_load"]

    total_floor_area = 0.0

    structural = st.session_state.get(
        "structural_model"
    ) or {}

    width = float(
        structural.get(
            "building_width",
            20,
        )
    )

    length = float(
        structural.get(
            "building_length",
            15,
        )
    )

    total_floor_area = width * length

    total_service_load = (
        floor_load
        * total_floor_area
        * number_of_floors
    )

    total_factored_load = (
        slab_loads["factored_gravity_load"]
        * total_floor_area
        * number_of_floors
    )

    load_model = {
        "slab": slab_loads,
        "number_of_floors": number_of_floors,
        "floor_area": round(total_floor_area, 3),
        "total_service_gravity_load": round(
            total_service_load,
            3,
        ),
        "total_factored_gravity_load": round(
            total_factored_load,
            3,
        ),
        "wall_load": float(
            inputs.get(
                "wall_load",
                8.0,
            )
        ),
    }

    combinations = {
        "1.5(DL + LL)": round(
            1.5 * (
                slab_loads["dead_load"]
                + slab_loads["live_load"]
            ),
            3,
        ),
        "1.2(DL + LL)": round(
            1.2 * (
                slab_loads["dead_load"]
                + slab_loads["live_load"]
            ),
            3,
        ),
        "1.5DL": round(
            1.5 * slab_loads["dead_load"],
            3,
        ),
        "DL + LL": round(
            slab_loads["dead_load"]
            + slab_loads["live_load"],
            3,
        ),
    }

    st.session_state.load_model = load_model

    st.session_state.load_combination_model = {
        "combinations": combinations,
        "note": (
            "Preliminary gravity combinations. "
            "Verify applicable code/project combinations."
        ),
    }

    return load_model


# =========================================================
# SLAB ENGINE
# =========================================================

def build_slab_model():

    grid = st.session_state.get("grid_model")

    if not isinstance(grid, dict):

        return {
            "panels": [],
            "count": 0,
        }

    panels = []

    for panel in grid.get("panels", []):

        short_span = float(
            panel.get(
                "short_span",
                0,
            )
        )

        long_span = float(
            panel.get(
                "long_span",
                0,
            )
        )

        if short_span <= 0:
            continue

        ratio = long_span / short_span

        if ratio >= 2.0:
            slab_type = "One-Way Slab"
        else:
            slab_type = "Two-Way Slab"

        preliminary_thickness = max(
            0.100,
            min(
                0.200,
                short_span / 30.0,
            ),
        )

        panels.append({
            "panel_id": panel.get("id", "Panel"),
            "short_span": round(short_span, 3),
            "long_span": round(long_span, 3),
            "aspect_ratio": round(ratio, 3),
            "type": slab_type,
            "preliminary_thickness": round(
                preliminary_thickness,
                3,
            ),
            "status": "Preliminary screening",
        })

    result = {
        "panels": panels,
        "count": len(panels),
        "note": (
            "Slab type and thickness are preliminary. "
            "Verify span/depth, deflection, shear and reinforcement "
            "using applicable design code."
        ),
    }

    st.session_state.slab_model = result

    return result


# =========================================================
# BEAM PRELIMINARY DESIGN
# =========================================================

def get_beam_tributary_width(beam):

    grid = st.session_state.get("grid_model") or {}

    x_axis = grid.get("x_axis", [])
    y_axis = grid.get("y_axis", [])

    direction = beam.get(
        "direction",
        "X",
    )

    if direction == "X":

        spacing_values = []

        for i in range(len(y_axis) - 1):

            spacing_values.append(
                abs(
                    y_axis[i + 1]["position"]
                    - y_axis[i]["position"]
                )
            )

    else:

        spacing_values = []

        for i in range(len(x_axis) - 1):

            spacing_values.append(
                abs(
                    x_axis[i + 1]["position"]
                    - x_axis[i]["position"]
                )
            )

    if not spacing_values:
        return 5.0

    return sum(spacing_values) / len(spacing_values)


def build_beam_design_model():

    beam_model = st.session_state.get(
        "beam_model"
    ) or {}

    load_model = st.session_state.get(
        "load_model"
    ) or {}

    inputs = st.session_state.design_inputs

    slab_load = (
        load_model
        .get("slab", {})
        .get(
            "factored_gravity_load",
            4.875,
        )
    )

    wall_load = float(
        inputs.get(
            "wall_load",
            8.0,
        )
    )

    unit_weight = get_concrete_unit_weight()

    beam_width = float(
        inputs.get(
            "beam_width",
            0.23,
        )
    )

    beam_depth = float(
        inputs.get(
            "beam_depth",
            0.45,
        )
    )

    beam_self_weight = (
        beam_width
        * beam_depth
        * unit_weight
        * 1.5
    )

    results = []

    for beam in beam_model.get("beams", []):

        span = max(
            float(
                beam.get(
                    "span",
                    5.0,
                )
            ),
            0.1,
        )

        tributary_width = get_beam_tributary_width(
            beam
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

        results.append({
            "beam_id": beam.get("id", "Beam"),
            "direction": beam.get(
                "direction",
                "",
            ),
            "span": round(span, 3),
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
        })

    result = {
        "beams": results,
        "count": len(results),
        "method": (
            "Simply-supported preliminary gravity "
            "screening using M = wL²/8 and V = wL/2."
        ),
        "warning": (
            "Continuous frame action, seismic action, "
            "torsion, redistribution, cracking and "
            "actual analysis are not included."
        ),
    }

    st.session_state.beam_design_model = result

    return result


# =========================================================
# COLUMN PRELIMINARY DESIGN
# =========================================================

def get_column_tributary_area(column):

    grid = st.session_state.get("grid_model") or {}

    x_axis = grid.get("x_axis", [])
    y_axis = grid.get("y_axis", [])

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

    for i, item in enumerate(x_axis):

        if item.get("label") == x_label:
            x_index = i
            break

    for i, item in enumerate(y_axis):

        if str(item.get("label")) == str(y_label):
            y_index = i
            break

    if x_index is None or y_index is None:
        return 25.0

    if len(x_axis) == 1:
        x_tributary = 5.0

    elif x_index == 0:

        x_tributary = (
            x_axis[1]["position"]
            - x_axis[0]["position"]
        ) / 2.0

    elif x_index == len(x_axis) - 1:

        x_tributary = (
            x_axis[-1]["position"]
            - x_axis[-2]["position"]
        ) / 2.0

    else:

        x_tributary = (
            x_axis[x_index + 1]["position"]
            - x_axis[x_index - 1]["position"]
        ) / 2.0

    if len(y_axis) == 1:
        y_tributary = 5.0

    elif y_index == 0:

        y_tributary = (
            y_axis[1]["position"]
            - y_axis[0]["position"]
        ) / 2.0

    elif y_index == len(y_axis) - 1:

        y_tributary = (
            y_axis[-1]["position"]
            - y_axis[-2]["position"]
        ) / 2.0

    else:

        y_tributary = (
            y_axis[y_index + 1]["position"]
            - y_axis[y_index - 1]["position"]
        ) / 2.0

    return max(
        x_tributary * y_tributary,
        1.0,
    )


def build_column_design_model():

    column_model = st.session_state.get(
        "column_model"
    ) or {}

    load_model = st.session_state.get(
        "load_model"
    ) or {}

    inputs = st.session_state.design_inputs

    factored_area_load = (
        load_model
        .get("slab", {})
        .get(
            "factored_gravity_load",
            4.875,
        )
    )

    number_of_floors = max(
        1,
        int(
            float(
                inputs.get(
                    "number_of_floors",
                    1,
                )
            )
        ),
    )

    results = []

    for column in column_model.get(
        "columns",
        [],
    ):

        tributary_area = get_column_tributary_area(
            column
        )

        axial_load = (
            factored_area_load
            * tributary_area
            * number_of_floors
        )

        results.append({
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
                f"{float(inputs.get('column_width', 0.30)):.2f} m x "
                f"{float(inputs.get('column_depth', 0.30)):.2f} m"
            ),
            "status": "Preliminary axial screening",
        })

    result = {
        "columns": results,
        "count": len(results),
        "warning": (
            "This is axial-load screening only. "
            "Final column design must include moments, "
            "slenderness, biaxial interaction, seismic "
            "requirements and frame analysis."
        ),
    }

    st.session_state.column_design_model = result

    return result


# =========================================================
# DESIGN SUMMARY
# =========================================================

def build_design_summary():

    load_model = st.session_state.get(
        "load_model"
    ) or {}

    slab_model = st.session_state.get(
        "slab_model"
    ) or {}

    beam_model = st.session_state.get(
        "beam_design_model"
    ) or {}

    column_model = st.session_state.get(
        "column_design_model"
    ) or {}

    grid_model = st.session_state.get(
        "grid_model"
    ) or {}

    summary = {
        "grid_count": (
            len(grid_model.get("x_axis", [])),
            len(grid_model.get("y_axis", [])),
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
            .get("slab", {})
            .get(
                "service_load",
                0,
            )
        ),
        "factored_load": (
            load_model
            .get("slab", {})
            .get(
                "factored_gravity_load",
                0,
            )
        ),
        "engine_status": (
            "PRELIMINARY - ENGINEER VERIFICATION REQUIRED"
        ),
    }

    st.session_state.design_summary = summary

    return summary


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption("BUILD 11 — Structural Design Engine")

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
        "Engineer Review",
        "Reports",
    ],
    key="build11_navigation",
)

st.sidebar.divider()

if st.sidebar.button(
    "Reset Session",
    key="build11_reset",
):

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()


# =========================================================
# DASHBOARD
# =========================================================

if menu == "Dashboard":

    st.title("🏗️ RAZASTR")

    st.subheader(
        "Structural Engineering Automation Platform"
    )

    st.info(
        "BUILD 11 adds the Preliminary Structural Design Engine."
    )

    cols = st.columns(4)

    cols[0].metric(
        "Projects",
        len(st.session_state.projects),
    )

    cols[1].metric(
        "Grid Nodes",
        len(
            (
                st.session_state.get("grid_model")
                or {}
            ).get(
                "x_axis",
                [],
            )
        )
        * len(
            (
                st.session_state.get("grid_model")
                or {}
            ).get(
                "y_axis",
                [],
            )
        ),
    )

    cols[2].metric(
        "Beams",
        (
            st.session_state.get("beam_model")
            or {}
        ).get(
            "count",
            0,
        ),
    )

    cols[3].metric(
        "Columns",
        (
            st.session_state.get("column_model")
            or {}
        ).get(
            "count",
            0,
        ),
    )

    st.markdown("### BUILD 11 Pipeline")

    st.write(
        "Architecture → Grid → Columns → Beams → "
        "Loads → Slabs → Preliminary Beam Design → "
        "Preliminary Column Design → Engineer Review"
    )

    st.warning(
        "All BUILD 11 structural calculations are preliminary "
        "engineering screening calculations. Final design approval "
        "requires engineer verification and applicable IS code checks."
    )


# =========================================================
# PROJECTS
# =========================================================

elif menu == "Projects":

    st.title("📁 Projects")

    project_name = st.text_input(
        "New Project Name",
        key="build11_project_name",
    )

    if st.button(
        "Create Project",
        key="build11_create_project",
    ):

        if project_name.strip():

            project = create_project(
                project_name
            )

            st.success(
                f"Project created: {project['name']}"
            )

        else:

            st.warning(
                "Please enter project name."
            )

    st.divider()

    if st.session_state.projects:

        for project in st.session_state.projects:

            if not isinstance(project, dict):
                continue

            st.write(
                f"**{project.get('name', 'Untitled')}** "
                f"— {project.get('id', '')}"
            )

            if st.button(
                f"Open {project.get('name', 'Project')}",
                key=f"build11_open_{project.get('id', 'x')}",
            ):

                st.session_state.current_project = project.get(
                    "id"
                )

                st.rerun()

    else:

        st.info("No projects created yet.")


# =========================================================
# MATERIALS
# =========================================================

elif menu == "Materials":

    st.title("🧱 Material Database")

    material = st.session_state.material_data

    concrete = st.text_input(
        "Concrete Grade",
        value=material.get(
            "concrete_grade",
            "M25",
        ),
        key="build11_concrete_grade",
    )

    steel = st.text_input(
        "Steel Grade",
        value=material.get(
            "steel_grade",
            "Fe500",
        ),
        key="build11_steel_grade",
    )

    concrete_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=float(
            material.get(
                "concrete_unit_weight",
                25.0,
            )
        ),
        step=0.5,
        key="build11_concrete_weight",
    )

    if st.button(
        "Save Material Data",
        key="build11_save_material",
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

    st.title("🌍 Soil Database")

    soil = st.session_state.soil_data

    soil_type = st.text_input(
        "Soil Type",
        value=soil.get(
            "soil_type",
            "Medium Dense Soil",
        ),
        key="build11_soil_type",
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=float(
            soil.get(
                "safe_bearing_capacity",
                150.0,
            )
        ),
        step=5.0,
        key="build11_sbc",
    )

    foundation_depth = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        max_value=10.0,
        value=float(
            soil.get(
                "depth_of_foundation",
                1.5,
            )
        ),
        step=0.1,
        key="build11_foundation_depth",
    )

    if st.button(
        "Save Soil Data",
        key="build11_save_soil",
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

    st.title("📐 Architecture Plan Upload")

    uploaded = st.file_uploader(
        "Upload Architecture DXF",
        type=["dxf"],
        key="build11_architecture_upload",
    )

    if uploaded is not None:

        if st.button(
            "Process DXF",
            key="build11_process_dxf",
        ):

            result = process_dxf(
                uploaded
            )

            if result.get("success"):

                st.session_state.dxf_analysis_result = result

                st.session_state.architecture_files.append({
                    "filename": uploaded.name,
                    "path": result.get("path"),
                    "uploaded_at": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                })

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

    latest = latest_architecture_file()

    if latest:

        st.write(
            f"Current file: **{latest.get('filename')}**"
        )


# =========================================================
# DXF ANALYSIS
# =========================================================

elif menu == "DXF Analysis":

    st.title("🔍 DXF Analysis")

    result = st.session_state.get(
        "dxf_analysis_result"
    )

    if not result:

        st.info(
            "Upload and process a DXF first."
        )

    else:

        if result.get("success"):

            st.success(
                f"DXF: {result.get('filename', '')}"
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
                            "Entity": k,
                            "Count": v,
                        }
                        for k, v in counts.items()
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

    st.title("🧠 Architecture Detection")

    latest = latest_architecture_file()

    if not latest:

        st.info(
            "Upload a DXF first."
        )

    else:

        if st.button(
            "Detect Architecture",
            key="build11_detect_architecture",
        ):

            detection = detect_architecture_elements(
                latest.get("path")
            )

            st.session_state.architecture_detection_result = detection

            st.success(
                "Architecture detection completed."
            )

        result = st.session_state.get(
            "architecture_detection_result"
        )

        if result:

            st.dataframe(
                [
                    {
                        "Element": key,
                        "Count": value,
                    }
                    for key, value in result.items()
                ],
                width="stretch",
            )


# =========================================================
# STRUCTURAL MODEL
# =========================================================

elif menu == "Structural Model":

    st.title("🏢 Structural Model")

    if st.button(
        "Build Structural Model",
        key="build11_structural_model",
    ):

        model = build_structural_model()

        st.success(
            "Structural model created."
        )

    model = st.session_state.get(
        "structural_model"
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

    st.title("📏 Grid Engine")

    structural = st.session_state.get(
        "structural_model"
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
            key="build11_x_spacing",
        )

        y_spacing = c2.number_input(
            "Y Grid Spacing (m)",
            min_value=1.0,
            max_value=20.0,
            value=5.0,
            step=0.5,
            key="build11_y_spacing",
        )

        if st.button(
            "Generate Grid",
            key="build11_generate_grid",
        ):

            st.session_state.grid_model = build_grid_model(
                structural,
                x_spacing,
                y_spacing,
            )

            st.success(
                "Grid generated."
            )

        grid = st.session_state.get(
            "grid_model"
        )

        if grid:

            st.write(
                f"X grids: {grid.get('x_count', 0)}"
            )

            st.write(
                f"Y grids: {grid.get('y_count', 0)}"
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

    st.title("🧱 Column Engine")

    grid = st.session_state.get(
        "grid_model"
    )

    if not grid:

        st.warning(
            "Generate Grid first."
        )

    else:

        if st.button(
            "Generate Columns",
            key="build11_generate_columns",
        ):

            st.session_state.column_model = build_column_model(
                grid
            )

            st.success(
                "Columns generated."
            )

        model = st.session_state.get(
            "column_model"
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

    st.title("🔩 Beam Engine")

    grid = st.session_state.get(
        "grid_model"
    )

    if not grid:

        st.warning(
            "Generate Grid first."
        )

    else:

        if st.button(
            "Generate Beams",
            key="build11_generate_beams",
        ):

            st.session_state.beam_model = build_beam_model(
                grid
            )

            st.success(
                "Beams generated."
            )

        model = st.session_state.get(
            "beam_model"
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

    st.title("⚙️ BUILD 11 — Design Inputs")

    st.info(
        "These inputs are preliminary project loading/design assumptions. "
        "Verify actual architectural and project requirements."
    )

    inputs = st.session_state.design_inputs

    c1, c2 = st.columns(2)

    floor_finish = c1.number_input(
        "Floor Finish Load (kN/m²)",
        min_value=0.0,
        max_value=10.0,
        value=float(
            inputs.get(
                "floor_finish_load",
                1.0,
            )
        ),
        step=0.05,
        key="build11_floor_finish",
    )

    ceiling_services = c2.number_input(
        "Ceiling + Services Load (kN/m²)",
        min_value=0.0,
        max_value=5.0,
        value=float(
            inputs.get(
                "ceiling_services_load",
                0.25,
            )
        ),
        step=0.05,
        key="build11_ceiling_services",
    )

    live_load = c1.number_input(
        "Live Load (kN/m²)",
        min_value=0.0,
        max_value=20.0,
        value=float(
            inputs.get(
                "live_load",
                2.0,
            )
        ),
        step=0.25,
        key="build11_live_load",
    )

    wall_load = c2.number_input(
        "Wall Load (kN/m)",
        min_value=0.0,
        max_value=30.0,
        value=float(
            inputs.get(
                "wall_load",
                8.0,
            )
        ),
        step=0.5,
        key="build11_wall_load",
    )

    slab_thickness = c1.number_input(
        "Initial Slab Thickness (m)",
        min_value=0.075,
        max_value=0.300,
        value=float(
            inputs.get(
                "cover_slab_thickness",
                0.125,
            )
        ),
        step=0.005,
        key="build11_slab_thickness",
    )

    roof_live_load = c2.number_input(
        "Roof Live Load (kN/m²)",
        min_value=0.0,
        max_value=10.0,
        value=float(
            inputs.get(
                "roof_live_load",
                1.5,
            )
        ),
        step=0.25,
        key="build11_roof_live",
    )

    st.subheader("Preliminary Member Sizes")

    c1, c2 = st.columns(2)

    beam_width = c1.number_input(
        "Beam Width (m)",
        min_value=0.15,
        max_value=0.60,
        value=float(
            inputs.get(
                "beam_width",
                0.23,
            )
        ),
        step=0.01,
        key="build11_beam_width",
    )

    beam_depth = c2.number_input(
        "Beam Depth (m)",
        min_value=0.20,
        max_value=1.00,
        value=float(
            inputs.get(
                "beam_depth",
                0.45,
            )
        ),
        step=0.025,
        key="build11_beam_depth",
    )

    column_width = c1.number_input(
        "Column Width (m)",
        min_value=0.20,
        max_value=1.00,
        value=float(
            inputs.get(
                "column_width",
                0.30,
            )
        ),
        step=0.025,
        key="build11_column_width",
    )

    column_depth = c2.number_input(
        "Column Depth (m)",
        min_value=0.20,
        max_value=1.00,
        value=float(
            inputs.get(
                "column_depth",
                0.30,
            )
        ),
        step=0.025,
        key="build11_column_depth",
    )

    floors = st.number_input(
        "Number of Floors Considered",
        min_value=1,
        max_value=50,
        value=int(
            inputs.get(
                "number_of_floors",
                1,
            )
        ),
        step=1,
        key="build11_number_of_floors",
    )

    if st.button(
        "Save Design Inputs",
        key="build11_design_inputs_save",
    ):

        st.session_state.design_inputs = {
            "floor_finish_load": floor_finish,
            "ceiling_services_load": ceiling_services,
            "live_load": live_load,
            "wall_load": wall_load,
            "roof_live_load": roof_live_load,
            "cover_slab_thickness": slab_thickness,
            "beam_width": beam_width,
            "beam_depth": beam_depth,
            "column_width": column_width,
            "column_depth": column_depth,
            "unit_weight_rc": get_concrete_unit_weight(),
            "number_of_floors": floors,
        }

        st.success(
            "Design inputs saved."
        )


# =========================================================
# LOAD MODEL
# =========================================================

elif menu == "Load Model":

    st.title("⚖️ Load Model")

    if not st.session_state.get(
        "structural_model"
    ):

        st.warning(
            "Build Structural Model first."
        )

    else:

        if st.button(
            "Generate Load Model",
            key="build11_generate_loads",
        ):

            build_load_model()

            st.success(
                "Load model generated."
            )

        load_model = st.session_state.get(
            "load_model"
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

            st.subheader(
                "Factored Gravity Load"
            )

            st.metric(
                "1.5(DL + LL)",
                f"{slab.get('factored_gravity_load', 0):.3f} kN/m²",
            )

            st.write(
                f"Floor Area: "
                f"{load_model.get('floor_area', 0):.2f} m²"
            )

            st.write(
                f"Floors Considered: "
                f"{load_model.get('number_of_floors', 1)}"
            )

            st.write(
                f"Total Factored Gravity Load: "
                f"{load_model.get('total_factored_gravity_load', 0):.2f} kN"
            )

            combinations = st.session_state.get(
                "load_combination_model"
            )

            if combinations:

                st.subheader(
                    "Preliminary Load Combinations"
                )

                st.dataframe(
                    [
                        {
                            "Combination": key,
                            "Load": value,
                        }
                        for key, value in combinations.get(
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

    st.title("🧮 Slab Engine")

    if not st.session_state.get(
        "grid_model"
    ):

        st.warning(
            "Generate Grid first."
        )

    else:

        if st.button(
            "Generate Slab System",
            key="build11_generate_slabs",
        ):

            build_slab_model()

            st.success(
                "Slab system generated."
            )

        model = st.session_state.get(
            "slab_model"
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

            st.info(
                model.get(
                    "note",
                    "",
                )
            )


# =========================================================
# BEAM DESIGN
# =========================================================

elif menu == "Beam Design":

    st.title("🔩 Preliminary Beam Design")

    if not st.session_state.get(
        "beam_model"
    ):

        st.warning(
            "Generate Beam Model first."
        )

    else:

        if not st.session_state.get(
            "load_model"
        ):

            st.warning(
                "Generate Load Model first."
            )

        else:

            if st.button(
                "Run Beam Preliminary Design",
                key="build11_generate_beam_design",
            ):

                build_beam_design_model()

                st.success(
                    "Beam preliminary design completed."
                )

            result = st.session_state.get(
                "beam_design_model"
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

    st.title("🧱 Preliminary Column Design")

    if not st.session_state.get(
        "column_model"
    ):

        st.warning(
            "Generate Column Model first."
        )

    else:

        if not st.session_state.get(
            "load_model"
        ):

            st.warning(
                "Generate Load Model first."
            )

        else:

            if st.button(
                "Run Column Preliminary Design",
                key="build11_generate_column_design",
            ):

                build_column_design_model()

                st.success(
                    "Column preliminary design completed."
                )

            result = st.session_state.get(
                "column_design_model"
            )

            if result:

                st.dataframe(
                    result.get(
                        "columns",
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
# PRELIMINARY DESIGN
# =========================================================

elif menu == "Preliminary Design":

    st.title("📊 Preliminary Structural Design")

    st.info(
        "Run the engines in sequence to create the complete "
        "BUILD 11 preliminary design model."
    )

    if st.button(
        "Generate Complete Preliminary Design",
        key="build11_generate_summary",
    ):

        if not st.session_state.get(
            "structural_model"
        ):

            build_structural_model()

        if not st.session_state.get(
            "grid_model"
        ):

            st.session_state.grid_model = build_grid_model(
                st.session_state.structural_model,
                5.0,
                5.0,
            )

        if not st.session_state.get(
            "column_model"
        ):

            st.session_state.column_model = build_column_model(
                st.session_state.grid_model
            )

        if not st.session_state.get(
            "beam_model"
        ):

            st.session_state.beam_model = build_beam_model(
                st.session_state.grid_model
            )

        build_load_model()
        build_slab_model()
        build_beam_design_model()
        build_column_design_model()
        build_design_summary()

        st.success(
            "Complete BUILD 11 preliminary design generated."
        )

    summary = st.session_state.get(
        "design_summary"
    )

    if summary:

        st.subheader(
            "Design Summary"
        )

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

        st.write(
            f"Service Gravity Load: "
            f"{summary.get('service_load', 0):.3f} kN/m²"
        )

        st.write(
            f"Factored Gravity Load: "
            f"{summary.get('factored_load', 0):.3f} kN/m²"
        )

        st.error(
            summary.get(
                "engine_status",
                "",
            )
        )


# =========================================================
# ENGINEER REVIEW
# =========================================================

elif menu == "Engineer Review":

    st.title("👷 Engineer Review")

    st.warning(
        "AUTOMATED OUTPUT IS PRELIMINARY. "
        "ENGINEER VERIFICATION AND APPROVAL REQUIRED."
    )

    checks = [
        "Architecture plan verified",
        "Grid alignment verified",
        "Column locations verified",
        "Beam spans verified",
        "Slab classification verified",
        "Dead loads verified",
        "Live loads verified",
        "Load combinations verified",
        "Beam analysis/design verified",
        "Column interaction/slenderness verified",
        "Seismic requirements verified",
        "Foundation design verified",
        "Soil report verified",
        "Final structural drawings reviewed",
    ]

    for item in checks:

        st.checkbox(
            item,
            key=f"build11_review_{abs(hash(item))}",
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
        "• Project geotechnical report"
    )

    st.write(
        "• Actual structural analysis model"
    )


# =========================================================
# REPORTS
# =========================================================

elif menu == "Reports":

    st.title("📄 Reports")

    summary = st.session_state.get(
        "design_summary"
    )

    if not summary:

        st.info(
            "Generate Preliminary Design first."
        )

    else:

        report = {
            "application": "RAZASTR",
            "build": "BUILD 11",
            "generated_at": datetime.now().isoformat(),
            "status": "PRELIMINARY",
            "engineer_verification_required": True,
            "summary": summary,
            "materials": st.session_state.material_data,
            "soil": st.session_state.soil_data,
            "design_inputs": st.session_state.design_inputs,
            "load_model": st.session_state.load_model,
            "load_combinations": st.session_state.load_combination_model,
            "slab_model": st.session_state.slab_model,
            "beam_design": st.session_state.beam_design_model,
            "column_design": st.session_state.column_design_model,
        }

        st.json(report)

        report_text = json.dumps(
            report,
            indent=2,
            default=str,
        )

        st.download_button(
            "Download Preliminary Design JSON",
            data=report_text,
            file_name="RAZASTR_BUILD11_Preliminary_Design.json",
            mime="application/json",
            key="build11_download_report",
        )

        st.warning(
            "This report is a preliminary engineering output and "
            "must not be treated as final structural approval."
        )


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "RAZASTR BUILD 11 | Structural Design Engine | "
    "Preliminary engineering automation — engineer verification required"
)
