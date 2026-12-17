import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import io
import zipfile
import copy
import traceback


# ============================================================
# RAZASTR
# BUILD 21
# RUNTIME STABILITY + FULL REGRESSION FIX
# ============================================================

APP_VERSION = "BUILD 21 - RUNTIME STABILITY + FULL REGRESSION FIX"

DISCLAIMER = (
    "PRELIMINARY — ENGINEER VERIFICATION REQUIRED\n"
    "This package is not construction approval. Final structural design, "
    "drawings, BBS, BOQ, loads, analysis, code compliance, and site conditions "
    "must be verified and approved by a qualified structural engineer."
)

try:
    import ezdxf
    EZDXF_AVAILABLE = True
except Exception:
    ezdxf = None
    EZDXF_AVAILABLE = False

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    REPORTLAB_AVAILABLE = True
except Exception:
    canvas = None
    A4 = None
    mm = None
    REPORTLAB_AVAILABLE = False


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)


# ============================================================
# DEFAULT INPUTS
# ============================================================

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

DEFAULT_BBS_INPUTS = {
    "beam_main_dia": 16,
    "beam_stirrup_dia": 8,
    "beam_stirrup_spacing": 150,
    "column_main_dia": 16,
    "column_tie_dia": 8,
    "column_tie_spacing": 150,
    "slab_main_dia": 10,
    "slab_distribution_dia": 8,
    "slab_main_spacing": 150,
    "slab_distribution_spacing": 200,
    "stair_main_dia": 12,
    "stair_distribution_dia": 8,
    "stair_main_spacing": 150,
    "stair_distribution_spacing": 200,
    "footing_main_dia": 12,
    "footing_distribution_dia": 10,
    "footing_spacing": 150,
    "lap_length_factor": 50,
    "development_length_factor": 47,
    "clear_cover_beam": 0.025,
    "clear_cover_column": 0.040,
    "clear_cover_slab": 0.020,
    "clear_cover_stair": 0.020,
    "clear_cover_footing": 0.050,
}

DEFAULT_BOQ_INPUTS = {
    "concrete_rate": 7500.0,
    "steel_rate": 75000.0,
    "formwork_rate": 900.0,
    "excavation_rate": 350.0,
    "backfill_rate": 250.0,
    "masonry_rate": 8500.0,
}


# ============================================================
# SAFE HELPERS
# ============================================================

def safe_str(value, default=""):
    try:
        if value is None:
            return default
        return str(value)
    except Exception:
        return default


def safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        if isinstance(value, bool):
            return float(value)
        return float(value)
    except Exception:
        return default


def safe_int(value, default=0):
    try:
        return int(float(value))
    except Exception:
        return default


def safe_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {
            "true",
            "yes",
            "1",
            "approved",
            "pass",
        }
    return default


def ensure_dict(value):
    return value if isinstance(value, dict) else {}


def ensure_list(value):
    return value if isinstance(value, list) else []


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def unique_sorted(values, tolerance=1e-6):
    cleaned = []

    for value in ensure_list(values):
        number = safe_float(value, None)

        if number is None:
            continue

        if not math.isfinite(number):
            continue

        cleaned.append(number)

    cleaned.sort()

    result = []

    for value in cleaned:
        if not result or abs(value - result[-1]) > tolerance:
            result.append(value)

    return result


def round_up(value, step=0.1):
    if step <= 0:
        return value

    return math.ceil(value / step - 1e-9) * step


def steel_unit_weight(diameter_mm):
    d = safe_float(diameter_mm, 0.0)

    if d <= 0:
        return 0.0

    return d * d / 162.0


def grid_label(index):
    try:
        n = int(index)
    except Exception:
        n = 0

    n = max(0, n)

    result = ""

    while True:
        n, remainder = divmod(n, 26)
        result = chr(65 + remainder) + result

        if n == 0:
            break

        n -= 1

    return result


# ============================================================
# SESSION STATE
# ============================================================

def init_state():

    defaults = {
        "projects": [],
        "current_project_id": None,

        "material_data": {
            "concrete_grade": "M25",
            "steel_grade": "Fe500",
        },

        "soil_data": {
            "sbc": 150.0,
            "soil_type": "General",
        },

        "design_inputs": copy.deepcopy(DEFAULT_DESIGN_INPUTS),
        "foundation_inputs": copy.deepcopy(DEFAULT_FOUNDATION_INPUTS),
        "bbs_inputs": copy.deepcopy(DEFAULT_BBS_INPUTS),
        "boq_inputs": copy.deepcopy(DEFAULT_BOQ_INPUTS),

        "architecture_files": [],

        "dxf_analysis_result": {},
        "architecture_detection_result": {},

        "structural_model": {},
        "grid_model": {},
        "column_model": {},
        "beam_model": {},
        "load_model": {},
        "slab_model": {},
        "beam_design_model": {},
        "column_design_model": {},
        "stair_model": {},
        "foundation_model": {},
        "structural_drawing_model": {},
        "bbs_model": {},
        "boq_model": {},

        "engineer_review_data": {
            "engineer_name": "",
            "engineer_registration": "",
            "review_date": "",
            "status": "Pending Engineer Review",
            "remarks": "",
            "approve_structural_model": False,
            "approve_bbs": False,
            "approve_boq": False,
            "approve_drawings": False,
        },

        "engineer_review": {},

        "qa_model": {},
        "qa_history": [],
        "approval_history": [],
        "revision_history": [],

        "final_package": None,
        "final_package_validation": {},

        "generated_files": {},
        "sync_log": [],
        "last_error": "",

        "project_created": False,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = copy.deepcopy(value)

    sanitize_state()


def sanitize_state():

    dict_keys = [
        "material_data",
        "soil_data",
        "design_inputs",
        "foundation_inputs",
        "bbs_inputs",
        "boq_inputs",
        "dxf_analysis_result",
        "architecture_detection_result",
        "structural_model",
        "grid_model",
        "column_model",
        "beam_model",
        "load_model",
        "slab_model",
        "beam_design_model",
        "column_design_model",
        "stair_model",
        "foundation_model",
        "structural_drawing_model",
        "bbs_model",
        "boq_model",
        "engineer_review_data",
        "engineer_review",
        "qa_model",
        "final_package_validation",
        "generated_files",
    ]

    for key in dict_keys:
        if not isinstance(st.session_state.get(key), dict):
            st.session_state[key] = {}

    list_keys = [
        "projects",
        "architecture_files",
        "qa_history",
        "approval_history",
        "revision_history",
        "sync_log",
    ]

    for key in list_keys:
        if not isinstance(st.session_state.get(key), list):
            st.session_state[key] = []


# ============================================================
# PROJECT
# ============================================================

def get_current_project():

    project_id = st.session_state.get("current_project_id")

    for project in st.session_state.projects:

        if safe_str(project.get("id")) == safe_str(project_id):
            return project

    return None


def create_project(name):

    name = safe_str(name).strip()

    if not name:
        name = "RAZASTR PROJECT"

    project = {
        "id": f"PRJ-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        "name": name,
        "created_at": now_text(),
        "updated_at": now_text(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project_id = project["id"]
    st.session_state.project_created = True

    return project


def ensure_project():

    project = get_current_project()

    if project:
        return project

    return create_project("RAZASTR PROJECT")


# ============================================================
# FILE HANDLING
# ============================================================

def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    try:
        raw = uploaded_file.getvalue()

        suffix = os.path.splitext(
            safe_str(getattr(uploaded_file, "name", "upload.dxf"))
        )[1]

        if not suffix:
            suffix = ".dxf"

        tmp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        )

        tmp.write(raw)
        tmp.flush()
        tmp.close()

        metadata = {
            "name": safe_str(getattr(uploaded_file, "name", "uploaded_file")),
            "size": len(raw),
            "type": safe_str(
                getattr(uploaded_file, "type", "application/octet-stream")
            ),
            "path": tmp.name,
            "uploaded_at": now_text(),
        }

        return metadata

    except Exception as exc:
        st.session_state.last_error = str(exc)
        return None


def latest_architecture_file():

    files = st.session_state.architecture_files

    if not files:
        return None

    for item in reversed(files):

        if isinstance(item, dict):

            path = safe_str(item.get("path"))

            if path and os.path.exists(path):
                return item

    return None


# ============================================================
# DXF GEOMETRY
# ============================================================

def extract_dxf_geometry(path):

    result = {
        "available": False,
        "file_path": path,
        "entity_counts": {},
        "x_values": [],
        "y_values": [],
        "x_frequent": [],
        "y_frequent": [],
        "model_extents": {},
        "entities_processed": 0,
        "errors": [],
        "message": "",
    }

    if not path or not os.path.exists(path):

        result["message"] = "DXF file not found."

        return result

    if not EZDXF_AVAILABLE:

        result["message"] = "ezdxf is not available."

        return result

    x_values = []
    y_values = []

    try:

        doc = ezdxf.readfile(path)

        modelspace = doc.modelspace()

        for entity in modelspace:

            try:

                etype = safe_str(entity.dxftype(), "UNKNOWN")

                result["entity_counts"][etype] = (
                    result["entity_counts"].get(etype, 0) + 1
                )

                result["entities_processed"] += 1

                if etype == "LINE":

                    start = entity.dxf.start
                    end = entity.dxf.end

                    x_values.extend([
                        safe_float(start.x),
                        safe_float(end.x),
                    ])

                    y_values.extend([
                        safe_float(start.y),
                        safe_float(end.y),
                    ])

                elif etype == "LWPOLYLINE":

                    for point in entity.get_points():

                        if len(point) >= 2:

                            x_values.append(safe_float(point[0]))
                            y_values.append(safe_float(point[1]))

                elif etype == "POLYLINE":

                    for vertex in entity.vertices():

                        point = vertex.dxf.location

                        x_values.append(safe_float(point.x))
                        y_values.append(safe_float(point.y))

                elif etype == "INSERT":

                    point = entity.dxf.insert

                    x_values.append(safe_float(point.x))
                    y_values.append(safe_float(point.y))

                elif etype == "POINT":

                    point = entity.dxf.location

                    x_values.append(safe_float(point.x))
                    y_values.append(safe_float(point.y))

                elif etype in {"CIRCLE", "ARC"}:

                    point = entity.dxf.center

                    x_values.append(safe_float(point.x))
                    y_values.append(safe_float(point.y))

            except Exception as entity_error:

                if len(result["errors"]) < 25:
                    result["errors"].append(str(entity_error))

        x_values = [
            x for x in x_values
            if math.isfinite(x)
        ]

        y_values = [
            y for y in y_values
            if math.isfinite(y)
        ]

        result["x_values"] = x_values
        result["y_values"] = y_values

        if x_values and y_values:

            result["model_extents"] = {
                "min_x": min(x_values),
                "max_x": max(x_values),
                "min_y": min(y_values),
                "max_y": max(y_values),
            }

        result["x_frequent"] = coordinate_frequency(x_values)
        result["y_frequent"] = coordinate_frequency(y_values)

        result["available"] = True
        result["message"] = "DXF geometry extracted successfully."

    except Exception as exc:

        result["message"] = str(exc)

        if len(result["errors"]) < 25:
            result["errors"].append(str(exc))

    return result


def cluster_coordinates(values, tolerance=0.02):

    values = unique_sorted(values, tolerance=1e-9)

    clusters = []

    for value in values:

        if not clusters:

            clusters.append([value])
            continue

        current = clusters[-1]

        center = sum(current) / len(current)

        if abs(value - center) <= tolerance:
            current.append(value)
        else:
            clusters.append([value])

    return [
        sum(cluster) / len(cluster)
        for cluster in clusters
        if cluster
    ]


def coordinate_frequency(values, tolerance=0.02):

    values = ensure_list(values)

    if not values:
        return []

    clusters = cluster_coordinates(values, tolerance)

    result = []

    for center in clusters:

        count = sum(
            1
            for value in values
            if abs(safe_float(value) - center) <= tolerance
        )

        result.append({
            "coordinate": round(center, 4),
            "count": count,
        })

    result.sort(
        key=lambda item: item.get("count", 0),
        reverse=True,
    )

    return result


# ============================================================
# GRID
# ============================================================

def first_existing(data, keys, default=None):

    data = ensure_dict(data)

    for key in keys:

        if key in data and data[key] not in (None, "", []):
            return data[key]

    return default


def extract_xy_from_item(item):

    item = ensure_dict(item)

    x = first_existing(
        item,
        ["x", "X", "x_coord", "x_coordinate"],
        None,
    )

    y = first_existing(
        item,
        ["y", "Y", "y_coord", "y_coordinate"],
        None,
    )

    return (
        safe_float(x, None),
        safe_float(y, None),
    )


def extract_coordinates_from_model(model):

    model = ensure_dict(model)

    xs = []
    ys = []

    possible_lists = [
        model.get("columns"),
        model.get("column_data"),
        model.get("members"),
        model.get("items"),
        model.get("elements"),
    ]

    for items in possible_lists:

        if not isinstance(items, list):
            continue

        for item in items:

            x, y = extract_xy_from_item(item)

            if x is not None:
                xs.append(x)

            if y is not None:
                ys.append(y)

    return (
        unique_sorted(xs),
        unique_sorted(ys),
    )


def derive_grid_from_columns():

    xs, ys = extract_coordinates_from_model(
        st.session_state.column_model
    )

    if len(xs) >= 2 and len(ys) >= 2:

        return xs, ys

    xs, ys = extract_coordinates_from_model(
        st.session_state.structural_model
    )

    return xs, ys


def derive_grid_candidates_from_dxf():

    dxf = ensure_dict(
        st.session_state.dxf_analysis_result
    )

    xs = []
    ys = []

    for item in ensure_list(dxf.get("x_frequent")):

        coordinate = safe_float(
            item.get("coordinate"),
            None,
        )

        count = safe_int(
            item.get("count"),
            0,
        )

        if coordinate is not None and count >= 2:
            xs.append(coordinate)

    for item in ensure_list(dxf.get("y_frequent")):

        coordinate = safe_float(
            item.get("coordinate"),
            None,
        )

        count = safe_int(
            item.get("count"),
            0,
        )

        if coordinate is not None and count >= 2:
            ys.append(coordinate)

    if len(xs) < 2 or len(ys) < 2:

        xs = cluster_coordinates(
            dxf.get("x_values", [])
        )

        ys = cluster_coordinates(
            dxf.get("y_values", [])
        )

    return unique_sorted(xs), unique_sorted(ys)


def normalize_grid_model():

    grid = ensure_dict(
        st.session_state.grid_model
    )

    candidates_x = first_existing(
        grid,
        [
            "x_lines",
            "grid_x",
            "x_coordinates",
            "x_coords",
            "x_grid",
        ],
        [],
    )

    candidates_y = first_existing(
        grid,
        [
            "y_lines",
            "grid_y",
            "y_coordinates",
            "y_coords",
            "y_grid",
        ],
        [],
    )

    xs = unique_sorted(candidates_x)
    ys = unique_sorted(candidates_y)

    source = safe_str(
        grid.get("source"),
        "",
    )

    if len(xs) < 2 or len(ys) < 2:

        col_x, col_y = derive_grid_from_columns()

        if len(col_x) >= 2 and len(col_y) >= 2:

            xs = col_x
            ys = col_y
            source = "COLUMN / STRUCTURAL MODEL"

    if len(xs) < 2 or len(ys) < 2:

        dxf_x, dxf_y = derive_grid_candidates_from_dxf()

        if len(dxf_x) >= 2 and len(dxf_y) >= 2:

            xs = dxf_x
            ys = dxf_y
            source = "ACTUAL DXF GEOMETRY"

    if len(xs) < 2 or len(ys) < 2:

        detection = ensure_dict(
            st.session_state.architecture_detection_result
        )

        dx = first_existing(
            detection,
            ["x_lines", "x_coordinates", "grid_x"],
            [],
        )

        dy = first_existing(
            detection,
            ["y_lines", "y_coordinates", "grid_y"],
            [],
        )

        dx = unique_sorted(dx)
        dy = unique_sorted(dy)

        if len(dx) >= 2 and len(dy) >= 2:

            xs = dx
            ys = dy
            source = "ARCHITECTURE DETECTION"

    if len(xs) >= 2 and len(ys) >= 2:

        grid = {
            "x_lines": xs,
            "y_lines": ys,
            "x_coordinates": xs,
            "y_coordinates": ys,
            "grid_x": xs,
            "grid_y": ys,
            "x_count": len(xs),
            "y_count": len(ys),
            "x_labels": [
                grid_label(i)
                for i in range(len(xs))
            ],
            "y_labels": [
                str(i + 1)
                for i in range(len(ys))
            ],
            "x_spans": [
                round(xs[i + 1] - xs[i], 4)
                for i in range(len(xs) - 1)
            ],
            "y_spans": [
                round(ys[i + 1] - ys[i], 4)
                for i in range(len(ys) - 1)
            ],
            "source": source or "SYNCHRONIZED MODEL",
            "updated_at": now_text(),
        }

        st.session_state.grid_model = grid

    return st.session_state.grid_model


# ============================================================
# SLAB
# ============================================================

def build_slab_from_grid():

    grid = normalize_grid_model()

    xs = unique_sorted(
        grid.get("x_lines", [])
    )

    ys = unique_sorted(
        grid.get("y_lines", [])
    )

    if len(xs) < 2 or len(ys) < 2:

        return st.session_state.slab_model

    panels = []

    for ix in range(len(xs) - 1):

        for iy in range(len(ys) - 1):

            x1 = xs[ix]
            x2 = xs[ix + 1]
            y1 = ys[iy]
            y2 = ys[iy + 1]

            lx = abs(x2 - x1)
            ly = abs(y2 - y1)

            short_span = min(lx, ly)
            long_span = max(lx, ly)

            if short_span <= 0:
                continue

            ratio = long_span / short_span

            classification = (
                "ONE-WAY"
                if ratio >= 2.0
                else "TWO-WAY"
            )

            panels.append({
                "id": f"S{len(panels) + 1}",
                "x1": x1,
                "x2": x2,
                "y1": y1,
                "y2": y2,
                "Lx": lx,
                "Ly": ly,
                "short_span": short_span,
                "long_span": long_span,
                "aspect_ratio": ratio,
                "classification": classification,
                "preliminary_thickness": (
                    max(
                        0.125,
                        min(
                            0.200,
                            short_span / (
                                32.0
                                if classification == "ONE-WAY"
                                else 40.0
                            ),
                        ),
                    )
                ),
            })

    one_way = sum(
        1
        for panel in panels
        if panel.get("classification") == "ONE-WAY"
    )

    two_way = sum(
        1
        for panel in panels
        if panel.get("classification") == "TWO-WAY"
    )

    if one_way and two_way:
        overall = "MIXED ONE-WAY / TWO-WAY"
    elif one_way:
        overall = "ONE-WAY"
    elif two_way:
        overall = "TWO-WAY"
    else:
        overall = "NOT CLASSIFIED"

    st.session_state.slab_model = {
        "panels": panels,
        "count": len(panels),
        "one_way_count": one_way,
        "two_way_count": two_way,
        "classification": overall,
        "source": "GRID SYNCHRONIZATION",
        "updated_at": now_text(),
    }

    return st.session_state.slab_model


# ============================================================
# STRUCTURAL MODEL FALLBACK
# ============================================================

def build_structural_model_if_missing():

    grid = normalize_grid_model()

    xs = unique_sorted(grid.get("x_lines", []))
    ys = unique_sorted(grid.get("y_lines", []))

    model = ensure_dict(
        st.session_state.structural_model
    )

    columns = ensure_list(model.get("columns"))
    beams = ensure_list(model.get("beams"))

    if not columns and len(xs) >= 2 and len(ys) >= 2:

        columns = []

        for iy, y in enumerate(ys):

            for ix, x in enumerate(xs):

                columns.append({
                    "id": f"C{len(columns) + 1}",
                    "x": x,
                    "y": y,
                    "grid_x": grid_label(ix),
                    "grid_y": str(iy + 1),
                    "width": 0.30,
                    "depth": 0.30,
                })

    if not beams and len(xs) >= 2 and len(ys) >= 2:

        beams = []

        for iy, y in enumerate(ys):

            for ix in range(len(xs) - 1):

                beams.append({
                    "id": f"B{len(beams) + 1}",
                    "direction": "X",
                    "x1": xs[ix],
                    "x2": xs[ix + 1],
                    "y1": y,
                    "y2": y,
                    "span": abs(xs[ix + 1] - xs[ix]),
                    "width": 0.23,
                    "depth": 0.45,
                })

        for ix, x in enumerate(xs):

            for iy in range(len(ys) - 1):

                beams.append({
                    "id": f"B{len(beams) + 1}",
                    "direction": "Y",
                    "x1": x,
                    "x2": x,
                    "y1": ys[iy],
                    "y2": ys[iy + 1],
                    "span": abs(ys[iy + 1] - ys[iy]),
                    "width": 0.23,
                    "depth": 0.45,
                })

    model["columns"] = columns
    model["beams"] = beams
    model["slabs"] = ensure_list(
        model.get("slabs")
    )

    model["column_count"] = len(columns)
    model["beam_count"] = len(beams)

    st.session_state.structural_model = model

    st.session_state.column_model = {
        "columns": columns,
        "count": len(columns),
    }

    st.session_state.beam_model = {
        "beams": beams,
        "count": len(beams),
    }

    return model


# ============================================================
# LOAD + PRELIMINARY DESIGN
# ============================================================

def build_design_calculations():

    inputs = st.session_state.design_inputs
    model = build_structural_model_if_missing()

    thickness = safe_float(
        inputs.get("cover_slab_thickness"),
        0.125,
    )

    unit_weight = safe_float(
        inputs.get("unit_weight_rc"),
        25.0,
    )

    finish = safe_float(
        inputs.get("floor_finish_load"),
        1.0,
    )

    ceiling = safe_float(
        inputs.get("ceiling_services_load"),
        0.25,
    )

    live = safe_float(
        inputs.get("live_load"),
        2.0,
    )

    wall = safe_float(
        inputs.get("wall_load"),
        8.0,
    )

    slab_self = thickness * unit_weight
    dead_load = slab_self + finish + ceiling
    service_load = dead_load + live
    factored_load = 1.5 * service_load

    st.session_state.load_model = {
        "slab_self_weight": slab_self,
        "dead_load": dead_load,
        "live_load": live,
        "service_load": service_load,
        "factored_gravity_load": factored_load,
        "wall_load": wall,
        "load_combinations": {
            "1.5(DL+LL)": factored_load,
            "1.2(DL+LL)": 1.2 * service_load,
            "1.5DL+1.5LL": 1.5 * dead_load + 1.5 * live,
        },
        "source": "PRELIMINARY LOAD SCREENING",
    }

    beams = ensure_list(
        model.get("beams")
    )

    beam_results = []

    for beam in beams:

        span = safe_float(
            beam.get("span"),
            0.0,
        )

        if span <= 0:
            continue

        tributary_width = 0.5

        line_load = (
            dead_load * tributary_width
            + wall
            + safe_float(
                inputs.get("beam_depth"),
                0.45,
            )
            * safe_float(
                inputs.get("beam_width"),
                0.23,
            )
            * unit_weight
        )

        moment = line_load * span * span / 8.0
        shear = line_load * span / 2.0

        beam_results.append({
            "id": beam.get("id"),
            "span": span,
            "tributary_width": tributary_width,
            "line_load": line_load,
            "M_kNm": moment,
            "V_kN": shear,
        })

    st.session_state.beam_design_model = {
        "beams": beam_results,
        "count": len(beam_results),
        "status": "PRELIMINARY SCREENING",
    }

    columns = ensure_list(
        model.get("columns")
    )

    floors = safe_int(
        inputs.get("number_of_floors"),
        2,
    )

    column_results = []

    for column in columns:

        tributary_area = 0.5

        axial = (
            factored_load
            * tributary_area
            * max(1, floors)
        )

        column_results.append({
            "id": column.get("id"),
            "tributary_area": tributary_area,
            "preliminary_axial_kN": axial,
        })

    st.session_state.column_design_model = {
        "columns": column_results,
        "count": len(column_results),
        "status": "PRELIMINARY AXIAL SCREENING",
    }

    return st.session_state.load_model


# ============================================================
# FOUNDATION
# ============================================================

def normalize_foundation_model():

    inputs = st.session_state.foundation_inputs
    model = ensure_dict(
        st.session_state.foundation_model
    )

    sbc = safe_float(
        inputs.get("sbc"),
        150.0,
    )

    if sbc <= 0:
        sbc = 150.0

    min_size = safe_float(
        inputs.get("min_footing_size"),
        1.0,
    )

    max_size = safe_float(
        inputs.get("max_footing_size"),
        3.5,
    )

    columns = ensure_list(
        st.session_state.structural_model.get("columns")
    )

    if not columns:
        columns = ensure_list(
            st.session_state.column_model.get("columns")
        )

    footings = ensure_list(
        model.get("footings")
    )

    if not footings:

        footings = []

        for index, column in enumerate(columns):

            axial = safe_float(
                st.session_state.column_design_model
                .get("columns", [{}] * len(columns))[index]
                .get("preliminary_axial_kN")
                if index < len(
                    ensure_list(
                        st.session_state.column_design_model.get(
                            "columns"
                        )
                    )
                )
                else 100.0,
                100.0,
            )

            design_load = max(
                50.0,
                axial * safe_float(
                    inputs.get("load_factor"),
                    1.5,
                ),
            )

            area = design_load / sbc

            side = math.sqrt(
                max(area, 0.01)
            )

            side = round_up(
                side,
                0.10,
            )

            side = max(
                min_size,
                min(max_size, side),
            )

            actual_area = side * side
            pressure = design_load / actual_area

            footings.append({
                "id": f"F{index + 1}",
                "column_id": column.get(
                    "id",
                    f"C{index + 1}",
                ),
                "x": safe_float(
                    column.get("x"),
                    0.0,
                ),
                "y": safe_float(
                    column.get("y"),
                    0.0,
                ),
                "size_x": side,
                "size_y": side,
                "area": actual_area,
                "design_load": design_load,
                "soil_pressure": pressure,
                "sbc": sbc,
                "thickness": safe_float(
                    inputs.get("initial_thickness"),
                    0.45,
                ),
                "status": (
                    "PASS"
                    if pressure <= sbc
                    else "FAIL"
                ),
            })

    model = {
        "footings": footings,
        "count": len(footings),
        "sbc": sbc,
        "soil_pressure_max": max(
            [
                safe_float(
                    item.get("soil_pressure"),
                    0.0,
                )
                for item in footings
            ],
            default=0.0,
        ),
        "source": "PRELIMINARY FOUNDATION SCREENING",
        "updated_at": now_text(),
    }

    st.session_state.foundation_model = model

    return model


# ============================================================
# BBS
# ============================================================

def normalize_bbs_row(row, index):

    row = ensure_dict(row)

    diameter = safe_float(
        first_existing(
            row,
            ["diameter", "dia", "bar_diameter"],
            12,
        ),
        12,
    )

    total_length = safe_float(
        first_existing(
            row,
            ["total_length", "length"],
            0,
        ),
        0,
    )

    quantity = safe_int(
        first_existing(
            row,
            ["number_of_bars", "quantity", "qty"],
            1,
        ),
        1,
    )

    if quantity <= 0:
        quantity = 1

    unit_weight = steel_unit_weight(
        diameter
    )

    total_weight = (
        total_length
        * unit_weight
    )

    return {
        "mark": safe_str(
            row.get(
                "mark",
                f"BAR-{index + 1}",
            )
        ),
        "member_type": safe_str(
            row.get(
                "member_type",
                "Structural",
            )
        ),
        "member_id": safe_str(
            row.get("member_id", "")
        ),
        "diameter": diameter,
        "spacing": row.get(
            "spacing",
            "",
        ),
        "quantity": quantity,
        "cut_length": safe_float(
            row.get("cut_length"),
            0,
        ),
        "number_of_bars": quantity,
        "total_length": total_length,
        "unit_weight": unit_weight,
        "total_steel_weight": total_weight,
        "remarks": safe_str(
            row.get("remarks", "")
        ),
    }


def build_bbs_if_missing():

    existing = ensure_list(
        st.session_state.bbs_model.get("rows")
    )

    if existing:

        rows = [
            normalize_bbs_row(row, index)
            for index, row in enumerate(existing)
        ]

        st.session_state.bbs_model = {
            "rows": rows,
            "count": len(rows),
            "total_steel_weight": sum(
                safe_float(
                    row.get("total_steel_weight"),
                    0,
                )
                for row in rows
            ),
            "source": "NORMALIZED EXISTING BBS",
        }

        return st.session_state.bbs_model

    rows = []

    beams = ensure_list(
        st.session_state.structural_model.get("beams")
    )

    for beam in beams:

        span = safe_float(
            beam.get("span"),
            0,
        )

        if span <= 0:
            continue

        rows.append({
            "mark": f"BM-{len(rows) + 1}",
            "member_type": "BEAM",
            "member_id": beam.get("id"),
            "diameter": st.session_state.bbs_inputs[
                "beam_main_dia"
            ],
            "spacing": "",
            "quantity": 4,
            "cut_length": span + 0.8,
            "number_of_bars": 4,
            "total_length": (
                4 * (span + 0.8)
            ),
            "remarks": "PRELIMINARY BEAM MAIN BAR",
        })

    columns = ensure_list(
        st.session_state.structural_model.get("columns")
    )

    floors = max(
        1,
        safe_int(
            st.session_state.design_inputs.get(
                "number_of_floors"
            ),
            2,
        ),
    )

    for column in columns:

        rows.append({
            "mark": f"CM-{len(rows) + 1}",
            "member_type": "COLUMN",
            "member_id": column.get("id"),
            "diameter": st.session_state.bbs_inputs[
                "column_main_dia"
            ],
            "spacing": "",
            "quantity": 8,
            "cut_length": 3.2 * floors,
            "number_of_bars": 8,
            "total_length": 8 * 3.2 * floors,
            "remarks": "PRELIMINARY COLUMN MAIN BAR",
        })

    panels = ensure_list(
        st.session_state.slab_model.get("panels")
    )

    for panel in panels:

        short_span = safe_float(
            panel.get("short_span"),
            0,
        )

        long_span = safe_float(
            panel.get("long_span"),
            0,
        )

        if short_span <= 0:
            continue

        rows.append({
            "mark": f"SM-{len(rows) + 1}",
            "member_type": "SLAB",
            "member_id": panel.get("id"),
            "diameter": st.session_state.bbs_inputs[
                "slab_main_dia"
            ],
            "spacing": st.session_state.bbs_inputs[
                "slab_main_spacing"
            ],
            "quantity": 1,
            "cut_length": short_span,
            "number_of_bars": max(
                1,
                int(long_span * 1000 / 150) + 1,
            ),
            "total_length": (
                short_span
                * (
                    max(
                        1,
                        int(long_span * 1000 / 150) + 1,
                    )
                )
            ),
            "remarks": "PRELIMINARY SLAB MAIN BAR",
        })

    footings = ensure_list(
        st.session_state.foundation_model.get("footings")
    )

    for footing in footings:

        size = safe_float(
            footing.get("size_x"),
            0,
        )

        if size <= 0:
            continue

        count = max(
            1,
            int(size * 1000 / 150) + 1,
        )

        rows.append({
            "mark": f"FM-{len(rows) + 1}",
            "member_type": "FOOTING",
            "member_id": footing.get("id"),
            "diameter": st.session_state.bbs_inputs[
                "footing_main_dia"
            ],
            "spacing": st.session_state.bbs_inputs[
                "footing_spacing"
            ],
            "quantity": 1,
            "cut_length": size,
            "number_of_bars": count,
            "total_length": size * count,
            "remarks": "PRELIMINARY FOOTING MAIN BAR",
        })

    normalized = [
        normalize_bbs_row(row, index)
        for index, row in enumerate(rows)
    ]

    total_weight = sum(
        safe_float(
            row.get("total_steel_weight"),
            0,
        )
        for row in normalized
    )

    st.session_state.bbs_model = {
        "rows": normalized,
        "count": len(normalized),
        "total_steel_weight": total_weight,
        "source": "PRELIMINARY BBS FALLBACK",
        "updated_at": now_text(),
    }

    return st.session_state.bbs_model


# ============================================================
# BOQ
# ============================================================

def calculate_concrete_quantity():

    model = st.session_state.structural_model

    total = 0.0

    for beam in ensure_list(
        model.get("beams")
    ):

        span = safe_float(
            beam.get("span"),
            0,
        )

        width = safe_float(
            beam.get("width"),
            0.23,
        )

        depth = safe_float(
            beam.get("depth"),
            0.45,
        )

        total += span * width * depth

    for column in ensure_list(
        model.get("columns")
    ):

        width = safe_float(
            column.get("width"),
            0.30,
        )

        depth = safe_float(
            column.get("depth"),
            0.30,
        )

        floors = max(
            1,
            safe_int(
                st.session_state.design_inputs.get(
                    "number_of_floors"
                ),
                2,
            ),
        )

        total += width * depth * 3.2 * floors

    for panel in ensure_list(
        st.session_state.slab_model.get("panels")
    ):

        lx = safe_float(
            panel.get("Lx"),
            0,
        )

        ly = safe_float(
            panel.get("Ly"),
            0,
        )

        thickness = safe_float(
            panel.get("preliminary_thickness"),
            0.125,
        )

        total += lx * ly * thickness

    for footing in ensure_list(
        st.session_state.foundation_model.get("footings")
    ):

        sx = safe_float(
            footing.get("size_x"),
            0,
        )

        sy = safe_float(
            footing.get("size_y"),
            0,
        )

        thickness = safe_float(
            footing.get("thickness"),
            0.45,
        )

        total += sx * sy * thickness

    return total


def normalize_boq_model():

    concrete = calculate_concrete_quantity()

    bbs_weight = safe_float(
        st.session_state.bbs_model.get(
            "total_steel_weight"
        ),
        0,
    )

    formwork = max(
        0.0,
        concrete * 5.0,
    )

    excavation = (
        len(
            ensure_list(
                st.session_state.foundation_model.get(
                    "footings"
                )
            )
        )
        * 2.5
        * 2.5
        * 1.5
    )

    backfill = excavation * 0.70

    rates = st.session_state.boq_inputs

    items = [
        {
            "code": "BOQ-01",
            "description": "RCC / Concrete",
            "unit": "m3",
            "quantity": concrete,
            "rate": safe_float(
                rates.get("concrete_rate"),
                7500,
            ),
        },
        {
            "code": "BOQ-02",
            "description": "Reinforcement Steel",
            "unit": "kg",
            "quantity": bbs_weight,
            "rate": safe_float(
                rates.get("steel_rate"),
                75000,
            ) / 1000.0,
        },
        {
            "code": "BOQ-03",
            "description": "Formwork",
            "unit": "m2",
            "quantity": formwork,
            "rate": safe_float(
                rates.get("formwork_rate"),
                900,
            ),
        },
        {
            "code": "BOQ-04",
            "description": "Excavation",
            "unit": "m3",
            "quantity": excavation,
            "rate": safe_float(
                rates.get("excavation_rate"),
                350,
            ),
        },
        {
            "code": "BOQ-05",
            "description": "Backfilling",
            "unit": "m3",
            "quantity": backfill,
            "rate": safe_float(
                rates.get("backfill_rate"),
                250,
            ),
        },
    ]

    for item in items:

        item["amount"] = (
            safe_float(item["quantity"])
            * safe_float(item["rate"])
        )

    total = sum(
        safe_float(item.get("amount"))
        for item in items
    )

    st.session_state.boq_model = {
        "items": items,
        "count": len(items),
        "total_estimated_cost": total,
        "steel_source": "BBS SINGLE SOURCE OF TRUTH",
        "updated_at": now_text(),
    }

    return st.session_state.boq_model


# ============================================================
# STRUCTURAL DRAWING MODEL
# ============================================================

def normalize_drawing_model():

    grid = normalize_grid_model()

    sheets = [
        {
            "sheet": "S-01",
            "title": "COLUMN & GRID LAYOUT",
        },
        {
            "sheet": "S-02",
            "title": "BEAM LAYOUT",
        },
        {
            "sheet": "S-03",
            "title": "SLAB LAYOUT",
        },
        {
            "sheet": "S-04",
            "title": "FOUNDATION LAYOUT",
        },
        {
            "sheet": "S-05",
            "title": "STAIR STRUCTURAL LAYOUT",
        },
    ]

    drawing = ensure_dict(
        st.session_state.structural_drawing_model
    )

    existing = ensure_list(
        drawing.get("sheets")
    )

    if existing:
        sheets = existing

    st.session_state.structural_drawing_model = {
        "sheets": sheets,
        "sheet_count": len(sheets),
        "grid": grid,
        "notes": [
            "PRELIMINARY — ENGINEER VERIFICATION REQUIRED",
            "Final dimensions and reinforcement to be verified.",
            "Refer applicable IS codes.",
        ],
        "updated_at": now_text(),
    }

    return st.session_state.structural_drawing_model


# ============================================================
# FULL SYNCHRONIZATION
# ============================================================

def sync_structural_data():

    logs = []

    try:

        latest = latest_architecture_file()

        if latest:

            dxf_result = extract_dxf_geometry(
                latest.get("path")
            )

            st.session_state.dxf_analysis_result = dxf_result

            logs.append(
                "DXF geometry synchronized."
            )

        normalize_grid_model()
        logs.append("Grid synchronized.")

        build_structural_model_if_missing()
        logs.append("Structural model checked.")

        build_slab_from_grid()
        logs.append("Slab classification synchronized.")

        build_design_calculations()
        logs.append("Load/design screening synchronized.")

        normalize_foundation_model()
        logs.append("Foundation synchronized.")

        build_bbs_if_missing()
        logs.append("BBS synchronized.")

        normalize_boq_model()
        logs.append("BOQ synchronized.")

        normalize_drawing_model()
        logs.append("Drawing model synchronized.")

        st.session_state.sync_log.append({
            "timestamp": now_text(),
            "status": "PASS",
            "steps": logs,
        })

        return True, logs

    except Exception as exc:

        st.session_state.sync_log.append({
            "timestamp": now_text(),
            "status": "ERROR",
            "message": str(exc),
        })

        st.session_state.last_error = str(exc)

        return False, [
            f"Synchronization error: {exc}"
        ]


# ============================================================
# QA
# ============================================================

def qa_issue(
    severity,
    category,
    item,
    message,
    details="",
):

    return {
        "severity": severity,
        "category": category,
        "item": item,
        "message": message,
        "details": details,
    }


def run_full_qa():

    issues = []

    grid = normalize_grid_model()
    slab = build_slab_from_grid()
    foundation = normalize_foundation_model()
    bbs = build_bbs_if_missing()
    boq = normalize_boq_model()
    drawing = normalize_drawing_model()

    xs = unique_sorted(
        grid.get("x_lines", [])
    )

    ys = unique_sorted(
        grid.get("y_lines", [])
    )

    if len(xs) < 2:

        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_X",
                "Insufficient X grid lines.",
                "At least 2 actual X coordinates are required.",
            )
        )
    else:

        issues.append(
            qa_issue(
                "PASS",
                "GRID",
                "GRID_X",
                "X grid lines available.",
            )
        )

    if len(ys) < 2:

        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_Y",
                "Insufficient Y grid lines.",
                "At least 2 actual Y coordinates are required.",
            )
        )
    else:

        issues.append(
            qa_issue(
                "PASS",
                "GRID",
                "GRID_Y",
                "Y grid lines available.",
            )
        )

    classification = safe_str(
        slab.get("classification")
    )

    if not classification or classification == "NOT CLASSIFIED":

        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab system classification missing.",
                "No one-way/two-way classification was generated.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "SLAB",
                "CLASSIFICATION",
                f"Slab classification: {classification}.",
            )
        )

    sbc = safe_float(
        foundation.get("sbc"),
        0,
    )

    if sbc <= 0:

        issues.append(
            qa_issue(
                "CRITICAL",
                "FOUNDATION",
                "SBC",
                "Foundation SBC invalid.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "FOUNDATION",
                "SBC",
                f"SBC = {sbc:.2f} kPa.",
            )
        )

    max_pressure = safe_float(
        foundation.get("soil_pressure_max"),
        0,
    )

    if max_pressure > sbc and sbc > 0:

        issues.append(
            qa_issue(
                "CRITICAL",
                "FOUNDATION",
                "SOIL PRESSURE",
                "Foundation soil pressure exceeds SBC.",
                f"Maximum pressure {max_pressure:.2f} kPa > SBC {sbc:.2f} kPa.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "FOUNDATION",
                "SOIL PRESSURE",
                "Foundation pressure within preliminary SBC.",
            )
        )

    structural = ensure_dict(
        st.session_state.structural_model
    )

    columns = ensure_list(
        structural.get("columns")
    )

    beams = ensure_list(
        structural.get("beams")
    )

    if not columns:

        issues.append(
            qa_issue(
                "CRITICAL",
                "MODEL",
                "COLUMNS",
                "No structural columns found.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "MODEL",
                "COLUMNS",
                f"{len(columns)} columns available.",
            )
        )

    if not beams:

        issues.append(
            qa_issue(
                "CRITICAL",
                "MODEL",
                "BEAMS",
                "No structural beams found.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "MODEL",
                "BEAMS",
                f"{len(beams)} beams available.",
            )
        )

    bbs_rows = ensure_list(
        bbs.get("rows")
    )

    if not bbs_rows:

        issues.append(
            qa_issue(
                "CRITICAL",
                "BBS",
                "BBS_ROWS",
                "BBS schedule is empty.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "BBS",
                "BBS_ROWS",
                f"{len(bbs_rows)} BBS rows available.",
            )
        )

    boq_items = ensure_list(
        boq.get("items")
    )

    if not boq_items:

        issues.append(
            qa_issue(
                "CRITICAL",
                "BOQ",
                "BOQ_ITEMS",
                "BOQ is empty.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "BOQ",
                "BOQ_ITEMS",
                f"{len(boq_items)} BOQ items available.",
            )
        )

    bbs_weight = safe_float(
        bbs.get("total_steel_weight"),
        0,
    )

    boq_steel = sum(
        safe_float(
            item.get("quantity"),
            0,
        )
        for item in boq_items
        if "steel" in safe_str(
            item.get("description")
        ).lower()
    )

    if bbs_weight > 0:

        difference = abs(
            boq_steel - bbs_weight
        ) / bbs_weight

        if difference > 0.01:

            issues.append(
                qa_issue(
                    "CRITICAL",
                    "BBS-BOQ",
                    "STEEL",
                    "BBS/BOQ steel mismatch.",
                    (
                        f"BBS={bbs_weight:.2f} kg, "
                        f"BOQ={boq_steel:.2f} kg."
                    ),
                )
            )

        else:

            issues.append(
                qa_issue(
                    "PASS",
                    "BBS-BOQ",
                    "STEEL",
                    "BBS and BOQ steel synchronized.",
                )
            )

    sheets = ensure_list(
        drawing.get("sheets")
    )

    if not sheets:

        issues.append(
            qa_issue(
                "CRITICAL",
                "DRAWING",
                "SHEETS",
                "Structural drawing sheets missing.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "DRAWING",
                "SHEETS",
                f"{len(sheets)} structural sheets available.",
            )
        )

    concrete = safe_str(
        st.session_state.material_data.get(
            "concrete_grade"
        )
    )

    steel = safe_str(
        st.session_state.material_data.get(
            "steel_grade"
        )
    )

    if not concrete or not steel:

        issues.append(
            qa_issue(
                "WARNING",
                "MATERIAL",
                "GRADES",
                "Material grades incomplete.",
            )
        )

    else:

        issues.append(
            qa_issue(
                "PASS",
                "MATERIAL",
                "GRADES",
                f"{concrete} / {steel}.",
            )
        )

    critical = sum(
        1
        for item in issues
        if item["severity"] == "CRITICAL"
    )

    warnings = sum(
        1
        for item in issues
        if item["severity"] == "WARNING"
    )

    passes = sum(
        1
        for item in issues
        if item["severity"] == "PASS"
    )

    if critical:
        overall = "BLOCKED — CRITICAL ISSUES"
    elif warnings:
        overall = "CONDITIONAL — REVIEW WARNINGS"
    else:
        overall = "PASS — NO AUTOMATED QA WARNINGS"

    qa = {
        "timestamp": now_text(),
        "app_version": APP_VERSION,
        "overall": overall,
        "critical_count": critical,
        "warning_count": warnings,
        "pass_count": passes,
        "issues": issues,
    }

    st.session_state.qa_model = qa
    st.session_state.qa_history.append(
        copy.deepcopy(qa)
    )

    return qa


# ============================================================
# FINAL PACKAGE VALIDATION
# ============================================================

def validate_final_package():

    qa = ensure_dict(
        st.session_state.qa_model
    )

    review = ensure_dict(
        st.session_state.engineer_review_data
    )

    grid = normalize_grid_model()
    slab = build_slab_from_grid()
    foundation = normalize_foundation_model()
    bbs = build_bbs_if_missing()
    boq = normalize_boq_model()
    drawing = normalize_drawing_model()

    checks = []

    checks.append((
        "QA CRITICAL COUNT = 0",
        safe_int(
            qa.get("critical_count"),
            999,
        ) == 0,
    ))

    checks.append((
        "X GRID >= 2",
        len(
            unique_sorted(
                grid.get("x_lines", [])
            )
        ) >= 2,
    ))

    checks.append((
        "Y GRID >= 2",
        len(
            unique_sorted(
                grid.get("y_lines", [])
            )
        ) >= 2,
    ))

    checks.append((
        "SLAB CLASSIFICATION",
        bool(
            safe_str(
                slab.get("classification")
            )
            and safe_str(
                slab.get("classification")
            ) != "NOT CLASSIFIED"
        ),
    ))

    checks.append((
        "FOUNDATION SBC",
        safe_float(
            foundation.get("sbc"),
            0,
        ) > 0,
    ))

    checks.append((
        "BBS ROWS",
        len(
            ensure_list(
                bbs.get("rows")
            )
        ) > 0,
    ))

    checks.append((
        "BOQ ITEMS",
        len(
            ensure_list(
                boq.get("items")
            )
        ) > 0,
    ))

    checks.append((
        "DRAWING SHEETS",
        len(
            ensure_list(
                drawing.get("sheets")
            )
        ) > 0,
    ))

    checks.append((
        "ENGINEER NAME",
        bool(
            safe_str(
                review.get("engineer_name")
            ).strip()
        ),
    ))

    checks.append((
        "ENGINEER REGISTRATION",
        bool(
            safe_str(
                review.get("engineer_registration")
            ).strip()
        ),
    ))

    failed = [
        name
        for name, status in checks
        if not status
    ]

    result = {
        "timestamp": now_text(),
        "passed": not failed,
        "checks": [
            {
                "check": name,
                "passed": status,
            }
            for name, status in checks
        ],
        "failed_checks": failed,
    }

    st.session_state.final_package_validation = result

    return result


def approval_gate_passed():

    validation = validate_final_package()

    review = ensure_dict(
        st.session_state.engineer_review_data
    )

    if not validation.get("passed"):
        return False

    if (
        safe_str(
            review.get("status")
        )
        != "Reviewed - Approved for Further Documentation"
    ):
        return False

    required = [
        "approve_structural_model",
        "approve_bbs",
        "approve_boq",
        "approve_drawings",
    ]

    for key in required:

        if not safe_bool(
            review.get(key),
            False,
        ):
            return False

    return True


# ============================================================
# REVISION
# ============================================================

def create_revision(reason):

    reason = safe_str(
        reason,
        "General revision",
    ).strip()

    if not reason:
        reason = "General revision"

    number = (
        len(
            st.session_state.revision_history
        )
        + 1
    )

    revision = {
        "revision": f"REV-{number:02d}",
        "reason": reason,
        "timestamp": now_text(),
    }

    st.session_state.revision_history.append(
        revision
    )

    st.session_state.final_package = None
    st.session_state.final_package_validation = {}

    return revision


# ============================================================
# STRUCTURAL DXF EXPORT
# ============================================================

def generate_structural_dxf():

    if not EZDXF_AVAILABLE:

        return None, "ezdxf unavailable."

    try:

        doc = ezdxf.new("R2018")

        layers = [
            "GRID",
            "COLUMN",
            "BEAM",
            "SLAB",
            "FOUNDATION",
            "TEXT",
            "DIM",
        ]

        for layer in layers:

            if layer not in doc.layers:
                doc.layers.add(layer)

        msp = doc.modelspace()

        grid = normalize_grid_model()

        xs = unique_sorted(
            grid.get("x_lines", [])
        )

        ys = unique_sorted(
            grid.get("y_lines", [])
        )

        for index, x in enumerate(xs):

            if len(ys) >= 2:

                msp.add_line(
                    (x, ys[0]),
                    (x, ys[-1]),
                    dxfattribs={
                        "layer": "GRID"
                    },
                )

                msp.add_text(
                    f"GRID {grid_label(index)}",
                    dxfattribs={
                        "layer": "TEXT",
                        "height": 0.20,
                    },
                ).set_placement(
                    (x, ys[-1] + 0.30)
                )

        for index, y in enumerate(ys):

            if len(xs) >= 2:

                msp.add_line(
                    (xs[0], y),
                    (xs[-1], y),
                    dxfattribs={
                        "layer": "GRID"
                    },
                )

                msp.add_text(
                    f"GRID {index + 1}",
                    dxfattribs={
                        "layer": "TEXT",
                        "height": 0.20,
                    },
                ).set_placement(
                    (xs[-1] + 0.30, y)
                )

        structural = st.session_state.structural_model

        for column in ensure_list(
            structural.get("columns")
        ):

            x = safe_float(
                column.get("x"),
                0,
            )

            y = safe_float(
                column.get("y"),
                0,
            )

            width = safe_float(
                column.get("width"),
                0.30,
            )

            depth = safe_float(
                column.get("depth"),
                0.30,
            )

            points = [
                (x - width / 2, y - depth / 2),
                (x + width / 2, y - depth / 2),
                (x + width / 2, y + depth / 2),
                (x - width / 2, y + depth / 2),
            ]

            msp.add_lwpolyline(
                points,
                close=True,
                dxfattribs={
                    "layer": "COLUMN"
                },
            )

            msp.add_text(
                safe_str(
                    column.get("id"),
                    "C",
                ),
                dxfattribs={
                    "layer": "TEXT",
                    "height": 0.15,
                },
            ).set_placement(
                (x, y)
            )

        for beam in ensure_list(
            structural.get("beams")
        ):

            x1 = safe_float(
                beam.get("x1"),
                0,
            )

            y1 = safe_float(
                beam.get("y1"),
                0,
            )

            x2 = safe_float(
                beam.get("x2"),
                0,
            )

            y2 = safe_float(
                beam.get("y2"),
                0,
            )

            msp.add_line(
                (x1, y1),
                (x2, y2),
                dxfattribs={
                    "layer": "BEAM"
                },
            )

            msp.add_text(
                safe_str(
                    beam.get("id"),
                    "B",
                ),
                dxfattribs={
                    "layer": "TEXT",
                    "height": 0.12,
                },
            ).set_placement(
                (
                    (x1 + x2) / 2,
                    (y1 + y2) / 2,
                )
            )

        for panel in ensure_list(
            st.session_state.slab_model.get("panels")
        ):

            x1 = safe_float(
                panel.get("x1"),
                0,
            )

            x2 = safe_float(
                panel.get("x2"),
                0,
            )

            y1 = safe_float(
                panel.get("y1"),
                0,
            )

            y2 = safe_float(
                panel.get("y2"),
                0,
            )

            msp.add_lwpolyline(
                [
                    (x1, y1),
                    (x2, y1),
                    (x2, y2),
                    (x1, y2),
                ],
                close=True,
                dxfattribs={
                    "layer": "SLAB"
                },
            )

            msp.add_text(
                safe_str(
                    panel.get("id"),
                    "S",
                ),
                dxfattribs={
                    "layer": "TEXT",
                    "height": 0.12,
                },
            ).set_placement(
                (
                    (x1 + x2) / 2,
                    (y1 + y2) / 2,
                )
            )

        for footing in ensure_list(
            st.session_state.foundation_model.get(
                "footings"
            )
        ):

            x = safe_float(
                footing.get("x"),
                0,
            )

            y = safe_float(
                footing.get("y"),
                0,
            )

            sx = safe_float(
                footing.get("size_x"),
                1,
            )

            sy = safe_float(
                footing.get("size_y"),
                sx,
            )

            msp.add_lwpolyline(
                [
                    (x - sx / 2, y - sy / 2),
                    (x + sx / 2, y - sy / 2),
                    (x + sx / 2, y + sy / 2),
                    (x - sx / 2, y + sy / 2),
                ],
                close=True,
                dxfattribs={
                    "layer": "FOUNDATION"
                },
            )

            msp.add_text(
                safe_str(
                    footing.get("id"),
                    "F",
                ),
                dxfattribs={
                    "layer": "TEXT",
                    "height": 0.15,
                },
            ).set_placement(
                (x, y)
            )

        buffer = io.StringIO()
        doc.write(buffer)

        return (
            buffer.getvalue().encode(
                "utf-8"
            ),
            "Structural DXF generated.",
        )

    except Exception as exc:

        return None, str(exc)


# ============================================================
# PDF
# ============================================================

def generate_pdf_report():

    if not REPORTLAB_AVAILABLE:

        return None

    buffer = io.BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=A4,
    )

    width, height = A4

    y = height - 20 * mm

    def line(text, size=9):

        nonlocal y

        pdf.setFont(
            "Helvetica",
            size,
        )

        pdf.drawString(
            15 * mm,
            y,
            safe_str(text)[:115],
        )

        y -= 5 * mm

        if y < 20 * mm:

            pdf.showPage()

            y = height - 20 * mm

    line("RAZASTR - STRUCTURAL ENGINEERING PACKAGE", 14)
    line(APP_VERSION, 10)
    line("")
    line(DISCLAIMER, 8)

    qa = st.session_state.qa_model

    line("")
    line(
        f"QA STATUS: {qa.get('overall', 'NOT RUN')}",
        10,
    )

    line(
        f"Critical: {qa.get('critical_count', 0)}"
    )

    line(
        f"Warnings: {qa.get('warning_count', 0)}"
    )

    line(
        f"Pass: {qa.get('pass_count', 0)}"
    )

    line("")

    grid = st.session_state.grid_model

    line(
        f"X Grid Count: {len(ensure_list(grid.get('x_lines')))}"
    )

    line(
        f"Y Grid Count: {len(ensure_list(grid.get('y_lines')))}"
    )

    slab = st.session_state.slab_model

    line(
        f"Slab Classification: {slab.get('classification', 'N/A')}"
    )

    foundation = st.session_state.foundation_model

    line(
        f"SBC: {safe_float(foundation.get('sbc')):.2f} kPa"
    )

    bbs = st.session_state.bbs_model

    line(
        f"Steel Weight: {safe_float(bbs.get('total_steel_weight')):.2f} kg"
    )

    boq = st.session_state.boq_model

    line(
        f"Estimated BOQ: Rs. {safe_float(boq.get('total_estimated_cost')):,.2f}"
    )

    review = st.session_state.engineer_review_data

    line("")
    line(
        f"Engineer: {review.get('engineer_name', '')}"
    )

    line(
        f"Registration: {review.get('engineer_registration', '')}"
    )

    line(
        f"Review Status: {review.get('status', '')}"
    )

    line("")
    line(
        "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION",
        10,
    )

    pdf.save()

    buffer.seek(0)

    return buffer.getvalue()


# ============================================================
# FINAL PACKAGE
# ============================================================

def build_final_package():

    if not approval_gate_passed():

        return None

    structural_dxf, dxf_message = (
        generate_structural_dxf()
    )

    pdf_bytes = generate_pdf_report()

    package = {
        "app_version": APP_VERSION,
        "generated_at": now_text(),
        "status": "PRELIMINARY — ENGINEER VERIFIED",
        "construction_status": (
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION"
        ),
        "disclaimer": DISCLAIMER,

        "project": ensure_project(),

        "grid": st.session_state.grid_model,
        "slab": st.session_state.slab_model,
        "structural_model": st.session_state.structural_model,
        "load_model": st.session_state.load_model,
        "beam_design": st.session_state.beam_design_model,
        "column_design": st.session_state.column_design_model,
        "foundation": st.session_state.foundation_model,

        "bbs": st.session_state.bbs_model,
        "boq": st.session_state.boq_model,
        "drawings": st.session_state.structural_drawing_model,

        "qa": st.session_state.qa_model,
        "engineer_review": st.session_state.engineer_review_data,

        "approval_history": st.session_state.approval_history,
        "revision_history": st.session_state.revision_history,

        "source_files": st.session_state.architecture_files,

        "dxf_generation": dxf_message,
    }

    st.session_state.final_package = package

    generated = {
        "json": json.dumps(
            package,
            indent=2,
            default=str,
        ).encode("utf-8"),
        "dxf": structural_dxf,
        "pdf": pdf_bytes,
    }

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(
        zip_buffer,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as archive:

        archive.writestr(
            "RAZASTR_FINAL_PACKAGE.json",
            generated["json"],
        )

        archive.writestr(
            "DISCLAIMER.txt",
            DISCLAIMER,
        )

        archive.writestr(
            "QA_REPORT.json",
            json.dumps(
                st.session_state.qa_model,
                indent=2,
                default=str,
            ),
        )

        archive.writestr(
            "ENGINEER_REVIEW.json",
            json.dumps(
                st.session_state.engineer_review_data,
                indent=2,
                default=str,
            ),
        )

        archive.writestr(
            "APPROVAL_HISTORY.json",
            json.dumps(
                st.session_state.approval_history,
                indent=2,
                default=str,
            ),
        )

        archive.writestr(
            "REVISION_HISTORY.json",
            json.dumps(
                st.session_state.revision_history,
                indent=2,
                default=str,
            ),
        )

        archive.writestr(
            "BBS.json",
            json.dumps(
                st.session_state.bbs_model,
                indent=2,
                default=str,
            ),
        )

        archive.writestr(
            "BOQ.json",
            json.dumps(
                st.session_state.boq_model,
                indent=2,
                default=str,
            ),
        )

        archive.writestr(
            "STRUCTURAL_DRAWING_MODEL.json",
            json.dumps(
                st.session_state.structural_drawing_model,
                indent=2,
                default=str,
            ),
        )

        if structural_dxf:

            archive.writestr(
                "STRUCTURAL_DRAWING.dxf",
                structural_dxf,
            )

        latest = latest_architecture_file()

        if latest:

            source_path = latest.get("path")

            if (
                source_path
                and os.path.exists(source_path)
            ):

                try:

                    with open(
                        source_path,
                        "rb",
                    ) as source_file:

                        archive.writestr(
                            f"SOURCE_{latest.get('name', 'SOURCE.DXF')}",
                            source_file.read(),
                        )

                except Exception:
                    pass

    zip_buffer.seek(0)

    generated["zip"] = zip_buffer.getvalue()

    st.session_state.generated_files = generated

    return package


# ============================================================
# DASHBOARD
# ============================================================

def page_dashboard():

    st.title("🏗️ RAZASTR")
    st.caption(APP_VERSION)

    st.warning(DISCLAIMER)

    project = ensure_project()

    st.subheader("PROJECT")

    st.write(
        f"**Project:** {project.get('name', '')}"
    )

    qa = st.session_state.qa_model

    cols = st.columns(4)

    cols[0].metric(
        "Critical",
        safe_int(
            qa.get("critical_count"),
            0,
        ),
    )

    cols[1].metric(
        "Warnings",
        safe_int(
            qa.get("warning_count"),
            0,
        ),
    )

    cols[2].metric(
        "X Grid",
        len(
            ensure_list(
                st.session_state.grid_model.get(
                    "x_lines"
                )
            )
        ),
    )

    cols[3].metric(
        "Y Grid",
        len(
            ensure_list(
                st.session_state.grid_model.get(
                    "y_lines"
                )
            )
        ),
    )

    st.subheader("CURRENT STATUS")

    if qa:

        st.info(
            safe_str(
                qa.get("overall"),
                "QA NOT RUN",
            )
        )

    else:

        st.info(
            "RUN FULL STRUCTURAL QA"
        )

    if st.session_state.last_error:

        with st.expander(
            "LAST RUNTIME ERROR"
        ):

            st.code(
                st.session_state.last_error
            )


# ============================================================
# PROJECT PAGE
# ============================================================

def page_project():

    st.title("📁 Project")

    project = ensure_project()

    name = st.text_input(
        "Project Name",
        value=safe_str(
            project.get("name")
        ),
        key="build21_project_name",
    )

    if st.button(
        "SAVE PROJECT NAME",
        key="build21_save_project",
        width="stretch",
    ):

        project["name"] = name
        project["updated_at"] = now_text()

        st.success(
            "Project name saved."
        )


# ============================================================
# ARCHITECTURE PAGE
# ============================================================

def page_architecture():

    st.title("📐 Architecture / DXF")

    uploaded = st.file_uploader(
        "Upload Architecture DXF",
        type=["dxf"],
        key="build21_dxf_upload",
    )

    if uploaded:

        existing_name = safe_str(
            uploaded.name
        )

        already = any(
            safe_str(
                item.get("name")
            ) == existing_name
            for item in st.session_state.architecture_files
            if isinstance(item, dict)
        )

        if not already:

            metadata = save_uploaded_file(
                uploaded
            )

            if metadata:

                st.session_state.architecture_files.append(
                    metadata
                )

                st.session_state.dxf_analysis_result = (
                    extract_dxf_geometry(
                        metadata.get("path")
                    )
                )

                st.success(
                    "DXF uploaded and saved safely."
                )

    latest = latest_architecture_file()

    if latest:

        st.write(
            f"**File:** {latest.get('name', '')}"
        )

        st.write(
            f"**Size:** {latest.get('size', 0)} bytes"
        )

        dxf = st.session_state.dxf_analysis_result

        if dxf:

            st.write(
                f"**Entities:** {dxf.get('entities_processed', 0)}"
            )

            st.write(
                f"**X points:** {len(ensure_list(dxf.get('x_values')))}"
            )

            st.write(
                f"**Y points:** {len(ensure_list(dxf.get('y_values')))}"
            )

            if dxf.get("model_extents"):

                st.json(
                    dxf.get("model_extents")
                )

            if dxf.get("errors"):

                with st.expander(
                    "DXF NON-FATAL ENTITY ERRORS"
                ):

                    st.write(
                        dxf.get("errors")
                    )


# ============================================================
# GRID + SLAB
# ============================================================

def page_grid_slab():

    st.title("📏 Grid & Slab")

    if st.button(
        "SYNC ACTUAL GRID FROM DXF / MODEL",
        key="build21_sync_grid",
        width="stretch",
    ):

        ok, logs = sync_structural_data()

        if ok:
            st.success("Synchronization complete.")
        else:
            st.error("Synchronization failed.")

        for item in logs:
            st.write(item)

    grid = normalize_grid_model()
    slab = build_slab_from_grid()

    st.subheader("GRID")

    c1, c2 = st.columns(2)

    c1.metric(
        "X Lines",
        len(
            ensure_list(
                grid.get("x_lines")
            )
        ),
    )

    c2.metric(
        "Y Lines",
        len(
            ensure_list(
                grid.get("y_lines")
            )
        ),
    )

    st.write(
        "**Source:**",
        grid.get("source", "N/A"),
    )

    st.write(
        "**X Coordinates:**",
        grid.get("x_lines", []),
    )

    st.write(
        "**Y Coordinates:**",
        grid.get("y_lines", []),
    )

    st.subheader("SLAB")

    st.info(
        f"Classification: {slab.get('classification', 'NOT CLASSIFIED')}"
    )

    st.write(
        f"Panels: {slab.get('count', 0)}"
    )

    if slab.get("panels"):

        st.dataframe(
            slab.get("panels"),
            width="stretch",
        )


# ============================================================
# STRUCTURAL MODEL
# ============================================================

def page_structural_model():

    st.title("🏢 Structural Model")

    build_structural_model_if_missing()

    model = st.session_state.structural_model

    c1, c2 = st.columns(2)

    c1.metric(
        "Columns",
        len(
            ensure_list(
                model.get("columns")
            )
        ),
    )

    c2.metric(
        "Beams",
        len(
            ensure_list(
                model.get("beams")
            )
        ),
    )

    if model.get("columns"):

        with st.expander(
            "COLUMN MODEL"
        ):

            st.dataframe(
                model.get("columns"),
                width="stretch",
            )

    if model.get("beams"):

        with st.expander(
            "BEAM MODEL"
        ):

            st.dataframe(
                model.get("beams"),
                width="stretch",
            )


# ============================================================
# DESIGN PAGE
# ============================================================

def page_design():

    st.title("🧮 Design / Calculation")

    build_design_calculations()

    load = st.session_state.load_model

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Slab Self Weight",
        f"{safe_float(load.get('slab_self_weight')):.2f} kN/m²",
    )

    c2.metric(
        "Dead Load",
        f"{safe_float(load.get('dead_load')):.2f} kN/m²",
    )

    c3.metric(
        "Factored Load",
        f"{safe_float(load.get('factored_gravity_load')):.2f} kN/m²",
    )

    st.subheader(
        "Load Combinations"
    )

    st.json(
        load.get("load_combinations", {})
    )

    st.subheader(
        "Beam Preliminary Screening"
    )

    st.dataframe(
        st.session_state.beam_design_model.get(
            "beams",
            []
        ),
        width="stretch",
    )

    st.subheader(
        "Column Preliminary Screening"
    )

    st.dataframe(
        st.session_state.column_design_model.get(
            "columns",
            []
        ),
        width="stretch",
    )


# ============================================================
# BBS / BOQ
# ============================================================

def page_bbs_boq():

    st.title("🧱 BBS & BOQ")

    bbs = build_bbs_if_missing()
    boq = normalize_boq_model()

    c1, c2 = st.columns(2)

    c1.metric(
        "BBS Rows",
        bbs.get("count", 0),
    )

    c2.metric(
        "Steel",
        f"{safe_float(bbs.get('total_steel_weight')):.2f} kg",
    )

    st.subheader("BBS")

    st.dataframe(
        bbs.get("rows", []),
        width="stretch",
    )

    st.subheader("BOQ")

    st.dataframe(
        boq.get("items", []),
        width="stretch",
    )

    st.metric(
        "Estimated Cost",
        f"₹ {safe_float(boq.get('total_estimated_cost')):,.2f}",
    )


# ============================================================
# DRAWINGS
# ============================================================

def page_drawings():

    st.title("📋 Structural Drawings")

    drawing = normalize_drawing_model()

    st.warning(
        "PRELIMINARY DRAWINGS — ENGINEER VERIFICATION REQUIRED"
    )

    st.dataframe(
        drawing.get("sheets", []),
        width="stretch",
    )

    if st.button(
        "GENERATE STRUCTURAL DXF",
        key="build21_generate_dxf",
        width="stretch",
    ):

        data, message = generate_structural_dxf()

        if data:

            st.session_state.generated_files[
                "dxf"
            ] = data

            st.success(message)

            st.download_button(
                "DOWNLOAD STRUCTURAL DXF",
                data=data,
                file_name="RAZASTR_STRUCTURAL_DRAWING.dxf",
                mime="application/dxf",
                key="build21_download_dxf",
                width="stretch",
            )

        else:

            st.error(message)


# ============================================================
# QA PAGE
# ============================================================

def page_qa():

    st.title("🔍 Structural QA")

    if st.button(
        "RUN FULL STRUCTURAL QA",
        key="build21_run_qa",
        width="stretch",
    ):

        qa = run_full_qa()

        if qa["critical_count"] == 0:

            st.success(
                f"CRITICAL = 0 | {qa['overall']}"
            )

        else:

            st.error(
                f"CRITICAL = {qa['critical_count']}"
            )

    qa = st.session_state.qa_model

    if not qa:

        st.info(
            "QA has not been run yet."
        )

        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "CRITICAL",
        qa.get("critical_count", 0),
    )

    c2.metric(
        "WARNING",
        qa.get("warning_count", 0),
    )

    c3.metric(
        "PASS",
        qa.get("pass_count", 0),
    )

    st.subheader(
        safe_str(
            qa.get("overall")
        )
    )

    issues = qa.get("issues", [])

    if issues:

        st.dataframe(
            issues,
            width="stretch",
        )


# ============================================================
# ENGINEER APPROVAL
# ============================================================

def page_engineer_approval():

    st.title("👷 Engineer Approval Gate")

    review = st.session_state.engineer_review_data

    st.warning(
        "QA PASS IS NOT CONSTRUCTION APPROVAL."
    )

    engineer_name = st.text_input(
        "Engineer Name",
        value=safe_str(
            review.get("engineer_name")
        ),
        key="build21_engineer_name",
    )

    registration = st.text_input(
        "Engineer Registration",
        value=safe_str(
            review.get("engineer_registration")
        ),
        key="build21_engineer_registration",
    )

    review_date = st.text_input(
        "Review Date",
        value=safe_str(
            review.get("review_date")
        ),
        key="build21_review_date",
    )

    status_options = [
        "Pending Engineer Review",
        "Reviewed - Revisions Required",
        "Reviewed - Approved for Further Documentation",
    ]

    current_status = safe_str(
        review.get("status")
    )

    if current_status not in status_options:
        current_status = status_options[0]

    status = st.selectbox(
        "Review Status",
        status_options,
        index=status_options.index(
            current_status
        ),
        key="build21_review_status",
    )

    remarks = st.text_area(
        "Engineer Remarks",
        value=safe_str(
            review.get("remarks")
        ),
        key="build21_engineer_remarks",
    )

    st.subheader(
        "Engineer Checklist"
    )

    approve_model = st.checkbox(
        "Structural Model Reviewed",
        value=safe_bool(
            review.get(
                "approve_structural_model"
            )
        ),
        key="build21_approve_model",
    )

    approve_bbs = st.checkbox(
        "BBS Reviewed",
        value=safe_bool(
            review.get(
                "approve_bbs"
            )
        ),
        key="build21_approve_bbs",
    )

    approve_boq = st.checkbox(
        "BOQ Reviewed",
        value=safe_bool(
            review.get(
                "approve_boq"
            )
        ),
        key="build21_approve_boq",
    )

    approve_drawings = st.checkbox(
        "Drawings Reviewed",
        value=safe_bool(
            review.get(
                "approve_drawings"
            )
        ),
        key="build21_approve_drawings",
    )

    review.update({
        "engineer_name": engineer_name,
        "engineer_registration": registration,
        "review_date": review_date,
        "status": status,
        "remarks": remarks,
        "approve_structural_model": approve_model,
        "approve_bbs": approve_bbs,
        "approve_boq": approve_boq,
        "approve_drawings": approve_drawings,
        "updated_at": now_text(),
    })

    if st.button(
        "SAVE ENGINEER REVIEW",
        key="build21_save_review",
        width="stretch",
    ):

        st.session_state.engineer_review = (
            copy.deepcopy(review)
        )

        st.session_state.approval_history.append({
            "timestamp": now_text(),
            "status": status,
            "engineer": engineer_name,
            "registration": registration,
            "remarks": remarks,
        })

        st.success(
            "Engineer review saved."
        )

    st.subheader(
        "Final Package Gate"
    )

    validation = validate_final_package()

    if validation.get("passed"):

        st.success(
            "FINAL PACKAGE VALIDATION PASSED"
        )

    else:

        st.error(
            "FINAL PACKAGE VALIDATION BLOCKED"
        )

        if validation.get(
            "failed_checks"
        ):

            st.write(
                validation.get(
                    "failed_checks"
                )
            )

    if approval_gate_passed():

        st.success(
            "ENGINEER APPROVAL GATE PASSED"
        )

    else:

        st.warning(
            "ENGINEER APPROVAL GATE NOT PASSED"
        )

    st.subheader(
        "Revision Control"
    )

    revision_reason = st.text_input(
        "Revision Reason",
        key="build21_revision_reason",
    )

    if st.button(
        "CREATE REVISION",
        key="build21_create_revision",
        width="stretch",
    ):

        revision = create_revision(
            revision_reason
        )

        st.success(
            f"{revision['revision']} created."
        )

    if st.session_state.revision_history:

        st.dataframe(
            st.session_state.revision_history,
            width="stretch",
        )


# ============================================================
# FINAL PACKAGE PAGE
# ============================================================

def page_final_package():

    st.title("📦 Final Package")

    st.warning(DISCLAIMER)

    if not approval_gate_passed():

        st.error(
            "FINAL PACKAGE IS LOCKED."
        )

        st.write(
            "Complete QA + Engineer Review + Engineer Checklist."
        )

        return

    if st.session_state.final_package is None:

        if st.button(
            "BUILD FINAL PACKAGE",
            key="build21_build_final_package",
            width="stretch",
        ):

            package = build_final_package()

            if package:

                st.success(
                    "Final package generated."
                )

    package = st.session_state.final_package

    if not package:
        return

    st.success(
        "PRELIMINARY — ENGINEER VERIFIED"
    )

    st.error(
        "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION"
    )

    files = st.session_state.generated_files

    if files.get("json"):

        st.download_button(
            "DOWNLOAD FINAL JSON",
            data=files["json"],
            file_name="RAZASTR_FINAL_PACKAGE.json",
            mime="application/json",
            key="build21_download_json",
            width="stretch",
        )

    if files.get("zip"):

        st.download_button(
            "DOWNLOAD FINAL ZIP PACKAGE",
            data=files["zip"],
            file_name="RAZASTR_FINAL_PACKAGE.zip",
            mime="application/zip",
            key="build21_download_zip",
            width="stretch",
        )

    if files.get("dxf"):

        st.download_button(
            "DOWNLOAD STRUCTURAL DXF",
            data=files["dxf"],
            file_name="RAZASTR_STRUCTURAL_DRAWING.dxf",
            mime="application/dxf",
            key="build21_download_final_dxf",
            width="stretch",
        )

    if files.get("pdf"):

        st.download_button(
            "DOWNLOAD PDF REPORT",
            data=files["pdf"],
            file_name="RAZASTR_STRUCTURAL_REPORT.pdf",
            mime="application/pdf",
            key="build21_download_pdf",
            width="stretch",
        )


# ============================================================
# REPORT PAGE
# ============================================================

def page_report():

    st.title("📄 Report")

    if st.button(
        "GENERATE PDF REPORT",
        key="build21_generate_pdf",
        width="stretch",
    ):

        data = generate_pdf_report()

        if data:

            st.session_state.generated_files[
                "pdf"
            ] = data

            st.success(
                "PDF report generated."
            )

        else:

            st.error(
                "ReportLab is unavailable."
            )

    pdf = st.session_state.generated_files.get(
        "pdf"
    )

    if pdf:

        st.download_button(
            "DOWNLOAD PDF",
            data=pdf,
            file_name="RAZASTR_REPORT.pdf",
            mime="application/pdf",
            key="build21_report_download",
            width="stretch",
        )


# ============================================================
# ABOUT
# ============================================================

def page_about():

    st.title("ℹ️ About RAZASTR")

    st.write(
        "RAZASTR is a preliminary structural engineering "
        "automation workflow."
    )

    st.write(
        "Architecture → Grid → Column → Beam → Slab → "
        "Foundation → BBS → BOQ → Drawings → QA → "
        "Engineer Review → Final Package."
    )

    st.warning(DISCLAIMER)

    st.write(
        f"Application Version: {APP_VERSION}"
    )

    st.write(
        f"ezdxf available: {EZDXF_AVAILABLE}"
    )

    st.write(
        f"ReportLab available: {REPORTLAB_AVAILABLE}"
    )


# ============================================================
# SIDEBAR
# ============================================================

def sidebar():

    st.sidebar.title("RAZASTR")

    st.sidebar.caption(
        APP_VERSION
    )

    ensure_project()

    project_names = [
        safe_str(
            project.get("name"),
            "Unnamed",
        )
        for project in st.session_state.projects
    ]

    current = get_current_project()

    if current and current.get("name") in project_names:

        selected = st.sidebar.selectbox(
            "Project",
            project_names,
            index=project_names.index(
                current.get("name")
            ),
            key="build21_project_selector",
        )

        for project in st.session_state.projects:

            if project.get("name") == selected:

                st.session_state.current_project_id = (
                    project.get("id")
                )

                break

    st.sidebar.divider()

    if st.sidebar.button(
        "RUN FULL SYNCHRONIZATION",
        key="build21_sidebar_sync",
        width="stretch",
    ):

        ok, logs = sync_structural_data()

        if ok:
            st.sidebar.success(
                "SYNC PASS"
            )
        else:
            st.sidebar.error(
                "SYNC ERROR"
            )

    if st.sidebar.button(
        "RUN FULL STRUCTURAL QA",
        key="build21_sidebar_qa",
        width="stretch",
    ):

        qa = run_full_qa()

        if qa.get("critical_count", 0) == 0:

            st.sidebar.success(
                f"CRITICAL = 0"
            )

        else:

            st.sidebar.error(
                f"CRITICAL = {qa.get('critical_count', 0)}"
            )

    st.sidebar.divider()

    if st.sidebar.button(
        "RESET CURRENT PROJECT DATA",
        key="build21_reset_project",
        width="stretch",
    ):

        for key in [
            "dxf_analysis_result",
            "architecture_detection_result",
            "structural_model",
            "grid_model",
            "column_model",
            "beam_model",
            "load_model",
            "slab_model",
            "beam_design_model",
            "column_design_model",
            "stair_model",
            "foundation_model",
            "structural_drawing_model",
            "bbs_model",
            "boq_model",
            "qa_model",
            "final_package",
            "final_package_validation",
            "generated_files",
        ]:

            st.session_state[key] = {}

        st.session_state.final_package = None

        st.sidebar.success(
            "Current structural data reset."
        )

    return st.sidebar.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Project",
            "Architecture / DXF",
            "Grid & Slab",
            "Structural Model",
            "Design / Calculation",
            "BBS & BOQ",
            "Structural Drawings",
            "QA",
            "Engineer Approval",
            "Final Package",
            "Report",
            "About",
        ],
        key="build21_navigation",
    )


# ============================================================
# MAIN
# ============================================================

def main():

    init_state()

    page = sidebar()

    if page == "Dashboard":
        page_dashboard()

    elif page == "Project":
        page_project()

    elif page == "Architecture / DXF":
        page_architecture()

    elif page == "Grid & Slab":
        page_grid_slab()

    elif page == "Structural Model":
        page_structural_model()

    elif page == "Design / Calculation":
        page_design()

    elif page == "BBS & BOQ":
        page_bbs_boq()

    elif page == "Structural Drawings":
        page_drawings()

    elif page == "QA":
        page_qa()

    elif page == "Engineer Approval":
        page_engineer_approval()

    elif page == "Final Package":
        page_final_package()

    elif page == "Report":
        page_report()

    elif page == "About":
        page_about()


# ============================================================
# GLOBAL RUNTIME GUARD
# ============================================================

try:

    main()

except Exception as exc:

    st.session_state["last_error"] = str(exc)

    st.error(
        "RAZASTR RUNTIME ERROR — APP DID NOT SILENTLY FAIL"
    )

    st.error(
        f"{type(exc).__name__}: {exc}"
    )

    with st.expander(
        "TECHNICAL ERROR DETAILS"
    ):

        st.code(
            traceback.format_exc()
        )

    st.warning(
        "Send the COMPLETE TECHNICAL ERROR DETAILS "
        "if another runtime error appears."
    )
