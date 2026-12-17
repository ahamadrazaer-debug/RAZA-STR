import streamlit as st
from datetime import datetime, date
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
# BUILD 21 - RUNTIME STABILITY + FULL REGRESSION FIX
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
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    REPORTLAB_AVAILABLE = True
except Exception:
    A4 = None
    canvas = None
    mm = 1
    REPORTLAB_AVAILABLE = False


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DEFAULTS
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
        if value is None or value == "":
            return float(default)
        return float(value)
    except Exception:
        return float(default)


def safe_int(value, default=0):
    try:
        if value is None or value == "":
            return int(default)
        return int(float(value))
    except Exception:
        return int(default)


def safe_bool(value, default=False):
    try:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower().strip() in (
                "true", "1", "yes", "y", "on"
            )
        return bool(value)
    except Exception:
        return default


def ensure_dict(value):
    return value if isinstance(value, dict) else {}


def ensure_list(value):
    return value if isinstance(value, list) else []


def deep_copy(value):
    try:
        return copy.deepcopy(value)
    except Exception:
        return value


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def unique_sorted(values, tolerance=1e-6):
    cleaned = []
    for value in ensure_list(values):
        number = safe_float(value, None)
        if number is None:
            continue
        if not any(abs(number - old) <= tolerance for old in cleaned):
            cleaned.append(number)
    return sorted(cleaned)


def round_up(value, step=0.1):
    value = safe_float(value, 0)
    if value <= 0:
        return 0
    return math.ceil(value / step - 1e-9) * step


def steel_unit_weight(diameter_mm):
    d = safe_float(diameter_mm, 0)
    if d <= 0:
        return 0
    return d * d / 162.0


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


# ============================================================
# STATE INITIALIZATION
# ============================================================

def default_state():
    return {
        "projects": [],
        "current_project_id": None,

        "material_data": {
            "concrete_grade": "M25",
            "steel_grade": "Fe500",
        },

        "soil_data": {
            "sbc": 150.0,
            "foundation_depth": 1.5,
        },

        "design_inputs": deep_copy(DEFAULT_DESIGN_INPUTS),
        "foundation_inputs": deep_copy(DEFAULT_FOUNDATION_INPUTS),
        "bbs_inputs": deep_copy(DEFAULT_BBS_INPUTS),
        "boq_inputs": deep_copy(DEFAULT_BOQ_INPUTS),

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

        "last_error": "",
        "sync_log": [],
    }


def init_state():
    defaults = default_state()

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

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
    ]

    list_keys = [
        "projects",
        "architecture_files",
        "qa_history",
        "approval_history",
        "revision_history",
        "sync_log",
    ]

    for key in dict_keys:
        if not isinstance(st.session_state.get(key), dict):
            st.session_state[key] = {}

    for key in list_keys:
        if not isinstance(st.session_state.get(key), list):
            st.session_state[key] = []

    if not isinstance(st.session_state.get("final_package"), dict):
        if st.session_state.get("final_package") is not None:
            st.session_state["final_package"] = None

    # Restore defaults where old builds left missing values.
    for key, defaults in [
        ("design_inputs", DEFAULT_DESIGN_INPUTS),
        ("foundation_inputs", DEFAULT_FOUNDATION_INPUTS),
        ("bbs_inputs", DEFAULT_BBS_INPUTS),
        ("boq_inputs", DEFAULT_BOQ_INPUTS),
    ]:
        for k, v in defaults.items():
            if k not in st.session_state[key]:
                st.session_state[key][k] = v


# ============================================================
# PROJECT HELPERS
# ============================================================

def create_project(name):
    project = {
        "id": f"PRJ-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        "name": safe_str(name, "Untitled Project"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project_id = project["id"]
    return project


def get_current_project():
    current_id = st.session_state.get("current_project_id")

    for project in ensure_list(st.session_state.projects):
        if safe_str(project.get("id")) == safe_str(current_id):
            return project

    projects = ensure_list(st.session_state.projects)

    if projects:
        project = projects[0]
        st.session_state.current_project_id = project.get("id")
        return project

    return create_project("RAZASTR Project")


def save_project_touch():
    project = get_current_project()

    if project:
        project["updated_at"] = now_iso()


# ============================================================
# FILE HANDLING
# ============================================================

def save_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return None

    try:
        data = uploaded_file.getvalue()
        original_name = safe_str(getattr(uploaded_file, "name", "upload.dxf"))
        extension = os.path.splitext(original_name)[1] or ".bin"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=extension
        ) as tmp:
            tmp.write(data)
            path = tmp.name

        metadata = {
            "name": original_name,
            "size": len(data),
            "type": safe_str(
                getattr(uploaded_file, "type", "application/octet-stream")
            ),
            "path": path,
            "uploaded_at": now_iso(),
        }

        return metadata

    except Exception as exc:
        st.session_state.last_error = str(exc)
        return None


def latest_architecture_file():
    files = ensure_list(st.session_state.architecture_files)

    valid = [
        f for f in files
        if isinstance(f, dict) and os.path.exists(safe_str(f.get("path")))
    ]

    if not valid:
        return None

    return valid[-1]


# ============================================================
# DXF GEOMETRY
# ============================================================

def extract_xy_from_entity(entity):
    xs = []
    ys = []

    try:
        dxftype = entity.dxftype()

        if dxftype == "LINE":
            xs.extend([
                safe_float(entity.dxf.start.x),
                safe_float(entity.dxf.end.x),
            ])
            ys.extend([
                safe_float(entity.dxf.start.y),
                safe_float(entity.dxf.end.y),
            ])

        elif dxftype == "LWPOLYLINE":
            for point in entity.get_points("xy"):
                xs.append(safe_float(point[0]))
                ys.append(safe_float(point[1]))

        elif dxftype == "POLYLINE":
            for vertex in entity.vertices:
                try:
                    xs.append(safe_float(vertex.dxf.location.x))
                    ys.append(safe_float(vertex.dxf.location.y))
                except Exception:
                    pass

        elif dxftype == "INSERT":
            xs.append(safe_float(entity.dxf.insert.x))
            ys.append(safe_float(entity.dxf.insert.y))

        elif dxftype == "POINT":
            xs.append(safe_float(entity.dxf.location.x))
            ys.append(safe_float(entity.dxf.location.y))

        elif dxftype in ("CIRCLE", "ARC"):
            xs.append(safe_float(entity.dxf.center.x))
            ys.append(safe_float(entity.dxf.center.y))

    except Exception:
        pass

    return xs, ys


def cluster_coordinates(values, tolerance=0.02):
    values = unique_sorted(values, tolerance=1e-9)

    if not values:
        return []

    clusters = []
    current = [values[0]]

    for value in values[1:]:
        if abs(value - current[-1]) <= tolerance:
            current.append(value)
        else:
            clusters.append(sum(current) / len(current))
            current = [value]

    clusters.append(sum(current) / len(current))

    return clusters


def coordinate_frequency(values, tolerance=0.02):
    clusters = cluster_coordinates(values, tolerance)

    result = []

    for cluster in clusters:
        count = sum(
            1 for value in values
            if abs(safe_float(value) - cluster) <= tolerance
        )

        result.append({
            "coordinate": cluster,
            "count": count,
        })

    return sorted(result, key=lambda x: x["count"], reverse=True)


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

    if not EZDXF_AVAILABLE:
        result["message"] = "ezdxf is not available."
        return result

    if not path or not os.path.exists(path):
        result["message"] = "DXF file path is not available."
        return result

    try:
        doc = ezdxf.readfile(path)
        msp = doc.modelspace()

        x_values = []
        y_values = []

        for entity in msp:
            try:
                entity_type = entity.dxftype()

                result["entity_counts"][entity_type] = (
                    result["entity_counts"].get(entity_type, 0) + 1
                )

                xs, ys = extract_xy_from_entity(entity)

                x_values.extend(xs)
                y_values.extend(ys)

                result["entities_processed"] += 1

            except Exception as exc:
                if len(result["errors"]) < 20:
                    result["errors"].append(str(exc))

        result["x_values"] = x_values
        result["y_values"] = y_values
        result["x_frequent"] = coordinate_frequency(x_values)
        result["y_frequent"] = coordinate_frequency(y_values)

        if x_values and y_values:
            result["model_extents"] = {
                "xmin": min(x_values),
                "xmax": max(x_values),
                "ymin": min(y_values),
                "ymax": max(y_values),
                "width": max(x_values) - min(x_values),
                "height": max(y_values) - min(y_values),
            }

        result["available"] = True
        result["message"] = "DXF geometry processed successfully."

    except Exception as exc:
        result["errors"].append(str(exc))
        result["message"] = f"DXF processing failed: {exc}"

    return result


# ============================================================
# GRID ENGINE
# ============================================================

def extract_xy_from_model(model):
    xs = []
    ys = []

    model = ensure_dict(model)

    for key in [
        "x_lines",
        "grid_x",
        "x_coordinates",
        "x_coords",
        "x_grid",
    ]:
        for value in ensure_list(model.get(key)):
            if isinstance(value, dict):
                value = (
                    value.get("coordinate")
                    or value.get("x")
                    or value.get("value")
                )
            number = safe_float(value, None)
            if number is not None:
                xs.append(number)

    for key in [
        "y_lines",
        "grid_y",
        "y_coordinates",
        "y_coords",
        "y_grid",
    ]:
        for value in ensure_list(model.get(key)):
            if isinstance(value, dict):
                value = (
                    value.get("coordinate")
                    or value.get("y")
                    or value.get("value")
                )
            number = safe_float(value, None)
            if number is not None:
                ys.append(number)

    return unique_sorted(xs), unique_sorted(ys)


def normalize_grid_model():
    existing = ensure_dict(st.session_state.grid_model)

    x, y = extract_xy_from_model(existing)

    source = safe_str(existing.get("source"), "existing")

    if len(x) < 2 or len(y) < 2:
        cx, cy = extract_xy_from_model(
            st.session_state.column_model
        )

        if len(cx) >= 2 and len(cy) >= 2:
            x, y = cx, cy
            source = "column_model"

    if len(x) < 2 or len(y) < 2:
        dxf = ensure_dict(st.session_state.dxf_analysis_result)

        if dxf.get("available"):
            xf = [
                item["coordinate"]
                for item in ensure_list(dxf.get("x_frequent"))
                if safe_int(item.get("count")) >= 2
            ]

            yf = [
                item["coordinate"]
                for item in ensure_list(dxf.get("y_frequent"))
                if safe_int(item.get("count")) >= 2
            ]

            if len(xf) >= 2 and len(yf) >= 2:
                x, y = unique_sorted(xf), unique_sorted(yf)
                source = "actual_dxf_repeated_geometry"
            else:
                x = cluster_coordinates(
                    dxf.get("x_values", []),
                    tolerance=0.05,
                )
                y = cluster_coordinates(
                    dxf.get("y_values", []),
                    tolerance=0.05,
                )

                if len(x) >= 2 and len(y) >= 2:
                    source = "actual_dxf_geometry"

    if len(x) < 2 or len(y) < 2:
        ax = ensure_dict(
            st.session_state.architecture_detection_result
        )

        ax_x, ax_y = extract_xy_from_model(ax)

        if len(ax_x) >= 2 and len(ax_y) >= 2:
            x, y = ax_x, ax_y
            source = "architecture_detection"

    if len(x) < 2 or len(y) < 2:
        sx, sy = extract_xy_from_model(
            st.session_state.structural_model
        )

        if len(sx) >= 2 and len(sy) >= 2:
            x, y = sx, sy
            source = "structural_model"

    x = unique_sorted(x)
    y = unique_sorted(y)

    model = {
        "x_lines": x,
        "y_lines": y,
        "x_coordinates": x,
        "y_coordinates": y,
        "grid_x": x,
        "grid_y": y,
        "x_count": len(x),
        "y_count": len(y),
        "x_labels": [grid_label(i) for i in range(len(x))],
        "y_labels": [str(i + 1) for i in range(len(y))],
        "source": source,
        "x_spans": [
            round(x[i + 1] - x[i], 4)
            for i in range(len(x) - 1)
        ],
        "y_spans": [
            round(y[i + 1] - y[i], 4)
            for i in range(len(y) - 1)
        ],
        "updated_at": now_iso(),
    }

    st.session_state.grid_model = model
    return model


# ============================================================
# STRUCTURAL MODEL FALLBACK
# ============================================================

def build_structural_model_if_missing():
    grid = normalize_grid_model()

    xs = ensure_list(grid.get("x_lines"))
    ys = ensure_list(grid.get("y_lines"))

    if len(xs) < 2 or len(ys) < 2:
        return st.session_state.structural_model

    current = ensure_dict(st.session_state.structural_model)

    columns = ensure_list(current.get("columns"))

    if not columns:
        columns = []

        count = 1

        for iy, y in enumerate(ys):
            for ix, x in enumerate(xs):
                columns.append({
                    "id": f"C{count}",
                    "grid": f"{grid_label(ix)}-{iy + 1}",
                    "x": x,
                    "y": y,
                    "width": safe_float(
                        st.session_state.design_inputs.get(
                            "column_width", 0.30
                        )
                    ),
                    "depth": safe_float(
                        st.session_state.design_inputs.get(
                            "column_depth", 0.30
                        )
                    ),
                })
                count += 1

    beams = ensure_list(current.get("beams"))

    if not beams:
        beams = []
        count = 1

        for iy, y in enumerate(ys):
            for ix in range(len(xs) - 1):
                beams.append({
                    "id": f"B{count}",
                    "direction": "X",
                    "start": [xs[ix], y],
                    "end": [xs[ix + 1], y],
                    "span": abs(xs[ix + 1] - xs[ix]),
                    "grid": f"{grid_label(ix)}-{iy + 1}",
                })
                count += 1

        for ix, x in enumerate(xs):
            for iy in range(len(ys) - 1):
                beams.append({
                    "id": f"B{count}",
                    "direction": "Y",
                    "start": [x, ys[iy]],
                    "end": [x, ys[iy + 1]],
                    "span": abs(ys[iy + 1] - ys[iy]),
                    "grid": f"{grid_label(ix)}",
                })
                count += 1

    current["columns"] = columns
    current["beams"] = beams
    current["grid"] = grid
    current["generated_by"] = current.get(
        "generated_by",
        "RAZASTR BUILD 21 fallback",
    )

    st.session_state.structural_model = current
    st.session_state.column_model = {
        "columns": columns,
        "count": len(columns),
    }
    st.session_state.beam_model = {
        "beams": beams,
        "count": len(beams),
    }

    return current


# ============================================================
# SLAB ENGINE
# ============================================================

def build_slab_from_grid():
    grid = normalize_grid_model()

    xs = ensure_list(grid.get("x_lines"))
    ys = ensure_list(grid.get("y_lines"))

    panels = []

    if len(xs) >= 2 and len(ys) >= 2:
        count = 1

        for iy in range(len(ys) - 1):
            for ix in range(len(xs) - 1):

                lx = abs(xs[ix + 1] - xs[ix])
                ly = abs(ys[iy + 1] - ys[iy])

                if lx <= 0 or ly <= 0:
                    continue

                short_span = min(lx, ly)
                long_span = max(lx, ly)

                ratio = long_span / short_span

                classification = (
                    "One-Way"
                    if ratio >= 2.0
                    else "Two-Way"
                )

                panels.append({
                    "id": f"S{count}",
                    "x1": xs[ix],
                    "x2": xs[ix + 1],
                    "y1": ys[iy],
                    "y2": ys[iy + 1],
                    "Lx": lx,
                    "Ly": ly,
                    "short_span": short_span,
                    "long_span": long_span,
                    "ratio": ratio,
                    "classification": classification,
                })

                count += 1

    classifications = [
        p["classification"] for p in panels
    ]

    if classifications:
        if all(c == "One-Way" for c in classifications):
            overall = "One-Way"
        elif all(c == "Two-Way" for c in classifications):
            overall = "Two-Way"
        else:
            overall = "Mixed"
    else:
        overall = ""

    model = {
        "panels": panels,
        "count": len(panels),
        "classification": overall,
        "updated_at": now_iso(),
    }

    st.session_state.slab_model = model
    return model


# ============================================================
# LOAD / DESIGN ENGINE
# ============================================================

def run_preliminary_design():
    inp = st.session_state.design_inputs
    grid = normalize_grid_model()
    slabs = build_slab_from_grid()
    model = build_structural_model_if_missing()

    thickness = safe_float(
        inp.get("cover_slab_thickness"), 0.125
    )

    rc_unit = safe_float(
        inp.get("unit_weight_rc"), 25
    )

    slab_self = thickness * rc_unit

    floor_finish = safe_float(
        inp.get("floor_finish_load"), 1
    )

    ceiling = safe_float(
        inp.get("ceiling_services_load"), 0.25
    )

    live = safe_float(
        inp.get("live_load"), 2
    )

    wall = safe_float(
        inp.get("wall_load"), 8
    )

    dead = slab_self + floor_finish + ceiling
    service = dead + live
    factored = 1.5 * service

    beam_results = []

    for beam in ensure_list(model.get("beams")):
        span = safe_float(beam.get("span"), 0)

        if span <= 0:
            start = beam.get("start", [0, 0])
            end = beam.get("end", [0, 0])

            if len(start) >= 2 and len(end) >= 2:
                span = math.hypot(
                    safe_float(end[0]) - safe_float(start[0]),
                    safe_float(end[1]) - safe_float(start[1]),
                )

        tributary = 0.0

        if beam.get("direction") == "X":
            spans = ensure_list(grid.get("y_spans"))
        else:
            spans = ensure_list(grid.get("x_spans"))

        if spans:
            tributary = sum(
                safe_float(v) for v in spans
            ) / len(spans)

        beam_self = (
            safe_float(inp.get("beam_width"), 0.23)
            * safe_float(inp.get("beam_depth"), 0.45)
            * rc_unit
        )

        line_load = (
            service * max(tributary, 0)
            + wall
            + beam_self
        )

        moment = line_load * span * span / 8.0
        shear = line_load * span / 2.0

        beam_results.append({
            "id": beam.get("id", ""),
            "span": span,
            "tributary_width": tributary,
            "line_load_kN_m": line_load,
            "M_kNm": moment,
            "V_kN": shear,
        })

    column_results = []

    floors = max(
        safe_int(inp.get("number_of_floors"), 1),
        1,
    )

    x_spans = ensure_list(grid.get("x_spans"))
    y_spans = ensure_list(grid.get("y_spans"))

    avg_x = (
        sum(map(safe_float, x_spans)) / len(x_spans)
        if x_spans else 0
    )

    avg_y = (
        sum(map(safe_float, y_spans)) / len(y_spans)
        if y_spans else 0
    )

    tributary_area = avg_x * avg_y

    for column in ensure_list(model.get("columns")):
        axial = factored * tributary_area * floors

        column_results.append({
            "id": column.get("id", ""),
            "tributary_area": tributary_area,
            "preliminary_axial_kN": axial,
        })

    slab_results = []

    for slab in ensure_list(slabs.get("panels")):
        short_span = safe_float(
            slab.get("short_span"), 0
        )

        preliminary_thickness = max(
            0.125,
            min(0.225, short_span / 28.0)
        )

        slab_results.append({
            "id": slab.get("id"),
            "classification": slab.get("classification"),
            "short_span": short_span,
            "preliminary_thickness_m": preliminary_thickness,
        })

    load_model = {
        "slab_self_weight_kN_m2": slab_self,
        "dead_load_kN_m2": dead,
        "service_load_kN_m2": service,
        "factored_gravity_load_kN_m2": factored,
        "live_load_kN_m2": live,
        "wall_load_kN_m": wall,
        "floors": floors,
        "code_basis": [
            "IS 456",
            "IS 875",
            "IS 1893 where applicable",
            "IS 13920 where applicable",
        ],
        "updated_at": now_iso(),
    }

    st.session_state.load_model = load_model
    st.session_state.beam_design_model = {
        "beams": beam_results,
        "count": len(beam_results),
    }
    st.session_state.column_design_model = {
        "columns": column_results,
        "count": len(column_results),
    }

    return load_model


# ============================================================
# FOUNDATION ENGINE
# ============================================================

def normalize_foundation_model():
    existing = ensure_dict(
        st.session_state.foundation_model
    )

    sbc = safe_float(
        st.session_state.foundation_inputs.get("sbc"),
        150,
    )

    columns = ensure_list(
        st.session_state.column_model.get("columns")
    )

    if not columns:
        model = build_structural_model_if_missing()
        columns = ensure_list(model.get("columns"))

    load_data = ensure_dict(
        st.session_state.column_design_model
    )

    results = ensure_list(existing.get("footings"))

    if not results:
        results = []

        min_size = safe_float(
            st.session_state.foundation_inputs.get(
                "min_footing_size"
            ),
            1.0,
        )

        max_size = safe_float(
            st.session_state.foundation_inputs.get(
                "max_footing_size"
            ),
            3.5,
        )

        thickness = safe_float(
            st.session_state.foundation_inputs.get(
                "initial_thickness"
            ),
            0.45,
        )

        for index, column in enumerate(columns):

            axial = 0.0

            if index < len(
                ensure_list(load_data.get("columns"))
            ):
                axial = safe_float(
                    load_data["columns"][index].get(
                        "preliminary_axial_kN"
                    ),
                    0,
                )

            design_load = max(
                axial * 1.10,
                100.0,
            )

            area = design_load / sbc if sbc > 0 else 0
            side = math.sqrt(area) if area > 0 else min_size

            side = round_up(side, 0.1)
            side = max(min_size, min(side, max_size))

            actual_area = side * side
            pressure = (
                design_load / actual_area
                if actual_area > 0 else 0
            )

            results.append({
                "id": f"F{index + 1}",
                "column_id": column.get(
                    "id",
                    f"C{index + 1}"
                ),
                "x": safe_float(column.get("x")),
                "y": safe_float(column.get("y")),
                "size_x": side,
                "size_y": side,
                "thickness": thickness,
                "design_load_kN": design_load,
                "soil_pressure_kPa": pressure,
                "sbc_kPa": sbc,
                "sbc_check": pressure <= sbc,
                "preliminary": True,
            })

    model = {
        "footings": results,
        "count": len(results),
        "sbc": sbc,
        "foundation_depth": safe_float(
            st.session_state.foundation_inputs.get(
                "foundation_depth"
            ),
            1.5,
        ),
        "concrete_grade": safe_str(
            st.session_state.foundation_inputs.get(
                "concrete_grade"
            ),
            "M25",
        ),
        "steel_grade": safe_str(
            st.session_state.foundation_inputs.get(
                "steel_grade"
            ),
            "Fe500",
        ),
        "updated_at": now_iso(),
    }

    st.session_state.foundation_model = model
    return model


# ============================================================
# BBS ENGINE
# ============================================================

def normalize_bbs_row(row, index):
    row = ensure_dict(row)

    diameter = safe_float(
        row.get("diameter", row.get("dia", 0)),
        0,
    )

    number = safe_int(
        row.get(
            "number_of_bars",
            row.get("quantity", 1)
        ),
        1,
    )

    cut_length = safe_float(
        row.get(
            "cut_length",
            row.get("length", 0)
        ),
        0,
    )

    total_length = safe_float(
        row.get("total_length"),
        number * cut_length,
    )

    unit_weight = steel_unit_weight(diameter)

    total_weight = safe_float(
        row.get("total_weight"),
        total_length * unit_weight,
    )

    return {
        "mark": safe_str(
            row.get("mark"),
            f"BR-{index + 1}",
        ),
        "member_type": safe_str(
            row.get("member_type"),
            "Structural",
        ),
        "member_id": safe_str(
            row.get("member_id"),
            "",
        ),
        "diameter": diameter,
        "spacing": row.get("spacing", ""),
        "quantity": number,
        "cut_length": cut_length,
        "number_of_bars": number,
        "total_length": total_length,
        "unit_weight": unit_weight,
        "total_weight": total_weight,
        "remarks": safe_str(row.get("remarks")),
    }


def build_bbs_if_missing():
    existing = ensure_dict(
        st.session_state.bbs_model
    )

    rows = ensure_list(existing.get("rows"))

    if rows:
        normalized = [
            normalize_bbs_row(row, i)
            for i, row in enumerate(rows)
        ]

        existing["rows"] = normalized
        existing["total_steel_kg"] = sum(
            safe_float(row.get("total_weight"))
            for row in normalized
        )

        st.session_state.bbs_model = existing
        return existing

    rows = []

    beams = ensure_list(
        st.session_state.beam_model.get("beams")
    )

    columns = ensure_list(
        st.session_state.column_model.get("columns")
    )

    slabs = ensure_list(
        st.session_state.slab_model.get("panels")
    )

    foundations = ensure_list(
        st.session_state.foundation_model.get("footings")
    )

    inp = st.session_state.bbs_inputs

    # Beam rows
    for i, beam in enumerate(beams):
        span = safe_float(beam.get("span"), 0)

        if span <= 0:
            span = 3.0

        rows.append({
            "mark": f"B-M-{i + 1}",
            "member_type": "Beam",
            "member_id": beam.get("id", f"B{i + 1}"),
            "diameter": safe_float(
                inp.get("beam_main_dia"), 16
            ),
            "quantity": 2,
            "cut_length": span + 0.60,
            "spacing": "",
            "remarks": "Preliminary main reinforcement",
        })

        rows.append({
            "mark": f"B-S-{i + 1}",
            "member_type": "Beam Stirrup",
            "member_id": beam.get("id", f"B{i + 1}"),
            "diameter": safe_float(
                inp.get("beam_stirrup_dia"), 8
            ),
            "quantity": max(
                2,
                int(span * 1000 /
                    max(
                        safe_float(
                            inp.get(
                                "beam_stirrup_spacing"
                            ),
                            150,
                        ),
                        1,
                    )
                ) + 1,
            ),
            "cut_length": 1.20,
            "spacing": safe_float(
                inp.get("beam_stirrup_spacing"), 150
            ),
            "remarks": "Preliminary stirrups",
        })

    # Columns
    for i, column in enumerate(columns):
        rows.append({
            "mark": f"C-M-{i + 1}",
            "member_type": "Column",
            "member_id": column.get("id", f"C{i + 1}"),
            "diameter": safe_float(
                inp.get("column_main_dia"), 16
            ),
            "quantity": 4,
            "cut_length": 3.2,
            "spacing": "",
            "remarks": "Preliminary longitudinal bars",
        })

        rows.append({
            "mark": f"C-T-{i + 1}",
            "member_type": "Column Tie",
            "member_id": column.get("id", f"C{i + 1}"),
            "diameter": safe_float(
                inp.get("column_tie_dia"), 8
            ),
            "quantity": 22,
            "cut_length": 1.0,
            "spacing": safe_float(
                inp.get("column_tie_spacing"), 150
            ),
            "remarks": "Preliminary ties",
        })

    # Slabs
    for i, slab in enumerate(slabs):
        short = safe_float(
            slab.get("short_span"), 3
        )

        rows.append({
            "mark": f"S-M-{i + 1}",
            "member_type": "Slab Main",
            "member_id": slab.get("id", f"S{i + 1}"),
            "diameter": safe_float(
                inp.get("slab_main_dia"), 10
            ),
            "quantity": max(
                1,
                int(
                    safe_float(
                        slab.get("long_span"), 3
                    ) * 1000 /
                    max(
                        safe_float(
                            inp.get(
                                "slab_main_spacing"
                            ),
                            150,
                        ),
                        1,
                    )
                ) + 1,
            ),
            "cut_length": short,
            "spacing": safe_float(
                inp.get("slab_main_spacing"), 150
            ),
            "remarks": "Preliminary slab reinforcement",
        })

    # Foundations
    for i, footing in enumerate(foundations):
        size = safe_float(
            footing.get("size_x"), 1
        )

        rows.append({
            "mark": f"F-M-{i + 1}",
            "member_type": "Footing",
            "member_id": footing.get(
                "id",
                f"F{i + 1}"
            ),
            "diameter": safe_float(
                inp.get("footing_main_dia"), 12
            ),
            "quantity": max(
                2,
                int(
                    size * 1000 /
                    max(
                        safe_float(
                            inp.get("footing_spacing"),
                            150,
                        ),
                        1,
                    )
                ) + 1,
            ),
            "cut_length": size,
            "spacing": safe_float(
                inp.get("footing_spacing"), 150
            ),
            "remarks": "Preliminary footing reinforcement",
        })

    normalized = [
        normalize_bbs_row(row, i)
        for i, row in enumerate(rows)
    ]

    model = {
        "rows": normalized,
        "total_steel_kg": sum(
            safe_float(row.get("total_weight"))
            for row in normalized
        ),
        "updated_at": now_iso(),
        "source": "preliminary fallback BBS",
    }

    st.session_state.bbs_model = model
    return model


# ============================================================
# BOQ ENGINE
# ============================================================

def normalize_boq_model():
    existing = ensure_dict(
        st.session_state.boq_model
    )

    items = ensure_list(existing.get("items"))

    bbs = build_bbs_if_missing()

    steel_kg = safe_float(
        bbs.get("total_steel_kg"), 0
    )

    if not items:
        model = st.session_state.structural_model
        beams = ensure_list(model.get("beams"))
        columns = ensure_list(model.get("columns"))
        slabs = ensure_list(
            st.session_state.slab_model.get("panels")
        )
        footings = ensure_list(
            st.session_state.foundation_model.get("footings")
        )

        concrete = 0.0
        formwork = 0.0
        excavation = 0.0

        beam_w = safe_float(
            st.session_state.design_inputs.get(
                "beam_width"
            ),
            0.23,
        )

        beam_d = safe_float(
            st.session_state.design_inputs.get(
                "beam_depth"
            ),
            0.45,
        )

        col_w = safe_float(
            st.session_state.design_inputs.get(
                "column_width"
            ),
            0.30,
        )

        col_d = safe_float(
            st.session_state.design_inputs.get(
                "column_depth"
            ),
            0.30,
        )

        for beam in beams:
            span = safe_float(
                beam.get("span"), 0
            )
            volume = beam_w * beam_d * span
            concrete += volume
            formwork += (
                2 * beam_d * span
                + beam_w * span
            )

        for column in columns:
            height = 3.0
            volume = col_w * col_d * height
            concrete += volume
            formwork += (
                2 * (col_w + col_d) * height
            )

        for slab in slabs:
            lx = safe_float(slab.get("Lx"), 0)
            ly = safe_float(slab.get("Ly"), 0)
            volume = (
                lx * ly *
                safe_float(
                    st.session_state.design_inputs.get(
                        "cover_slab_thickness"
                    ),
                    0.125,
                )
            )
            concrete += volume
            formwork += lx * ly

        for footing in footings:
            sx = safe_float(
                footing.get("size_x"), 0
            )
            sy = safe_float(
                footing.get("size_y"), 0
            )
            thickness = safe_float(
                footing.get("thickness"), 0.45
            )

            concrete += sx * sy * thickness
            excavation += sx * sy * (
                safe_float(
                    st.session_state.foundation_inputs.get(
                        "foundation_depth"
                    ),
                    1.5,
                ) + thickness
            )

        rates = st.session_state.boq_inputs

        def item(code, description, unit, qty, rate):
            qty = max(0.0, safe_float(qty))
            rate = max(0.0, safe_float(rate))

            return {
                "item_code": code,
                "description": description,
                "unit": unit,
                "quantity": qty,
                "rate": rate,
                "amount": qty * rate,
            }

        items = [
            item(
                "BOQ-01",
                "Reinforced Concrete",
                "m3",
                concrete,
                rates.get("concrete_rate"),
            ),
            item(
                "BOQ-02",
                "Reinforcement Steel",
                "kg",
                steel_kg,
                rates.get("steel_rate"),
            ),
            item(
                "BOQ-03",
                "Formwork",
                "m2",
                formwork,
                rates.get("formwork_rate"),
            ),
            item(
                "BOQ-04",
                "Foundation Excavation",
                "m3",
                excavation,
                rates.get("excavation_rate"),
            ),
        ]

    for item_row in items:
        item_row["quantity"] = max(
            0,
            safe_float(item_row.get("quantity"))
        )
        item_row["rate"] = max(
            0,
            safe_float(item_row.get("rate"))
        )
        item_row["amount"] = (
            item_row["quantity"]
            * item_row["rate"]
        )

    total = sum(
        safe_float(row.get("amount"))
        for row in items
    )

    model = {
        "items": items,
        "total_estimated_cost": total,
        "steel_quantity_kg": steel_kg,
        "updated_at": now_iso(),
        "preliminary": True,
    }

    st.session_state.boq_model = model
    return model


# ============================================================
# DRAWING MODEL
# ============================================================

def normalize_drawing_model():
    existing = ensure_dict(
        st.session_state.structural_drawing_model
    )

    sheets = ensure_list(existing.get("sheets"))

    if not sheets:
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

    model = {
        "sheets": sheets,
        "general_notes": [
            "PRELIMINARY — ENGINEER VERIFICATION REQUIRED",
            "Verify dimensions and structural assumptions.",
            "Verify loads and site conditions.",
            "Refer to applicable IS codes.",
        ],
        "codes": [
            "IS 456",
            "IS 875",
            "IS 1893 where applicable",
            "IS 13920 where applicable",
            "IS 1904",
        ],
        "updated_at": now_iso(),
    }

    st.session_state.structural_drawing_model = model
    return model


# ============================================================
# STRUCTURAL DRAWING DXF EXPORT
# ============================================================

def add_text(msp, text, x, y, height=0.25):
    try:
        msp.add_text(
            safe_str(text),
            dxfattribs={
                "height": height,
            },
        ).set_placement((x, y))
    except Exception:
        pass


def export_structural_dxf():
    if not EZDXF_AVAILABLE:
        return None

    try:
        grid = normalize_grid_model()
        model = build_structural_model_if_missing()
        slab = build_slab_from_grid()
        foundation = normalize_foundation_model()
        drawing = normalize_drawing_model()

        doc = ezdxf.new("R2018")
        msp = doc.modelspace()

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
            try:
                doc.layers.add(layer)
            except Exception:
                pass

        xs = ensure_list(grid.get("x_lines"))
        ys = ensure_list(grid.get("y_lines"))

        # Grid
        if xs and ys:
            xmin = min(xs)
            xmax = max(xs)
            ymin = min(ys)
            ymax = max(ys)

            pad = max(
                2.0,
                0.05 * max(
                    xmax - xmin,
                    ymax - ymin,
                    1,
                ),
            )

            for i, x in enumerate(xs):
                msp.add_line(
                    (x, ymin - pad),
                    (x, ymax + pad),
                    dxfattribs={"layer": "GRID"},
                )
                add_text(
                    msp,
                    grid_label(i),
                    x,
                    ymin - pad - 0.5,
                    0.25,
                )

            for i, y in enumerate(ys):
                msp.add_line(
                    (xmin - pad, y),
                    (xmax + pad, y),
                    dxfattribs={"layer": "GRID"},
                )
                add_text(
                    msp,
                    str(i + 1),
                    xmin - pad - 0.5,
                    y,
                    0.25,
                )

        # Columns
        for column in ensure_list(
            model.get("columns")
        ):
            x = safe_float(column.get("x"))
            y = safe_float(column.get("y"))

            w = safe_float(
                column.get("width"),
                0.30,
            )

            d = safe_float(
                column.get("depth"),
                0.30,
            )

            points = [
                (x - w / 2, y - d / 2),
                (x + w / 2, y - d / 2),
                (x + w / 2, y + d / 2),
                (x - w / 2, y + d / 2),
            ]

            msp.add_lwpolyline(
                points,
                close=True,
                dxfattribs={"layer": "COLUMN"},
            )

            add_text(
                msp,
                column.get("id", ""),
                x + w / 2,
                y + d / 2,
                0.18,
            )

        # Beams
        for beam in ensure_list(
            model.get("beams")
        ):
            start = beam.get("start", [0, 0])
            end = beam.get("end", [0, 0])

            if len(start) >= 2 and len(end) >= 2:
                msp.add_line(
                    (
                        safe_float(start[0]),
                        safe_float(start[1]),
                    ),
                    (
                        safe_float(end[0]),
                        safe_float(end[1]),
                    ),
                    dxfattribs={"layer": "BEAM"},
                )

        # Slabs
        for panel in ensure_list(
            slab.get("panels")
        ):
            x1 = safe_float(panel.get("x1"))
            x2 = safe_float(panel.get("x2"))
            y1 = safe_float(panel.get("y1"))
            y2 = safe_float(panel.get("y2"))

            msp.add_lwpolyline(
                [
                    (x1, y1),
                    (x2, y1),
                    (x2, y2),
                    (x1, y2),
                ],
                close=True,
                dxfattribs={"layer": "SLAB"},
            )

            add_text(
                msp,
                f"{panel.get('id')} "
                f"{panel.get('classification')}",
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                0.16,
            )

        # Foundations
        for footing in ensure_list(
            foundation.get("footings")
        ):
            x = safe_float(footing.get("x"))
            y = safe_float(footing.get("y"))
            sx = safe_float(
                footing.get("size_x"),
                1.0,
            )
            sy = safe_float(
                footing.get("size_y"),
                1.0,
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

            add_text(
                msp,
                footing.get("id", ""),
                x,
                y,
                0.18,
            )

        # Title
        add_text(
            msp,
            "RAZASTR - PRELIMINARY STRUCTURAL DRAWING",
            0,
            max(ys) + 3 if ys else 3,
            0.40,
        )

        add_text(
            msp,
            DISCLAIMER,
            0,
            max(ys) + 2 if ys else 2,
            0.18,
        )

        buffer = io.StringIO()
        doc.write(buffer)

        return buffer.getvalue().encode("utf-8")

    except Exception:
        # Binary DXF fallback via temporary file.
        try:
            temp_path = tempfile.mktemp(
                suffix=".dxf"
            )

            # Re-run with file writer.
            doc = ezdxf.new("R2018")
            msp = doc.modelspace()

            grid = normalize_grid_model()

            for i, x in enumerate(
                ensure_list(grid.get("x_lines"))
            ):
                msp.add_line(
                    (x, -10),
                    (x, 100),
                )

            for i, y in enumerate(
                ensure_list(grid.get("y_lines"))
            ):
                msp.add_line(
                    (-10, y),
                    (100, y),
                )

            doc.saveas(temp_path)

            with open(temp_path, "rb") as file:
                data = file.read()

            try:
                os.remove(temp_path)
            except Exception:
                pass

            return data

        except Exception:
            return None


# ============================================================
# SYNCHRONIZATION
# ============================================================

def synchronize_structural_data():
    log = []

    try:
        latest = latest_architecture_file()

        if latest:
            dxf_result = extract_dxf_geometry(
                latest.get("path")
            )
            st.session_state.dxf_analysis_result = dxf_result
            log.append("DXF geometry synchronized.")

        grid = normalize_grid_model()
        log.append(
            f"Grid synchronized: "
            f"{len(grid.get('x_lines', []))} X / "
            f"{len(grid.get('y_lines', []))} Y."
        )

        build_structural_model_if_missing()
        log.append("Structural model synchronized.")

        slab = build_slab_from_grid()
        log.append(
            f"Slab panels synchronized: "
            f"{len(slab.get('panels', []))}."
        )

        run_preliminary_design()
        log.append("Preliminary design calculations updated.")

        normalize_foundation_model()
        log.append("Foundation model synchronized.")

        build_bbs_if_missing()
        log.append("BBS synchronized.")

        normalize_boq_model()
        log.append("BOQ synchronized.")

        normalize_drawing_model()
        log.append("Structural drawing model synchronized.")

        st.session_state.sync_log = (
            st.session_state.sync_log + [
                {
                    "timestamp": now_iso(),
                    "messages": log,
                }
            ]
        )[-20:]

        return True, log

    except Exception as exc:
        st.session_state.last_error = str(exc)
        return False, [str(exc)]


# ============================================================
# QA ENGINE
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
    model = build_structural_model_if_missing()
    foundation = normalize_foundation_model()
    bbs = build_bbs_if_missing()
    boq = normalize_boq_model()
    drawing = normalize_drawing_model()

    # GRID
    if len(ensure_list(grid.get("x_lines"))) < 2:
        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_X",
                "Insufficient X grid lines.",
                "At least 2 actual X grid coordinates are required.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "GRID",
                "GRID_X",
                "X grid is available.",
            )
        )

    if len(ensure_list(grid.get("y_lines"))) < 2:
        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_Y",
                "Insufficient Y grid lines.",
                "At least 2 actual Y grid coordinates are required.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "GRID",
                "GRID_Y",
                "Y grid is available.",
            )
        )

    # STRUCTURAL MODEL
    if not ensure_list(model.get("columns")):
        issues.append(
            qa_issue(
                "CRITICAL",
                "MODEL",
                "COLUMNS",
                "Column model is missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "MODEL",
                "COLUMNS",
                "Column model available.",
            )
        )

    if not ensure_list(model.get("beams")):
        issues.append(
            qa_issue(
                "CRITICAL",
                "MODEL",
                "BEAMS",
                "Beam model is missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "MODEL",
                "BEAMS",
                "Beam model available.",
            )
        )

    # SLAB
    if not ensure_list(slab.get("panels")):
        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab classification missing.",
            )
        )
    elif not safe_str(slab.get("classification")):
        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab classification missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "SLAB",
                "CLASSIFICATION",
                f"Slab system: {slab.get('classification')}.",
            )
        )

    # FOUNDATION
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
                "Foundation SBC is invalid.",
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

    for footing in ensure_list(
        foundation.get("footings")
    ):
        pressure = safe_float(
            footing.get("soil_pressure_kPa"),
            0,
        )

        if sbc > 0 and pressure > sbc * 1.001:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "FOUNDATION",
                    footing.get("id", ""),
                    "Soil pressure exceeds SBC.",
                    f"Pressure={pressure:.2f} kPa, "
                    f"SBC={sbc:.2f} kPa.",
                )
            )
        else:
            issues.append(
                qa_issue(
                    "PASS",
                    "FOUNDATION",
                    footing.get("id", ""),
                    "Preliminary soil pressure is within SBC.",
                )
            )

    # BBS
    bbs_rows = ensure_list(
        bbs.get("rows")
    )

    if not bbs_rows:
        issues.append(
            qa_issue(
                "CRITICAL",
                "BBS",
                "BAR_SCHEDULE",
                "BBS rows are missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "BBS",
                "BAR_SCHEDULE",
                f"{len(bbs_rows)} BBS rows available.",
            )
        )

    # BOQ
    boq_items = ensure_list(
        boq.get("items")
    )

    if not boq_items:
        issues.append(
            qa_issue(
                "CRITICAL",
                "BOQ",
                "ITEMS",
                "BOQ items are missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "BOQ",
                "ITEMS",
                f"{len(boq_items)} BOQ items available.",
            )
        )

    # BBS / BOQ STEEL CONSISTENCY
    bbs_steel = safe_float(
        bbs.get("total_steel_kg"),
        0,
    )

    boq_steel = 0.0

    for item in boq_items:
        description = safe_str(
            item.get("description")
        ).lower()

        if "steel" in description or "reinforcement" in description:
            boq_steel += safe_float(
                item.get("quantity"),
                0,
            )

    if bbs_steel <= 0 and boq_steel <= 0:
        issues.append(
            qa_issue(
                "WARNING",
                "CONSISTENCY",
                "STEEL",
                "No reinforcement steel quantity found.",
            )
        )
    else:
        reference = max(
            abs(bbs_steel),
            abs(boq_steel),
            1.0,
        )

        mismatch = abs(
            bbs_steel - boq_steel
        ) / reference

        if mismatch > 0.01:
            issues.append(
                qa_issue(
                    "CRITICAL",
                    "CONSISTENCY",
                    "BBS_BOQ_STEEL",
                    "BBS and BOQ steel quantities mismatch.",
                    f"BBS={bbs_steel:.2f} kg, "
                    f"BOQ={boq_steel:.2f} kg.",
                )
            )
        else:
            issues.append(
                qa_issue(
                    "PASS",
                    "CONSISTENCY",
                    "BBS_BOQ_STEEL",
                    "BBS and BOQ steel quantities are synchronized.",
                )
            )

    # DRAWINGS
    sheets = ensure_list(
        drawing.get("sheets")
    )

    if not sheets:
        issues.append(
            qa_issue(
                "CRITICAL",
                "DRAWING",
                "SHEETS",
                "Structural drawing sheets are missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "DRAWING",
                "SHEETS",
                f"{len(sheets)} drawing sheets available.",
            )
        )

    # MATERIALS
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
                "CRITICAL",
                "MATERIAL",
                "GRADE",
                "Concrete or steel grade is missing.",
            )
        )
    else:
        issues.append(
            qa_issue(
                "PASS",
                "MATERIAL",
                "GRADE",
                f"Concrete={concrete}, Steel={steel}.",
            )
        )

    critical = sum(
        1 for x in issues
        if x["severity"] == "CRITICAL"
    )

    warning = sum(
        1 for x in issues
        if x["severity"] == "WARNING"
    )

    passed = sum(
        1 for x in issues
        if x["severity"] == "PASS"
    )

    if critical > 0:
        overall = "BLOCKED — CRITICAL ISSUES"
    elif warning > 0:
        overall = "CONDITIONAL — REVIEW WARNINGS"
    else:
        overall = "PASS — NO AUTOMATED QA WARNINGS"

    qa = {
        "timestamp": now_iso(),
        "app_version": APP_VERSION,
        "overall": overall,
        "critical_count": critical,
        "warning_count": warning,
        "pass_count": passed,
        "issues": issues,
        "disclaimer": DISCLAIMER,
    }

    st.session_state.qa_model = qa
    st.session_state.qa_history.append(
        deep_copy(qa)
    )

    return qa


# ============================================================
# FINAL PACKAGE VALIDATION
# ============================================================

def validate_final_package():
    qa = ensure_dict(
        st.session_state.qa_model
    )

    grid = normalize_grid_model()
    slab = build_slab_from_grid()
    foundation = normalize_foundation_model()
    bbs = build_bbs_if_missing()
    boq = normalize_boq_model()
    drawing = normalize_drawing_model()

    review = ensure_dict(
        st.session_state.engineer_review_data
    )

    errors = []

    if not qa:
        errors.append(
            "FULL QA has not been executed."
        )

    if safe_int(
        qa.get("critical_count"),
        999,
    ) > 0:
        errors.append(
            "QA contains critical issues."
        )

    if len(
        ensure_list(grid.get("x_lines"))
    ) < 2:
        errors.append(
            "Minimum X grid requirement not satisfied."
        )

    if len(
        ensure_list(grid.get("y_lines"))
    ) < 2:
        errors.append(
            "Minimum Y grid requirement not satisfied."
        )

    if not safe_str(
        slab.get("classification")
    ):
        errors.append(
            "Slab classification is missing."
        )

    if safe_float(
        foundation.get("sbc"),
        0,
    ) <= 0:
        errors.append(
            "Foundation SBC is invalid."
        )

    if not ensure_list(
        bbs.get("rows")
    ):
        errors.append(
            "BBS is missing."
        )

    if not ensure_list(
        boq.get("items")
    ):
        errors.append(
            "BOQ is missing."
        )

    if not ensure_list(
        drawing.get("sheets")
    ):
        errors.append(
            "Structural drawing sheets are missing."
        )

    if not safe_str(
        review.get("engineer_name")
    ):
        errors.append(
            "Engineer name is required."
        )

    if not safe_str(
        review.get("engineer_registration")
    ):
        errors.append(
            "Engineer registration is required."
        )

    validation = {
        "timestamp": now_iso(),
        "valid": len(errors) == 0,
        "errors": errors,
        "disclaimer": DISCLAIMER,
    }

    st.session_state.final_package_validation = validation

    return validation


def approval_gate_passed():
    validation = validate_final_package()
    review = ensure_dict(
        st.session_state.engineer_review_data
    )

    if not validation.get("valid"):
        return False

    if review.get("status") != (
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
        safe_bool(review.get(key))
        for key in required
    )


# ============================================================
# REVISION ENGINE
# ============================================================

def create_revision(reason):
    revisions = st.session_state.revision_history

    revision_number = len(revisions) + 1

    revision = {
        "revision": f"REV-{revision_number:02d}",
        "reason": safe_str(
            reason,
            "Engineering revision",
        ),
        "created_at": now_iso(),
        "previous_package_invalidated": True,
    }

    revisions.append(revision)

    st.session_state.final_package = None
    st.session_state.final_package_validation = {}

    st.session_state.engineer_review_data[
        "status"
    ] = "Pending Engineer Review"

    st.session_state.approval_history.append({
        "timestamp": now_iso(),
        "action": "REVISION CREATED",
        "revision": revision["revision"],
        "reason": revision["reason"],
    })

    return revision


# ============================================================
# FINAL PACKAGE BUILDER
# ============================================================

def build_final_package():
    if not approval_gate_passed():
        return None, "Approval gate is not passed."

    package = {
        "app": {
            "name": "RAZASTR",
            "version": APP_VERSION,
            "generated_at": now_iso(),
        },

        "status": (
            "PRELIMINARY — ENGINEER VERIFIED"
        ),

        "construction_status": (
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION"
        ),

        "disclaimer": DISCLAIMER,

        "project": deep_copy(
            get_current_project()
        ),

        "grid": deep_copy(
            normalize_grid_model()
        ),

        "slab": deep_copy(
            build_slab_from_grid()
        ),

        "structural_model": deep_copy(
            build_structural_model_if_missing()
        ),

        "load_model": deep_copy(
            st.session_state.load_model
        ),

        "beam_design": deep_copy(
            st.session_state.beam_design_model
        ),

        "column_design": deep_copy(
            st.session_state.column_design_model
        ),

        "foundation": deep_copy(
            normalize_foundation_model()
        ),

        "bbs": deep_copy(
            build_bbs_if_missing()
        ),

        "boq": deep_copy(
            normalize_boq_model()
        ),

        "drawings": deep_copy(
            normalize_drawing_model()
        ),

        "qa": deep_copy(
            st.session_state.qa_model
        ),

        "engineer_review": deep_copy(
            st.session_state.engineer_review_data
        ),

        "approval_history": deep_copy(
            st.session_state.approval_history
        ),

        "revision_history": deep_copy(
            st.session_state.revision_history
        ),

        "source_files": deep_copy(
            st.session_state.architecture_files
        ),
    }

    st.session_state.final_package = package

    return package, None


# ============================================================
# JSON / PDF / ZIP
# ============================================================

def json_bytes(data):
    return json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")


def build_pdf_report(package):
    if not REPORTLAB_AVAILABLE:
        return None

    try:
        buffer = io.BytesIO()

        pdf = canvas.Canvas(
            buffer,
            pagesize=A4,
        )

        width, height = A4
        y = height - 20 * mm

        def line(text, size=9):
            nonlocal y

            if y < 20 * mm:
                pdf.showPage()
                y = height - 20 * mm

            pdf.setFont("Helvetica", size)

            text = safe_str(text)

            # ReportLab standard font safe truncation.
            pdf.drawString(
                15 * mm,
                y,
                text[:115],
            )

            y -= 5 * mm

        pdf.setFont("Helvetica-Bold", 16)

        pdf.drawString(
            15 * mm,
            y,
            "RAZASTR STRUCTURAL PACKAGE",
        )

        y -= 10 * mm

        line(APP_VERSION, 9)
        line("")

        line("PRELIMINARY — ENGINEER VERIFIED", 11)
        line(
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION",
            10,
        )

        line("")
        line("PROJECT", 12)

        project = ensure_dict(
            package.get("project")
        )

        line(
            f"Project: {project.get('name', '')}"
        )

        line(
            f"Generated: "
            f"{package.get('app', {}).get('generated_at', '')}"
        )

        line("")

        qa = ensure_dict(
            package.get("qa")
        )

        line("QA SUMMARY", 12)

        line(
            f"Overall: {qa.get('overall', '')}"
        )

        line(
            f"Critical: "
            f"{qa.get('critical_count', 0)}"
        )

        line(
            f"Warnings: "
            f"{qa.get('warning_count', 0)}"
        )

        line(
            f"Pass: "
            f"{qa.get('pass_count', 0)}"
        )

        line("")

        grid = ensure_dict(
            package.get("grid")
        )

        line("GRID", 12)

        line(
            f"X lines: "
            f"{len(grid.get('x_lines', []))}"
        )

        line(
            f"Y lines: "
            f"{len(grid.get('y_lines', []))}"
        )

        slab = ensure_dict(
            package.get("slab")
        )

        line(
            f"Slab classification: "
            f"{slab.get('classification', '')}"
        )

        foundation = ensure_dict(
            package.get("foundation")
        )

        line("FOUNDATION", 12)

        line(
            f"SBC: "
            f"{safe_float(foundation.get('sbc')):.2f} kPa"
        )

        bbs = ensure_dict(
            package.get("bbs")
        )

        line("BBS", 12)

        line(
            f"Steel quantity: "
            f"{safe_float(bbs.get('total_steel_kg')):.2f} kg"
        )

        boq = ensure_dict(
            package.get("boq")
        )

        line("BOQ", 12)

        line(
            f"Estimated cost: "
            f"Rs. {safe_float(boq.get('total_estimated_cost')):,.2f}"
        )

        line("")
        line("ENGINEER REVIEW", 12)

        review = ensure_dict(
            package.get("engineer_review")
        )

        line(
            f"Engineer: "
            f"{review.get('engineer_name', '')}"
        )

        line(
            f"Registration: "
            f"{review.get('engineer_registration', '')}"
        )

        line(
            f"Status: "
            f"{review.get('status', '')}"
        )

        line("")
        line("DISCLAIMER", 12)

        for part in DISCLAIMER.split("\n"):
            line(part, 8)

        pdf.save()

        return buffer.getvalue()

    except Exception:
        return None


def build_zip_package(package):
    buffer = io.BytesIO()

    structural_dxf = export_structural_dxf()
    pdf = build_pdf_report(package)

    with zipfile.ZipFile(
        buffer,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as archive:

        archive.writestr(
            "RAZASTR_FINAL_PACKAGE.json",
            json_bytes(package),
        )

        archive.writestr(
            "DISCLAIMER.txt",
            DISCLAIMER,
        )

        archive.writestr(
            "QA_REPORT.json",
            json_bytes(
                package.get("qa", {})
            ),
        )

        archive.writestr(
            "ENGINEER_REVIEW.json",
            json_bytes(
                package.get("engineer_review", {})
            ),
        )

        archive.writestr(
            "APPROVAL_HISTORY.json",
            json_bytes(
                package.get("approval_history", [])
            ),
        )

        archive.writestr(
            "REVISION_HISTORY.json",
            json_bytes(
                package.get("revision_history", [])
            ),
        )

        archive.writestr(
            "BBS.json",
            json_bytes(
                package.get("bbs", {})
            ),
        )

        archive.writestr(
            "BOQ.json",
            json_bytes(
                package.get("boq", {})
            ),
        )

        archive.writestr(
            "STRUCTURAL_DRAWING_MODEL.json",
            json_bytes(
                package.get("drawings", {})
            ),
        )

        if structural_dxf:
            archive.writestr(
                "STRUCTURAL_DRAWING.dxf",
                structural_dxf,
            )

        if pdf:
            archive.writestr(
                "RAZASTR_REPORT.pdf",
                pdf,
            )

        for file_data in ensure_list(
            package.get("source_files")
        ):
            path = safe_str(
                file_data.get("path")
            )

            name = safe_str(
                file_data.get("name"),
                "SOURCE.dxf",
            )

            if path and os.path.exists(path):
                try:
                    with open(path, "rb") as source:
                        archive.writestr(
                            f"SOURCE/{name}",
                            source.read(),
                        )
                except Exception:
                    pass

    return buffer.getvalue()


# ============================================================
# UI: DASHBOARD
# ============================================================

def page_dashboard():
    st.title("🏗️ RAZASTR")
    st.caption(APP_VERSION)

    project = get_current_project()

    st.info(DISCLAIMER)

    c1, c2, c3, c4 = st.columns(4)

    grid = ensure_dict(
        st.session_state.grid_model
    )

    model = ensure_dict(
        st.session_state.structural_model
    )

    bbs = ensure_dict(
        st.session_state.bbs_model
    )

    qa = ensure_dict(
        st.session_state.qa_model
    )

    c1.metric(
        "X Grid",
        len(grid.get("x_lines", [])),
    )

    c2.metric(
        "Y Grid",
        len(grid.get("y_lines", [])),
    )

    c3.metric(
        "Columns",
        len(model.get("columns", [])),
    )

    c4.metric(
        "Steel kg",
        round(
            safe_float(
                bbs.get("total_steel_kg")
            ),
            1,
        ),
    )

    st.subheader("PROJECT")
    st.write(project.get("name"))

    st.subheader("QA STATUS")

    if qa:
        status = qa.get("overall", "NOT RUN")

        if safe_int(
            qa.get("critical_count"), 0
        ) == 0:
            st.success(status)
        else:
            st.error(status)

        st.write(
            f"Critical: {qa.get('critical_count', 0)} | "
            f"Warnings: {qa.get('warning_count', 0)} | "
            f"Pass: {qa.get('pass_count', 0)}"
        )
    else:
        st.warning(
            "QA has not been executed."
        )


# ============================================================
# UI: PROJECT
# ============================================================

def page_project():
    st.title("📁 Project")

    projects = ensure_list(
        st.session_state.projects
    )

    names = [
        f"{p.get('name', 'Project')} "
        f"({p.get('id', '')})"
        for p in projects
    ]

    if names:
        current = get_current_project()

        current_index = 0

        for i, p in enumerate(projects):
            if p.get("id") == current.get("id"):
                current_index = i

        selected = st.selectbox(
            "Current Project",
            names,
            index=current_index,
            key="build21_project_select",
        )

        st.session_state.current_project_id = (
            projects[
                names.index(selected)
            ].get("id")
        )

    new_name = st.text_input(
        "New Project Name",
        key="build21_new_project_name",
    )

    if st.button(
        "CREATE PROJECT",
        key="build21_create_project",
        width="stretch",
    ):
        if new_name.strip():
            create_project(new_name.strip())
            st.success(
                "Project created."
            )
            st.rerun()

    st.divider()

    st.json(
        get_current_project()
    )


# ============================================================
# UI: ARCHITECTURE / DXF
# ============================================================

def page_architecture():
    st.title("📐 Architecture / DXF")

    uploaded = st.file_uploader(
        "Upload Architecture DXF",
        type=["dxf"],
        key="build21_dxf_upload",
    )

    if uploaded is not None:
        existing_name = safe_str(
            getattr(uploaded, "name", "")
        )

        latest = latest_architecture_file()

        if not latest or latest.get("name") != existing_name:
            metadata = save_uploaded_file(
                uploaded
            )

            if metadata:
                st.session_state.architecture_files.append(
                    metadata
                )

                result = extract_dxf_geometry(
                    metadata.get("path")
                )

                st.session_state.dxf_analysis_result = result

                st.success(
                    "DXF uploaded and processed."
                )

    latest = latest_architecture_file()

    if latest:
        st.write(
            f"**File:** {latest.get('name')}"
        )

        st.write(
            f"**Size:** "
            f"{latest.get('size', 0):,} bytes"
        )

    dxf = ensure_dict(
        st.session_state.dxf_analysis_result
    )

    if dxf:
        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Entities",
            dxf.get("entities_processed", 0),
        )

        c2.metric(
            "X Coordinates",
            len(dxf.get("x_values", [])),
        )

        c3.metric(
            "Y Coordinates",
            len(dxf.get("y_values", [])),
        )

        if dxf.get("model_extents"):
            st.json(
                dxf.get("model_extents")
            )

        st.write(
            "Entity Counts"
        )

        st.json(
            dxf.get("entity_counts", {})
        )

    if st.button(
        "SYNC ACTUAL DXF GEOMETRY",
        key="build21_sync_dxf",
        width="stretch",
    ):
        if latest:
            st.session_state.dxf_analysis_result = (
                extract_dxf_geometry(
                    latest.get("path")
                )
            )

            ok, log = synchronize_structural_data()

            if ok:
                st.success(
                    "DXF structural synchronization completed."
                )

                for message in log:
                    st.write("•", message)
            else:
                st.error(
                    "Synchronization failed."
                )


# ============================================================
# UI: GRID & SLAB
# ============================================================

def page_grid_slab():
    st.title("📏 Grid & Slab")

    if st.button(
        "SYNC ACTUAL GRID FROM DXF / STRUCTURAL DATA",
        key="build21_grid_sync",
        width="stretch",
    ):
        ok, log = synchronize_structural_data()

        if ok:
            st.success(
                "Structural synchronization completed."
            )
            for message in log:
                st.write("•", message)
        else:
            st.error(
                "Synchronization failed."
            )

    grid = normalize_grid_model()
    slab = build_slab_from_grid()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "X Lines",
        len(grid.get("x_lines", [])),
    )

    c2.metric(
        "Y Lines",
        len(grid.get("y_lines", [])),
    )

    c3.metric(
        "Slab Panels",
        len(slab.get("panels", [])),
    )

    st.write(
        f"**Grid Source:** "
        f"{grid.get('source', '')}"
    )

    st.write(
        f"**Slab Classification:** "
        f"{slab.get('classification', '')}"
    )

    st.subheader("X Grid")
    st.write(grid.get("x_lines", []))

    st.subheader("Y Grid")
    st.write(grid.get("y_lines", []))

    if slab.get("panels"):
        st.dataframe(
            slab.get("panels"),
            width="stretch",
        )


# ============================================================
# UI: STRUCTURAL MODEL
# ============================================================

def page_structural_model():
    st.title("🏗️ Structural Model")

    model = build_structural_model_if_missing()

    c1, c2 = st.columns(2)

    c1.metric(
        "Columns",
        len(model.get("columns", [])),
    )

    c2.metric(
        "Beams",
        len(model.get("beams", [])),
    )

    st.subheader("Columns")

    if model.get("columns"):
        st.dataframe(
            model.get("columns"),
            width="stretch",
        )

    st.subheader("Beams")

    if model.get("beams"):
        st.dataframe(
            model.get("beams"),
            width="stretch",
        )


# ============================================================
# UI: DESIGN
# ============================================================

def page_design():
    st.title("🧮 Design / Calculation")

    inp = st.session_state.design_inputs

    col1, col2, col3 = st.columns(3)

    inp["live_load"] = col1.number_input(
        "Live Load kN/m²",
        value=float(inp.get("live_load", 2)),
        key="build21_live_load",
    )

    inp["floor_finish_load"] = col2.number_input(
        "Floor Finish kN/m²",
        value=float(
            inp.get("floor_finish_load", 1)
        ),
        key="build21_floor_finish",
    )

    inp["wall_load"] = col3.number_input(
        "Wall Load kN/m",
        value=float(
            inp.get("wall_load", 8)
        ),
        key="build21_wall_load",
    )

    if st.button(
        "RUN PRELIMINARY DESIGN",
        key="build21_design_run",
        width="stretch",
    ):
        run_preliminary_design()
        normalize_foundation_model()
        build_bbs_if_missing()
        normalize_boq_model()

        st.success(
            "Preliminary design calculations updated."
        )

    load = ensure_dict(
        st.session_state.load_model
    )

    if load:
        st.subheader("Load Summary")
        st.json(load)

    beam = ensure_dict(
        st.session_state.beam_design_model
    )

    if beam.get("beams"):
        st.subheader("Beam Screening")
        st.dataframe(
            beam.get("beams"),
            width="stretch",
        )

    column = ensure_dict(
        st.session_state.column_design_model
    )

    if column.get("columns"):
        st.subheader("Column Screening")
        st.dataframe(
            column.get("columns"),
            width="stretch",
        )


# ============================================================
# UI: BBS / BOQ
# ============================================================

def page_bbs_boq():
    st.title("🧱 BBS & BOQ")

    bbs = build_bbs_if_missing()
    boq = normalize_boq_model()

    c1, c2 = st.columns(2)

    c1.metric(
        "BBS Steel",
        f"{safe_float(bbs.get('total_steel_kg')):,.2f} kg",
    )

    c2.metric(
        "BOQ Estimate",
        f"₹{safe_float(boq.get('total_estimated_cost')):,.2f}",
    )

    st.subheader("Bar Bending Schedule")

    if bbs.get("rows"):
        st.dataframe(
            bbs.get("rows"),
            width="stretch",
        )

    st.subheader("BOQ")

    if boq.get("items"):
        st.dataframe(
            boq.get("items"),
            width="stretch",
        )


# ============================================================
# UI: DRAWINGS
# ============================================================

def page_drawings():
    st.title("📄 Structural Drawings")

    drawing = normalize_drawing_model()

    st.info(DISCLAIMER)

    st.dataframe(
        drawing.get("sheets", []),
        width="stretch",
    )

    if st.button(
        "GENERATE STRUCTURAL DXF",
        key="build21_generate_dxf",
        width="stretch",
    ):
        data = export_structural_dxf()

        if data:
            st.session_state.generated_files[
                "structural_dxf"
            ] = data

            st.success(
                "Structural DXF generated."
            )
        else:
            st.error(
                "DXF export unavailable."
            )

    dxf_data = st.session_state.generated_files.get(
        "structural_dxf"
    )

    if dxf_data:
        st.download_button(
            "DOWNLOAD STRUCTURAL DXF",
            data=dxf_data,
            file_name="RAZASTR_STRUCTURAL_DRAWING.dxf",
            mime="application/dxf",
            key="build21_download_dxf",
            width="stretch",
        )


# ============================================================
# UI: QA
# ============================================================

def page_qa():
    st.title("🔍 Structural QA")

    if st.button(
        "RUN FULL STRUCTURAL QA",
        key="build21_qa_run",
        width="stretch",
    ):
        qa = run_full_qa()

        if qa.get("critical_count", 0) == 0:
            st.success(
                qa.get("overall")
            )
        else:
            st.error(
                qa.get("overall")
            )

    qa = ensure_dict(
        st.session_state.qa_model
    )

    if not qa:
        st.warning(
            "QA not run yet."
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

    if qa.get("critical_count", 0) == 0:
        st.success(
            qa.get("overall")
        )
    else:
        st.error(
            qa.get("overall")
        )

    issues = ensure_list(
        qa.get("issues")
    )

    if issues:
        st.dataframe(
            issues,
            width="stretch",
        )


# ============================================================
# UI: ENGINEER APPROVAL
# ============================================================

def page_engineer_approval():
    st.title("👷 Engineer Approval Gate")

    review = st.session_state.engineer_review_data

    st.info(DISCLAIMER)

    name = st.text_input(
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
        review.get("status"),
        status_options[0],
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
        "Engineer Verification Checklist"
    )

    a = st.checkbox(
        "Structural Model Verified",
        value=safe_bool(
            review.get(
                "approve_structural_model"
            )
        ),
        key="build21_approve_model",
    )

    b = st.checkbox(
        "BBS Verified",
        value=safe_bool(
            review.get("approve_bbs")
        ),
        key="build21_approve_bbs",
    )

    c = st.checkbox(
        "BOQ Verified",
        value=safe_bool(
            review.get("approve_boq")
        ),
        key="build21_approve_boq",
    )

    d = st.checkbox(
        "Drawings Verified",
        value=safe_bool(
            review.get("approve_drawings")
        ),
        key="build21_approve_drawings",
    )

    review["engineer_name"] = name
    review["engineer_registration"] = registration
    review["review_date"] = review_date
    review["status"] = status
    review["remarks"] = remarks
    review["approve_structural_model"] = a
    review["approve_bbs"] = b
    review["approve_boq"] = c
    review["approve_drawings"] = d

    if st.button(
        "SAVE ENGINEER REVIEW",
        key="build21_save_review",
        width="stretch",
    ):
        st.session_state.engineer_review = (
            deep_copy(review)
        )

        st.session_state.approval_history.append({
            "timestamp": now_iso(),
            "action": "ENGINEER REVIEW UPDATED",
            "status": status,
            "engineer": name,
        })

        st.success(
            "Engineer review saved."
        )

    st.divider()

    st.subheader("Revision Control")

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
            or "Engineering revision"
        )

        st.warning(
            f"{revision.get('revision')} created. "
            "Final package lock invalidated."
        )

    st.divider()

    validation = validate_final_package()

    if validation.get("valid"):
        st.success(
            "FINAL PACKAGE VALIDATION: PASS"
        )
    else:
        st.warning(
            "FINAL PACKAGE VALIDATION: BLOCKED"
        )

        for error in validation.get(
            "errors", []
        ):
            st.write(
                "•", error
            )

    if approval_gate_passed():
        st.success(
            "ENGINEER APPROVAL GATE PASSED"
        )
    else:
        st.warning(
            "ENGINEER APPROVAL GATE NOT PASSED"
        )


# ============================================================
# UI: FINAL PACKAGE
# ============================================================

def page_final_package():
    st.title("📦 Final Package")

    st.info(DISCLAIMER)

    validation = validate_final_package()

    if not validation.get("valid"):
        st.error(
            "FINAL PACKAGE IS BLOCKED."
        )

        for error in validation.get(
            "errors", []
        ):
            st.write(
                "•", error
            )

        return

    if not approval_gate_passed():
        st.warning(
            "Engineer approval gate is not passed."
        )

        st.write(
            "Required status:"
        )

        st.code(
            "Reviewed - Approved for Further Documentation"
        )

        return

    if st.button(
        "BUILD FINAL PACKAGE",
        key="build21_build_package",
        width="stretch",
    ):
        package, error = build_final_package()

        if package:
            st.success(
                "Final package generated."
            )
        else:
            st.error(
                error or "Package generation failed."
            )

    package = st.session_state.final_package

    if not package:
        return

    st.success(
        "PRELIMINARY — ENGINEER VERIFIED"
    )

    st.warning(
        "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION"
    )

    json_data = json_bytes(package)

    st.download_button(
        "DOWNLOAD FINAL JSON",
        data=json_data,
        file_name="RAZASTR_FINAL_PACKAGE.json",
        mime="application/json",
        key="build21_download_final_json",
        width="stretch",
    )

    zip_data = build_zip_package(
        package
    )

    st.download_button(
        "DOWNLOAD COMPLETE ZIP PACKAGE",
        data=zip_data,
        file_name="RAZASTR_FINAL_PACKAGE.zip",
        mime="application/zip",
        key="build21_download_final_zip",
        width="stretch",
    )


# ============================================================
# UI: REPORT
# ============================================================

def page_report():
    st.title("📑 Report")

    package = st.session_state.final_package

    if not package:
        st.warning(
            "Build the Final Package first."
        )
        return

    pdf = build_pdf_report(
        package
    )

    if pdf:
        st.download_button(
            "DOWNLOAD PDF REPORT",
            data=pdf,
            file_name="RAZASTR_STRUCTURAL_REPORT.pdf",
            mime="application/pdf",
            key="build21_download_pdf",
            width="stretch",
        )
    else:
        st.warning(
            "ReportLab is unavailable. "
            "JSON/ZIP package remains available."
        )


# ============================================================
# UI: ABOUT
# ============================================================

def page_about():
    st.title("ℹ️ About RAZASTR")

    st.write(
        "**RAZASTR** is a preliminary structural engineering "
        "workflow automation platform."
    )

    st.write(
        "Architecture plan → Structural interpretation → "
        "Grid → Column → Beam → Slab → Foundation → "
        "BBS → BOQ → Drawings → QA → Engineer Review → "
        "Final Documentation."
    )

    st.info(DISCLAIMER)

    st.subheader("Build")
    st.code(APP_VERSION)

    st.subheader("Available Engines")

    engines = [
        "Architecture / DXF",
        "Actual Geometry Extraction",
        "Grid Synchronization",
        "Slab Classification",
        "Structural Model",
        "Preliminary Load Calculation",
        "Beam Screening",
        "Column Screening",
        "Foundation Screening",
        "BBS",
        "BOQ",
        "Structural Drawing Model",
        "Structural DXF Export",
        "Structural QA",
        "Engineer Approval Gate",
        "Revision Control",
        "PDF Report",
        "ZIP Final Package",
    ]

    for engine in engines:
        st.write("✓", engine)


# ============================================================
# SIDEBAR
# ============================================================

def sidebar():
    st.sidebar.title("RAZASTR")

    st.sidebar.caption(
        APP_VERSION
    )

    pages = [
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
    ]

    page = st.sidebar.radio(
        "Navigation",
        pages,
        key="build21_navigation",
    )

    st.sidebar.divider()

    st.sidebar.subheader(
        "ENGINEERING ACTIONS"
    )

    if st.sidebar.button(
        "RUN FULL SYNCHRONIZATION",
        key="build21_sidebar_sync",
        width="stretch",
    ):
        ok, log = synchronize_structural_data()

        if ok:
            st.sidebar.success(
                "Synchronization complete."
            )
        else:
            st.sidebar.error(
                "Synchronization failed."
            )

    if st.sidebar.button(
        "RUN FULL STRUCTURAL QA",
        key="build21_sidebar_qa",
        width="stretch",
    ):
        qa = run_full_qa()

        if qa.get("critical_count", 0) == 0:
            st.sidebar.success(
                "CRITICAL = 0"
            )
        else:
            st.sidebar.error(
                f"CRITICAL = "
                f"{qa.get('critical_count')}"
            )

    st.sidebar.divider()

    if st.sidebar.button(
        "RESET CURRENT ENGINE DATA",
        key="build21_reset_engine",
        width="stretch",
    ):
        reset_engine_data()
        st.sidebar.success(
            "Engine data reset."
        )
        st.rerun()

    st.sidebar.divider()

    st.sidebar.caption(
        "QA PASS does not mean construction approval."
    )

    return page


# ============================================================
# RESET
# ============================================================

def reset_engine_data():
    keep = {
        "projects": st.session_state.get(
            "projects", []
        ),
        "current_project_id": st.session_state.get(
            "current_project_id"
        ),
    }

    defaults = default_state()

    for key, value in defaults.items():
        if key not in keep:
            st.session_state[key] = value

    st.session_state.projects = keep[
        "projects"
    ]

    st.session_state.current_project_id = keep[
        "current_project_id"
    ]

    st.session_state.last_error = ""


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
# GLOBAL RUNTIME PROTECTION
# ============================================================

try:
    main()

except Exception as exc:
    st.session_state["last_error"] = safe_str(exc)

    st.error(
        "RAZASTR runtime error detected."
    )

    st.error(
        f"{type(exc).__name__}: {exc}"
    )

    with st.expander(
        "TECHNICAL ERROR DETAILS"
    ):
        st.code(
            traceback.format_exc(),
            language="text",
        )

    st.info(
        "BUILD 21 runtime protection captured "
        "the exact traceback above. "
        "Send this traceback if another error occurs."
    )
