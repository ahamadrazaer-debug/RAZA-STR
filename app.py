import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR
# BUILD 19 FINAL-2
# ACTUAL DXF GEOMETRY -> GRID -> SLAB -> QA -> APPROVAL
# =========================================================

APP_VERSION = "BUILD 19 FINAL-2"

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

# =========================================================
# OPTIONAL DXF ENGINE
# =========================================================

try:
    import ezdxf
except Exception:
    ezdxf = None


# =========================================================
# MANDATORY DISCLAIMER
# =========================================================

DISCLAIMER = """
**PRELIMINARY — ENGINEER VERIFICATION REQUIRED**

This package is not construction approval.

Final structural design, drawings, BBS, BOQ, loads, analysis,
code compliance, detailing and site conditions must be verified
and approved by a qualified structural engineer before construction.
"""

st.warning(DISCLAIMER)


# =========================================================
# DEFAULT INPUTS
# =========================================================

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


# =========================================================
# SESSION STATE
# =========================================================

def init_state():
    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": {
            "concrete_grade": "M25",
            "steel_grade": "Fe500",
            "density_rc": 25.0,
        },

        "soil_data": {
            "sbc": 150.0,
            "soil_type": "General",
        },

        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),
        "bbs_inputs": DEFAULT_BBS_INPUTS.copy(),
        "boq_inputs": DEFAULT_BOQ_INPUTS.copy(),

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

        "final_package": None,

        "qa_model": {},
        "qa_history": [],

        "page": "Dashboard",
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():
    if not isinstance(st.session_state.get("projects"), list):
        st.session_state.projects = []

    if not isinstance(st.session_state.get("architecture_files"), list):
        st.session_state.architecture_files = []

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
        "qa_model",
    ]

    for key in dict_keys:
        if not isinstance(st.session_state.get(key), dict):
            st.session_state[key] = {}

    if not isinstance(st.session_state.get("qa_history"), list):
        st.session_state.qa_history = []

    if not isinstance(st.session_state.get("engineer_review_data"), dict):
        st.session_state.engineer_review_data = {}

    if not isinstance(st.session_state.get("final_package"), (dict, type(None))):
        st.session_state.final_package = None


init_state()
sanitize_state()


# =========================================================
# BASIC HELPERS
# =========================================================

def safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def safe_int(value, default=0):
    try:
        if value is None:
            return default
        return int(float(value))
    except Exception:
        return default


def unique_sorted(values, tolerance=1e-6):
    cleaned = []

    for value in values:
        try:
            v = float(value)
        except Exception:
            continue

        if not math.isfinite(v):
            continue

        cleaned.append(v)

    cleaned.sort()

    result = []

    for value in cleaned:
        if not result:
            result.append(value)
        elif abs(value - result[-1]) > tolerance:
            result.append(value)
        else:
            result[-1] = (result[-1] + value) / 2.0

    return result


def first_existing(data, keys, default=None):
    if not isinstance(data, dict):
        return default

    for key in keys:
        if key in data and data[key] not in (None, "", []):
            return data[key]

    return default


def grid_label(index):
    try:
        n = int(index)
    except Exception:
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


def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_current_project():
    project_id = st.session_state.get("current_project")

    for project in st.session_state.projects:
        if isinstance(project, dict) and project.get("id") == project_id:
            return project

    return None


def create_project(name):
    project = {
        "id": f"P-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": name.strip() or "Untitled Project",
        "created_at": now_string(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def save_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return None

    suffix = os.path.splitext(uploaded_file.name)[1].lower()

    temp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=suffix,
    )

    temp.write(uploaded_file.getbuffer())
    temp.close()

    return temp.name


def get_latest_dxf_file():
    files = st.session_state.get("architecture_files", [])

    for item in reversed(files):
        if not isinstance(item, dict):
            continue

        name = str(item.get("name", ""))

        if name.lower().endswith(".dxf"):
            path = item.get("path")

            if path and os.path.exists(path):
                return path

    return None


# =========================================================
# DXF GEOMETRY ENGINE
# =========================================================

def extract_xy_from_item(item):
    xs = []
    ys = []

    if not isinstance(item, dict):
        return xs, ys

    for key in [
        "x",
        "x1",
        "x2",
        "start_x",
        "end_x",
        "insert_x",
        "center_x",
    ]:
        if key in item:
            try:
                xs.append(float(item[key]))
            except Exception:
                pass

    for key in [
        "y",
        "y1",
        "y2",
        "start_y",
        "end_y",
        "insert_y",
        "center_y",
    ]:
        if key in item:
            try:
                ys.append(float(item[key]))
            except Exception:
                pass

    for key in ["start", "end", "insert", "center", "point"]:
        value = item.get(key)

        if isinstance(value, (list, tuple)) and len(value) >= 2:
            try:
                xs.append(float(value[0]))
                ys.append(float(value[1]))
            except Exception:
                pass

    return xs, ys


def extract_coordinates_from_model(model):
    xs = []
    ys = []

    if not isinstance(model, dict):
        return xs, ys

    candidate_keys = [
        "x_lines",
        "y_lines",
        "x_coordinates",
        "y_coordinates",
        "x_coords",
        "y_coords",
        "grid_x",
        "grid_y",
    ]

    for key in candidate_keys:
        values = model.get(key)

        if isinstance(values, list):
            for value in values:
                if isinstance(value, (int, float)):
                    if key.startswith("y") or "y_" in key or key == "grid_y":
                        ys.append(float(value))
                    else:
                        xs.append(float(value))

    for key in [
        "columns",
        "beams",
        "lines",
        "walls",
        "elements",
        "members",
        "grid_lines",
    ]:
        values = model.get(key)

        if isinstance(values, dict):
            values = list(values.values())

        if not isinstance(values, list):
            continue

        for item in values:
            ix, iy = extract_xy_from_item(item)
            xs.extend(ix)
            ys.extend(iy)

    return xs, ys


def cluster_coordinates(values, tolerance=0.02):
    values = [
        safe_float(v, None)
        for v in values
        if safe_float(v, None) is not None
    ]

    values = [
        v for v in values
        if math.isfinite(v)
    ]

    if not values:
        return []

    values.sort()

    clusters = [[values[0]]]

    for value in values[1:]:
        current_mean = sum(clusters[-1]) / len(clusters[-1])

        if abs(value - current_mean) <= tolerance:
            clusters[-1].append(value)
        else:
            clusters.append([value])

    return [
        sum(cluster) / len(cluster)
        for cluster in clusters
    ]


def coordinate_frequency(values, tolerance=0.02):
    values = [
        safe_float(v, None)
        for v in values
        if safe_float(v, None) is not None
    ]

    if not values:
        return []

    values.sort()

    groups = []

    for value in values:
        placed = False

        for group in groups:
            mean = sum(group["values"]) / len(group["values"])

            if abs(value - mean) <= tolerance:
                group["values"].append(value)
                placed = True
                break

        if not placed:
            groups.append({"values": [value]})

    result = []

    for group in groups:
        vals = group["values"]

        result.append({
            "coordinate": sum(vals) / len(vals),
            "frequency": len(vals),
        })

    return result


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
        "message": "",
    }

    if not path:
        result["message"] = "No DXF file path available."
        return result

    if not os.path.exists(path):
        result["message"] = "DXF file path does not exist."
        return result

    if ezdxf is None:
        result["message"] = (
            "ezdxf is not installed. DXF geometry extraction unavailable."
        )
        return result

    try:
        doc = ezdxf.readfile(path)
        msp = doc.modelspace()

        xs = []
        ys = []

        counts = {}

        for entity in msp:
            try:
                entity_type = entity.dxftype()
            except Exception:
                continue

            counts[entity_type] = counts.get(entity_type, 0) + 1

            try:
                if entity_type == "LINE":
                    start = entity.dxf.start
                    end = entity.dxf.end

                    xs.extend([float(start.x), float(end.x)])
                    ys.extend([float(start.y), float(end.y)])

                elif entity_type == "LWPOLYLINE":
                    points = entity.get_points("xy")

                    for point in points:
                        xs.append(float(point[0]))
                        ys.append(float(point[1]))

                elif entity_type == "POLYLINE":
                    for vertex in entity.vertices:
                        point = vertex.dxf.location
                        xs.append(float(point.x))
                        ys.append(float(point.y))

                elif entity_type == "INSERT":
                    point = entity.dxf.insert

                    xs.append(float(point.x))
                    ys.append(float(point.y))

                elif entity_type == "POINT":
                    point = entity.dxf.location

                    xs.append(float(point.x))
                    ys.append(float(point.y))

                elif entity_type == "CIRCLE":
                    center = entity.dxf.center

                    xs.append(float(center.x))
                    ys.append(float(center.y))

                elif entity_type == "ARC":
                    center = entity.dxf.center

                    xs.append(float(center.x))
                    ys.append(float(center.y))

            except Exception:
                continue

        result["available"] = True
        result["entity_counts"] = counts
        result["entities_processed"] = sum(counts.values())

        result["x_values"] = unique_sorted(xs, 1e-9)
        result["y_values"] = unique_sorted(ys, 1e-9)

        result["x_frequent"] = coordinate_frequency(
            xs,
            tolerance=0.02,
        )

        result["y_frequent"] = coordinate_frequency(
            ys,
            tolerance=0.02,
        )

        if xs and ys:
            result["model_extents"] = {
                "min_x": min(xs),
                "max_x": max(xs),
                "min_y": min(ys),
                "max_y": max(ys),
            }

        result["message"] = (
            f"DXF geometry extracted: "
            f"{len(xs)} X observations, "
            f"{len(ys)} Y observations."
        )

    except Exception as exc:
        result["message"] = f"DXF extraction error: {exc}"

    return result


def update_dxf_geometry():
    path = get_latest_dxf_file()

    if not path:
        return False

    result = extract_dxf_geometry(path)

    old = st.session_state.get("dxf_analysis_result", {})

    if isinstance(old, dict):
        old.update(result)
        st.session_state.dxf_analysis_result = old
    else:
        st.session_state.dxf_analysis_result = result

    return bool(result.get("available"))


# =========================================================
# GRID ENGINE
# =========================================================

def derive_grid_from_columns():
    model = st.session_state.get("column_model", {})

    xs, ys = extract_coordinates_from_model(model)

    x_lines = cluster_coordinates(xs, tolerance=0.02)
    y_lines = cluster_coordinates(ys, tolerance=0.02)

    if len(x_lines) >= 2 and len(y_lines) >= 2:
        return {
            "x_lines": x_lines,
            "y_lines": y_lines,
            "source": "column_model",
        }

    return None


def derive_grid_candidates_from_dxf():
    dxf = st.session_state.get("dxf_analysis_result", {})

    if not isinstance(dxf, dict):
        return None

    raw_x = dxf.get("x_values", [])
    raw_y = dxf.get("y_values", [])

    if not raw_x or not raw_y:
        return None

    x_freq = dxf.get("x_frequent", [])
    y_freq = dxf.get("y_frequent", [])

    x_candidates = []
    y_candidates = []

    # Repeated geometry coordinates have higher confidence.
    for item in x_freq:
        frequency = safe_int(item.get("frequency"), 0)

        if frequency >= 2:
            x_candidates.append(
                safe_float(item.get("coordinate"))
            )

    for item in y_freq:
        frequency = safe_int(item.get("frequency"), 0)

        if frequency >= 2:
            y_candidates.append(
                safe_float(item.get("coordinate"))
            )

    # If repeated coordinates are too few, use clustered actual
    # architectural geometry, but never fabricate regular spacing.
    if len(x_candidates) < 2:
        x_candidates = cluster_coordinates(
            raw_x,
            tolerance=0.02,
        )

    if len(y_candidates) < 2:
        y_candidates = cluster_coordinates(
            raw_y,
            tolerance=0.02,
        )

    x_candidates = unique_sorted(
        x_candidates,
        tolerance=0.05,
    )

    y_candidates = unique_sorted(
        y_candidates,
        tolerance=0.05,
    )

    if len(x_candidates) >= 2 and len(y_candidates) >= 2:
        return {
            "x_lines": x_candidates,
            "y_lines": y_candidates,
            "source": "dxf_geometry",
        }

    return None


def derive_grid_from_architecture_detection():
    model = st.session_state.get(
        "architecture_detection_result",
        {},
    )

    xs, ys = extract_coordinates_from_model(model)

    x_lines = cluster_coordinates(xs, tolerance=0.02)
    y_lines = cluster_coordinates(ys, tolerance=0.02)

    if len(x_lines) >= 2 and len(y_lines) >= 2:
        return {
            "x_lines": x_lines,
            "y_lines": y_lines,
            "source": "architecture_detection",
        }

    return None


def derive_grid_from_structural_model():
    model = st.session_state.get(
        "structural_model",
        {},
    )

    xs, ys = extract_coordinates_from_model(model)

    x_lines = cluster_coordinates(xs, tolerance=0.02)
    y_lines = cluster_coordinates(ys, tolerance=0.02)

    if len(x_lines) >= 2 and len(y_lines) >= 2:
        return {
            "x_lines": x_lines,
            "y_lines": y_lines,
            "source": "structural_model",
        }

    return None


def normalize_grid_model():
    existing = st.session_state.get("grid_model", {})

    if not isinstance(existing, dict):
        existing = {}

    # -----------------------------------------------------
    # 1. Existing verified structural grid
    # -----------------------------------------------------

    x_values = first_existing(
        existing,
        [
            "x_lines",
            "grid_x",
            "x_coordinates",
            "x_coords",
        ],
        [],
    )

    y_values = first_existing(
        existing,
        [
            "y_lines",
            "grid_y",
            "y_coordinates",
            "y_coords",
        ],
        [],
    )

    x_lines = unique_sorted(
        x_values if isinstance(x_values, list) else [],
        tolerance=0.02,
    )

    y_lines = unique_sorted(
        y_values if isinstance(y_values, list) else [],
        tolerance=0.02,
    )

    source = existing.get("source", "existing_grid")

    # -----------------------------------------------------
    # 2. Column model
    # -----------------------------------------------------

    if len(x_lines) < 2 or len(y_lines) < 2:
        candidate = derive_grid_from_columns()

        if candidate:
            x_lines = candidate["x_lines"]
            y_lines = candidate["y_lines"]
            source = candidate["source"]

    # -----------------------------------------------------
    # 3. DXF geometry
    # -----------------------------------------------------

    if len(x_lines) < 2 or len(y_lines) < 2:
        candidate = derive_grid_candidates_from_dxf()

        if candidate:
            x_lines = candidate["x_lines"]
            y_lines = candidate["y_lines"]
            source = candidate["source"]

    # -----------------------------------------------------
    # 4. Architecture detection
    # -----------------------------------------------------

    if len(x_lines) < 2 or len(y_lines) < 2:
        candidate = derive_grid_from_architecture_detection()

        if candidate:
            x_lines = candidate["x_lines"]
            y_lines = candidate["y_lines"]
            source = candidate["source"]

    # -----------------------------------------------------
    # 5. Structural model
    # -----------------------------------------------------

    if len(x_lines) < 2 or len(y_lines) < 2:
        candidate = derive_grid_from_structural_model()

        if candidate:
            x_lines = candidate["x_lines"]
            y_lines = candidate["y_lines"]
            source = candidate["source"]

    # -----------------------------------------------------
    # Store normalized model
    # -----------------------------------------------------

    normalized = {
        "x_lines": x_lines,
        "y_lines": y_lines,
        "x_coordinates": x_lines,
        "y_coordinates": y_lines,
        "grid_x": x_lines,
        "grid_y": y_lines,
        "x_count": len(x_lines),
        "y_count": len(y_lines),
        "x_labels": [
            grid_label(i)
            for i in range(len(x_lines))
        ],
        "y_labels": [
            str(i + 1)
            for i in range(len(y_lines))
        ],
        "source": source,
        "synchronized_at": now_string(),
    }

    if len(x_lines) >= 2:
        normalized["x_spans"] = [
            abs(x_lines[i + 1] - x_lines[i])
            for i in range(len(x_lines) - 1)
        ]
    else:
        normalized["x_spans"] = []

    if len(y_lines) >= 2:
        normalized["y_spans"] = [
            abs(y_lines[i + 1] - y_lines[i])
            for i in range(len(y_lines) - 1)
        ]
    else:
        normalized["y_spans"] = []

    st.session_state.grid_model = normalized

    return normalized


# =========================================================
# SLAB ENGINE
# =========================================================

def build_slab_from_grid():
    grid = normalize_grid_model()

    xs = grid.get("x_lines", [])
    ys = grid.get("y_lines", [])

    slabs = []

    if len(xs) >= 2 and len(ys) >= 2:

        for ix in range(len(xs) - 1):

            lx = abs(
                safe_float(xs[ix + 1])
                - safe_float(xs[ix])
            )

            for iy in range(len(ys) - 1):

                ly = abs(
                    safe_float(ys[iy + 1])
                    - safe_float(ys[iy])
                )

                if lx <= 0 or ly <= 0:
                    continue

                long_span = max(lx, ly)
                short_span = min(lx, ly)

                ratio = (
                    long_span / short_span
                    if short_span > 0
                    else 0
                )

                classification = (
                    "One-Way"
                    if ratio >= 2.0
                    else "Two-Way"
                )

                slab_id = (
                    f"S{ix + 1}-{iy + 1}"
                )

                slabs.append({
                    "id": slab_id,
                    "grid_x": (
                        f"{grid['x_labels'][ix]}-"
                        f"{grid['x_labels'][ix + 1]}"
                    ),
                    "grid_y": (
                        f"{grid['y_labels'][iy]}-"
                        f"{grid['y_labels'][iy + 1]}"
                    ),
                    "x_start": xs[ix],
                    "x_end": xs[ix + 1],
                    "y_start": ys[iy],
                    "y_end": ys[iy + 1],
                    "span_x": lx,
                    "span_y": ly,
                    "long_span": long_span,
                    "short_span": short_span,
                    "aspect_ratio": ratio,
                    "classification": classification,
                    "status": "PRELIMINARY",
                })

    slab_model = {
        "slabs": slabs,
        "count": len(slabs),
        "grid_source": grid.get("source"),
        "classification_method": (
            "Long span / Short span >= 2.0 => One-Way; "
            "otherwise Two-Way"
        ),
        "generated_at": now_string(),
    }

    st.session_state.slab_model = slab_model

    return slab_model


# =========================================================
# STRUCTURAL MODEL SYNCHRONIZATION
# =========================================================

def synchronize_structural_data():
    update_dxf_geometry()
    grid = normalize_grid_model()
    slab = build_slab_from_grid()

    return {
        "grid": grid,
        "slab": slab,
    }


# =========================================================
# STEEL / BBS ENGINE
# =========================================================

def steel_unit_weight(diameter_mm):
    d = safe_float(diameter_mm)

    if d <= 0:
        return 0.0

    return (d * d) / 162.0


def normalize_bbs_row(row, index):
    if not isinstance(row, dict):
        row = {}

    diameter = safe_float(
        row.get("diameter", 0)
    )

    total_length = safe_float(
        row.get("total_length", 0)
    )

    number_of_bars = safe_int(
        row.get("number_of_bars", 0)
    )

    spacing = safe_float(
        row.get("spacing", 0)
    )

    unit_weight = steel_unit_weight(
        diameter
    )

    total_weight = (
        total_length * unit_weight
    )

    if total_weight <= 0 and number_of_bars > 0:
        cut_length = safe_float(
            row.get("cut_length", 0)
        )

        total_length = (
            cut_length * number_of_bars
        )

        total_weight = (
            total_length * unit_weight
        )

    return {
        "mark": row.get(
            "mark",
            f"B{index + 1}",
        ),
        "member_type": row.get(
            "member_type",
            "GENERAL",
        ),
        "member_id": row.get(
            "member_id",
            "",
        ),
        "diameter": diameter,
        "spacing": spacing,
        "quantity": row.get(
            "quantity",
            number_of_bars,
        ),
        "cut_length": safe_float(
            row.get("cut_length", 0)
        ),
        "number_of_bars": number_of_bars,
        "total_length": total_length,
        "unit_weight": unit_weight,
        "total_weight": total_weight,
        "remarks": row.get(
            "remarks",
            "PRELIMINARY",
        ),
    }


def build_bbs_if_missing():
    current = st.session_state.get(
        "bbs_model",
        {},
    )

    if isinstance(current, dict):
        existing_rows = current.get(
            "rows",
            [],
        )

        if isinstance(existing_rows, list) and existing_rows:
            return normalize_bbs_model()

    rows = []

    beams = st.session_state.get(
        "beam_model",
        {},
    )

    beam_items = beams.get("beams", [])

    if isinstance(beam_items, dict):
        beam_items = list(
            beam_items.values()
        )

    inputs = st.session_state.bbs_inputs

    for i, beam in enumerate(
        beam_items or []
    ):
        span = safe_float(
            beam.get(
                "span",
                beam.get("length", 4.0),
            ),
            4.0,
        )

        rows.append({
            "mark": f"BM-{i + 1}",
            "member_type": "BEAM",
            "member_id": beam.get(
                "id",
                f"B{i + 1}",
            ),
            "diameter": inputs[
                "beam_main_dia"
            ],
            "cut_length": span,
            "number_of_bars": 4,
            "spacing": 0,
            "remarks": "Preliminary beam main bars",
        })

        stirrup_count = max(
            2,
            int(
                (span * 1000)
                / max(
                    1,
                    inputs[
                        "beam_stirrup_spacing"
                    ],
                )
            ) + 1,
        )

        stirrup_length = max(
            0.5,
            2 * (
                inputs["clear_cover_beam"]
            ),
        )

        rows.append({
            "mark": f"BS-{i + 1}",
            "member_type": "BEAM STIRRUP",
            "member_id": beam.get(
                "id",
                f"B{i + 1}",
            ),
            "diameter": inputs[
                "beam_stirrup_dia"
            ],
            "cut_length": stirrup_length,
            "number_of_bars": stirrup_count,
            "spacing": inputs[
                "beam_stirrup_spacing"
            ],
            "remarks": "Preliminary stirrups",
        })

    columns = st.session_state.get(
        "column_model",
        {},
    )

    column_items = columns.get(
        "columns",
        [],
    )

    if isinstance(column_items, dict):
        column_items = list(
            column_items.values()
        )

    for i, column in enumerate(
        column_items or []
    ):
        height = safe_float(
            column.get(
                "height",
                3.0,
            ),
            3.0,
        )

        rows.append({
            "mark": f"CM-{i + 1}",
            "member_type": "COLUMN",
            "member_id": column.get(
                "id",
                f"C{i + 1}",
            ),
            "diameter": inputs[
                "column_main_dia"
            ],
            "cut_length": height,
            "number_of_bars": 8,
            "spacing": 0,
            "remarks": "Preliminary column bars",
        })

    # Slab reinforcement
    slab = st.session_state.get(
        "slab_model",
        {},
    )

    slabs = slab.get(
        "slabs",
        [],
    )

    for i, panel in enumerate(
        slabs or []
    ):
        short_span = safe_float(
            panel.get(
                "short_span",
                3.0,
            ),
            3.0,
        )

        long_span = safe_float(
            panel.get(
                "long_span",
                4.0,
            ),
            4.0,
        )

        rows.append({
            "mark": f"SM-{i + 1}",
            "member_type": "SLAB MAIN",
            "member_id": panel.get(
                "id",
                f"S{i + 1}",
            ),
            "diameter": inputs[
                "slab_main_dia"
            ],
            "cut_length": short_span,
            "number_of_bars": max(
                2,
                int(
                    long_span * 1000
                    / inputs[
                        "slab_main_spacing"
                    ]
                ) + 1,
            ),
            "spacing": inputs[
                "slab_main_spacing"
            ],
            "remarks": "Preliminary slab main reinforcement",
        })

        rows.append({
            "mark": f"SD-{i + 1}",
            "member_type": "SLAB DISTRIBUTION",
            "member_id": panel.get(
                "id",
                f"S{i + 1}",
            ),
            "diameter": inputs[
                "slab_distribution_dia"
            ],
            "cut_length": long_span,
            "number_of_bars": max(
                2,
                int(
                    short_span * 1000
                    / inputs[
                        "slab_distribution_spacing"
                    ]
                ) + 1,
            ),
            "spacing": inputs[
                "slab_distribution_spacing"
            ],
            "remarks": "Preliminary slab distribution reinforcement",
        })

    # Foundation reinforcement
    foundation = st.session_state.get(
        "foundation_model",
        {},
    )

    footings = foundation.get(
        "footings",
        [],
    )

    for i, footing in enumerate(
        footings or []
    ):
        size = safe_float(
            footing.get(
                "size",
                footing.get(
                    "side",
                    1.5,
                ),
            ),
            1.5,
        )

        rows.append({
            "mark": f"FM-{i + 1}",
            "member_type": "FOOTING",
            "member_id": footing.get(
                "id",
                f"F{i + 1}",
            ),
            "diameter": inputs[
                "footing_main_dia"
            ],
            "cut_length": size,
            "number_of_bars": max(
                2,
                int(
                    size * 1000
                    / inputs[
                        "footing_spacing"
                    ]
                ) + 1,
            ),
            "spacing": inputs[
                "footing_spacing"
            ],
            "remarks": "Preliminary footing reinforcement",
        })

    normalized = [
        normalize_bbs_row(
            row,
            i,
        )
        for i, row in enumerate(rows)
    ]

    st.session_state.bbs_model = {
        "rows": normalized,
        "generated_at": now_string(),
        "source": "RAZASTR preliminary BBS engine",
    }

    return normalize_bbs_model()


def normalize_bbs_model():
    model = st.session_state.get(
        "bbs_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    rows = model.get(
        "rows",
        [],
    )

    if not isinstance(rows, list):
        rows = []

    normalized_rows = []

    for i, row in enumerate(rows):
        normalized_rows.append(
            normalize_bbs_row(
                row,
                i,
            )
        )

    total_weight = sum(
        safe_float(
            row.get(
                "total_weight",
                0,
            )
        )
        for row in normalized_rows
    )

    model["rows"] = normalized_rows
    model["total_steel_weight"] = total_weight
    model["total_bars"] = sum(
        safe_int(
            row.get(
                "number_of_bars",
                0,
            )
        )
        for row in normalized_rows
    )

    model["generated_at"] = (
        model.get(
            "generated_at",
            now_string(),
        )
    )

    st.session_state.bbs_model = model

    return model


# =========================================================
# FOUNDATION ENGINE NORMALIZATION
# =========================================================

def normalize_foundation_model():
    model = st.session_state.get(
        "foundation_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    inputs = st.session_state.foundation_inputs

    sbc = safe_float(
        inputs.get("sbc", 150),
        150,
    )

    model["sbc"] = sbc
    model["footing_type"] = inputs.get(
        "footing_type",
        "Isolated Footing",
    )

    footings = model.get(
        "footings",
        [],
    )

    if not isinstance(footings, list):
        footings = []

    normalized = []

    for i, footing in enumerate(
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
                footing.get(
                    "side",
                    0,
                ),
            )
        )

        design_load = safe_float(
            footing.get(
                "design_load",
                footing.get(
                    "load",
                    0,
                ),
            )
        )

        area = (
            size * size
            if size > 0
            else 0
        )

        pressure = (
            design_load / area
            if area > 0
            else 0
        )

        footing["id"] = footing.get(
            "id",
            f"F{i + 1}",
        )

        footing["size"] = size
        footing["area"] = area
        footing["design_load"] = design_load
        footing["soil_pressure"] = pressure
        footing["sbc"] = sbc
        footing["sbc_check"] = (
            pressure <= sbc
            if sbc > 0 and area > 0
            else False
        )

        normalized.append(
            footing
        )

    model["footings"] = normalized
    model["count"] = len(normalized)

    st.session_state.foundation_model = model

    return model


# =========================================================
# DRAWING MODEL
# =========================================================

def normalize_drawing_model():
    model = st.session_state.get(
        "structural_drawing_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    sheets = model.get(
        "sheets",
        [],
    )

    if not isinstance(sheets, list):
        sheets = []

    default_sheets = [
        {
            "sheet_no": "S-01",
            "title": "COLUMN & GRID LAYOUT",
        },
        {
            "sheet_no": "S-02",
            "title": "BEAM LAYOUT",
        },
        {
            "sheet_no": "S-03",
            "title": "SLAB LAYOUT",
        },
        {
            "sheet_no": "S-04",
            "title": "FOUNDATION LAYOUT",
        },
        {
            "sheet_no": "S-05",
            "title": "STAIR STRUCTURAL LAYOUT",
        },
    ]

    if not sheets:
        sheets = default_sheets

    model["sheets"] = sheets
    model["status"] = "PRELIMINARY"
    model["engineer_verification_required"] = True

    st.session_state.structural_drawing_model = model

    return model


# =========================================================
# BOQ ENGINE
# =========================================================

def normalize_boq_model():
    model = st.session_state.get(
        "boq_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    bbs = normalize_bbs_model()

    items = model.get(
        "items",
        [],
    )

    if not isinstance(items, list):
        items = []

    steel_weight = safe_float(
        bbs.get(
            "total_steel_weight",
            0,
        )
    )

    steel_rate = safe_float(
        st.session_state.boq_inputs.get(
            "steel_rate",
            75000,
        )
    )

    steel_item = None

    for item in items:
        if not isinstance(item, dict):
            continue

        description = str(
            item.get(
                "description",
                "",
            )
        ).lower()

        if "steel" in description or "reinforcement" in description:
            steel_item = item
            break

    if steel_item is None:
        steel_item = {
            "item_code": "BOQ-STEEL",
            "description": "Reinforcement Steel",
            "unit": "kg",
            "quantity": steel_weight,
            "rate": steel_rate,
            "amount": steel_weight * steel_rate,
            "source": "BBS",
        }

        items.append(steel_item)

    else:
        steel_item["quantity"] = steel_weight
        steel_item["rate"] = steel_rate
        steel_item["amount"] = (
            steel_weight * steel_rate
        )
        steel_item["source"] = "BBS"

    total = 0.0

    for item in items:
        if not isinstance(item, dict):
            continue

        quantity = safe_float(
            item.get(
                "quantity",
                0,
            )
        )

        rate = safe_float(
            item.get(
                "rate",
                0,
            )
        )

        amount = quantity * rate

        item["amount"] = amount

        if amount >= 0:
            total += amount

    model["items"] = items
    model["total_estimated_cost"] = total
    model["steel_source"] = "BBS"
    model["status"] = "PRELIMINARY"

    st.session_state.boq_model = model

    return model


# =========================================================
# QA ENGINE
# =========================================================

def qa_issue(
    severity,
    category,
    code,
    message,
    root_cause="",
    correction="",
):
    return {
        "severity": severity,
        "category": category,
        "code": code,
        "message": message,
        "root_cause": root_cause,
        "correction": correction,
    }


def run_full_qa():
    issues = []

    # -----------------------------------------------------
    # Synchronize actual geometry first
    # -----------------------------------------------------

    update_dxf_geometry()
    grid = normalize_grid_model()
    slab = build_slab_from_grid()

    foundation = normalize_foundation_model()
    bbs = normalize_bbs_model()
    drawing = normalize_drawing_model()
    boq = normalize_boq_model()

    # -----------------------------------------------------
    # MODEL
    # -----------------------------------------------------

    if not st.session_state.get(
        "structural_model"
    ):
        issues.append(
            qa_issue(
                "WARNING",
                "MODEL",
                "STRUCTURAL_MODEL",
                "Structural model is empty.",
                "No structural model is currently stored.",
                "Create or synchronize the structural model.",
            )
        )

    # -----------------------------------------------------
    # GRID X
    # -----------------------------------------------------

    x_lines = grid.get(
        "x_lines",
        [],
    )

    if len(x_lines) < 2:
        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_X",
                "Insufficient X grid lines.",
                "Valid X coordinates were not synchronized from available structural or DXF geometry.",
                "Upload/process a valid DXF architecture plan or provide verified structural X coordinates.",
            )
        )

    # -----------------------------------------------------
    # GRID Y
    # -----------------------------------------------------

    y_lines = grid.get(
        "y_lines",
        [],
    )

    if len(y_lines) < 2:
        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_Y",
                "Insufficient Y grid lines.",
                "Valid Y coordinates were not synchronized from available structural or DXF geometry.",
                "Upload/process a valid DXF architecture plan or provide verified structural Y coordinates.",
            )
        )

    # -----------------------------------------------------
    # GRID SPACING
    # -----------------------------------------------------

    for i, span in enumerate(
        grid.get("x_spans", [])
    ):
        if safe_float(span) <= 0:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "GRID",
                    f"X_SPAN_{i + 1}",
                    "Invalid X grid spacing.",
                    "Adjacent X grid coordinates are identical or invalid.",
                    "Verify grid coordinates.",
                )
            )

    for i, span in enumerate(
        grid.get("y_spans", [])
    ):
        if safe_float(span) <= 0:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "GRID",
                    f"Y_SPAN_{i + 1}",
                    "Invalid Y grid spacing.",
                    "Adjacent Y grid coordinates are identical or invalid.",
                    "Verify grid coordinates.",
                )
            )

    # -----------------------------------------------------
    # SLAB CLASSIFICATION
    # -----------------------------------------------------

    slabs = slab.get(
        "slabs",
        [],
    )

    if not slabs:
        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab system classification missing.",
                "No valid slab panel could be generated from the synchronized structural grid.",
                "Resolve X/Y grid synchronization first, then regenerate slab panels.",
            )
        )
    else:
        for panel in slabs:
            classification = str(
                panel.get(
                    "classification",
                    "",
                )
            ).strip()

            if classification not in [
                "One-Way",
                "Two-Way",
            ]:
                issues.append(
                    qa_issue(
                        "CRITICAL",
                        "SLAB",
                        "CLASSIFICATION",
                        f"Invalid slab classification for {panel.get('id', 'UNKNOWN')}.",
                        "Slab aspect-ratio classification is missing or invalid.",
                        "Regenerate slab panels from verified grid spans.",
                    )
                )

    # -----------------------------------------------------
    # FOUNDATION SBC
    # -----------------------------------------------------

    sbc = safe_float(
        foundation.get(
            "sbc",
            0,
        )
    )

    if sbc <= 0:
        issues.append(
            qa_issue(
                "CRITICAL",
                "FOUNDATION",
                "SBC",
                "Foundation SBC is invalid.",
                "Allowable soil bearing capacity is zero or missing.",
                "Enter verified geotechnical SBC.",
            )
        )

    for footing in foundation.get(
        "footings",
        [],
    ):
        pressure = safe_float(
            footing.get(
                "soil_pressure",
                0,
            )
        )

        if pressure > sbc and sbc > 0:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "FOUNDATION",
                    footing.get(
                        "id",
                        "FOOTING",
                    ),
                    "Soil pressure exceeds SBC.",
                    (
                        f"Calculated pressure "
                        f"{pressure:.2f} kN/m² exceeds "
                        f"SBC {sbc:.2f} kN/m²."
                    ),
                    "Increase footing size or revise the verified foundation design.",
                )
            )

    # -----------------------------------------------------
    # BBS
    # -----------------------------------------------------

    bbs_weight = safe_float(
        bbs.get(
            "total_steel_weight",
            0,
        )
    )

    if bbs_weight <= 0:
        issues.append(
            qa_issue(
                "CRITICAL",
                "BBS",
                "STEEL_WEIGHT",
                "BBS steel weight is zero or missing.",
                "No valid reinforcement quantity/length/diameter combination was found.",
                "Regenerate BBS from the structural model.",
            )
        )

    # -----------------------------------------------------
    # BOQ
    # -----------------------------------------------------

    boq_items = boq.get(
        "items",
        [],
    )

    if not isinstance(
        boq_items,
        list,
    ):
        boq_items = []

    if not boq_items:
        issues.append(
            qa_issue(
                "WARNING",
                "BOQ",
                "NO_ITEMS",
                "BOQ has no items.",
                "No quantity/rate items are currently stored.",
                "Generate the preliminary BOQ.",
            )
        )

    for item in boq_items:
        quantity = safe_float(
            item.get(
                "quantity",
                0,
            )
        )

        rate = safe_float(
            item.get(
                "rate",
                0,
            )
        )

        if quantity < 0:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "BOQ",
                    "NEGATIVE_QUANTITY",
                    "BOQ contains a negative quantity.",
                    "Negative quantity is not valid for a BOQ item.",
                    "Correct the quantity.",
                )
            )

        if rate < 0:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "BOQ",
                    "NEGATIVE_RATE",
                    "BOQ contains a negative rate.",
                    "Negative rate is not valid.",
                    "Correct the rate.",
                )
            )

    # -----------------------------------------------------
    # BBS ↔ BOQ STEEL
    # -----------------------------------------------------

    boq_steel_weight = 0.0

    for item in boq_items:
        description = str(
            item.get(
                "description",
                "",
            )
        ).lower()

        if (
            "steel" in description
            or "reinforcement" in description
        ):
            boq_steel_weight += safe_float(
                item.get(
                    "quantity",
                    0,
                )
            )

    if bbs_weight > 0:
        difference = abs(
            boq_steel_weight - bbs_weight
        )

        tolerance = max(
            1.0,
            0.01 * bbs_weight,
        )

        if difference > tolerance:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "BBS-BOQ",
                    "STEEL_MISMATCH",
                    "BBS and BOQ steel quantities do not match.",
                    (
                        f"BBS = {bbs_weight:.2f} kg; "
                        f"BOQ = {boq_steel_weight:.2f} kg."
                    ),
                    "BOQ reinforcement steel must use BBS total steel weight as the single source of truth.",
                )
            )

    # -----------------------------------------------------
    # DRAWINGS
    # -----------------------------------------------------

    if not drawing.get("sheets"):
        issues.append(
            qa_issue(
                "CRITICAL",
                "DRAWING",
                "SHEETS",
                "Structural drawing sheets are missing.",
                "No structural drawing sheet model exists.",
                "Generate structural drawing sheets.",
            )
        )

    # -----------------------------------------------------
    # MATERIAL
    # -----------------------------------------------------

    concrete_grade = str(
        st.session_state.material_data.get(
            "concrete_grade",
            "",
        )
    ).strip()

    steel_grade = str(
        st.session_state.material_data.get(
            "steel_grade",
            "",
        )
    ).strip()

    if not concrete_grade:
        issues.append(
            qa_issue(
                "WARNING",
                "MATERIAL",
                "CONCRETE_GRADE",
                "Concrete grade is missing.",
                "Material database has no concrete grade.",
                "Enter verified concrete grade.",
            )
        )

    if not steel_grade:
        issues.append(
            qa_issue(
                "WARNING",
                "MATERIAL",
                "STEEL_GRADE",
                "Steel grade is missing.",
                "Material database has no steel grade.",
                "Enter verified steel grade.",
            )
        )

    # -----------------------------------------------------
    # ENGINEER REVIEW
    # -----------------------------------------------------

    review = st.session_state.get(
        "engineer_review_data",
        {},
    )

    if not review.get(
        "engineer_name"
    ):
        issues.append(
            qa_issue(
                "WARNING",
                "ENGINEER",
                "IDENTITY",
                "Engineer identity is not completed.",
                "Engineer name is blank.",
                "Qualified engineer must enter review identity.",
            )
        )

    # -----------------------------------------------------
    # STATUS
    # -----------------------------------------------------

    critical_count = sum(
        1
        for issue in issues
        if issue.get("severity") == "CRITICAL"
    )

    warning_count = sum(
        1
        for issue in issues
        if issue.get("severity") == "WARNING"
    )

    if critical_count > 0:
        overall = (
            "BLOCKED — CRITICAL ISSUES"
        )
    elif warning_count > 0:
        overall = (
            "CONDITIONAL — REVIEW WARNINGS"
        )
    else:
        overall = (
            "PASS — NO AUTOMATED QA WARNINGS"
        )

    qa = {
        "run_at": now_string(),
        "app_version": APP_VERSION,
        "overall_status": overall,
        "critical_count": critical_count,
        "warning_count": warning_count,
        "issues": issues,
        "grid": grid,
        "slab": slab,
        "bbs": bbs,
        "boq": boq,
        "foundation": foundation,
    }

    st.session_state.qa_model = qa

    st.session_state.qa_history.append({
        "run_at": qa["run_at"],
        "overall_status": overall,
        "critical_count": critical_count,
        "warning_count": warning_count,
    })

    return qa


# =========================================================
# ENGINEER APPROVAL GATE
# =========================================================

def engineer_approval_allowed():
    qa = st.session_state.get(
        "qa_model",
        {},
    )

    critical_count = safe_int(
        qa.get(
            "critical_count",
            999,
        )
    )

    review = st.session_state.get(
        "engineer_review_data",
        {},
    )

    identity_complete = bool(
        review.get("engineer_name")
        and review.get(
            "engineer_registration"
        )
        and review.get("review_date")
    )

    checklist_complete = all([
        bool(
            review.get(
                "approve_structural_model",
                False,
            )
        ),
        bool(
            review.get(
                "approve_bbs",
                False,
            )
        ),
        bool(
            review.get(
                "approve_boq",
                False,
            )
        ),
        bool(
            review.get(
                "approve_drawings",
                False,
            )
        ),
    ])

    declaration = bool(
        review.get(
            "final_declaration",
            False,
        )
    )

    return (
        critical_count == 0
        and identity_complete
        and checklist_complete
        and declaration
    )


def create_final_package():
    qa = st.session_state.get(
        "qa_model",
        {},
    )

    if safe_int(
        qa.get(
            "critical_count",
            999,
        )
    ) > 0:
        return None

    review = st.session_state.get(
        "engineer_review_data",
        {},
    )

    package = {
        "package_id": (
            f"RAZASTR-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        ),
        "created_at": now_string(),
        "app_version": APP_VERSION,

        "status": (
            "PRELIMINARY — ENGINEER VERIFIED"
            if engineer_approval_allowed()
            else "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
        ),

        "disclaimer": DISCLAIMER,

        "grid_model": st.session_state.grid_model,
        "slab_model": st.session_state.slab_model,
        "structural_model": st.session_state.structural_model,
        "column_model": st.session_state.column_model,
        "beam_model": st.session_state.beam_model,
        "foundation_model": st.session_state.foundation_model,
        "bbs_model": st.session_state.bbs_model,
        "boq_model": st.session_state.boq_model,
        "drawing_model": st.session_state.structural_drawing_model,
        "qa_model": qa,
        "engineer_review": review,
    }

    st.session_state.final_package = package

    return package


# =========================================================
# PAGE - DASHBOARD
# =========================================================

def page_dashboard():
    st.title("🏗️ RAZASTR")
    st.caption(APP_VERSION)

    st.info(
        "Architecture → Structural Model → Grid → "
        "Column → Beam → Slab → Foundation → "
        "BBS → BOQ → QA → Engineer Approval"
    )

    project = get_current_project()

    if project:
        st.success(
            f"Current Project: {project.get('name', 'Untitled')}"
        )
    else:
        st.warning(
            "No project selected."
        )

    qa = st.session_state.get(
        "qa_model",
        {},
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Grid X",
        len(
            st.session_state.grid_model.get(
                "x_lines",
                [],
            )
        ),
    )

    col2.metric(
        "Grid Y",
        len(
            st.session_state.grid_model.get(
                "y_lines",
                [],
            )
        ),
    )

    col3.metric(
        "Slab Panels",
        len(
            st.session_state.slab_model.get(
                "slabs",
                [],
            )
        ),
    )

    col4.metric(
        "QA Critical",
        qa.get(
            "critical_count",
            "-",
        ),
    )

    st.subheader("Current QA Status")

    if qa:
        status = qa.get(
            "overall_status",
            "QA NOT RUN",
        )

        if "BLOCKED" in status:
            st.error(status)
        elif "CONDITIONAL" in status:
            st.warning(status)
        else:
            st.success(status)

    else:
        st.info(
            "Run Structural QA from the QA page."
        )


# =========================================================
# PAGE - PROJECT
# =========================================================

def page_project():
    st.title("📁 Project")

    name = st.text_input(
        "Project Name",
        key="build19f2_project_name",
    )

    if st.button(
        "Create Project",
        key="build19f2_create_project",
        width="stretch",
    ):
        if name.strip():
            create_project(name)
            st.success(
                "Project created."
            )
        else:
            st.error(
                "Enter project name."
            )

    if st.session_state.projects:
        st.subheader("Projects")

        for project in st.session_state.projects:
            st.write(
                f"**{project.get('name', 'Untitled')}** "
                f"— {project.get('id', '')}"
            )

            if st.button(
                f"Select {project.get('name', 'Project')}",
                key=f"build19f2_select_{project.get('id', '')}",
            ):
                st.session_state.current_project = project.get(
                    "id"
                )
                st.success(
                    "Project selected."
                )


# =========================================================
# PAGE - ARCHITECTURE
# =========================================================

def page_architecture():
    st.title("📐 Architecture Plan")

    uploaded = st.file_uploader(
        "Upload Architecture Plan",
        type=[
            "dxf",
            "pdf",
            "png",
            "jpg",
            "jpeg",
        ],
        key="build19f2_arch_upload",
    )

    if st.button(
        "Process Architecture File",
        key="build19f2_process_arch",
        width="stretch",
    ):

        if uploaded is None:
            st.error(
                "Please upload a file first."
            )
            return

        path = save_uploaded_file(
            uploaded
        )

        metadata = {
            "name": uploaded.name,
            "type": uploaded.type,
            "size": uploaded.size,
            "path": path,
            "uploaded_at": now_string(),
        }

        st.session_state.architecture_files.append(
            metadata
        )

        if uploaded.name.lower().endswith(
            ".dxf"
        ):
            result = extract_dxf_geometry(
                path
            )

            st.session_state.dxf_analysis_result = result

            if result.get("available"):
                st.success(
                    result.get(
                        "message",
                        "DXF processed.",
                    )
                )

                st.info(
                    "DXF geometry is now available "
                    "for actual Grid X/Y synchronization."
                )
            else:
                st.error(
                    result.get(
                        "message",
                        "DXF processing failed.",
                    )
                )
        else:
            st.info(
                "File stored. "
                "DXF geometry synchronization requires a DXF plan."
            )

    files = st.session_state.architecture_files

    if files:
        st.subheader("Uploaded Files")

        for item in files:
            st.write(
                f"📄 {item.get('name', 'Unknown')} "
                f"— {item.get('type', '')}"
            )

    dxf = st.session_state.dxf_analysis_result

    if dxf:
        st.subheader("DXF Geometry Summary")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Entities",
            dxf.get(
                "entities_processed",
                0,
            ),
        )

        c2.metric(
            "X Observations",
            len(
                dxf.get(
                    "x_values",
                    [],
                )
            ),
        )

        c3.metric(
            "Y Observations",
            len(
                dxf.get(
                    "y_values",
                    [],
                )
            ),
        )

        st.write(
            dxf.get(
                "message",
                "",
            )
        )

        if dxf.get("entity_counts"):
            st.json(
                dxf.get(
                    "entity_counts"
                )
            )


# =========================================================
# PAGE - GRID
# =========================================================

def page_grid():
    st.title("📏 Grid Engine")

    if st.button(
        "SYNC ACTUAL GRID FROM DXF / STRUCTURAL DATA",
        key="build19f2_sync_grid",
        width="stretch",
    ):
        result = synchronize_structural_data()

        st.success(
            "Grid and slab synchronization completed."
        )

        st.json({
            "grid_source": result["grid"].get(
                "source"
            ),
            "x_count": result["grid"].get(
                "x_count"
            ),
            "y_count": result["grid"].get(
                "y_count"
            ),
            "slab_count": result["slab"].get(
                "count"
            ),
        })

    grid = normalize_grid_model()

    st.subheader("Grid Synchronization Result")

    st.write(
        f"**Source:** {grid.get('source', 'UNKNOWN')}"
    )

    st.write(
        f"**X Grid Lines:** {grid.get('x_count', 0)}"
    )

    st.write(
        f"**Y Grid Lines:** {grid.get('y_count', 0)}"
    )

    if grid.get("x_lines"):
        st.write(
            "X Coordinates:",
            [
                round(
                    safe_float(x),
                    4,
                )
                for x in grid["x_lines"]
            ],
        )

    if grid.get("y_lines"):
        st.write(
            "Y Coordinates:",
            [
                round(
                    safe_float(y),
                    4,
                )
                for y in grid["y_lines"]
            ],
        )

    if grid.get("x_spans"):
        st.write(
            "X Spans:",
            [
                round(
                    safe_float(x),
                    4,
                )
                for x in grid["x_spans"]
            ],
        )

    if grid.get("y_spans"):
        st.write(
            "Y Spans:",
            [
                round(
                    safe_float(y),
                    4,
                )
                for y in grid["y_spans"]
            ],
        )

    st.subheader("Slab Panels")

    slab = build_slab_from_grid()

    if slab.get("slabs"):
        for panel in slab["slabs"]:
            st.write(
                f"**{panel['id']}** | "
                f"{panel['grid_x']} / {panel['grid_y']} | "
                f"{panel['span_x']:.3f} × "
                f"{panel['span_y']:.3f} | "
                f"**{panel['classification']}**"
            )
    else:
        st.warning(
            "No slab panels generated. "
            "Valid X and Y grid coordinates are required."
        )


# =========================================================
# PAGE - DESIGN
# =========================================================

def page_design():
    st.title("🧮 Preliminary Structural Design")

    inputs = st.session_state.design_inputs

    c1, c2 = st.columns(2)

    with c1:
        inputs["live_load"] = st.number_input(
            "Live Load kN/m²",
            value=float(inputs["live_load"]),
            key="build19f2_live_load",
        )

        inputs["wall_load"] = st.number_input(
            "Wall Load kN/m",
            value=float(inputs["wall_load"]),
            key="build19f2_wall_load",
        )

        inputs["number_of_floors"] = st.number_input(
            "Number of Floors",
            min_value=1,
            value=int(inputs["number_of_floors"]),
            key="build19f2_floor_count",
        )

    with c2:
        inputs["cover_slab_thickness"] = st.number_input(
            "Slab Thickness m",
            min_value=0.05,
            value=float(
                inputs[
                    "cover_slab_thickness"
                ]
            ),
            key="build19f2_slab_thickness",
        )

        inputs["beam_width"] = st.number_input(
            "Beam Width m",
            min_value=0.10,
            value=float(
                inputs["beam_width"]
            ),
            key="build19f2_beam_width",
        )

        inputs["beam_depth"] = st.number_input(
            "Beam Depth m",
            min_value=0.15,
            value=float(
                inputs["beam_depth"]
            ),
            key="build19f2_beam_depth",
        )

    slab_self_weight = (
        inputs["cover_slab_thickness"]
        * inputs["unit_weight_rc"]
    )

    dead_load = (
        slab_self_weight
        + inputs["floor_finish_load"]
        + inputs["ceiling_services_load"]
    )

    service_load = (
        dead_load
        + inputs["live_load"]
    )

    factored_load = (
        1.5
        * service_load
    )

    st.subheader("Preliminary Load Summary")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Slab Self Weight",
        f"{slab_self_weight:.2f} kN/m²",
    )

    c2.metric(
        "Dead Load",
        f"{dead_load:.2f} kN/m²",
    )

    c3.metric(
        "Factored Load",
        f"{factored_load:.2f} kN/m²",
    )

    st.info(
        "Loads are preliminary screening values only."
    )


# =========================================================
# PAGE - BBS
# =========================================================

def page_bbs():
    st.title("🔩 BBS Engine")

    if st.button(
        "GENERATE / NORMALIZE BBS",
        key="build19f2_bbs",
        width="stretch",
    ):
        build_bbs_if_missing()
        st.success(
            "BBS generated/normalized."
        )

    bbs = normalize_bbs_model()

    st.metric(
        "Total Steel",
        f"{bbs.get('total_steel_weight', 0):.2f} kg",
    )

    rows = bbs.get(
        "rows",
        [],
    )

    if rows:
        st.dataframe(
            rows,
            width="stretch",
        )
    else:
        st.warning(
            "No BBS rows available."
        )


# =========================================================
# PAGE - BOQ
# =========================================================

def page_boq():
    st.title("📦 BOQ Engine")

    if st.button(
        "GENERATE / NORMALIZE BOQ",
        key="build19f2_boq",
        width="stretch",
    ):
        normalize_bbs_model()
        normalize_boq_model()

        st.success(
            "BOQ synchronized with BBS."
        )

    boq = normalize_boq_model()

    st.metric(
        "Estimated Cost",
        f"₹ {boq.get('total_estimated_cost', 0):,.2f}",
    )

    if boq.get("items"):
        st.dataframe(
            boq["items"],
            width="stretch",
        )


# =========================================================
# PAGE - QA
# =========================================================

def page_qa():
    st.title("🛡️ Structural QA")

    st.info(
        "QA is an automated consistency check. "
        "QA PASS does not mean construction approval."
    )

    if st.button(
        "RUN FULL STRUCTURAL QA",
        key="build19f2_run_qa",
        width="stretch",
    ):
        qa = run_full_qa()

        if (
            qa["critical_count"]
            > 0
        ):
            st.error(
                qa["overall_status"]
            )
        elif (
            qa["warning_count"]
            > 0
        ):
            st.warning(
                qa["overall_status"]
            )
        else:
            st.success(
                qa["overall_status"]
            )

    qa = st.session_state.get(
        "qa_model",
        {},
    )

    if not qa:
        st.info(
            "QA has not been run yet."
        )
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Overall",
        qa.get(
            "overall_status",
            "-",
        ),
    )

    c2.metric(
        "Critical",
        qa.get(
            "critical_count",
            0,
        ),
    )

    c3.metric(
        "Warnings",
        qa.get(
            "warning_count",
            0,
        ),
    )

    issues = qa.get(
        "issues",
        [],
    )

    if issues:
        st.subheader(
            "QA Issues"
        )

        for issue in issues:

            severity = issue.get(
                "severity",
                "WARNING",
            )

            text_value = (
                f"**{severity} | "
                f"{issue.get('category')} | "
                f"{issue.get('code')}**\n\n"
                f"{issue.get('message')}\n\n"
                f"Root Cause: "
                f"{issue.get('root_cause')}\n\n"
                f"Correction: "
                f"{issue.get('correction')}"
            )

            if severity == "CRITICAL":
                st.error(text_value)
            else:
                st.warning(text_value)

    st.subheader(
        "Synchronized Grid"
    )

    grid = qa.get(
        "grid",
        {},
    )

    st.write(
        "Source:",
        grid.get(
            "source",
            "UNKNOWN",
        ),
    )

    st.write(
        "X:",
        grid.get(
            "x_lines",
            [],
        ),
    )

    st.write(
        "Y:",
        grid.get(
            "y_lines",
            [],
        ),
    )

    st.subheader(
        "Slab Classification"
    )

    slab = qa.get(
        "slab",
        {},
    )

    for panel in slab.get(
        "slabs",
        [],
    ):
        st.write(
            f"{panel.get('id')} — "
            f"{panel.get('classification')} — "
            f"{panel.get('span_x'):.3f} × "
            f"{panel.get('span_y'):.3f}"
        )


# =========================================================
# PAGE - ENGINEER APPROVAL
# =========================================================

def page_engineer_approval():
    st.title("👷 Engineer Approval Gate")

    st.error(
        "Construction approval is NOT granted automatically."
    )

    review = st.session_state.engineer_review_data

    review["engineer_name"] = st.text_input(
        "Engineer Name",
        value=review.get(
            "engineer_name",
            "",
        ),
        key="build19f2_engineer_name",
    )

    review["engineer_registration"] = st.text_input(
        "Engineer Registration / License",
        value=review.get(
            "engineer_registration",
            "",
        ),
        key="build19f2_engineer_reg",
    )

    review["review_date"] = st.date_input(
        "Review Date",
        value=(
            datetime.now().date()
        ),
        key="build19f2_review_date",
    ).isoformat()

    review["status"] = st.selectbox(
        "Review Status",
        [
            "Pending Engineer Review",
            "Reviewed - Revisions Required",
            "Reviewed - Approved for Further Documentation",
        ],
        index=[
            "Pending Engineer Review",
            "Reviewed - Revisions Required",
            "Reviewed - Approved for Further Documentation",
        ].index(
            review.get(
                "status",
                "Pending Engineer Review",
            )
        ),
        key="build19f2_review_status",
    )

    review["remarks"] = st.text_area(
        "Engineer Remarks",
        value=review.get(
            "remarks",
            "",
        ),
        key="build19f2_review_remarks",
    )

    st.subheader(
        "Engineer Checklist"
    )

    review[
        "approve_structural_model"
    ] = st.checkbox(
        "I have reviewed the preliminary structural model.",
        value=review.get(
            "approve_structural_model",
            False,
        ),
        key="build19f2_check_model",
    )

    review[
        "approve_bbs"
    ] = st.checkbox(
        "I have reviewed the BBS.",
        value=review.get(
            "approve_bbs",
            False,
        ),
        key="build19f2_check_bbs",
    )

    review[
        "approve_boq"
    ] = st.checkbox(
        "I have reviewed the BOQ.",
        value=review.get(
            "approve_boq",
            False,
        ),
        key="build19f2_check_boq",
    )

    review[
        "approve_drawings"
    ] = st.checkbox(
        "I have reviewed the structural drawings.",
        value=review.get(
            "approve_drawings",
            False,
        ),
        key="build19f2_check_drawings",
    )

    review[
        "final_declaration"
    ] = st.checkbox(
        "I confirm that final structural verification and professional approval are required before construction.",
        value=review.get(
            "final_declaration",
            False,
        ),
        key="build19f2_final_declaration",
    )

    qa = st.session_state.get(
        "qa_model",
        {},
    )

    critical = safe_int(
        qa.get(
            "critical_count",
            999,
        )
    )

    if critical > 0:
        st.error(
            f"Approval BLOCKED: {critical} critical QA issue(s) remain."
        )
    else:
        st.success(
            "No automated critical QA issues detected."
        )

    if st.button(
        "SAVE ENGINEER REVIEW",
        key="build19f2_save_review",
        width="stretch",
    ):
        st.session_state.engineer_review_data = review

        if engineer_approval_allowed():
            review["status"] = (
                "Reviewed - Approved for Further Documentation"
            )

            st.success(
                "Engineer review checklist saved."
            )

            create_final_package()

        else:
            st.warning(
                "Review saved, but final package remains "
                "PRELIMINARY / verification required."
            )


# =========================================================
# PAGE - FINAL PACKAGE
# =========================================================

def page_final_package():
    st.title("📦 Final Package")

    package = st.session_state.get(
        "final_package"
    )

    if not package:
        st.info(
            "Final package has not been generated."
        )

        if st.button(
            "GENERATE FINAL PACKAGE",
            key="build19f2_generate_package",
            width="stretch",
        ):
            qa = run_full_qa()

            if safe_int(
                qa.get(
                    "critical_count",
                    999,
                )
            ) > 0:
                st.error(
                    "Package generation blocked by critical QA issues."
                )
            else:
                package = create_final_package()

                if package:
                    st.success(
                        "Final package generated."
                    )

        return

    st.info(
        package.get(
            "status",
            "PRELIMINARY",
        )
    )

    st.write(
        f"Package ID: **{package.get('package_id')}**"
    )

    st.json({
        "grid_x": len(
            package.get(
                "grid_model",
                {},
            ).get(
                "x_lines",
                [],
            )
        ),
        "grid_y": len(
            package.get(
                "grid_model",
                {},
            ).get(
                "y_lines",
                [],
            )
        ),
        "slab_panels": len(
            package.get(
                "slab_model",
                {},
            ).get(
                "slabs",
                [],
            )
        ),
        "steel_kg": package.get(
            "bbs_model",
            {},
        ).get(
            "total_steel_weight",
            0,
        ),
        "boq_total": package.get(
            "boq_model",
            {},
        ).get(
            "total_estimated_cost",
            0,
        ),
    })

    st.download_button(
        "DOWNLOAD FINAL PACKAGE JSON",
        data=json.dumps(
            package,
            indent=2,
            default=str,
        ),
        file_name="RAZASTR_FINAL_PACKAGE.json",
        mime="application/json",
        key="build19f2_download_package",
        width="stretch",
    )


# =========================================================
# PAGE - REPORT
# =========================================================

def page_report():
    st.title("📄 Structural Report")

    grid = normalize_grid_model()
    slab = build_slab_from_grid()
    bbs = normalize_bbs_model()
    boq = normalize_boq_model()
    foundation = normalize_foundation_model()

    report = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": now_string(),

        "status": (
            "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
        ),

        "grid": {
            "source": grid.get(
                "source"
            ),
            "x_lines": grid.get(
                "x_lines"
            ),
            "y_lines": grid.get(
                "y_lines"
            ),
            "x_spans": grid.get(
                "x_spans"
            ),
            "y_spans": grid.get(
                "y_spans"
            ),
        },

        "slabs": slab,

        "foundation": foundation,

        "bbs": {
            "total_steel_weight": bbs.get(
                "total_steel_weight",
                0,
            ),
            "rows": bbs.get(
                "rows",
                [],
            ),
        },

        "boq": boq,

        "engineer_review": (
            st.session_state.engineer_review_data
        ),

        "qa": (
            st.session_state.qa_model
        ),
    }

    st.download_button(
        "DOWNLOAD STRUCTURAL REPORT JSON",
        data=json.dumps(
            report,
            indent=2,
            default=str,
        ),
        file_name="RAZASTR_STRUCTURAL_REPORT.json",
        mime="application/json",
        key="build19f2_download_report",
        width="stretch",
    )

    st.subheader(
        "Grid Summary"
    )

    st.write(
        f"Source: **{grid.get('source', 'UNKNOWN')}**"
    )

    st.write(
        f"X Grid Count: **{len(grid.get('x_lines', []))}**"
    )

    st.write(
        f"Y Grid Count: **{len(grid.get('y_lines', []))}**"
    )

    st.subheader(
        "Slab Summary"
    )

    st.write(
        f"Slab Panels: **{len(slab.get('slabs', []))}**"
    )

    for panel in slab.get(
        "slabs",
        [],
    ):
        st.write(
            f"{panel.get('id')} → "
            f"{panel.get('classification')}"
        )


# =========================================================
# PAGE - SETTINGS / MATERIAL
# =========================================================

def page_settings():
    st.title("⚙️ Engineering Inputs")

    material = st.session_state.material_data
    foundation = st.session_state.foundation_inputs
    boq = st.session_state.boq_inputs

    material["concrete_grade"] = st.selectbox(
        "Concrete Grade",
        [
            "M20",
            "M25",
            "M30",
            "M35",
            "M40",
        ],
        index=[
            "M20",
            "M25",
            "M30",
            "M35",
            "M40",
        ].index(
            material.get(
                "concrete_grade",
                "M25",
            )
        ),
        key="build19f2_concrete_grade",
    )

    material["steel_grade"] = st.selectbox(
        "Steel Grade",
        [
            "Fe415",
            "Fe500",
            "Fe550",
        ],
        index=[
            "Fe415",
            "Fe500",
            "Fe550",
        ].index(
            material.get(
                "steel_grade",
                "Fe500",
            )
        ),
        key="build19f2_steel_grade",
    )

    st.subheader(
        "Foundation"
    )

    foundation["sbc"] = st.number_input(
        "SBC kN/m²",
        min_value=1.0,
        value=float(
            foundation.get(
                "sbc",
                150,
            )
        ),
        key="build19f2_sbc",
    )

    foundation["foundation_depth"] = st.number_input(
        "Foundation Depth m",
        min_value=0.5,
        value=float(
            foundation.get(
                "foundation_depth",
                1.5,
            )
        ),
        key="build19f2_foundation_depth",
    )

    st.subheader(
        "BOQ Rates"
    )

    boq["concrete_rate"] = st.number_input(
        "Concrete Rate ₹/m³",
        min_value=0.0,
        value=float(
            boq.get(
                "concrete_rate",
                7500,
            )
        ),
        key="build19f2_concrete_rate",
    )

    boq["steel_rate"] = st.number_input(
        "Steel Rate ₹/kg",
        min_value=0.0,
        value=float(
            boq.get(
                "steel_rate",
                75000,
            )
        ),
        key="build19f2_steel_rate",
    )

    st.success(
        "Engineering inputs saved in session."
    )


# =========================================================
# PAGE - ABOUT
# =========================================================

def page_about():
    st.title("ℹ️ About RAZASTR")

    st.markdown(
        """
### RAZASTR Structural Engineering Automation

**Workflow**

Architecture Plan  
↓  
DXF / Geometry Extraction  
↓  
Grid Synchronization  
↓  
Column / Beam Model  
↓  
Slab Classification  
↓  
Foundation  
↓  
BBS  
↓  
BOQ  
↓  
Structural QA  
↓  
Engineer Review  
↓  
Final Documentation

### Current Build

**BUILD 19 FINAL-2**

Main improvement:

**Actual DXF geometry → coordinate clustering → Grid X/Y → slab panels → One-Way/Two-Way classification**

### Engineering Status

All automated results are preliminary.

**PRELIMINARY — ENGINEER VERIFICATION REQUIRED**
"""
    )


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.title("🏗️ RAZASTR")

    st.caption(
        APP_VERSION
    )

    pages = [
        "Dashboard",
        "Project",
        "Architecture",
        "Grid & Slab",
        "Design",
        "BBS",
        "BOQ",
        "Structural QA",
        "Engineer Approval",
        "Final Package",
        "Report",
        "Engineering Inputs",
        "About",
    ]

    selected_page = st.radio(
        "Navigation",
        pages,
        key="build19f2_navigation",
    )

    st.divider()

    if st.button(
        "🔄 RUN FULL SYNCHRONIZATION",
        key="build19f2_full_sync",
        width="stretch",
    ):
        synchronize_structural_data()
        build_bbs_if_missing()
        normalize_foundation_model()
        normalize_drawing_model()
        normalize_boq_model()
        st.success(
            "Structural data synchronized."
        )

    if st.button(
        "🛡️ RUN QA NOW",
        key="build19f2_sidebar_qa",
        width="stretch",
    ):
        run_full_qa()
        st.success(
            "QA completed."
        )

    st.divider()

    st.caption(
        "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
    )


# =========================================================
# PAGE ROUTER
# =========================================================

if selected_page == "Dashboard":
    page_dashboard()

elif selected_page == "Project":
    page_project()

elif selected_page == "Architecture":
    page_architecture()

elif selected_page == "Grid & Slab":
    page_grid()

elif selected_page == "Design":
    page_design()

elif selected_page == "BBS":
    page_bbs()

elif selected_page == "BOQ":
    page_boq()

elif selected_page == "Structural QA":
    page_qa()

elif selected_page == "Engineer Approval":
    page_engineer_approval()

elif selected_page == "Final Package":
    page_final_package()

elif selected_page == "Report":
    page_report()

elif selected_page == "Engineering Inputs":
    page_settings()

elif selected_page == "About":
    page_about()
