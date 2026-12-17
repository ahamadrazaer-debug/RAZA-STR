import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import zipfile
import io
import traceback


# =========================================================
# RAZASTR
# BUILD 21
# RUNTIME STABILITY + FULL REGRESSION FIX
# =========================================================

APP_VERSION = "BUILD 21 - RUNTIME STABILITY + FULL REGRESSION FIX"

DISCLAIMER = (
    "PRELIMINARY — ENGINEER VERIFICATION REQUIRED\n"
    "This package is not construction approval. Final structural design, "
    "drawings, BBS, BOQ, loads, analysis, code compliance, and site conditions "
    "must be verified and approved by a qualified structural engineer."
)


# =========================================================
# OPTIONAL LIBRARIES
# =========================================================

try:
    import ezdxf

    EZDXF_AVAILABLE = True
    EZDXF_ERROR = ""
except Exception as exc:
    ezdxf = None
    EZDXF_AVAILABLE = False
    EZDXF_ERROR = str(exc)


try:
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        PageBreak,
    )
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm

    REPORTLAB_AVAILABLE = True
    REPORTLAB_ERROR = ""
except Exception as exc:
    REPORTLAB_AVAILABLE = False
    REPORTLAB_ERROR = str(exc)


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# DEFAULTS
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
# BASIC HELPERS
# =========================================================

def safe_float(value, default=0.0):
    try:
        if value is None or value == "":
            return float(default)

        result = float(value)

        if not math.isfinite(result):
            return float(default)

        return result

    except Exception:
        return float(default)


def safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return int(default)


def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def unique_sorted(values, tolerance=1e-6):
    clean = []

    if not isinstance(values, (list, tuple)):
        return clean

    for value in values:
        try:
            value = float(value)
        except Exception:
            continue

        if not math.isfinite(value):
            continue

        if not any(
            abs(value - old) <= tolerance
            for old in clean
        ):
            clean.append(value)

    return sorted(clean)


def first_existing(data, keys, default=None):
    if not isinstance(data, dict):
        return default

    for key in keys:
        try:
            value = data.get(key)

            if value is not None and value != "" and value != []:
                return value
        except Exception:
            pass

    return default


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


def steel_unit_weight(diameter_mm):
    diameter = safe_float(diameter_mm)

    if diameter <= 0:
        return 0.0

    return (diameter * diameter) / 162.0


def safe_json(data):
    try:
        return json.dumps(
            data,
            indent=2,
            default=str,
        )
    except Exception:
        return json.dumps(
            {"error": "JSON serialization failed"},
            indent=2,
        )


# =========================================================
# SESSION STATE
# =========================================================

def default_state():
    return {
        "projects": [],
        "current_project": None,

        "material_data": {
            "concrete_grade": "M25",
            "steel_grade": "Fe500",
        },

        "soil_data": {
            "sbc": 150.0,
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

        "qa_model": {},
        "qa_history": [],

        "engineer_review_data": {
            "engineer_name": "",
            "engineer_registration": "",
            "review_date": datetime.now().date().isoformat(),
            "status": "Pending Engineer Review",
            "remarks": "",
            "approve_structural_model": False,
            "approve_bbs": False,
            "approve_boq": False,
            "approve_drawings": False,
        },

        "approval_history": [],
        "revision_history": [],

        "final_package": None,
        "final_package_history": [],

        "package_validation": {},
        "package_locked": False,

        "last_sync_time": None,
        "last_qa_time": None,

        "runtime_errors": [],
    }


def init_state():
    defaults = default_state()

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():
    list_keys = [
        "projects",
        "architecture_files",
        "qa_history",
        "approval_history",
        "revision_history",
        "final_package_history",
        "runtime_errors",
    ]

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
        "engineer_review_data",
        "package_validation",
    ]

    for key in list_keys:
        if not isinstance(
            st.session_state.get(key),
            list,
        ):
            st.session_state[key] = []

    for key in dict_keys:
        if not isinstance(
            st.session_state.get(key),
            dict,
        ):
            st.session_state[key] = {}

    # Repair missing engineer review fields.
    review_defaults = default_state()[
        "engineer_review_data"
    ]

    for key, value in review_defaults.items():
        if key not in st.session_state.engineer_review_data:
            st.session_state.engineer_review_data[key] = value


init_state()
sanitize_state()


# =========================================================
# RUNTIME ERROR LOGGER
# =========================================================

def record_runtime_error(context, exc):
    record = {
        "timestamp": now_string(),
        "context": str(context),
        "error_type": type(exc).__name__,
        "message": str(exc),
        "traceback": traceback.format_exc(),
    }

    st.session_state.runtime_errors.append(record)

    # Keep only latest 10 runtime errors.
    st.session_state.runtime_errors = (
        st.session_state.runtime_errors[-10:]
    )


def safe_call(function, context, default=None):
    try:
        return function()
    except Exception as exc:
        record_runtime_error(context, exc)
        return default


# =========================================================
# PROJECT ENGINE
# =========================================================

def create_project(name):
    name = str(name or "").strip()

    if not name:
        name = (
            f"RAZASTR Project "
            f"{len(st.session_state.projects) + 1:02d}"
        )

    project = {
        "id": (
            "PRJ-"
            + datetime.now().strftime(
                "%Y%m%d%H%M%S%f"
            )
        ),
        "name": name,
        "created_at": now_string(),
        "updated_at": now_string(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def get_current_project():
    current_id = st.session_state.get(
        "current_project"
    )

    if current_id:
        for project in st.session_state.projects:
            if (
                isinstance(project, dict)
                and project.get("id") == current_id
            ):
                return project

    if st.session_state.projects:
        project = st.session_state.projects[0]

        if isinstance(project, dict):
            st.session_state.current_project = (
                project.get("id")
            )

        return project

    return create_project(
        "RAZASTR Project 01"
    )


def touch_project():
    project = get_current_project()

    if isinstance(project, dict):
        project["updated_at"] = now_string()


# =========================================================
# FILE ENGINE
# =========================================================

def save_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return None

    try:
        original_name = str(
            getattr(
                uploaded_file,
                "name",
                "architecture.dxf",
            )
        )

        suffix = os.path.splitext(
            original_name
        )[1]

        temp_dir = tempfile.mkdtemp(
            prefix="razastr_"
        )

        safe_name = os.path.basename(
            original_name
        )

        path = os.path.join(
            temp_dir,
            safe_name,
        )

        file_bytes = uploaded_file.getbuffer()

        with open(path, "wb") as file:
            file.write(file_bytes)

        return {
            "id": (
                "FILE-"
                + datetime.now().strftime(
                    "%Y%m%d%H%M%S%f"
                )
            ),
            "name": safe_name,
            "path": path,
            "size": os.path.getsize(path),
            "type": getattr(
                uploaded_file,
                "type",
                "",
            ),
            "uploaded_at": now_string(),
            "suffix": suffix.lower(),
        }

    except Exception as exc:
        record_runtime_error(
            "save_uploaded_file",
            exc,
        )

        st.error(
            f"File save error: {exc}"
        )

        return None


def latest_architecture_file():
    files = st.session_state.get(
        "architecture_files",
        [],
    )

    if not files:
        return None

    return files[-1]


# =========================================================
# DXF ENGINE
# =========================================================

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
        result["message"] = (
            "DXF file path is empty."
        )
        return result

    if not os.path.exists(path):
        result["message"] = (
            "DXF file not found."
        )
        return result

    if not EZDXF_AVAILABLE:
        result["message"] = (
            "ezdxf is unavailable: "
            + EZDXF_ERROR
        )
        return result

    try:
        doc = ezdxf.readfile(path)
        msp = doc.modelspace()

        x_values = []
        y_values = []
        counts = {}

        for entity in msp:
            try:
                entity_type = entity.dxftype()

                counts[entity_type] = (
                    counts.get(
                        entity_type,
                        0,
                    )
                    + 1
                )

                if entity_type == "LINE":
                    start = entity.dxf.start
                    end = entity.dxf.end

                    x_values.extend(
                        [
                            float(start.x),
                            float(end.x),
                        ]
                    )

                    y_values.extend(
                        [
                            float(start.y),
                            float(end.y),
                        ]
                    )

                elif entity_type == "LWPOLYLINE":
                    for point in entity.get_points():
                        x_values.append(
                            float(point[0])
                        )
                        y_values.append(
                            float(point[1])
                        )

                elif entity_type == "POLYLINE":
                    for vertex in entity.vertices:
                        location = vertex.dxf.location

                        x_values.append(
                            float(location.x)
                        )

                        y_values.append(
                            float(location.y)
                        )

                elif entity_type == "INSERT":
                    point = entity.dxf.insert

                    x_values.append(
                        float(point.x)
                    )

                    y_values.append(
                        float(point.y)
                    )

                elif entity_type == "POINT":
                    point = entity.dxf.location

                    x_values.append(
                        float(point.x)
                    )

                    y_values.append(
                        float(point.y)
                    )

                elif entity_type in (
                    "CIRCLE",
                    "ARC",
                ):
                    center = entity.dxf.center

                    x_values.append(
                        float(center.x)
                    )

                    y_values.append(
                        float(center.y)
                    )

            except Exception:
                # One malformed entity must not crash
                # the complete DXF import.
                continue

        x_values = [
            value
            for value in x_values
            if math.isfinite(value)
        ]

        y_values = [
            value
            for value in y_values
            if math.isfinite(value)
        ]

        extents = {}

        if x_values and y_values:
            extents = {
                "xmin": min(x_values),
                "xmax": max(x_values),
                "ymin": min(y_values),
                "ymax": max(y_values),
            }

        result.update(
            {
                "available": True,
                "entity_counts": counts,
                "x_values": x_values,
                "y_values": y_values,
                "entities_processed": sum(
                    counts.values()
                ),
                "model_extents": extents,
                "message": (
                    "DXF geometry extracted "
                    "successfully."
                ),
            }
        )

        return result

    except Exception as exc:
        record_runtime_error(
            "extract_dxf_geometry",
            exc,
        )

        result["message"] = (
            f"DXF extraction failed: {exc}"
        )

        return result


def cluster_coordinates(values, tolerance=0.02):
    numbers = []

    for value in values or []:
        number = safe_float(
            value,
            None,
        )

        if number is not None:
            numbers.append(number)

    numbers.sort()

    clusters = []

    for value in numbers:
        if not clusters:
            clusters.append([value])
            continue

        current = clusters[-1]

        center = (
            sum(current) / len(current)
        )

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
    numbers = []

    for value in values or []:
        number = safe_float(
            value,
            None,
        )

        if number is not None:
            numbers.append(number)

    clusters = []

    for value in numbers:
        matched = False

        for cluster in clusters:
            center = cluster["center"]

            if abs(value - center) <= tolerance:
                cluster["values"].append(value)

                cluster["center"] = (
                    sum(cluster["values"])
                    / len(cluster["values"])
                )

                matched = True
                break

        if not matched:
            clusters.append(
                {
                    "center": value,
                    "values": [value],
                }
            )

    clusters.sort(
        key=lambda item: len(
            item["values"]
        ),
        reverse=True,
    )

    return [
        {
            "coordinate": round(
                item["center"],
                6,
            ),
            "frequency": len(
                item["values"]
            ),
        }
        for item in clusters
    ]


def derive_grid_candidates_from_dxf():
    dxf = st.session_state.get(
        "dxf_analysis_result",
        {},
    )

    x_values = dxf.get(
        "x_values",
        [],
    )

    y_values = dxf.get(
        "y_values",
        [],
    )

    if not x_values or not y_values:
        return (
            [],
            [],
            "DXF geometry unavailable",
        )

    x_freq = coordinate_frequency(
        x_values
    )

    y_freq = coordinate_frequency(
        y_values
    )

    x_candidates = [
        item["coordinate"]
        for item in x_freq
        if item["frequency"] >= 2
    ]

    y_candidates = [
        item["coordinate"]
        for item in y_freq
        if item["frequency"] >= 2
    ]

    if len(x_candidates) < 2:
        x_candidates = cluster_coordinates(
            x_values
        )

    if len(y_candidates) < 2:
        y_candidates = cluster_coordinates(
            y_values
        )

    return (
        unique_sorted(x_candidates),
        unique_sorted(y_candidates),
        "DXF geometry frequency / coordinate clustering",
    )


# =========================================================
# GRID ENGINE
# =========================================================

def extract_xy_from_item(item):
    if not isinstance(item, dict):
        return None, None

    x = first_existing(
        item,
        [
            "x",
            "X",
            "x_coord",
            "x_coordinate",
            "grid_x",
        ],
    )

    y = first_existing(
        item,
        [
            "y",
            "Y",
            "y_coord",
            "y_coordinate",
            "grid_y",
        ],
    )

    if x is None or y is None:
        return None, None

    return (
        safe_float(x),
        safe_float(y),
    )


def extract_coordinates_from_model(model):
    x_values = []
    y_values = []

    if not isinstance(model, dict):
        return [], []

    for key in [
        "columns",
        "column_list",
        "supports",
        "nodes",
        "points",
        "members",
    ]:
        items = model.get(key)

        if not isinstance(items, list):
            continue

        for item in items:
            x, y = extract_xy_from_item(
                item
            )

            if x is not None and y is not None:
                x_values.append(x)
                y_values.append(y)

    return (
        unique_sorted(x_values),
        unique_sorted(y_values),
    )


def normalize_grid_model():
    existing = st.session_state.get(
        "grid_model",
        {},
    )

    if not isinstance(existing, dict):
        existing = {}

    x_lines = first_existing(
        existing,
        [
            "x_lines",
            "grid_x",
            "x_coordinates",
            "x_coords",
            "x_grid",
        ],
        [],
    )

    y_lines = first_existing(
        existing,
        [
            "y_lines",
            "grid_y",
            "y_coordinates",
            "y_coords",
            "y_grid",
        ],
        [],
    )

    x_lines = unique_sorted(
        x_lines or []
    )

    y_lines = unique_sorted(
        y_lines or []
    )

    source = existing.get(
        "source",
        "existing",
    )

    # Existing valid grid remains authoritative.
    if len(x_lines) >= 2 and len(y_lines) >= 2:
        source = existing.get(
            "source",
            "existing_verified",
        )

    else:
        cx, cy = extract_coordinates_from_model(
            st.session_state.get(
                "column_model",
                {},
            )
        )

        if len(cx) >= 2 and len(cy) >= 2:
            x_lines = cx
            y_lines = cy
            source = "column_model"

    if len(x_lines) < 2 or len(y_lines) < 2:
        dx, dy, dsource = (
            derive_grid_candidates_from_dxf()
        )

        if len(dx) >= 2 and len(dy) >= 2:
            x_lines = dx
            y_lines = dy
            source = dsource

    if len(x_lines) < 2 or len(y_lines) < 2:
        ax, ay = extract_coordinates_from_model(
            st.session_state.get(
                "architecture_detection_result",
                {},
            )
        )

        if len(ax) >= 2 and len(ay) >= 2:
            x_lines = ax
            y_lines = ay
            source = "architecture_detection"

    if len(x_lines) < 2 or len(y_lines) < 2:
        sx, sy = extract_coordinates_from_model(
            st.session_state.get(
                "structural_model",
                {},
            )
        )

        if len(sx) >= 2 and len(sy) >= 2:
            x_lines = sx
            y_lines = sy
            source = "structural_model"

    x_lines = unique_sorted(x_lines)
    y_lines = unique_sorted(y_lines)

    x_spans = [
        round(
            x_lines[i + 1] - x_lines[i],
            4,
        )
        for i in range(
            len(x_lines) - 1
        )
    ]

    y_spans = [
        round(
            y_lines[i + 1] - y_lines[i],
            4,
        )
        for i in range(
            len(y_lines) - 1
        )
    ]

    model = {
        **existing,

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

        "x_spans": x_spans,
        "y_spans": y_spans,

        "source": source,
        "synchronized_at": now_string(),
    }

    st.session_state.grid_model = model

    return model


# =========================================================
# SLAB ENGINE
# =========================================================

def build_slab_from_grid():
    grid = st.session_state.get(
        "grid_model",
        {},
    )

    x = grid.get(
        "x_lines",
        [],
    )

    y = grid.get(
        "y_lines",
        [],
    )

    panels = []

    if len(x) < 2 or len(y) < 2:
        model = {
            "classification": None,
            "classification_status": "Missing",
            "panels": [],
            "panel_count": 0,
            "source": "grid",
            "generated_at": now_string(),
        }

        st.session_state.slab_model = model

        return model

    panel_no = 1

    for ix in range(len(x) - 1):
        lx = abs(
            x[ix + 1] - x[ix]
        )

        for iy in range(len(y) - 1):
            ly = abs(
                y[iy + 1] - y[iy]
            )

            if min(lx, ly) <= 0:
                continue

            long_span = max(lx, ly)
            short_span = min(lx, ly)

            ratio = (
                long_span / short_span
            )

            classification = (
                "One-Way"
                if ratio >= 2.0
                else "Two-Way"
            )

            panels.append(
                {
                    "id": f"S{panel_no}",
                    "x_grid": (
                        f"{grid_label(ix)}-"
                        f"{grid_label(ix + 1)}"
                    ),
                    "y_grid": (
                        f"{iy + 1}-{iy + 2}"
                    ),
                    "x_span": round(
                        lx,
                        3,
                    ),
                    "y_span": round(
                        ly,
                        3,
                    ),
                    "long_span": round(
                        long_span,
                        3,
                    ),
                    "short_span": round(
                        short_span,
                        3,
                    ),
                    "ratio": round(
                        ratio,
                        3,
                    ),
                    "classification": classification,
                }
            )

            panel_no += 1

    classifications = [
        panel.get(
            "classification"
        )
        for panel in panels
    ]

    if classifications:
        if all(
            value == "One-Way"
            for value in classifications
        ):
            overall = "One-Way"

        elif all(
            value == "Two-Way"
            for value in classifications
        ):
            overall = "Two-Way"

        else:
            overall = (
                "Mixed One-Way / Two-Way"
            )
    else:
        overall = None

    model = {
        "classification": overall,
        "classification_status": (
            "Available"
            if panels
            else "Missing"
        ),
        "panels": panels,
        "panel_count": len(panels),
        "source": "synchronized_grid",
        "generated_at": now_string(),
    }

    st.session_state.slab_model = model

    return model


# =========================================================
# FOUNDATION
# =========================================================

def normalize_foundation_model():
    model = st.session_state.get(
        "foundation_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    inputs = st.session_state.get(
        "foundation_inputs",
        DEFAULT_FOUNDATION_INPUTS,
    )

    sbc = safe_float(
        first_existing(
            model,
            [
                "sbc",
                "soil_bearing_capacity",
            ],
            inputs.get(
                "sbc",
                150.0,
            ),
        ),
        inputs.get(
            "sbc",
            150.0,
        ),
    )

    foundations = model.get(
        "foundations",
        model.get(
            "footings",
            [],
        ),
    )

    if not isinstance(
        foundations,
        list,
    ):
        foundations = []

    normalized = []

    for index, item in enumerate(
        foundations
    ):
        if not isinstance(
            item,
            dict,
        ):
            continue

        design_load = safe_float(
            first_existing(
                item,
                [
                    "design_load",
                    "load",
                    "axial_load",
                    "factored_load",
                ],
                0.0,
            )
        )

        area = safe_float(
            first_existing(
                item,
                [
                    "area",
                    "footing_area",
                ],
                0.0,
            )
        )

        pressure = safe_float(
            first_existing(
                item,
                [
                    "soil_pressure",
                    "bearing_pressure",
                    "pressure",
                ],
                0.0,
            )
        )

        if (
            pressure <= 0
            and area > 0
        ):
            pressure = (
                design_load / area
            )

        normalized.append(
            {
                **item,
                "id": item.get(
                    "id",
                    f"F{index + 1}",
                ),
                "design_load": design_load,
                "area": area,
                "soil_pressure": pressure,
                "sbc": sbc,
                "sbc_check": (
                    "PASS"
                    if (
                        pressure <= sbc
                        and sbc > 0
                    )
                    else "FAIL"
                ),
            }
        )

    result = {
        **model,
        "sbc": sbc,
        "foundations": normalized,
        "footings": normalized,
        "foundation_count": len(
            normalized
        ),
        "sbc_valid": sbc > 0,
        "normalized_at": now_string(),
    }

    st.session_state.foundation_model = result

    return result


# =========================================================
# BBS
# =========================================================

def normalize_bbs_row(row, index):
    if not isinstance(row, dict):
        row = {}

    diameter = safe_float(
        first_existing(
            row,
            [
                "diameter",
                "dia",
                "bar_dia",
            ],
            0,
        )
    )

    number = safe_float(
        first_existing(
            row,
            [
                "number_of_bars",
                "quantity",
                "qty",
                "bars",
            ],
            0,
        )
    )

    cut_length = safe_float(
        first_existing(
            row,
            [
                "cut_length",
                "length",
                "bar_length",
            ],
            0,
        )
    )

    calculated_total_length = (
        number * cut_length
    )

    total_length = safe_float(
        first_existing(
            row,
            ["total_length"],
            calculated_total_length,
        ),
        calculated_total_length,
    )

    weight_per_m = steel_unit_weight(
        diameter
    )

    calculated_weight = (
        total_length
        * weight_per_m
    )

    total_weight = safe_float(
        first_existing(
            row,
            [
                "total_weight",
                "steel_weight",
                "weight",
            ],
            calculated_weight,
        ),
        calculated_weight,
    )

    return {
        **row,
        "mark": row.get(
            "mark",
            f"B{index + 1}",
        ),
        "member_type": row.get(
            "member_type",
            row.get(
                "type",
                "General",
            ),
        ),
        "member_id": row.get(
            "member_id",
            row.get(
                "member",
                "",
            ),
        ),
        "diameter": diameter,
        "spacing": row.get(
            "spacing",
            "",
        ),
        "number_of_bars": number,
        "cut_length": cut_length,
        "total_length": total_length,
        "unit_weight": weight_per_m,
        "total_weight": total_weight,
        "remarks": row.get(
            "remarks",
            "",
        ),
    }


def normalize_bbs_model():
    model = st.session_state.get(
        "bbs_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    rows = model.get(
        "rows",
        model.get(
            "bars",
            model.get(
                "schedule",
                [],
            ),
        ),
    )

    if not isinstance(
        rows,
        list,
    ):
        rows = []

    normalized = [
        normalize_bbs_row(
            row,
            index,
        )
        for index, row in enumerate(
            rows
        )
    ]

    total_weight = sum(
        safe_float(
            row.get(
                "total_weight"
            )
        )
        for row in normalized
    )

    total_length = sum(
        safe_float(
            row.get(
                "total_length"
            )
        )
        for row in normalized
    )

    result = {
        **model,
        "rows": normalized,
        "bars": normalized,
        "schedule": normalized,
        "bar_count": len(
            normalized
        ),
        "total_length": total_length,
        "total_weight": total_weight,
        "steel_weight": total_weight,
        "normalized_at": now_string(),
    }

    st.session_state.bbs_model = result

    return result


# =========================================================
# BOQ
# =========================================================

def normalize_boq_model():
    model = st.session_state.get(
        "boq_model",
        {},
    )

    if not isinstance(model, dict):
        model = {}

    items = model.get(
        "items",
        model.get(
            "boq_items",
            [],
        ),
    )

    if not isinstance(
        items,
        list,
    ):
        items = []

    bbs = normalize_bbs_model()

    bbs_steel = safe_float(
        bbs.get(
            "total_weight"
        )
    )

    normalized = []
    steel_seen = False

    for index, item in enumerate(
        items
    ):
        if not isinstance(
            item,
            dict,
        ):
            continue

        description = str(
            item.get(
                "description",
                "Structural Item",
            )
        )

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

        if (
            "steel" in
            description.lower()
        ):
            if steel_seen:
                continue

            quantity = bbs_steel
            steel_seen = True

        amount = (
            quantity * rate
        )

        normalized.append(
            {
                **item,
                "item_code": item.get(
                    "item_code",
                    f"BOQ-{index + 1:03d}",
                ),
                "description": description,
                "unit": item.get(
                    "unit",
                    "Nos",
                ),
                "quantity": quantity,
                "rate": rate,
                "amount": amount,
            }
        )

    total_amount = sum(
        safe_float(
            item.get(
                "amount"
            )
        )
        for item in normalized
    )

    result = {
        **model,
        "items": normalized,
        "boq_items": normalized,
        "item_count": len(
            normalized
        ),
        "total_amount": total_amount,
        "bbs_steel_source_weight": bbs_steel,
        "normalized_at": now_string(),
    }

    st.session_state.boq_model = result

    return result


# =========================================================
# DRAWING MODEL
# =========================================================

def normalize_drawing_model():
    model = st.session_state.get(
        "structural_drawing_model",
        {},
    )

    if not isinstance(
        model,
        dict,
    ):
        model = {}

    sheets = model.get(
        "sheets",
        [],
    )

    if not isinstance(
        sheets,
        list,
    ):
        sheets = []

    # Do not replace existing drawing data.
    # Only create standard framework when completely absent.
    if not sheets:
        sheets = [
            {
                "sheet_no": "S-01",
                "title": (
                    "COLUMN & GRID LAYOUT"
                ),
                "status": "Preliminary",
            },
            {
                "sheet_no": "S-02",
                "title": "BEAM LAYOUT",
                "status": "Preliminary",
            },
            {
                "sheet_no": "S-03",
                "title": "SLAB LAYOUT",
                "status": "Preliminary",
            },
            {
                "sheet_no": "S-04",
                "title": (
                    "FOUNDATION LAYOUT"
                ),
                "status": "Preliminary",
            },
            {
                "sheet_no": "S-05",
                "title": (
                    "STAIR STRUCTURAL LAYOUT"
                ),
                "status": "Preliminary",
            },
        ]

    result = {
        **model,
        "sheets": sheets,
        "sheet_count": len(
            sheets
        ),
        "status": "Preliminary",
        "disclaimer": DISCLAIMER,
        "normalized_at": now_string(),
    }

    st.session_state.structural_drawing_model = (
        result
    )

    return result


# =========================================================
# SYNCHRONIZATION
# =========================================================

def synchronize_structural_data():
    try:
        file_info = latest_architecture_file()

        if file_info:
            path = file_info.get(
                "path"
            )

            if (
                path
                and path.lower().endswith(
                    ".dxf"
                )
            ):
                st.session_state.dxf_analysis_result = (
                    extract_dxf_geometry(
                        path
                    )
                )

        grid = normalize_grid_model()
        slab = build_slab_from_grid()
        foundation = normalize_foundation_model()
        bbs = normalize_bbs_model()
        boq = normalize_boq_model()
        drawing = normalize_drawing_model()

        st.session_state.last_sync_time = (
            now_string()
        )

        touch_project()

        return {
            "grid": grid,
            "slab": slab,
            "foundation": foundation,
            "bbs": bbs,
            "boq": boq,
            "drawing": drawing,
        }

    except Exception as exc:
        record_runtime_error(
            "synchronize_structural_data",
            exc,
        )

        return None


# =========================================================
# QA
# =========================================================

def qa_issue(
    severity,
    category,
    check,
    message,
    recommendation="",
):
    return {
        "severity": severity,
        "category": category,
        "check": check,
        "message": message,
        "recommendation": recommendation,
    }


def run_full_qa():
    issues = []

    grid = normalize_grid_model()
    slab = build_slab_from_grid()
    foundation = normalize_foundation_model()
    bbs = normalize_bbs_model()
    boq = normalize_boq_model()
    drawing = normalize_drawing_model()

    x_lines = grid.get(
        "x_lines",
        [],
    )

    y_lines = grid.get(
        "y_lines",
        [],
    )

    # ---------------- GRID ----------------

    if len(x_lines) < 2:
        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_X",
                "Insufficient X grid lines.",
                "Synchronize actual architectural/structural geometry.",
            )
        )
    elif len(x_lines) == 2:
        issues.append(
            qa_issue(
                "WARNING",
                "GRID",
                "GRID_X_MINIMUM",
                "Only two X grid lines are available.",
                "Engineer should verify actual structural grid.",
            )
        )

    if len(y_lines) < 2:
        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_Y",
                "Insufficient Y grid lines.",
                "Synchronize actual architectural/structural geometry.",
            )
        )
    elif len(y_lines) == 2:
        issues.append(
            qa_issue(
                "WARNING",
                "GRID",
                "GRID_Y_MINIMUM",
                "Only two Y grid lines are available.",
                "Engineer should verify actual structural grid.",
            )
        )

    # ---------------- SLAB ----------------

    if not slab.get("panels"):
        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab system classification missing.",
                "Generate valid slab panels from synchronized grid.",
            )
        )
    elif not slab.get(
        "classification"
    ):
        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab classification unavailable.",
                "Engineer must verify slab system.",
            )
        )

    # ---------------- FOUNDATION ----------------

    sbc = safe_float(
        foundation.get("sbc")
    )

    if sbc <= 0:
        issues.append(
            qa_issue(
                "CRITICAL",
                "FOUNDATION",
                "SBC",
                "Foundation SBC is invalid.",
                "Enter verified soil bearing capacity.",
            )
        )

    for item in foundation.get(
        "foundations",
        [],
    ):
        pressure = safe_float(
            item.get(
                "soil_pressure"
            )
        )

        if (
            sbc > 0
            and pressure > sbc
        ):
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "FOUNDATION",
                    item.get(
                        "id",
                        "FOUNDATION",
                    ),
                    (
                        f"Soil pressure "
                        f"{pressure:.2f} exceeds "
                        f"SBC {sbc:.2f}."
                    ),
                    "Increase footing size or revise structural design.",
                )
            )

    # ---------------- BBS ----------------

    bbs_rows = bbs.get(
        "rows",
        [],
    )

    if not bbs_rows:
        issues.append(
            qa_issue(
                "WARNING",
                "BBS",
                "BBS_ROWS",
                "No BBS rows available.",
                "Generate and verify reinforcement schedule.",
            )
        )

    bbs_weight = safe_float(
        bbs.get(
            "total_weight"
        )
    )

    if bbs_weight < 0:
        issues.append(
            qa_issue(
                "CRITICAL",
                "BBS",
                "STEEL_WEIGHT",
                "BBS steel weight is negative.",
                "Correct reinforcement schedule.",
            )
        )

    # ---------------- BOQ ----------------

    boq_items = boq.get(
        "items",
        [],
    )

    if not boq_items:
        issues.append(
            qa_issue(
                "WARNING",
                "BOQ",
                "BOQ_ITEMS",
                "No BOQ items available.",
                "Generate BOQ before final package.",
            )
        )

    for item in boq_items:
        quantity = safe_float(
            item.get(
                "quantity"
            )
        )

        amount = safe_float(
            item.get(
                "amount"
            )
        )

        if (
            quantity < 0
            or amount < 0
        ):
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "BOQ",
                    item.get(
                        "item_code",
                        "BOQ",
                    ),
                    "Negative BOQ quantity or amount detected.",
                    "Correct BOQ calculation.",
                )
            )

    # ---------------- BBS ↔ BOQ ----------------

    steel_boq_values = [
        safe_float(
            item.get(
                "quantity"
            )
        )
        for item in boq_items
        if (
            "steel"
            in str(
                item.get(
                    "description",
                    "",
                )
            ).lower()
        )
    ]

    if steel_boq_values:
        steel_boq = steel_boq_values[0]

        tolerance = max(
            0.5,
            bbs_weight * 0.01,
        )

        if (
            abs(
                steel_boq - bbs_weight
            )
            > tolerance
        ):
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "BBS-BOQ",
                    "STEEL_WEIGHT",
                    (
                        f"BBS steel "
                        f"{bbs_weight:.2f} kg "
                        f"does not match BOQ "
                        f"steel {steel_boq:.2f} kg."
                    ),
                    "Regenerate BOQ steel quantity from BBS.",
                )
            )

    # ---------------- DRAWINGS ----------------

    sheets = drawing.get(
        "sheets",
        [],
    )

    if len(sheets) < 5:
        issues.append(
            qa_issue(
                "WARNING",
                "DRAWING",
                "SHEET_COUNT",
                "Structural drawing package has fewer than 5 standard sheets.",
                "Engineer should verify required drawing set.",
            )
        )

    # ---------------- MATERIAL ----------------

    material = st.session_state.get(
        "material_data",
        {},
    )

    concrete_grade = material.get(
        "concrete_grade"
    )

    steel_grade = material.get(
        "steel_grade"
    )

    if not concrete_grade:
        issues.append(
            qa_issue(
                "CRITICAL",
                "MATERIAL",
                "CONCRETE_GRADE",
                "Concrete grade is missing.",
                "Enter verified concrete grade.",
            )
        )

    if not steel_grade:
        issues.append(
            qa_issue(
                "CRITICAL",
                "MATERIAL",
                "STEEL_GRADE",
                "Steel grade is missing.",
                "Enter verified reinforcement grade.",
            )
        )

    # ---------------- ENGINEER ----------------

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
                "ENGINEER_NAME",
                "Engineer name is not entered.",
                "Engineer must identify reviewer before final package.",
            )
        )

    if not review.get(
        "engineer_registration"
    ):
        issues.append(
            qa_issue(
                "WARNING",
                "ENGINEER",
                "REGISTRATION",
                "Engineer registration number is not entered.",
                "Enter applicable professional registration.",
            )
        )

    critical_count = sum(
        1
        for issue in issues
        if issue.get(
            "severity"
        ) == "CRITICAL"
    )

    warning_count = sum(
        1
        for issue in issues
        if issue.get(
            "severity"
        ) == "WARNING"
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
        "timestamp": now_string(),
        "overall": overall,
        "critical_count": critical_count,
        "warning_count": warning_count,
        "issues": issues,
        "grid_source": grid.get(
            "source"
        ),
        "grid_x_count": len(
            x_lines
        ),
        "grid_y_count": len(
            y_lines
        ),
        "slab_classification": slab.get(
            "classification"
        ),
        "foundation_sbc": sbc,
        "bbs_steel_weight": bbs_weight,
        "boq_total": safe_float(
            boq.get(
                "total_amount"
            )
        ),
        "drawing_sheet_count": len(
            sheets
        ),
    }

    st.session_state.qa_model = qa
    st.session_state.last_qa_time = (
        now_string()
    )

    st.session_state.qa_history.append(
        qa.copy()
    )

    return qa


# =========================================================
# PACKAGE VALIDATION
# =========================================================

def validate_final_package():
    qa = st.session_state.get(
        "qa_model",
        {},
    )

    review = st.session_state.get(
        "engineer_review_data",
        {},
    )

    drawing = normalize_drawing_model()
    bbs = normalize_bbs_model()
    boq = normalize_boq_model()
    foundation = normalize_foundation_model()
    grid = normalize_grid_model()
    slab = build_slab_from_grid()

    checks = []

    def check(
        name,
        condition,
        reason,
    ):
        checks.append(
            {
                "check": name,
                "status": (
                    "PASS"
                    if condition
                    else "FAIL"
                ),
                "reason": reason,
            }
        )

    check(
        "QA execution",
        bool(qa),
        "Latest automated QA must exist.",
    )

    check(
        "QA critical count = 0",
        safe_int(
            qa.get(
                "critical_count"
            )
        ) == 0,
        "No automated critical issue may remain.",
    )

    check(
        "Grid X",
        len(
            grid.get(
                "x_lines",
                [],
            )
        ) >= 2,
        "Minimum synchronized X grid required.",
    )

    check(
        "Grid Y",
        len(
            grid.get(
                "y_lines",
                [],
            )
        ) >= 2,
        "Minimum synchronized Y grid required.",
    )

    check(
        "Slab classification",
        bool(
            slab.get(
                "classification"
            )
        ),
        "Valid slab classification required.",
    )

    check(
        "Foundation SBC",
        safe_float(
            foundation.get(
                "sbc"
            )
        ) > 0,
        "Verified SBC input required.",
    )

    check(
        "BBS",
        len(
            bbs.get(
                "rows",
                [],
            )
        ) > 0,
        "BBS rows required.",
    )

    check(
        "BOQ",
        len(
            boq.get(
                "items",
                [],
            )
        ) > 0,
        "BOQ items required.",
    )

    check(
        "Drawing sheets",
        len(
            drawing.get(
                "sheets",
                [],
            )
        ) >= 1,
        "At least one structural drawing sheet required.",
    )

    check(
        "Engineer name",
        bool(
            str(
                review.get(
                    "engineer_name",
                    "",
                )
            ).strip()
        ),
        "Engineer name required.",
    )

    check(
        "Engineer registration",
        bool(
            str(
                review.get(
                    "engineer_registration",
                    "",
                )
            ).strip()
        ),
        "Engineer registration required.",
    )

    all_pass = all(
        item.get(
            "status"
        ) == "PASS"
        for item in checks
    )

    validation = {
        "timestamp": now_string(),
        "all_pass": all_pass,
        "checks": checks,
    }

    st.session_state.package_validation = (
        validation
    )

    return validation


# =========================================================
# APPROVAL GATE
# =========================================================

def approval_gate_passed():
    review = st.session_state.get(
        "engineer_review_data",
        {},
    )

    validation = st.session_state.get(
        "package_validation",
        {},
    )

    if not validation.get(
        "all_pass"
    ):
        return False

    if review.get(
        "status"
    ) != (
        "Reviewed - Approved for Further Documentation"
    ):
        return False

    required = [
        "approve_structural_model",
        "approve_bbs",
        "approve_boq",
        "approve_drawings",
    ]

    return all(
        bool(review.get(key))
        for key in required
    )


# =========================================================
# REVISION ENGINE
# =========================================================

def create_revision(reason):
    reason = str(
        reason or ""
    ).strip()

    if not reason:
        return None

    revision_number = (
        len(
            st.session_state.revision_history
        )
        + 1
    )

    revision = {
        "revision": (
            f"REV-{revision_number:02d}"
        ),
        "timestamp": now_string(),
        "reason": reason,
        "qa_status": (
            st.session_state.qa_model.get(
                "overall",
                "Not Run",
            )
        ),
        "engineer": (
            st.session_state.engineer_review_data.get(
                "engineer_name",
                "",
            )
        ),
    }

    st.session_state.revision_history.append(
        revision
    )

    # Revision invalidates previous final package.
    st.session_state.package_locked = False
    st.session_state.final_package = None
    st.session_state.package_validation = {}

    return revision


# =========================================================
# APPROVAL AUDIT
# =========================================================

def record_approval_action(
    action,
    remarks="",
):
    review = st.session_state.get(
        "engineer_review_data",
        {},
    )

    record = {
        "timestamp": now_string(),
        "action": action,
        "engineer_name": review.get(
            "engineer_name",
            "",
        ),
        "engineer_registration": review.get(
            "engineer_registration",
            "",
        ),
        "status": review.get(
            "status",
            "",
        ),
        "remarks": remarks,
    }

    st.session_state.approval_history.append(
        record
    )

    return record


# =========================================================
# FINAL PACKAGE
# =========================================================

def build_final_package():
    validation = validate_final_package()

    if not validation.get(
        "all_pass"
    ):
        return (
            None,
            "Final package validation failed.",
        )

    if not approval_gate_passed():
        return (
            None,
            "Engineer approval gate is not satisfied.",
        )

    revision = (
        f"REV-"
        f"{len(st.session_state.revision_history) + 1:02d}"
    )

    package = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "package_type": (
            "Preliminary Structural "
            "Engineering Package"
        ),
        "generated_at": now_string(),
        "revision": revision,

        "status": (
            "PRELIMINARY — ENGINEER VERIFIED"
        ),

        "construction_status": (
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION"
        ),

        "disclaimer": DISCLAIMER,

        "project": get_current_project(),

        "design_inputs": (
            st.session_state.design_inputs
        ),

        "foundation_inputs": (
            st.session_state.foundation_inputs
        ),

        "grid_model": (
            st.session_state.grid_model
        ),

        "structural_model": (
            st.session_state.structural_model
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

        "slab_model": (
            st.session_state.slab_model
        ),

        "stair_model": (
            st.session_state.stair_model
        ),

        "foundation_model": (
            st.session_state.foundation_model
        ),

        "drawing_model": (
            st.session_state.structural_drawing_model
        ),

        "bbs_model": (
            st.session_state.bbs_model
        ),

        "boq_model": (
            st.session_state.boq_model
        ),

        "qa_model": (
            st.session_state.qa_model
        ),

        "engineer_review": (
            st.session_state.engineer_review_data
        ),

        "approval_history": (
            st.session_state.approval_history
        ),

        "revision_history": (
            st.session_state.revision_history
        ),

        "package_validation": validation,
    }

    st.session_state.final_package = package
    st.session_state.package_locked = True

    st.session_state.final_package_history.append(
        package
    )

    return (
        package,
        None,
    )


# =========================================================
# PDF
# =========================================================

def generate_pdf_report():
    if not REPORTLAB_AVAILABLE:
        return (
            None,
            "reportlab is not installed: "
            + REPORTLAB_ERROR,
        )

    package = st.session_state.get(
        "final_package"
    )

    if not package:
        return (
            None,
            "Final package is not available.",
        )

    try:
        buffer = io.BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )

        styles = getSampleStyleSheet()
        story = []

        story.append(
            Paragraph(
                "RAZASTR — STRUCTURAL ENGINEERING PACKAGE",
                styles["Title"],
            )
        )

        story.append(
            Spacer(
                1,
                8,
            )
        )

        story.append(
            Paragraph(
                DISCLAIMER.replace(
                    "\n",
                    "<br/>",
                ),
                styles["Normal"],
            )
        )

        story.append(
            Spacer(
                1,
                12,
            )
        )

        project = package.get(
            "project",
            {},
        )

        story.append(
            Paragraph(
                f"<b>Project:</b> "
                f"{project.get('name', '')}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"<b>Revision:</b> "
                f"{package.get('revision', '')}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"<b>Generated:</b> "
                f"{package.get('generated_at', '')}",
                styles["Normal"],
            )
        )

        story.append(
            Spacer(
                1,
                10,
            )
        )

        qa = package.get(
            "qa_model",
            {},
        )

        qa_table = [
            [
                "QA Parameter",
                "Value",
            ],
            [
                "Overall",
                qa.get(
                    "overall",
                    "",
                ),
            ],
            [
                "Critical Issues",
                str(
                    qa.get(
                        "critical_count",
                        0,
                    )
                ),
            ],
            [
                "Warnings",
                str(
                    qa.get(
                        "warning_count",
                        0,
                    )
                ),
            ],
            [
                "Grid X",
                str(
                    qa.get(
                        "grid_x_count",
                        0,
                    )
                ),
            ],
            [
                "Grid Y",
                str(
                    qa.get(
                        "grid_y_count",
                        0,
                    )
                ),
            ],
            [
                "Slab",
                str(
                    qa.get(
                        "slab_classification",
                        "",
                    )
                ),
            ],
            [
                "BBS Steel kg",
                f"{safe_float(qa.get('bbs_steel_weight')):.2f}",
            ],
        ]

        table = Table(
            qa_table,
            colWidths=[
                65 * mm,
                100 * mm,
            ],
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.lightgrey,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                ]
            )
        )

        story.append(table)

        story.append(
            Spacer(
                1,
                12,
            )
        )

        review = package.get(
            "engineer_review",
            {},
        )

        story.append(
            Paragraph(
                "<b>Engineer Review</b>",
                styles["Heading2"],
            )
        )

        review_rows = [
            [
                "Engineer",
                review.get(
                    "engineer_name",
                    "",
                ),
            ],
            [
                "Registration",
                review.get(
                    "engineer_registration",
                    "",
                ),
            ],
            [
                "Review Date",
                review.get(
                    "review_date",
                    "",
                ),
            ],
            [
                "Status",
                review.get(
                    "status",
                    "",
                ),
            ],
            [
                "Remarks",
                review.get(
                    "remarks",
                    "",
                ),
            ],
        ]

        review_table = Table(
            review_rows,
            colWidths=[
                55 * mm,
                110 * mm,
            ],
        )

        review_table.setStyle(
            TableStyle(
                [
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                ]
            )
        )

        story.append(
            review_table
        )

        story.append(
            PageBreak()
        )

        story.append(
            Paragraph(
                "<b>Structural Drawing Sheets</b>",
                styles["Heading2"],
            )
        )

        for sheet in package.get(
            "drawing_model",
            {},
        ).get(
            "sheets",
            [],
        ):
            story.append(
                Paragraph(
                    (
                        f"{sheet.get('sheet_no', '')} "
                        f"— "
                        f"{sheet.get('title', '')}"
                    ),
                    styles["Normal"],
                )
            )

        story.append(
            Spacer(
                1,
                10,
            )
        )

        story.append(
            Paragraph(
                "<b>Final Construction Notice</b>",
                styles["Heading2"],
            )
        )

        story.append(
            Paragraph(
                "This package does not constitute automatic approval "
                "for construction. Construction shall proceed only after "
                "independent professional review, applicable statutory "
                "approval, site verification, and qualified structural "
                "engineer authorization.",
                styles["Normal"],
            )
        )

        document.build(
            story
        )

        buffer.seek(0)

        return (
            buffer.getvalue(),
            None,
        )

    except Exception as exc:
        record_runtime_error(
            "generate_pdf_report",
            exc,
        )

        return (
            None,
            f"PDF generation failed: {exc}",
        )


# =========================================================
# ZIP
# =========================================================

def build_zip_package():
    package = st.session_state.get(
        "final_package"
    )

    if not package:
        return (
            None,
            "Final package not available.",
        )

    try:
        buffer = io.BytesIO()

        with zipfile.ZipFile(
            buffer,
            "w",
            zipfile.ZIP_DEFLATED,
        ) as archive:

            archive.writestr(
                "RAZASTR_FINAL_PACKAGE.json",
                safe_json(package),
            )

            archive.writestr(
                "DISCLAIMER.txt",
                DISCLAIMER
                + "\n\n"
                + (
                    "NOT AUTOMATICALLY APPROVED "
                    "FOR CONSTRUCTION."
                ),
            )

            archive.writestr(
                "QA_REPORT.json",
                safe_json(
                    st.session_state.qa_model
                ),
            )

            archive.writestr(
                "ENGINEER_REVIEW.json",
                safe_json(
                    st.session_state.engineer_review_data
                ),
            )

            archive.writestr(
                "APPROVAL_HISTORY.json",
                safe_json(
                    st.session_state.approval_history
                ),
            )

            archive.writestr(
                "REVISION_HISTORY.json",
                safe_json(
                    st.session_state.revision_history
                ),
            )

            archive.writestr(
                "BBS.json",
                safe_json(
                    st.session_state.bbs_model
                ),
            )

            archive.writestr(
                "BOQ.json",
                safe_json(
                    st.session_state.boq_model
                ),
            )

            archive.writestr(
                "STRUCTURAL_DRAWINGS.json",
                safe_json(
                    st.session_state.structural_drawing_model
                ),
            )

            architecture_file = (
                latest_architecture_file()
            )

            if architecture_file:
                path = architecture_file.get(
                    "path"
                )

                if (
                    path
                    and os.path.exists(path)
                ):
                    try:
                        archive.write(
                            path,
                            arcname=(
                                "SOURCE/"
                                + architecture_file.get(
                                    "name",
                                    "architecture.dxf",
                                )
                            ),
                        )
                    except Exception:
                        pass

        buffer.seek(0)

        return (
            buffer.getvalue(),
            None,
        )

    except Exception as exc:
        record_runtime_error(
            "build_zip_package",
            exc,
        )

        return (
            None,
            f"ZIP generation failed: {exc}",
        )


# =========================================================
# SIDEBAR
# =========================================================

def render_sidebar():
    st.sidebar.title(
        "🏗️ RAZASTR"
    )

    st.sidebar.caption(
        APP_VERSION
    )

    st.sidebar.warning(
        "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
    )

    page = st.sidebar.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Architecture",
            "Grid & Slab",
            "Structural Model",
            "BBS & BOQ",
            "Structural Drawings",
            "QA",
            "Engineer Approval",
            "Final Package",
            "Report",
            "Diagnostics",
            "About",
        ],
        key="build21_navigation",
    )

    st.sidebar.divider()

    if st.sidebar.button(
        "🔄 RUN FULL SYNCHRONIZATION",
        key="build21_sync_button",
        width="stretch",
    ):
        result = synchronize_structural_data()

        if result:
            st.sidebar.success(
                "Structural data synchronized."
            )
        else:
            st.sidebar.error(
                "Synchronization failed. Check Diagnostics."
            )

    if st.sidebar.button(
        "🧪 RUN QA NOW",
        key="build21_qa_button",
        width="stretch",
    ):
        result = synchronize_structural_data()

        if result:
            qa = run_full_qa()

            if qa.get(
                "critical_count",
                0,
            ) == 0:
                st.sidebar.success(
                    "QA CRITICAL = 0 | "
                    f"WARNINGS = "
                    f"{qa.get('warning_count', 0)}"
                )
            else:
                st.sidebar.error(
                    "QA CRITICAL = "
                    f"{qa.get('critical_count', 0)}"
                )
        else:
            st.sidebar.error(
                "QA could not start."
            )

    return page


# =========================================================
# HEADER
# =========================================================

def render_header():
    st.title("🏗️ RAZASTR")

    st.caption(
        "Architecture → Structural Model → "
        "QA → Engineer Review → Final Package"
    )

    st.info(
        DISCLAIMER
    )


# =========================================================
# DASHBOARD
# =========================================================

def render_dashboard():
    project = get_current_project()

    st.subheader(
        "Project Dashboard"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Project",
        project.get(
            "name",
            "Project",
        ),
    )

    c2.metric(
        "Grid X",
        len(
            st.session_state.grid_model.get(
                "x_lines",
                [],
            )
        ),
    )

    c3.metric(
        "Grid Y",
        len(
            st.session_state.grid_model.get(
                "y_lines",
                [],
            )
        ),
    )

    qa = st.session_state.qa_model

    c4.metric(
        "QA Critical",
        qa.get(
            "critical_count",
            "—",
        ),
    )

    st.divider()

    st.subheader(
        "System Status"
    )

    status_data = {
        "DXF": bool(
            st.session_state.dxf_analysis_result
        ),
        "Grid": (
            len(
                st.session_state.grid_model.get(
                    "x_lines",
                    [],
                )
            ) >= 2
            and
            len(
                st.session_state.grid_model.get(
                    "y_lines",
                    [],
                )
            ) >= 2
        ),
        "Slab": bool(
            st.session_state.slab_model.get(
                "classification"
            )
        ),
        "BBS": bool(
            st.session_state.bbs_model.get(
                "rows"
            )
        ),
        "BOQ": bool(
            st.session_state.boq_model.get(
                "items"
            )
        ),
        "Drawings": bool(
            st.session_state.structural_drawing_model.get(
                "sheets"
            )
        ),
        "QA": bool(qa),
        "Engineer Review": bool(
            st.session_state.engineer_review_data
        ),
    }

    for name, status in status_data.items():
        st.write(
            f"{'🟢' if status else '🔴'} "
            f"**{name}**"
        )

    st.divider()

    st.write(
        "**Last Synchronization:** "
        f"{st.session_state.last_sync_time or 'Not Run'}"
    )

    st.write(
        "**Last QA:** "
        f"{st.session_state.last_qa_time or 'Not Run'}"
    )


# =========================================================
# ARCHITECTURE PAGE
# =========================================================

def render_architecture():
    st.subheader(
        "Architecture Plan / DXF"
    )

    uploaded = st.file_uploader(
        "Upload Architecture DXF",
        type=["dxf"],
        key="build21_architecture_upload",
    )

    if uploaded is not None:
        if st.button(
            "PROCESS DXF",
            key="build21_process_dxf",
        ):
            metadata = save_uploaded_file(
                uploaded
            )

            if metadata:
                st.session_state.architecture_files.append(
                    metadata
                )

                st.session_state.dxf_analysis_result = (
                    extract_dxf_geometry(
                        metadata.get(
                            "path"
                        )
                    )
                )

                st.success(
                    "DXF uploaded and geometry processed."
                )

    dxf = st.session_state.dxf_analysis_result

    if dxf:
        st.write(
            "**Status:** "
            f"{dxf.get('message', '')}"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Entities",
            dxf.get(
                "entities_processed",
                0,
            ),
        )

        c2.metric(
            "X Coordinates",
            len(
                dxf.get(
                    "x_values",
                    [],
                )
            ),
        )

        c3.metric(
            "Y Coordinates",
            len(
                dxf.get(
                    "y_values",
                    [],
                )
            ),
        )

        if dxf.get(
            "model_extents"
        ):
            st.write(
                "### Model Extents"
            )

            st.json(
                dxf.get(
                    "model_extents"
                )
            )

        st.write(
            "### Entity Counts"
        )

        st.json(
            dxf.get(
                "entity_counts",
                {},
            )
        )

    if st.session_state.architecture_files:
        st.write(
            "### Uploaded Architecture Files"
        )

        for file_info in (
            st.session_state.architecture_files
        ):
            st.write(
                f"📄 "
                f"{file_info.get('name', '')} "
                f"— "
                f"{file_info.get('uploaded_at', '')}"
            )


# =========================================================
# GRID & SLAB PAGE
# =========================================================

def render_grid_slab():
    st.subheader(
        "Grid & Slab Synchronization"
    )

    if st.button(
        "SYNC ACTUAL GRID FROM DXF / STRUCTURAL DATA",
        key="build21_grid_sync",
        width="stretch",
    ):
        result = synchronize_structural_data()

        if result:
            st.success(
                "Grid + slab synchronized."
            )
        else:
            st.error(
                "Synchronization failed."
            )

    grid = normalize_grid_model()
    slab = build_slab_from_grid()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "X Grid Lines",
        len(
            grid.get(
                "x_lines",
                [],
            )
        ),
    )

    c2.metric(
        "Y Grid Lines",
        len(
            grid.get(
                "y_lines",
                [],
            )
        ),
    )

    c3.metric(
        "Slab Panels",
        len(
            slab.get(
                "panels",
                [],
            )
        ),
    )

    st.write(
        "**Grid Source:** "
        f"{grid.get('source', '')}"
    )

    st.write(
        "**Slab Classification:** "
        f"{slab.get('classification', 'Missing')}"
    )

    st.write(
        "### X Grid Coordinates"
    )

    st.write(
        grid.get(
            "x_lines",
            [],
        )
    )

    st.write(
        "### Y Grid Coordinates"
    )

    st.write(
        grid.get(
            "y_lines",
            [],
        )
    )

    if slab.get(
        "panels"
    ):
        st.dataframe(
            slab["panels"],
            width="stretch",
        )


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def render_structural_model():
    st.subheader(
        "Structural Model"
    )

    if not st.session_state.last_sync_time:
        synchronize_structural_data()

    model_status = [
        (
            "Structural Model",
            bool(
                st.session_state.structural_model
            ),
        ),
        (
            "Column Model",
            bool(
                st.session_state.column_model
            ),
        ),
        (
            "Beam Model",
            bool(
                st.session_state.beam_model
            ),
        ),
        (
            "Stair Model",
            bool(
                st.session_state.stair_model
            ),
        ),
        (
            "Foundation Model",
            bool(
                st.session_state.foundation_model
            ),
        ),
    ]

    for name, status in model_status:
        st.write(
            f"{'🟢' if status else '⚪'} "
            f"**{name}**"
        )

    st.divider()

    with st.expander(
        "Structural Model Data"
    ):
        st.json(
            st.session_state.structural_model
        )

    with st.expander(
        "Column Model"
    ):
        st.json(
            st.session_state.column_model
        )

    with st.expander(
        "Beam Model"
    ):
        st.json(
            st.session_state.beam_model
        )


# =========================================================
# BBS & BOQ
# =========================================================

def render_bbs_boq():
    st.subheader(
        "BBS + BOQ"
    )

    bbs = normalize_bbs_model()
    boq = normalize_boq_model()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "BBS Bars",
        bbs.get(
            "bar_count",
            0,
        ),
    )

    c2.metric(
        "Steel Weight",
        (
            f"{safe_float(bbs.get('total_weight')):.2f} kg"
        ),
    )

    c3.metric(
        "BOQ Total",
        (
            f"₹ "
            f"{safe_float(boq.get('total_amount')):,.2f}"
        ),
    )

    st.write(
        "### Bar Bending Schedule"
    )

    if bbs.get(
        "rows"
    ):
        st.dataframe(
            bbs["rows"],
            width="stretch",
        )
    else:
        st.warning(
            "No BBS rows available."
        )

    st.write(
        "### Bill of Quantities"
    )

    if boq.get(
        "items"
    ):
        st.dataframe(
            boq["items"],
            width="stretch",
        )
    else:
        st.warning(
            "No BOQ items available."
        )


# =========================================================
# DRAWINGS
# =========================================================

def render_drawings():
    st.subheader(
        "Structural Drawing Package"
    )

    drawing = normalize_drawing_model()

    st.write(
        "**Status:** "
        f"{drawing.get('status', '')}"
    )

    st.write(
        "**Sheets:** "
        f"{drawing.get('sheet_count', 0)}"
    )

    if drawing.get(
        "sheets"
    ):
        st.dataframe(
            drawing["sheets"],
            width="stretch",
        )

    st.info(
        "Drawing package remains preliminary until engineer verification."
    )


# =========================================================
# QA PAGE
# =========================================================

def render_qa():
    st.subheader(
        "Structural QA + Consistency Validation"
    )

    if st.button(
        "RUN FULL STRUCTURAL QA",
        key="build21_full_qa",
        width="stretch",
    ):
        result = synchronize_structural_data()

        if result:
            qa = run_full_qa()

            if qa.get(
                "critical_count",
                0,
            ) == 0:
                st.success(
                    "CRITICAL = 0 | "
                    f"WARNINGS = "
                    f"{qa.get('warning_count', 0)}"
                )
            else:
                st.error(
                    "CRITICAL = "
                    f"{qa.get('critical_count', 0)}"
                )
        else:
            st.error(
                "Synchronization failed."
            )

    qa = st.session_state.qa_model

    if qa:
        st.metric(
            "QA Status",
            qa.get(
                "overall",
                "Not Run",
            ),
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "Critical",
            qa.get(
                "critical_count",
                0,
            ),
        )

        c2.metric(
            "Warnings",
            qa.get(
                "warning_count",
                0,
            ),
        )

        if qa.get(
            "issues"
        ):
            st.dataframe(
                qa["issues"],
                width="stretch",
            )
        else:
            st.success(
                "NO AUTOMATED QA ISSUES DETECTED."
            )

    else:
        st.info(
            "Run FULL STRUCTURAL QA."
        )

    if st.session_state.qa_history:
        with st.expander(
            "QA History"
        ):
            history_rows = []

            for item in (
                st.session_state.qa_history
            ):
                history_rows.append(
                    {
                        "Timestamp": item.get(
                            "timestamp",
                            "",
                        ),
                        "Overall": item.get(
                            "overall",
                            "",
                        ),
                        "Critical": item.get(
                            "critical_count",
                            0,
                        ),
                        "Warnings": item.get(
                            "warning_count",
                            0,
                        ),
                    }
                )

            st.dataframe(
                history_rows,
                width="stretch",
            )


# =========================================================
# ENGINEER APPROVAL
# =========================================================

def render_engineer_approval():
    st.subheader(
        "👷 Engineer Review & Approval Gate"
    )

    st.warning(
        "QA PASS does NOT automatically mean Approved for Construction."
    )

    review = st.session_state.engineer_review_data

    st.write(
        "### Engineer Identity"
    )

    engineer_name = st.text_input(
        "Engineer Name",
        value=str(
            review.get(
                "engineer_name",
                "",
            )
        ),
        key="build21_engineer_name",
    )

    engineer_registration = st.text_input(
        "Engineer Registration / License No.",
        value=str(
            review.get(
                "engineer_registration",
                "",
            )
        ),
        key="build21_engineer_registration",
    )

    review_date = st.date_input(
        "Review Date",
        value=(
            datetime.now().date()
        ),
        key="build21_review_date",
    )

    remarks = st.text_area(
        "Engineer Remarks",
        value=str(
            review.get(
                "remarks",
                "",
            )
        ),
        key="build21_engineer_remarks",
    )

    st.divider()

    st.write(
        "### Engineer Verification Checklist"
    )

    approve_structural_model = st.checkbox(
        "I have reviewed the preliminary structural model.",
        value=bool(
            review.get(
                "approve_structural_model",
                False,
            )
        ),
        key="build21_approve_model",
    )

    approve_bbs = st.checkbox(
        "I have reviewed the BBS.",
        value=bool(
            review.get(
                "approve_bbs",
                False,
            )
        ),
        key="build21_approve_bbs",
    )

    approve_boq = st.checkbox(
        "I have reviewed the BOQ.",
        value=bool(
            review.get(
                "approve_boq",
                False,
            )
        ),
        key="build21_approve_boq",
    )

    approve_drawings = st.checkbox(
        "I have reviewed the structural drawings.",
        value=bool(
            review.get(
                "approve_drawings",
                False,
            )
        ),
        key="build21_approve_drawings",
    )

    st.divider()

    status_options = [
        "Pending Engineer Review",
        "Reviewed - Revisions Required",
        "Reviewed - Approved for Further Documentation",
    ]

    current_status = review.get(
        "status",
        status_options[0],
    )

    if current_status not in status_options:
        current_status = status_options[0]

    status = st.selectbox(
        "Engineer Review Status",
        status_options,
        index=status_options.index(
            current_status
        ),
        key="build21_review_status",
    )

    # -----------------------------------------------------
    # Save only when button is pressed.
    # This avoids unnecessary state mutation.
    # -----------------------------------------------------

    if st.button(
        "SAVE ENGINEER REVIEW",
        key="build21_save_review",
        width="stretch",
    ):
        review["engineer_name"] = (
            engineer_name.strip()
        )

        review["engineer_registration"] = (
            engineer_registration.strip()
        )

        review["review_date"] = (
            review_date.isoformat()
        )

        review["remarks"] = remarks
        review["approve_structural_model"] = (
            approve_structural_model
        )
        review["approve_bbs"] = approve_bbs
        review["approve_boq"] = approve_boq
        review["approve_drawings"] = (
            approve_drawings
        )
        review["status"] = status

        record_approval_action(
            "ENGINEER REVIEW SAVED",
            remarks,
        )

        touch_project()

        st.success(
            "Engineer review saved."
        )

    # -----------------------------------------------------
    # Revision form
    # -----------------------------------------------------

    st.divider()

    st.write(
        "### Revision Control"
    )

    with st.form(
        "build21_revision_form",
        clear_on_submit=True,
    ):
        revision_reason = st.text_area(
            "Revision Reason",
            placeholder=(
                "Enter reason for revision..."
            ),
            key="build21_revision_reason",
        )

        create_revision_submit = st.form_submit_button(
            "CREATE REVISION",
            width="stretch",
        )

    if create_revision_submit:
        if revision_reason.strip():
            revision = create_revision(
                revision_reason
            )

            if revision:
                record_approval_action(
                    "REVISION CREATED",
                    revision_reason,
                )

                st.success(
                    f"{revision['revision']} created."
                )
        else:
            st.warning(
                "Enter revision reason."
            )

    st.divider()

    validation = validate_final_package()

    if validation.get(
        "all_pass"
    ):
        st.success(
            "FINAL PACKAGE VALIDATION = PASS"
        )
    else:
        st.warning(
            "FINAL PACKAGE VALIDATION = NOT READY"
        )

    st.dataframe(
        validation.get(
            "checks",
            [],
        ),
        width="stretch",
    )

    if approval_gate_passed():
        st.success(
            "ENGINEER APPROVAL GATE = PASS"
        )
    else:
        st.info(
            "ENGINEER APPROVAL GATE = NOT PASSED"
        )

    if st.session_state.approval_history:
        with st.expander(
            "Approval Audit Trail"
        ):
            st.dataframe(
                st.session_state.approval_history,
                width="stretch",
            )

    if st.session_state.revision_history:
        with st.expander(
            "Revision History"
        ):
            st.dataframe(
                st.session_state.revision_history,
                width="stretch",
            )


# =========================================================
# FINAL PACKAGE PAGE
# =========================================================

def render_final_package():
    st.subheader(
        "📦 Final Package Hardening"
    )

    st.warning(
        "FINAL PACKAGE IS NOT AUTOMATIC CONSTRUCTION APPROVAL."
    )

    validation = validate_final_package()

    c1, c2 = st.columns(2)

    c1.metric(
        "Validation",
        (
            "PASS"
            if validation.get(
                "all_pass"
            )
            else "NOT READY"
        ),
    )

    c2.metric(
        "Engineer Gate",
        (
            "PASS"
            if approval_gate_passed()
            else "NOT PASSED"
        ),
    )

    st.dataframe(
        validation.get(
            "checks",
            [],
        ),
        width="stretch",
    )

    st.divider()

    if approval_gate_passed():
        if st.button(
            "🔒 BUILD & LOCK FINAL PACKAGE",
            key="build21_lock_package",
            width="stretch",
        ):
            package, error = (
                build_final_package()
            )

            if error:
                st.error(error)
            else:
                record_approval_action(
                    "FINAL PACKAGE BUILT AND LOCKED",
                    (
                        "Final package generated "
                        "after validation and "
                        "engineer gate."
                    ),
                )

                st.success(
                    "FINAL PACKAGE BUILT AND LOCKED."
                )
    else:
        st.info(
            "Complete QA + Engineer Approval Gate "
            "before final package generation."
        )

    package = st.session_state.final_package

    if package:
        st.divider()

        st.success(
            "FINAL PACKAGE STATUS: "
            "PRELIMINARY — ENGINEER VERIFIED"
        )

        st.error(
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION"
        )

        st.json(
            {
                "version": package.get(
                    "version"
                ),
                "revision": package.get(
                    "revision"
                ),
                "generated_at": package.get(
                    "generated_at"
                ),
                "status": package.get(
                    "status"
                ),
                "construction_status": package.get(
                    "construction_status"
                ),
            }
        )

        package_json = safe_json(
            package
        )

        st.download_button(
            "⬇️ DOWNLOAD FINAL PACKAGE JSON",
            data=package_json,
            file_name=(
                "RAZASTR_FINAL_PACKAGE.json"
            ),
            mime="application/json",
            key="build21_download_json",
            width="stretch",
        )

        zip_data, zip_error = (
            build_zip_package()
        )

        if zip_data:
            st.download_button(
                "⬇️ DOWNLOAD COMPLETE PACKAGE ZIP",
                data=zip_data,
                file_name=(
                    "RAZASTR_FINAL_PACKAGE.zip"
                ),
                mime="application/zip",
                key="build21_download_zip",
                width="stretch",
            )
        elif zip_error:
            st.warning(
                zip_error
            )

    else:
        st.info(
            "Final package has not been generated."
        )


# =========================================================
# REPORT PAGE
# =========================================================

def render_report():
    st.subheader(
        "📄 Final Structural Report"
    )

    if not st.session_state.final_package:
        st.warning(
            "Build and lock the final package first."
        )
        return

    pdf_data, pdf_error = (
        generate_pdf_report()
    )

    if pdf_data:
        st.success(
            "PDF report generated."
        )

        st.download_button(
            "⬇️ DOWNLOAD FINAL PDF REPORT",
            data=pdf_data,
            file_name=(
                "RAZASTR_FINAL_STRUCTURAL_REPORT.pdf"
            ),
            mime="application/pdf",
            key="build21_download_pdf",
            width="stretch",
        )
    else:
        st.error(
            pdf_error
        )

    st.divider()

    package = (
        st.session_state.final_package
    )

    st.write(
        "### Package Summary"
    )

    st.json(
        {
            "Project": package.get(
                "project",
                {},
            ).get(
                "name",
                "",
            ),
            "Revision": package.get(
                "revision",
                "",
            ),
            "QA": package.get(
                "qa_model",
                {},
            ).get(
                "overall",
                "",
            ),
            "Engineer": package.get(
                "engineer_review",
                {},
            ).get(
                "engineer_name",
                "",
            ),
            "Status": package.get(
                "status",
                "",
            ),
        }
    )


# =========================================================
# DIAGNOSTICS
# =========================================================

def render_diagnostics():
    st.subheader(
        "🛠️ RAZASTR Runtime Diagnostics"
    )

    st.write(
        "This page is intended for application testing "
        "and runtime troubleshooting."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Python",
        "Runtime",
    )

    c2.metric(
        "ezdxf",
        (
            "AVAILABLE"
            if EZDXF_AVAILABLE
            else "UNAVAILABLE"
        ),
    )

    c3.metric(
        "ReportLab",
        (
            "AVAILABLE"
            if REPORTLAB_AVAILABLE
            else "UNAVAILABLE"
        ),
    )

    st.divider()

    st.write(
        "### Application Information"
    )

    st.json(
        {
            "Application": "RAZASTR",
            "Version": APP_VERSION,
            "Streamlit": getattr(
                st,
                "__version__",
                "unknown",
            ),
            "EZDXF Available": EZDXF_AVAILABLE,
            "ReportLab Available": REPORTLAB_AVAILABLE,
            "Project Count": len(
                st.session_state.projects
            ),
            "Architecture Files": len(
                st.session_state.architecture_files
            ),
            "QA History": len(
                st.session_state.qa_history
            ),
            "Revision History": len(
                st.session_state.revision_history
            ),
        }
    )

    if not EZDXF_AVAILABLE:
        st.warning(
            "ezdxf unavailable: "
            + EZDXF_ERROR
        )

    if not REPORTLAB_AVAILABLE:
        st.warning(
            "reportlab unavailable: "
            + REPORTLAB_ERROR
        )

    st.divider()

    st.write(
        "### Session-State Health"
    )

    health = {
        "projects": isinstance(
            st.session_state.projects,
            list,
        ),
        "architecture_files": isinstance(
            st.session_state.architecture_files,
            list,
        ),
        "grid_model": isinstance(
            st.session_state.grid_model,
            dict,
        ),
        "structural_model": isinstance(
            st.session_state.structural_model,
            dict,
        ),
        "bbs_model": isinstance(
            st.session_state.bbs_model,
            dict,
        ),
        "boq_model": isinstance(
            st.session_state.boq_model,
            dict,
        ),
        "qa_model": isinstance(
            st.session_state.qa_model,
            dict,
        ),
        "engineer_review": isinstance(
            st.session_state.engineer_review_data,
            dict,
        ),
    }

    for key, value in health.items():
        st.write(
            f"{'🟢' if value else '🔴'} "
            f"**{key}**"
        )

    st.divider()

    st.write(
        "### Runtime Errors"
    )

    errors = st.session_state.runtime_errors

    if not errors:
        st.success(
            "NO RUNTIME ERRORS RECORDED."
        )
    else:
        st.error(
            f"{len(errors)} runtime error(s) recorded."
        )

        for index, error in enumerate(
            reversed(errors),
            start=1,
        ):
            with st.expander(
                f"Error {index} — "
                f"{error.get('error_type', '')}"
            ):
                st.write(
                    "**Context:** "
                    f"{error.get('context', '')}"
                )

                st.write(
                    "**Message:** "
                    f"{error.get('message', '')}"
                )

                st.code(
                    error.get(
                        "traceback",
                        "",
                    )
                )

    st.divider()

    if st.button(
        "CLEAR DIAGNOSTIC ERRORS",
        key="build21_clear_diagnostics",
    ):
        st.session_state.runtime_errors = []

        st.success(
            "Diagnostic error history cleared."
        )

    st.write(
        "### Current State Snapshot"
    )

    snapshot = {
        "current_project": (
            st.session_state.current_project
        ),
        "last_sync": (
            st.session_state.last_sync_time
        ),
        "last_qa": (
            st.session_state.last_qa_time
        ),
        "package_locked": (
            st.session_state.package_locked
        ),
        "qa": st.session_state.qa_model,
    }

    st.json(snapshot)


# =========================================================
# ABOUT
# =========================================================

def render_about():
    st.subheader(
        "About RAZASTR"
    )

    st.write(
        """
RAZASTR is a preliminary structural engineering
automation platform intended to assist qualified engineers.

Workflow:

Architecture Plan
→ Geometry Understanding
→ Structural Grid
→ Column / Beam / Slab
→ Stair / Foundation
→ Preliminary Design
→ BBS
→ BOQ
→ Structural Drawings
→ Automated QA
→ Engineer Review
→ Final Documentation
"""
    )

    st.divider()

    st.write(
        "### Supported Reference Standards"
    )

    standards = [
        "IS 456",
        "IS 875",
        "IS 1893 where applicable",
        "IS 13920 where applicable",
        "IS 1904",
        "Applicable geotechnical provisions",
    ]

    for standard in standards:
        st.write(
            f"• {standard}"
        )

    st.divider()

    st.error(
        DISCLAIMER
    )

    st.caption(
        f"RAZASTR {APP_VERSION}"
    )


# =========================================================
# MAIN APPLICATION
# =========================================================

def main():
    page = render_sidebar()

    render_header()

    if page == "Dashboard":
        render_dashboard()

    elif page == "Architecture":
        render_architecture()

    elif page == "Grid & Slab":
        render_grid_slab()

    elif page == "Structural Model":
        render_structural_model()

    elif page == "BBS & BOQ":
        render_bbs_boq()

    elif page == "Structural Drawings":
        render_drawings()

    elif page == "QA":
        render_qa()

    elif page == "Engineer Approval":
        render_engineer_approval()

    elif page == "Final Package":
        render_final_package()

    elif page == "Report":
        render_report()

    elif page == "Diagnostics":
        render_diagnostics()

    elif page == "About":
        render_about()


# =========================================================
# TOP-LEVEL RUNTIME PROTECTION
# =========================================================

try:
    main()

except Exception as exc:
    record_runtime_error(
        "TOP_LEVEL_APPLICATION",
        exc,
    )

    st.error(
        "RAZASTR encountered a runtime error."
    )

    st.warning(
        "Open the Diagnostics page or copy the "
        "traceback below for the next stability fix."
    )

    st.code(
        traceback.format_exc()
    )
