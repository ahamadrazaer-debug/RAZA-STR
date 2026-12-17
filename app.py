import streamlit as st
from datetime import datetime
import os
import math
import json
import io
import zipfile
import tempfile
import traceback
from copy import deepcopy

# ============================================================
# RAZASTR
# BUILD 22
# CLEAN FRESH RUNTIME-SAFE ARCHITECTURE
# ============================================================

APP_VERSION = "BUILD 22 - CLEAN FRESH RUNTIME SAFE"

DISCLAIMER = (
    "PRELIMINARY — ENGINEER VERIFICATION REQUIRED\n"
    "This package is not construction approval. Final structural design, "
    "drawings, BBS, BOQ, loads, analysis, code compliance, and site conditions "
    "must be verified and approved by a qualified structural engineer."
)

# ============================================================
# OPTIONAL LIBRARIES
# ============================================================

try:
    import ezdxf
    EZDXF_AVAILABLE = True
except Exception:
    ezdxf = None
    EZDXF_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except Exception:
    A4 = None
    canvas = None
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

DEFAULT_DESIGN = {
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

DEFAULT_FOUNDATION = {
    "sbc": 150.0,
    "foundation_depth": 1.50,
    "load_factor": 1.50,
    "min_footing_size": 1.00,
    "max_footing_size": 3.50,
    "initial_thickness": 0.45,
    "clear_cover": 0.050,
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
}

DEFAULT_BBS = {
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

DEFAULT_BOQ = {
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

def safe_float(value, default=0.0):
    try:
        if value is None:
            return float(default)
        return float(value)
    except Exception:
        return float(default)


def safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return int(default)


def safe_str(value, default=""):
    try:
        if value is None:
            return default
        return str(value)
    except Exception:
        return default


def safe_bool(value, default=False):
    try:
        return bool(value)
    except Exception:
        return default


def ensure_dict(value):
    return value if isinstance(value, dict) else {}


def ensure_list(value):
    return value if isinstance(value, list) else []


def round_up(value, step=0.1):
    value = safe_float(value)
    if step <= 0:
        return value
    return math.ceil(value / step) * step


def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def steel_unit_weight(dia):
    dia = safe_float(dia)
    return dia * dia / 162.0


def unique_sorted(values):
    result = []
    for v in values:
        x = safe_float(v, None)
        if x is not None:
            if not any(abs(x - old) < 0.001 for old in result):
                result.append(x)
    return sorted(result)


# ============================================================
# SESSION STATE
# ============================================================

STATE_DEFAULTS = {
    "projects": [],
    "current_project_id": None,

    "material_data": {
        "concrete_grade": "M25",
        "steel_grade": "Fe500",
    },

    "soil_data": {
        "sbc": 150.0,
        "soil_type": "To be verified",
    },

    "design_inputs": deepcopy(DEFAULT_DESIGN),
    "foundation_inputs": deepcopy(DEFAULT_FOUNDATION),
    "bbs_inputs": deepcopy(DEFAULT_BBS),
    "boq_inputs": deepcopy(DEFAULT_BOQ),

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

    "qa_model": {},
    "qa_history": [],
    "approval_history": [],
    "revision_history": [],

    "final_package": {},
    "final_package_validation": {},
    "generated_files": {},

    "sync_log": [],
    "last_error": "",
}

for key, value in STATE_DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = deepcopy(value)


# ============================================================
# PROJECT FUNCTIONS
# ============================================================

def current_project():
    project_id = st.session_state.get("current_project_id")

    for project in st.session_state["projects"]:
        if project.get("id") == project_id:
            return project

    return None


def create_project(name):
    project_id = "PRJ-" + datetime.now().strftime("%Y%m%d%H%M%S")

    project = {
        "id": project_id,
        "name": name.strip() or "Untitled Structural Project",
        "created_at": now_string(),
        "updated_at": now_string(),
    }

    st.session_state["projects"].append(project)
    st.session_state["current_project_id"] = project_id

    return project


def update_project_time():
    project = current_project()

    if project:
        project["updated_at"] = now_string()


def ensure_project():
    if current_project() is None:
        create_project("RAZASTR Project")


# ============================================================
# RESET
# ============================================================

def reset_project_data():
    preserved_projects = st.session_state.get("projects", [])
    preserved_current = st.session_state.get("current_project_id")

    for key, value in STATE_DEFAULTS.items():
        if key not in ["projects", "current_project_id"]:
            st.session_state[key] = deepcopy(value)

    st.session_state["projects"] = preserved_projects
    st.session_state["current_project_id"] = preserved_current


# ============================================================
# FILE HANDLING
# ============================================================

def save_uploaded_file(uploaded):
    if uploaded is None:
        return None

    try:
        data = uploaded.getvalue()

        suffix = os.path.splitext(uploaded.name)[1]

        fd, path = tempfile.mkstemp(
            prefix="razastr_",
            suffix=suffix,
        )

        with os.fdopen(fd, "wb") as f:
            f.write(data)

        return {
            "name": safe_str(uploaded.name),
            "size": len(data),
            "type": safe_str(uploaded.type),
            "path": path,
            "uploaded_at": now_string(),
        }

    except Exception as exc:
        st.session_state["last_error"] = traceback.format_exc()
        st.error(f"File processing failed: {exc}")
        return None


# ============================================================
# DXF GEOMETRY
# ============================================================

def extract_dxf_geometry(path):
    result = {
        "available": False,
        "path": path,
        "entities": [],
        "x_coordinates": [],
        "y_coordinates": [],
        "entity_count": 0,
        "error": "",
    }

    if not EZDXF_AVAILABLE:
        result["error"] = "ezdxf not installed."
        return result

    if not path or not os.path.exists(path):
        result["error"] = "DXF file path not found."
        return result

    try:
        doc = ezdxf.readfile(path)
        msp = doc.modelspace()

        xs = []
        ys = []
        entities = []

        for entity in msp:

            try:
                etype = entity.dxftype()

                item = {
                    "type": etype,
                }

                if etype == "LINE":

                    start = entity.dxf.start
                    end = entity.dxf.end

                    item["start"] = [float(start.x), float(start.y)]
                    item["end"] = [float(end.x), float(end.y)]

                    xs.extend([start.x, end.x])
                    ys.extend([start.y, end.y])

                elif etype == "LWPOLYLINE":

                    points = []

                    for point in entity.get_points():
                        x = float(point[0])
                        y = float(point[1])

                        points.append([x, y])
                        xs.append(x)
                        ys.append(y)

                    item["points"] = points

                elif etype == "POLYLINE":

                    points = []

                    for vertex in entity.vertices():
                        x = float(vertex.dxf.location.x)
                        y = float(vertex.dxf.location.y)

                        points.append([x, y])
                        xs.append(x)
                        ys.append(y)

                    item["points"] = points

                elif etype == "POINT":

                    p = entity.dxf.location

                    item["point"] = [
                        float(p.x),
                        float(p.y),
                    ]

                    xs.append(p.x)
                    ys.append(p.y)

                elif etype == "CIRCLE":

                    c = entity.dxf.center

                    item["center"] = [
                        float(c.x),
                        float(c.y),
                    ]

                    item["radius"] = float(entity.dxf.radius)

                    xs.append(c.x)
                    ys.append(c.y)

                elif etype == "ARC":

                    c = entity.dxf.center

                    item["center"] = [
                        float(c.x),
                        float(c.y),
                    ]

                    item["radius"] = float(entity.dxf.radius)

                    xs.append(c.x)
                    ys.append(c.y)

                elif etype == "INSERT":

                    p = entity.dxf.insert

                    item["insert"] = [
                        float(p.x),
                        float(p.y),
                    ]

                    item["block"] = safe_str(
                        entity.dxf.name,
                        "BLOCK",
                    )

                    xs.append(p.x)
                    ys.append(p.y)

                else:
                    continue

                entities.append(item)

            except Exception:
                continue

        result["available"] = True
        result["entities"] = entities
        result["entity_count"] = len(entities)
        result["x_coordinates"] = unique_sorted(xs)
        result["y_coordinates"] = unique_sorted(ys)

        return result

    except Exception as exc:
        result["error"] = str(exc)
        return result


# ============================================================
# GRID ENGINE
# ============================================================

def extract_existing_grid():
    grid = ensure_dict(st.session_state.get("grid_model"))

    x_candidates = (
        grid.get("x_lines")
        or grid.get("grid_x")
        or grid.get("x_coordinates")
        or grid.get("x_coords")
        or []
    )

    y_candidates = (
        grid.get("y_lines")
        or grid.get("grid_y")
        or grid.get("y_coordinates")
        or grid.get("y_coords")
        or []
    )

    return unique_sorted(x_candidates), unique_sorted(y_candidates)


def grid_from_columns():
    columns = ensure_dict(
        st.session_state.get("column_model")
    )

    rows = ensure_list(columns.get("columns"))

    xs = []
    ys = []

    for row in rows:
        xs.append(row.get("x"))
        ys.append(row.get("y"))

    return unique_sorted(xs), unique_sorted(ys)


def grid_from_dxf():
    dxf = ensure_dict(
        st.session_state.get("dxf_analysis_result")
    )

    return (
        unique_sorted(dxf.get("x_coordinates", [])),
        unique_sorted(dxf.get("y_coordinates", [])),
    )


def normalize_grid():
    existing_x, existing_y = extract_existing_grid()

    source = ""

    if len(existing_x) >= 2 and len(existing_y) >= 2:
        xs = existing_x
        ys = existing_y
        source = "Existing Structural Grid"

    else:
        column_x, column_y = grid_from_columns()

        if len(column_x) >= 2 and len(column_y) >= 2:
            xs = column_x
            ys = column_y
            source = "Column Model"

        else:
            dxf_x, dxf_y = grid_from_dxf()

            if len(dxf_x) >= 2 and len(dxf_y) >= 2:
                xs = dxf_x
                ys = dxf_y
                source = "DXF Geometry"

            else:
                xs = existing_x
                ys = existing_y
                source = "Available Geometry"

    labels_x = [
        chr(65 + i) if i < 26 else f"X{i + 1}"
        for i in range(len(xs))
    ]

    labels_y = [
        str(i + 1)
        for i in range(len(ys))
    ]

    spans_x = [
        round(xs[i + 1] - xs[i], 3)
        for i in range(len(xs) - 1)
    ]

    spans_y = [
        round(ys[i + 1] - ys[i], 3)
        for i in range(len(ys) - 1)
    ]

    model = {
        "x_lines": xs,
        "y_lines": ys,
        "x_coordinates": xs,
        "y_coordinates": ys,
        "grid_x": xs,
        "grid_y": ys,
        "x_count": len(xs),
        "y_count": len(ys),
        "x_labels": labels_x,
        "y_labels": labels_y,
        "x_spans": spans_x,
        "y_spans": spans_y,
        "source": source,
        "verified": False,
        "updated_at": now_string(),
    }

    st.session_state["grid_model"] = model

    return model


# ============================================================
# SLAB ENGINE
# ============================================================

def generate_slab_model():

    grid = normalize_grid()

    xs = grid.get("x_coordinates", [])
    ys = grid.get("y_coordinates", [])

    panels = []

    for i in range(len(xs) - 1):

        for j in range(len(ys) - 1):

            lx = abs(xs[i + 1] - xs[i])
            ly = abs(ys[j + 1] - ys[j])

            if lx <= 0 or ly <= 0:
                continue

            short_span = min(lx, ly)
            long_span = max(lx, ly)

            ratio = (
                long_span / short_span
                if short_span > 0
                else 0
            )

            classification = (
                "ONE-WAY"
                if ratio >= 2.0
                else "TWO-WAY"
            )

            panels.append({
                "id": f"S{i + 1}-{j + 1}",
                "x1": xs[i],
                "x2": xs[i + 1],
                "y1": ys[j],
                "y2": ys[j + 1],
                "Lx": round(lx, 3),
                "Ly": round(ly, 3),
                "short_span": round(short_span, 3),
                "long_span": round(long_span, 3),
                "ratio": round(ratio, 3),
                "classification": classification,
            })

    one_way = sum(
        1 for p in panels
        if p["classification"] == "ONE-WAY"
    )

    two_way = sum(
        1 for p in panels
        if p["classification"] == "TWO-WAY"
    )

    model = {
        "panels": panels,
        "panel_count": len(panels),
        "one_way_count": one_way,
        "two_way_count": two_way,
        "classification": (
            "MIXED"
            if one_way and two_way
            else "ONE-WAY"
            if one_way
            else "TWO-WAY"
            if two_way
            else "UNCLASSIFIED"
        ),
        "updated_at": now_string(),
    }

    st.session_state["slab_model"] = model

    return model


# ============================================================
# STRUCTURAL MODEL
# ============================================================

def generate_structural_model():

    grid = normalize_grid()

    xs = grid.get("x_coordinates", [])
    ys = grid.get("y_coordinates", [])

    columns = []
    beams = []

    for i, x in enumerate(xs):

        for j, y in enumerate(ys):

            columns.append({
                "id": f"C{i + 1}{j + 1}",
                "x": x,
                "y": y,
                "size": "300x300 mm",
                "width": safe_float(
                    st.session_state["design_inputs"]["column_width"]
                ),
                "depth": safe_float(
                    st.session_state["design_inputs"]["column_depth"]
                ),
            })

    beam_no = 1

    for i in range(len(xs)):

        for j in range(len(ys) - 1):

            beams.append({
                "id": f"B{beam_no}",
                "start": [xs[i], ys[j]],
                "end": [xs[i], ys[j + 1]],
                "span": round(abs(ys[j + 1] - ys[j]), 3),
                "direction": "Y",
                "width": safe_float(
                    st.session_state["design_inputs"]["beam_width"]
                ),
                "depth": safe_float(
                    st.session_state["design_inputs"]["beam_depth"]
                ),
            })

            beam_no += 1

    for j in range(len(ys)):

        for i in range(len(xs) - 1):

            beams.append({
                "id": f"B{beam_no}",
                "start": [xs[i], ys[j]],
                "end": [xs[i + 1], ys[j]],
                "span": round(abs(xs[i + 1] - xs[i]), 3),
                "direction": "X",
                "width": safe_float(
                    st.session_state["design_inputs"]["beam_width"]
                ),
                "depth": safe_float(
                    st.session_state["design_inputs"]["beam_depth"]
                ),
            })

            beam_no += 1

    slab = generate_slab_model()

    model = {
        "columns": columns,
        "beams": beams,
        "slabs": slab.get("panels", []),
        "column_count": len(columns),
        "beam_count": len(beams),
        "slab_count": len(slab.get("panels", [])),
        "source": "RAZASTR Preliminary Structural Model",
        "updated_at": now_string(),
    }

    st.session_state["structural_model"] = model
    st.session_state["column_model"] = {
        "columns": columns,
        "column_count": len(columns),
    }
    st.session_state["beam_model"] = {
        "beams": beams,
        "beam_count": len(beams),
    }

    return model


# ============================================================
# LOAD ENGINE
# ============================================================

def calculate_loads():

    inp = st.session_state["design_inputs"]

    thickness = safe_float(
        inp.get("cover_slab_thickness"),
        0.125,
    )

    unit_weight = safe_float(
        inp.get("unit_weight_rc"),
        25.0,
    )

    floor_finish = safe_float(
        inp.get("floor_finish_load"),
        1.0,
    )

    ceiling = safe_float(
        inp.get("ceiling_services_load"),
        0.25,
    )

    live = safe_float(
        inp.get("live_load"),
        2.0,
    )

    wall = safe_float(
        inp.get("wall_load"),
        8.0,
    )

    slab_self = thickness * unit_weight

    dead_load = slab_self + floor_finish + ceiling

    service_load = dead_load + live

    factored = 1.5 * service_load

    model = {
        "slab_self_weight": round(slab_self, 3),
        "floor_finish": floor_finish,
        "ceiling_services": ceiling,
        "dead_load": round(dead_load, 3),
        "live_load": live,
        "wall_load": wall,
        "service_load": round(service_load, 3),
        "factored_gravity_load": round(factored, 3),
        "units": "kN/m2",
        "updated_at": now_string(),
    }

    st.session_state["load_model"] = model

    return model


# ============================================================
# BEAM DESIGN SCREENING
# ============================================================

def calculate_beams():

    model = ensure_dict(
        st.session_state.get("beam_model")
    )

    loads = calculate_loads()

    beams = []

    line_load_base = (
        loads.get("factored_gravity_load", 0)
    )

    for beam in ensure_list(model.get("beams")):

        span = safe_float(beam.get("span"))

        if span <= 0:
            continue

        tributary_width = 1.0

        w = line_load_base * tributary_width

        moment = w * span * span / 8.0

        shear = w * span / 2.0

        beams.append({
            "id": beam.get("id"),
            "span": round(span, 3),
            "tributary_width": tributary_width,
            "factored_line_load": round(w, 3),
            "Mu_screening": round(moment, 3),
            "Vu_screening": round(shear, 3),
        })

    result = {
        "beams": beams,
        "beam_count": len(beams),
        "method": "Preliminary gravity screening",
        "updated_at": now_string(),
    }

    st.session_state["beam_design_model"] = result

    return result


# ============================================================
# COLUMN SCREENING
# ============================================================

def calculate_columns():

    columns = ensure_dict(
        st.session_state.get("column_model")
    )

    inp = st.session_state["design_inputs"]
    loads = calculate_loads()

    floors = safe_int(
        inp.get("number_of_floors"),
        2,
    )

    tributary_area = 1.0

    column_rows = []

    axial_per_floor = (
        loads.get("service_load", 0)
        * tributary_area
    )

    total_axial = axial_per_floor * max(floors, 1)

    factored_axial = 1.5 * total_axial

    for col in ensure_list(columns.get("columns")):

        column_rows.append({
            "id": col.get("id"),
            "tributary_area": tributary_area,
            "service_axial_load": round(
                total_axial,
                3,
            ),
            "factored_axial_load": round(
                factored_axial,
                3,
            ),
        })

    result = {
        "columns": column_rows,
        "column_count": len(column_rows),
        "method": "Preliminary tributary-area screening",
        "updated_at": now_string(),
    }

    st.session_state["column_design_model"] = result

    return result


# ============================================================
# FOUNDATION
# ============================================================

def calculate_foundation():

    inp = st.session_state["foundation_inputs"]

    sbc = safe_float(inp.get("sbc"), 150.0)
    factor = safe_float(inp.get("load_factor"), 1.5)

    column_design = ensure_dict(
        st.session_state.get("column_design_model")
    )

    rows = []

    for col in ensure_list(
        column_design.get("columns")
    ):

        service_load = safe_float(
            col.get("service_axial_load")
        )

        design_load = service_load * factor

        if sbc > 0:
            area = design_load / sbc
        else:
            area = 0

        side = round_up(
            math.sqrt(max(area, 0)),
            0.10,
        )

        side = max(
            safe_float(inp.get("min_footing_size"), 1.0),
            side,
        )

        side = min(
            safe_float(inp.get("max_footing_size"), 3.5),
            side,
        )

        provided_area = side * side

        pressure = (
            design_load / provided_area
            if provided_area > 0
            else 0
        )

        rows.append({
            "column_id": col.get("id"),
            "design_load": round(design_load, 3),
            "required_area": round(area, 3),
            "footing_size": round(side, 2),
            "provided_area": round(provided_area, 3),
            "soil_pressure": round(pressure, 3),
            "sbc": sbc,
            "status": "PASS"
            if pressure <= sbc
            else "FAIL",
        })

    model = {
        "footings": rows,
        "footing_count": len(rows),
        "sbc": sbc,
        "foundation_depth": safe_float(
            inp.get("foundation_depth"),
            1.5,
        ),
        "initial_thickness": safe_float(
            inp.get("initial_thickness"),
            0.45,
        ),
        "method": "Preliminary isolated footing screening",
        "updated_at": now_string(),
    }

    st.session_state["foundation_model"] = model

    return model


# ============================================================
# BBS
# ============================================================

def generate_bbs():

    structural = ensure_dict(
        st.session_state.get("structural_model")
    )

    foundation = ensure_dict(
        st.session_state.get("foundation_model")
    )

    inp = st.session_state["bbs_inputs"]

    rows = []

    # --------------------------------------------------------
    # BEAMS
    # --------------------------------------------------------

    for beam in ensure_list(
        structural.get("beams")
    ):

        span = safe_float(beam.get("span"))

        if span <= 0:
            continue

        dia = safe_float(
            inp.get("beam_main_dia"),
            16,
        )

        length = span + 1.0

        qty = 2

        unit = steel_unit_weight(dia)

        weight = qty * length * unit

        rows.append({
            "member": beam.get("id"),
            "type": "Beam Main",
            "dia_mm": dia,
            "qty": qty,
            "length_m": round(length, 3),
            "unit_weight_kg_m": round(unit, 3),
            "weight_kg": round(weight, 3),
        })

        stirrup_dia = safe_float(
            inp.get("beam_stirrup_dia"),
            8,
        )

        spacing = max(
            safe_float(
                inp.get("beam_stirrup_spacing"),
                150,
            ),
            50,
        )

        stirrup_count = max(
            2,
            int((span * 1000) / spacing) + 1,
        )

        stirrup_length = (
            2 * (
                safe_float(
                    st.session_state["design_inputs"]
                    .get("beam_width"),
                    0.23,
                )
                +
                safe_float(
                    st.session_state["design_inputs"]
                    .get("beam_depth"),
                    0.45,
                )
            )
            + 0.20
        )

        stirrup_unit = steel_unit_weight(
            stirrup_dia
        )

        stirrup_weight = (
            stirrup_count
            * stirrup_length
            * stirrup_unit
        )

        rows.append({
            "member": beam.get("id"),
            "type": "Beam Stirrup",
            "dia_mm": stirrup_dia,
            "qty": stirrup_count,
            "length_m": round(stirrup_length, 3),
            "unit_weight_kg_m": round(
                stirrup_unit,
                3,
            ),
            "weight_kg": round(
                stirrup_weight,
                3,
            ),
        })

    # --------------------------------------------------------
    # COLUMNS
    # --------------------------------------------------------

    for col in ensure_list(
        structural.get("columns")
    ):

        dia = safe_float(
            inp.get("column_main_dia"),
            16,
        )

        qty = 8
        length = 3.0

        weight = (
            qty
            * length
            * steel_unit_weight(dia)
        )

        rows.append({
            "member": col.get("id"),
            "type": "Column Main",
            "dia_mm": dia,
            "qty": qty,
            "length_m": length,
            "unit_weight_kg_m": round(
                steel_unit_weight(dia),
                3,
            ),
            "weight_kg": round(
                weight,
                3,
            ),
        })

        tie_dia = safe_float(
            inp.get("column_tie_dia"),
            8,
        )

        tie_spacing = max(
            safe_float(
                inp.get("column_tie_spacing"),
                150,
            ),
            50,
        )

        tie_count = max(
            2,
            int((3.0 * 1000) / tie_spacing) + 1,
        )

        tie_length = 1.0

        tie_weight = (
            tie_count
            * tie_length
            * steel_unit_weight(tie_dia)
        )

        rows.append({
            "member": col.get("id"),
            "type": "Column Tie",
            "dia_mm": tie_dia,
            "qty": tie_count,
            "length_m": tie_length,
            "unit_weight_kg_m": round(
                steel_unit_weight(tie_dia),
                3,
            ),
            "weight_kg": round(
                tie_weight,
                3,
            ),
        })

    # --------------------------------------------------------
    # SLABS
    # --------------------------------------------------------

    for slab in ensure_list(
        structural.get("slabs")
    ):

        short_span = safe_float(
            slab.get("short_span")
        )

        if short_span <= 0:
            continue

        dia = safe_float(
            inp.get("slab_main_dia"),
            10,
        )

        length = short_span + 0.30
        qty = max(
            1,
            int((safe_float(slab.get("long_span")) * 1000)
                / max(
                    safe_float(
                        inp.get("slab_main_spacing"),
                        150,
                    ),
                    50,
                ))
            + 1,
        )

        weight = (
            qty
            * length
            * steel_unit_weight(dia)
        )

        rows.append({
            "member": slab.get("id"),
            "type": "Slab Main",
            "dia_mm": dia,
            "qty": qty,
            "length_m": round(length, 3),
            "unit_weight_kg_m": round(
                steel_unit_weight(dia),
                3,
            ),
            "weight_kg": round(weight, 3),
        })

    # --------------------------------------------------------
    # FOOTINGS
    # --------------------------------------------------------

    for footing in ensure_list(
        foundation.get("footings")
    ):

        side = safe_float(
            footing.get("footing_size")
        )

        if side <= 0:
            continue

        dia = safe_float(
            inp.get("footing_main_dia"),
            12,
        )

        spacing = max(
            safe_float(
                inp.get("footing_spacing"),
                150,
            ),
            50,
        )

        qty = max(
            1,
            int((side * 1000) / spacing) + 1,
        )

        length = side

        weight = (
            qty
            * length
            * steel_unit_weight(dia)
        )

        rows.append({
            "member": footing.get("column_id"),
            "type": "Footing Main",
            "dia_mm": dia,
            "qty": qty,
            "length_m": round(length, 3),
            "unit_weight_kg_m": round(
                steel_unit_weight(dia),
                3,
            ),
            "weight_kg": round(
                weight,
                3,
            ),
        })

    total = sum(
        safe_float(row.get("weight_kg"))
        for row in rows
    )

    model = {
        "rows": rows,
        "row_count": len(rows),
        "total_steel_kg": round(total, 3),
        "updated_at": now_string(),
    }

    st.session_state["bbs_model"] = model

    return model


# ============================================================
# BOQ
# ============================================================

def generate_boq():

    structural = ensure_dict(
        st.session_state.get("structural_model")
    )

    foundation = ensure_dict(
        st.session_state.get("foundation_model")
    )

    bbs = ensure_dict(
        st.session_state.get("bbs_model")
    )

    inp = st.session_state["boq_inputs"]

    concrete_qty = 0.0
    formwork_qty = 0.0
    excavation_qty = 0.0

    # Slab concrete
    for slab in ensure_list(
        structural.get("slabs")
    ):

        lx = safe_float(slab.get("Lx"))
        ly = safe_float(slab.get("Ly"))

        thickness = safe_float(
            st.session_state["design_inputs"]
            .get("cover_slab_thickness"),
            0.125,
        )

        concrete_qty += (
            lx * ly * thickness
        )

    # Beams
    for beam in ensure_list(
        structural.get("beams")
    ):

        span = safe_float(
            beam.get("span")
        )

        width = safe_float(
            beam.get("width"),
            0.23,
        )

        depth = safe_float(
            beam.get("depth"),
            0.45,
        )

        concrete_qty += (
            span * width * depth
        )

        formwork_qty += (
            span * (
                2 * depth + width
            )
        )

    # Columns
    for col in ensure_list(
        structural.get("columns")
    ):

        width = safe_float(
            col.get("width"),
            0.30,
        )

        depth = safe_float(
            col.get("depth"),
            0.30,
        )

        height = 3.0

        concrete_qty += (
            width * depth * height
        )

        formwork_qty += (
            2 * (
                width + depth
            ) * height
        )

    # Footings
    for footing in ensure_list(
        foundation.get("footings")
    ):

        side = safe_float(
            footing.get("footing_size")
        )

        thickness = safe_float(
            foundation.get("initial_thickness"),
            0.45,
        )

        concrete_qty += (
            side * side * thickness
        )

        excavation_qty += (
            side * side * 1.5
        )

    steel_kg = safe_float(
        bbs.get("total_steel_kg")
    )

    steel_tonne = steel_kg / 1000.0

    items = [
        {
            "item": "Concrete",
            "quantity": round(
                concrete_qty,
                3,
            ),
            "unit": "m3",
            "rate": safe_float(
                inp.get("concrete_rate")
            ),
            "amount": round(
                concrete_qty
                * safe_float(
                    inp.get("concrete_rate")
                ),
                2,
            ),
        },
        {
            "item": "Reinforcement Steel",
            "quantity": round(
                steel_tonne,
                3,
            ),
            "unit": "tonne",
            "rate": safe_float(
                inp.get("steel_rate")
            ),
            "amount": round(
                steel_tonne
                * safe_float(
                    inp.get("steel_rate")
                ),
                2,
            ),
        },
        {
            "item": "Formwork",
            "quantity": round(
                formwork_qty,
                3,
            ),
            "unit": "m2",
            "rate": safe_float(
                inp.get("formwork_rate")
            ),
            "amount": round(
                formwork_qty
                * safe_float(
                    inp.get("formwork_rate")
                ),
                2,
            ),
        },
        {
            "item": "Excavation",
            "quantity": round(
                excavation_qty,
                3,
            ),
            "unit": "m3",
            "rate": safe_float(
                inp.get("excavation_rate")
            ),
            "amount": round(
                excavation_qty
                * safe_float(
                    inp.get("excavation_rate")
                ),
                2,
            ),
        },
    ]

    total = sum(
        safe_float(x.get("amount"))
        for x in items
    )

    model = {
        "items": items,
        "item_count": len(items),
        "total_amount": round(total, 2),
        "steel_kg_source": steel_kg,
        "updated_at": now_string(),
    }

    st.session_state["boq_model"] = model

    return model


# ============================================================
# STRUCTURAL DRAWING MODEL
# ============================================================

def generate_drawing_model():

    grid = ensure_dict(
        st.session_state.get("grid_model")
    )

    structural = ensure_dict(
        st.session_state.get("structural_model")
    )

    foundation = ensure_dict(
        st.session_state.get("foundation_model")
    )

    sheets = [
        {
            "sheet": "S-01",
            "title": "Structural General Notes",
        },
        {
            "sheet": "S-02",
            "title": "Grid, Column & Beam Layout",
        },
        {
            "sheet": "S-03",
            "title": "Slab Layout",
        },
        {
            "sheet": "S-04",
            "title": "Foundation Layout",
        },
        {
            "sheet": "S-05",
            "title": "Structural Schedule",
        },
    ]

    model = {
        "sheets": sheets,
        "sheet_count": len(sheets),
        "grid_count_x": len(
            grid.get("x_coordinates", [])
        ),
        "grid_count_y": len(
            grid.get("y_coordinates", [])
        ),
        "column_count": len(
            structural.get("columns", [])
        ),
        "beam_count": len(
            structural.get("beams", [])
        ),
        "foundation_count": len(
            foundation.get("footings", [])
        ),
        "updated_at": now_string(),
    }

    st.session_state[
        "structural_drawing_model"
    ] = model

    return model


# ============================================================
# STRUCTURAL DXF EXPORT
# ============================================================

def build_structural_dxf():

    if not EZDXF_AVAILABLE:
        return None

    grid = ensure_dict(
        st.session_state.get("grid_model")
    )

    structural = ensure_dict(
        st.session_state.get("structural_model")
    )

    foundation = ensure_dict(
        st.session_state.get("foundation_model")
    )

    try:

        doc = ezdxf.new(
            dxfversion="R2018"
        )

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
            if layer not in doc.layers:
                doc.layers.add(layer)

        xs = grid.get(
            "x_coordinates",
            [],
        )

        ys = grid.get(
            "y_coordinates",
            [],
        )

        if xs and ys:

            min_x = min(xs) - 2
            max_x = max(xs) + 2
            min_y = min(ys) - 2
            max_y = max(ys) + 2

            # Grid
            for i, x in enumerate(xs):

                msp.add_line(
                    (x, min_y),
                    (x, max_y),
                    dxfattribs={
                        "layer": "GRID"
                    },
                )

                label = (
                    chr(65 + i)
                    if i < 26
                    else f"X{i + 1}"
                )

                msp.add_text(
                    label,
                    dxfattribs={
                        "layer": "TEXT",
                        "height": 0.30,
                    },
                ).set_placement(
                    (x, max_y + 0.5)
                )

            for j, y in enumerate(ys):

                msp.add_line(
                    (min_x, y),
                    (max_x, y),
                    dxfattribs={
                        "layer": "GRID"
                    },
                )

                label = str(j + 1)

                msp.add_text(
                    label,
                    dxfattribs={
                        "layer": "TEXT",
                        "height": 0.30,
                    },
                ).set_placement(
                    (min_x - 0.7, y)
                )

        # Columns
        for col in ensure_list(
            structural.get("columns")
        ):

            x = safe_float(col.get("x"))
            y = safe_float(col.get("y"))

            size = 0.15

            msp.add_lwpolyline(
                [
                    (x - size, y - size),
                    (x + size, y - size),
                    (x + size, y + size),
                    (x - size, y + size),
                    (x - size, y - size),
                ],
                dxfattribs={
                    "layer": "COLUMN"
                },
            )

            msp.add_text(
                safe_str(col.get("id")),
                dxfattribs={
                    "layer": "TEXT",
                    "height": 0.18,
                },
            ).set_placement(
                (x + 0.20, y + 0.20)
            )

        # Beams
        for beam in ensure_list(
            structural.get("beams")
        ):

            start = beam.get(
                "start",
                [0, 0],
            )

            end = beam.get(
                "end",
                [0, 0],
            )

            msp.add_line(
                start,
                end,
                dxfattribs={
                    "layer": "BEAM"
                },
            )

        # Slabs
        for slab in ensure_list(
            structural.get("slabs")
        ):

            x1 = safe_float(slab.get("x1"))
            x2 = safe_float(slab.get("x2"))
            y1 = safe_float(slab.get("y1"))
            y2 = safe_float(slab.get("y2"))

            msp.add_lwpolyline(
                [
                    (x1, y1),
                    (x2, y1),
                    (x2, y2),
                    (x1, y2),
                    (x1, y1),
                ],
                dxfattribs={
                    "layer": "SLAB"
                },
            )

        # Foundations
        for footing in ensure_list(
            foundation.get("footings")
        ):

            col_id = safe_str(
                footing.get("column_id")
            )

            column = next(
                (
                    c
                    for c in ensure_list(
                        structural.get("columns")
                    )
                    if safe_str(c.get("id")) == col_id
                ),
                None,
            )

            if column is None:
                continue

            x = safe_float(
                column.get("x")
            )

            y = safe_float(
                column.get("y")
            )

            side = safe_float(
                footing.get("footing_size"),
                1.0,
            )

            h = side / 2.0

            msp.add_lwpolyline(
                [
                    (x - h, y - h),
                    (x + h, y - h),
                    (x + h, y + h),
                    (x - h, y + h),
                    (x - h, y - h),
                ],
                dxfattribs={
                    "layer": "FOUNDATION"
                },
            )

        # Title
        msp.add_text(
            "RAZASTR - PRELIMINARY STRUCTURAL DRAWING",
            dxfattribs={
                "layer": "TEXT",
                "height": 0.50,
            },
        ).set_placement(
            (0, -3)
        )

        msp.add_text(
            "PRELIMINARY - ENGINEER VERIFICATION REQUIRED",
            dxfattribs={
                "layer": "TEXT",
                "height": 0.30,
            },
        ).set_placement(
            (0, -3.7)
        )

        stream = io.StringIO()
        doc.write(stream)

        return stream.getvalue().encode(
            "utf-8",
            errors="ignore",
        )

    except Exception:
        return None


# ============================================================
# QA ENGINE
# ============================================================

def run_qa():

    checks = []

    grid = ensure_dict(
        st.session_state.get("grid_model")
    )

    structural = ensure_dict(
        st.session_state.get("structural_model")
    )

    slab = ensure_dict(
        st.session_state.get("slab_model")
    )

    foundation = ensure_dict(
        st.session_state.get("foundation_model")
    )

    bbs = ensure_dict(
        st.session_state.get("bbs_model")
    )

    boq = ensure_dict(
        st.session_state.get("boq_model")
    )

    drawings = ensure_dict(
        st.session_state.get(
            "structural_drawing_model"
        )
    )

    # Grid X
    x_count = len(
        grid.get("x_coordinates", [])
    )

    checks.append({
        "severity": "PASS"
        if x_count >= 2
        else "CRITICAL",
        "category": "GRID",
        "item": "GRID_X",
        "message": (
            "X grid lines available."
            if x_count >= 2
            else "Insufficient X grid lines."
        ),
    })

    # Grid Y
    y_count = len(
        grid.get("y_coordinates", [])
    )

    checks.append({
        "severity": "PASS"
        if y_count >= 2
        else "CRITICAL",
        "category": "GRID",
        "item": "GRID_Y",
        "message": (
            "Y grid lines available."
            if y_count >= 2
            else "Insufficient Y grid lines."
        ),
    })

    # Columns
    column_count = len(
        structural.get("columns", [])
    )

    checks.append({
        "severity": "PASS"
        if column_count > 0
        else "CRITICAL",
        "category": "COLUMN",
        "item": "COLUMN_COUNT",
        "message": (
            f"{column_count} columns available."
            if column_count > 0
            else "No structural columns found."
        ),
    })

    # Beams
    beam_count = len(
        structural.get("beams", [])
    )

    checks.append({
        "severity": "PASS"
        if beam_count > 0
        else "CRITICAL",
        "category": "BEAM",
        "item": "BEAM_COUNT",
        "message": (
            f"{beam_count} beams available."
            if beam_count > 0
            else "No structural beams found."
        ),
    })

    # Slabs
    panel_count = len(
        slab.get("panels", [])
    )

    checks.append({
        "severity": "PASS"
        if panel_count > 0
        else "CRITICAL",
        "category": "SLAB",
        "item": "CLASSIFICATION",
        "message": (
            f"Slab panels classified: "
            f"{slab.get('classification', 'UNCLASSIFIED')}."
            if panel_count > 0
            else "Slab system classification missing."
        ),
    })

    # Foundation
    sbc = safe_float(
        foundation.get("sbc"),
        0,
    )

    footing_rows = ensure_list(
        foundation.get("footings")
    )

    foundation_failures = sum(
        1
        for row in footing_rows
        if safe_str(row.get("status")) == "FAIL"
    )

    if sbc <= 0:

        severity = "CRITICAL"
        message = "Foundation SBC missing or invalid."

    elif foundation_failures > 0:

        severity = "WARNING"
        message = (
            f"{foundation_failures} footing pressure "
            f"screening result(s) exceed SBC."
        )

    else:

        severity = "PASS"
        message = "Foundation preliminary SBC screening available."

    checks.append({
        "severity": severity,
        "category": "FOUNDATION",
        "item": "SBC",
        "message": message,
    })

    # BBS
    bbs_rows = ensure_list(
        bbs.get("rows")
    )

    checks.append({
        "severity": "PASS"
        if bbs_rows
        else "CRITICAL",
        "category": "BBS",
        "item": "BAR_SCHEDULE",
        "message": (
            f"{len(bbs_rows)} BBS rows available."
            if bbs_rows
            else "BBS bar schedule missing."
        ),
    })

    # BOQ
    boq_items = ensure_list(
        boq.get("items")
    )

    checks.append({
        "severity": "PASS"
        if boq_items
        else "CRITICAL",
        "category": "BOQ",
        "item": "ITEMS",
        "message": (
            f"{len(boq_items)} BOQ items available."
            if boq_items
            else "BOQ items missing."
        ),
    })

    # BBS / BOQ steel consistency
    bbs_steel = safe_float(
        bbs.get("total_steel_kg")
    )

    boq_steel = safe_float(
        boq.get("steel_kg_source")
    )

    difference = abs(
        bbs_steel - boq_steel
    )

    if bbs_steel <= 0:

        steel_severity = "CRITICAL"
        steel_message = "BBS steel quantity unavailable."

    elif difference <= max(
        1.0,
        bbs_steel * 0.01,
    ):

        steel_severity = "PASS"
        steel_message = (
            "BBS and BOQ steel quantities synchronized."
        )

    else:

        steel_severity = "WARNING"
        steel_message = (
            "BBS and BOQ steel quantities differ."
        )

    checks.append({
        "severity": steel_severity,
        "category": "BBS-BOQ",
        "item": "STEEL_CONSISTENCY",
        "message": steel_message,
    })

    # Drawings
    sheet_count = len(
        drawings.get("sheets", [])
    )

    checks.append({
        "severity": "PASS"
        if sheet_count > 0
        else "CRITICAL",
        "category": "DRAWING",
        "item": "SHEETS",
        "message": (
            f"{sheet_count} structural drawing sheets available."
            if sheet_count > 0
            else "Structural drawing sheets missing."
        ),
    })

    # Materials
    concrete = safe_str(
        st.session_state["material_data"].get(
            "concrete_grade"
        )
    )

    steel = safe_str(
        st.session_state["material_data"].get(
            "steel_grade"
        )
    )

    material_pass = bool(
        concrete and steel
    )

    checks.append({
        "severity": "PASS"
        if material_pass
        else "WARNING",
        "category": "MATERIAL",
        "item": "GRADES",
        "message": (
            f"Concrete {concrete}, Steel {steel}."
            if material_pass
            else "Material grades incomplete."
        ),
    })

    critical = sum(
        1
        for c in checks
        if c.get("severity") == "CRITICAL"
    )

    warnings = sum(
        1
        for c in checks
        if c.get("severity") == "WARNING"
    )

    passed = sum(
        1
        for c in checks
        if c.get("severity") == "PASS"
    )

    if critical > 0:

        overall = "BLOCKED — CRITICAL ISSUES"

    elif warnings > 0:

        overall = "CONDITIONAL — REVIEW WARNINGS"

    else:

        overall = "PASS — NO AUTOMATED QA WARNINGS"

    result = {
        "checks": checks,
        "critical_count": critical,
        "warning_count": warnings,
        "pass_count": passed,
        "overall_status": overall,
        "timestamp": now_string(),
    }

    st.session_state["qa_model"] = result

    st.session_state["qa_history"].append({
        "timestamp": now_string(),
        "overall_status": overall,
        "critical_count": critical,
        "warning_count": warnings,
    })

    return result


# ============================================================
# FULL SYNCHRONIZATION
# ============================================================

def run_full_sync():

    ensure_project()

    logs = []

    grid = normalize_grid()
    logs.append(
        f"Grid synchronized: "
        f"{grid.get('x_count', 0)} X / "
        f"{grid.get('y_count', 0)} Y"
    )

    structural = generate_structural_model()
    logs.append(
        f"Structural model: "
        f"{structural.get('column_count', 0)} columns, "
        f"{structural.get('beam_count', 0)} beams, "
        f"{structural.get('slab_count', 0)} slabs"
    )

    loads = calculate_loads()
    logs.append(
        f"Loads calculated: DL="
        f"{loads.get('dead_load', 0)} kN/m2, "
        f"LL={loads.get('live_load', 0)} kN/m2"
    )

    calculate_beams()
    calculate_columns()
    logs.append("Beam and column screening completed.")

    foundation = calculate_foundation()
    logs.append(
        f"Foundation screening: "
        f"{foundation.get('footing_count', 0)} footings"
    )

    bbs = generate_bbs()
    logs.append(
        f"BBS generated: "
        f"{bbs.get('row_count', 0)} rows / "
        f"{bbs.get('total_steel_kg', 0)} kg"
    )

    boq = generate_boq()
    logs.append(
        f"BOQ generated: "
        f"{boq.get('item_count', 0)} items"
    )

    drawings = generate_drawing_model()
    logs.append(
        f"Drawing package: "
        f"{drawings.get('sheet_count', 0)} sheets"
    )

    qa = run_qa()
    logs.append(
        f"QA: {qa.get('overall_status')}"
    )

    st.session_state["sync_log"] = logs

    update_project_time()

    return {
        "grid": grid,
        "structural": structural,
        "loads": loads,
        "foundation": foundation,
        "bbs": bbs,
        "boq": boq,
        "drawings": drawings,
        "qa": qa,
    }


# ============================================================
# FINAL PACKAGE VALIDATION
# ============================================================

def validate_final_package():

    qa = ensure_dict(
        st.session_state.get("qa_model")
    )

    review = ensure_dict(
        st.session_state.get(
            "engineer_review_data"
        )
    )

    checks = []

    checks.append({
        "item": "QA Critical Issues",
        "pass": safe_int(
            qa.get("critical_count")
        ) == 0,
        "detail": (
            f"Critical = "
            f"{qa.get('critical_count', 0)}"
        ),
    })

    checks.append({
        "item": "Grid",
        "pass": (
            len(
                ensure_dict(
                    st.session_state.get(
                        "grid_model"
                    )
                ).get(
                    "x_coordinates",
                    [],
                )
            ) >= 2
            and
            len(
                ensure_dict(
                    st.session_state.get(
                        "grid_model"
                    )
                ).get(
                    "y_coordinates",
                    [],
                )
            ) >= 2
        ),
        "detail": "Minimum X/Y grid requirement",
    })

    checks.append({
        "item": "BBS",
        "pass": bool(
            ensure_list(
                ensure_dict(
                    st.session_state.get(
                        "bbs_model"
                    )
                ).get(
                    "rows",
                    [],
                )
            )
        ),
        "detail": "BBS rows available",
    })

    checks.append({
        "item": "BOQ",
        "pass": bool(
            ensure_list(
                ensure_dict(
                    st.session_state.get(
                        "boq_model"
                    ).get(
                        "items",
                        [],
                    )
                )
            )
        ),
        "detail": "BOQ items available",
    })

    checks.append({
        "item": "Drawing Sheets",
        "pass": bool(
            ensure_list(
                ensure_dict(
                    st.session_state.get(
                        "structural_drawing_model"
                    ).get(
                        "sheets",
                        [],
                    )
                )
            )
        ),
        "detail": "Drawing sheets available",
    })

    checks.append({
        "item": "Engineer Identity",
        "pass": bool(
            safe_str(
                review.get("engineer_name")
            ).strip()
            and
            safe_str(
                review.get("engineer_registration")
            ).strip()
        ),
        "detail": "Engineer name and registration",
    })

    checks.append({
        "item": "Engineer Checklist",
        "pass": all([
            safe_bool(
                review.get(
                    "approve_structural_model"
                )
            ),
            safe_bool(
                review.get(
                    "approve_bbs"
                )
            ),
            safe_bool(
                review.get(
                    "approve_boq"
                )
            ),
            safe_bool(
                review.get(
                    "approve_drawings"
                )
            ),
        ]),
        "detail": "All four review items checked",
    })

    all_pass = all(
        x["pass"]
        for x in checks
    )

    result = {
        "checks": checks,
        "valid": all_pass,
        "timestamp": now_string(),
    }

    st.session_state[
        "final_package_validation"
    ] = result

    return result


# ============================================================
# FINAL PACKAGE
# ============================================================

def build_final_package():

    validation = validate_final_package()

    project = current_project()

    package = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": now_string(),

        "status": (
            "PRELIMINARY — ENGINEER VERIFIED"
            if validation.get("valid")
            else "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
        ),

        "construction_status":
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION",

        "disclaimer": DISCLAIMER,

        "project": project,

        "grid": st.session_state.get(
            "grid_model",
            {},
        ),

        "structural_model": st.session_state.get(
            "structural_model",
            {},
        ),

        "loads": st.session_state.get(
            "load_model",
            {},
        ),

        "beam_design": st.session_state.get(
            "beam_design_model",
            {},
        ),

        "column_design": st.session_state.get(
            "column_design_model",
            {},
        ),

        "slab": st.session_state.get(
            "slab_model",
            {},
        ),

        "foundation": st.session_state.get(
            "foundation_model",
            {},
        ),

        "bbs": st.session_state.get(
            "bbs_model",
            {},
        ),

        "boq": st.session_state.get(
            "boq_model",
            {},
        ),

        "drawings": st.session_state.get(
            "structural_drawing_model",
            {},
        ),

        "qa": st.session_state.get(
            "qa_model",
            {},
        ),

        "engineer_review": st.session_state.get(
            "engineer_review_data",
            {},
        ),

        "approval_history": st.session_state.get(
            "approval_history",
            [],
        ),

        "revision_history": st.session_state.get(
            "revision_history",
            [],
        ),

        "source_files": st.session_state.get(
            "architecture_files",
            [],
        ),

        "validation": validation,
    }

    st.session_state[
        "final_package"
    ] = package

    return package


# ============================================================
# PDF
# ============================================================

def build_pdf():

    if not REPORTLAB_AVAILABLE:
        return None

    package = ensure_dict(
        st.session_state.get(
            "final_package"
        )
    )

    try:

        buffer = io.BytesIO()

        pdf = canvas.Canvas(
            buffer,
            pagesize=A4,
        )

        width, height = A4

        y = height - 40

        pdf.setFont(
            "Helvetica-Bold",
            16,
        )

        pdf.drawString(
            40,
            y,
            "RAZASTR - STRUCTURAL REPORT",
        )

        y -= 30

        pdf.setFont(
            "Helvetica",
            9,
        )

        lines = [
            f"Application: RAZASTR",
            f"Version: {APP_VERSION}",
            f"Generated: {now_string()}",
            "",
            "PRELIMINARY — ENGINEER VERIFICATION REQUIRED",
            "",
            "Project:",
            safe_str(
                ensure_dict(
                    package.get("project")
                ).get(
                    "name",
                    "Untitled",
                )
            ),
            "",
            "QA Status:",
            safe_str(
                ensure_dict(
                    package.get("qa")
                ).get(
                    "overall_status",
                    "N/A",
                )
            ),
            "",
            "Engineer:",
            safe_str(
                ensure_dict(
                    package.get("engineer_review")
                ).get(
                    "engineer_name",
                    "Pending",
                )
            ),
            "",
            "Registration:",
            safe_str(
                ensure_dict(
                    package.get("engineer_review")
                ).get(
                    "engineer_registration",
                    "Pending",
                )
            ),
            "",
            "Construction Status:",
            "NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION",
        ]

        for line in lines:

            if y < 50:

                pdf.showPage()
                y = height - 40

            pdf.drawString(
                40,
                y,
                line[:110],
            )

            y -= 15

        pdf.save()

        return buffer.getvalue()

    except Exception:
        return None


# ============================================================
# ZIP PACKAGE
# ============================================================

def build_zip():

    package = ensure_dict(
        st.session_state.get(
            "final_package"
        )
    )

    if not package:
        package = build_final_package()

    memory = io.BytesIO()

    with zipfile.ZipFile(
        memory,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as z:

        z.writestr(
            "RAZASTR_FINAL_PACKAGE.json",
            json.dumps(
                package,
                indent=2,
                default=str,
            ),
        )

        pdf_data = build_pdf()

        if pdf_data:
            z.writestr(
                "RAZASTR_STRUCTURAL_REPORT.pdf",
                pdf_data,
            )

        dxf_data = build_structural_dxf()

        if dxf_data:
            z.writestr(
                "RAZASTR_STRUCTURAL_DRAWING.dxf",
                dxf_data,
            )

        z.writestr(
            "DISCLAIMER.txt",
            DISCLAIMER,
        )

    return memory.getvalue()


# ============================================================
# SIDEBAR
# ============================================================

def render_sidebar():

    st.sidebar.title("🏗️ RAZASTR")

    st.sidebar.caption(
        APP_VERSION
    )

    st.sidebar.divider()

    projects = st.session_state["projects"]

    project_names = [
        p.get("name", "Unnamed")
        for p in projects
    ]

    if project_names:

        current = current_project()

        current_name = (
            current.get("name")
            if current
            else project_names[0]
        )

        selected = st.sidebar.selectbox(
            "CURRENT PROJECT",
            project_names,
            index=(
                project_names.index(
                    current_name
                )
                if current_name in project_names
                else 0
            ),
            key="build22_project_selector",
        )

        for project in projects:

            if project.get("name") == selected:
                st.session_state[
                    "current_project_id"
                ] = project.get("id")
                break

    with st.sidebar.expander(
        "NEW PROJECT",
        expanded=False,
    ):

        new_name = st.text_input(
            "Project Name",
            key="build22_new_project_name",
        )

        if st.button(
            "CREATE PROJECT",
            key="build22_create_project",
            width="stretch",
        ):

            create_project(new_name)
            st.rerun()

    st.sidebar.divider()

    if st.sidebar.button(
        "🔄 RUN FULL SYNCHRONIZATION",
        key="build22_full_sync",
        width="stretch",
    ):

        try:
            run_full_sync()
            st.sidebar.success(
                "Synchronization completed."
            )
        except Exception:
            st.session_state[
                "last_error"
            ] = traceback.format_exc()

            st.sidebar.error(
                "Synchronization failed."
            )

    if st.sidebar.button(
        "🧪 RUN FULL QA",
        key="build22_full_qa",
        width="stretch",
    ):

        try:
            run_qa()
            st.sidebar.success(
                "QA completed."
            )
        except Exception:
            st.session_state[
                "last_error"
            ] = traceback.format_exc()

            st.sidebar.error(
                "QA failed."
            )

    st.sidebar.divider()

    if st.sidebar.button(
        "♻️ RESET CURRENT DATA",
        key="build22_reset",
        width="stretch",
    ):

        reset_project_data()

        st.sidebar.success(
            "Current project data reset."
        )

    st.sidebar.divider()

    st.sidebar.caption(
        "PRELIMINARY ONLY — ENGINEER VERIFICATION REQUIRED"
    )


# ============================================================
# DASHBOARD
# ============================================================

def page_dashboard():

    st.title("🏗️ RAZASTR")

    st.subheader(
        "Structural Engineering Automation Platform"
    )

    st.warning(DISCLAIMER)

    project = current_project()

    if project:

        st.info(
            f"Current Project: **{project.get('name')}**"
        )

    else:

        st.info(
            "Create or select a project to begin."
        )

    qa = ensure_dict(
        st.session_state.get("qa_model")
    )

    structural = ensure_dict(
        st.session_state.get(
            "structural_model"
        )
    )

    bbs = ensure_dict(
        st.session_state.get("bbs_model")
    )

    boq = ensure_dict(
        st.session_state.get("boq_model")
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Columns",
        len(
            structural.get(
                "columns",
                [],
            )
        ),
    )

    c2.metric(
        "Beams",
        len(
            structural.get(
                "beams",
                [],
            )
        ),
    )

    c3.metric(
        "BBS Steel",
        f"{safe_float(bbs.get('total_steel_kg')):.1f} kg",
    )

    c4.metric(
        "QA Critical",
        safe_int(
            qa.get("critical_count")
        ),
    )

    st.divider()

    st.subheader("Workflow")

    st.markdown(
        """
**Architecture/DXF → Grid → Column → Beam → Slab → Loads → Design Screening → Foundation → BBS → BOQ → Drawings → QA → Engineer Review → Final Package**
"""
    )

    if qa:

        st.subheader("Latest QA")

        st.success(
            qa.get(
                "overall_status",
                "QA not run",
            )
        )


# ============================================================
# PROJECT PAGE
# ============================================================

def page_project():

    st.title("📁 Project")

    project = current_project()

    if not project:

        st.warning(
            "No project selected."
        )
        return

    st.write(
        f"**Project ID:** {project.get('id')}"
    )

    name = st.text_input(
        "Project Name",
        value=project.get(
            "name",
            "",
        ),
        key="build22_project_name",
    )

    if st.button(
        "SAVE PROJECT",
        key="build22_save_project",
    ):

        project["name"] = name
        update_project_time()

        st.success(
            "Project saved."
        )


# ============================================================
# ARCHITECTURE PAGE
# ============================================================

def page_architecture():

    st.title(
        "📐 Architecture / DXF"
    )

    st.info(
        "Upload architectural DXF. "
        "RAZASTR extracts available geometry only; "
        "it does not assume architectural intent."
    )

    uploaded = st.file_uploader(
        "UPLOAD DXF",
        type=["dxf"],
        key="build22_dxf_upload",
    )

    if uploaded:

        if st.button(
            "PROCESS DXF",
            key="build22_process_dxf",
        ):

            file_meta = save_uploaded_file(
                uploaded
            )

            if file_meta:

                st.session_state[
                    "architecture_files"
                ].append(file_meta)

                result = extract_dxf_geometry(
                    file_meta.get("path")
                )

                st.session_state[
                    "dxf_analysis_result"
                ] = result

                if result.get("available"):

                    st.success(
                        f"DXF processed: "
                        f"{result.get('entity_count', 0)} entities"
                    )

                else:

                    st.error(
                        result.get(
                            "error",
                            "DXF processing failed.",
                        )
                    )

    dxf = ensure_dict(
        st.session_state.get(
            "dxf_analysis_result"
        )
    )

    if dxf:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Entities",
            dxf.get("entity_count", 0),
        )

        c2.metric(
            "X Coordinates",
            len(
                dxf.get(
                    "x_coordinates",
                    [],
                )
            ),
        )

        c3.metric(
            "Y Coordinates",
            len(
                dxf.get(
                    "y_coordinates",
                    [],
                )
            ),
        )

        st.subheader(
            "Detected Geometry"
        )

        st.write(
            "X:",
            dxf.get(
                "x_coordinates",
                [],
            ),
        )

        st.write(
            "Y:",
            dxf.get(
                "y_coordinates",
                [],
            ),
        )


# ============================================================
# GRID & SLAB
# ============================================================

def page_grid_slab():

    st.title(
        "📏 Grid & Slab"
    )

    if st.button(
        "GENERATE / SYNC GRID",
        key="build22_generate_grid",
    ):

        normalize_grid()
        generate_slab_model()

        st.success(
            "Grid and slab synchronized."
        )

    grid = ensure_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    slab = ensure_dict(
        st.session_state.get(
            "slab_model"
        )
    )

    if grid:

        st.subheader("Grid")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "X Lines",
            grid.get("x_count", 0),
        )

        c2.metric(
            "Y Lines",
            grid.get("y_count", 0),
        )

        c3.metric(
            "Source",
            grid.get(
                "source",
                "N/A",
            ),
        )

        st.write(
            "X Coordinates:",
            grid.get(
                "x_coordinates",
                [],
            ),
        )

        st.write(
            "Y Coordinates:",
            grid.get(
                "y_coordinates",
                [],
            ),
        )

    if slab:

        st.subheader("Slab")

        st.write(
            "Classification:",
            slab.get(
                "classification",
                "UNCLASSIFIED",
            ),
        )

        st.dataframe(
            slab.get(
                "panels",
                [],
            ),
            width="stretch",
        )


# ============================================================
# STRUCTURAL MODEL
# ============================================================

def page_structural():

    st.title(
        "🏢 Structural Model"
    )

    if st.button(
        "GENERATE PRELIMINARY MODEL",
        key="build22_generate_model",
    ):

        generate_structural_model()
        calculate_loads()
        calculate_beams()
        calculate_columns()

        st.success(
            "Structural model generated."
        )

    model = ensure_dict(
        st.session_state.get(
            "structural_model"
        )
    )

    if not model:
        st.info(
            "No structural model yet."
        )
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Columns",
        model.get(
            "column_count",
            0,
        ),
    )

    c2.metric(
        "Beams",
        model.get(
            "beam_count",
            0,
        ),
    )

    c3.metric(
        "Slabs",
        model.get(
            "slab_count",
            0,
        ),
    )

    tab1, tab2, tab3 = st.tabs(
        [
            "Columns",
            "Beams",
            "Slabs",
        ]
    )

    with tab1:

        st.dataframe(
            model.get(
                "columns",
                [],
            ),
            width="stretch",
        )

    with tab2:

        st.dataframe(
            model.get(
                "beams",
                [],
            ),
            width="stretch",
        )

    with tab3:

        st.dataframe(
            model.get(
                "slabs",
                [],
            ),
            width="stretch",
        )


# ============================================================
# DESIGN PAGE
# ============================================================

def page_design():

    st.title(
        "🧮 Design / Calculation"
    )

    st.subheader(
        "Preliminary Design Inputs"
    )

    inp = st.session_state[
        "design_inputs"
    ]

    c1, c2, c3 = st.columns(3)

    with c1:

        inp["floor_finish_load"] = st.number_input(
            "Floor Finish kN/m²",
            value=safe_float(
                inp.get("floor_finish_load"),
                1.0,
            ),
            key="build22_floor_finish",
        )

        inp["ceiling_services_load"] = st.number_input(
            "Ceiling / Services kN/m²",
            value=safe_float(
                inp.get("ceiling_services_load"),
                0.25,
            ),
            key="build22_ceiling",
        )

        inp["live_load"] = st.number_input(
            "Live Load kN/m²",
            value=safe_float(
                inp.get("live_load"),
                2.0,
            ),
            key="build22_live",
        )

    with c2:

        inp["cover_slab_thickness"] = st.number_input(
            "Slab Thickness m",
            value=safe_float(
                inp.get("cover_slab_thickness"),
                0.125,
            ),
            min_value=0.05,
            max_value=1.0,
            key="build22_slab_thickness",
        )

        inp["beam_width"] = st.number_input(
            "Beam Width m",
            value=safe_float(
                inp.get("beam_width"),
                0.23,
            ),
            key="build22_beam_width",
        )

        inp["beam_depth"] = st.number_input(
            "Beam Depth m",
            value=safe_float(
                inp.get("beam_depth"),
                0.45,
            ),
            key="build22_beam_depth",
        )

    with c3:

        inp["column_width"] = st.number_input(
            "Column Width m",
            value=safe_float(
                inp.get("column_width"),
                0.30,
            ),
            key="build22_column_width",
        )

        inp["column_depth"] = st.number_input(
            "Column Depth m",
            value=safe_float(
                inp.get("column_depth"),
                0.30,
            ),
            key="build22_column_depth",
        )

        inp["number_of_floors"] = st.number_input(
            "Number of Floors",
            value=safe_int(
                inp.get("number_of_floors"),
                2,
            ),
            min_value=1,
            max_value=50,
            key="build22_floor_count",
        )

    if st.button(
        "CALCULATE LOADS",
        key="build22_calculate_loads",
    ):

        result = calculate_loads()

        st.success(
            "Loads calculated."
        )

        st.dataframe(
            [
                {
                    "Parameter": k,
                    "Value": v,
                }
                for k, v in result.items()
            ],
            width="stretch",
        )

    loads = ensure_dict(
        st.session_state.get(
            "load_model"
        )
    )

    if loads:

        st.subheader(
            "Load Summary"
        )

        st.metric(
            "Dead Load",
            f"{safe_float(loads.get('dead_load')):.3f} kN/m²",
        )

        st.metric(
            "Service Load",
            f"{safe_float(loads.get('service_load')):.3f} kN/m²",
        )

        st.metric(
            "Factored",
            f"{safe_float(loads.get('factored_gravity_load')):.3f} kN/m²",
        )

    beam_design = ensure_dict(
        st.session_state.get(
            "beam_design_model"
        )
    )

    if beam_design:

        st.subheader(
            "Beam Screening"
        )

        st.dataframe(
            beam_design.get(
                "beams",
                [],
            ),
            width="stretch",
        )

    column_design = ensure_dict(
        st.session_state.get(
            "column_design_model"
        )
    )

    if column_design:

        st.subheader(
            "Column Screening"
        )

        st.dataframe(
            column_design.get(
                "columns",
                [],
            ),
            width="stretch",
        )


# ============================================================
# BBS & BOQ
# ============================================================

def page_bbs_boq():

    st.title(
        "🔩 BBS & BOQ"
    )

    if st.button(
        "GENERATE BBS + BOQ",
        key="build22_generate_bbs_boq",
    ):

        if not st.session_state.get(
            "structural_model"
        ):
            generate_structural_model()

        calculate_columns()
        calculate_foundation()
        generate_bbs()
        generate_boq()

        st.success(
            "BBS and BOQ generated."
        )

    bbs = ensure_dict(
        st.session_state.get(
            "bbs_model"
        )
    )

    boq = ensure_dict(
        st.session_state.get(
            "boq_model"
        )
    )

    tab1, tab2 = st.tabs(
        [
            "BBS",
            "BOQ",
        ]
    )

    with tab1:

        if bbs:

            st.metric(
                "Total Steel",
                f"{safe_float(bbs.get('total_steel_kg')):.2f} kg",
            )

            st.dataframe(
                bbs.get(
                    "rows",
                    [],
                ),
                width="stretch",
            )

        else:

            st.info(
                "BBS not generated."
            )

    with tab2:

        if boq:

            st.metric(
                "Estimated BOQ Amount",
                f"₹ {safe_float(boq.get('total_amount')):,.2f}",
            )

            st.dataframe(
                boq.get(
                    "items",
                    [],
                ),
                width="stretch",
            )

        else:

            st.info(
                "BOQ not generated."
            )


# ============================================================
# DRAWINGS
# ============================================================

def page_drawings():

    st.title(
        "📄 Structural Drawings"
    )

    if st.button(
        "GENERATE DRAWING PACKAGE",
        key="build22_generate_drawings",
    ):

        if not st.session_state.get(
            "structural_model"
        ):
            generate_structural_model()

        calculate_columns()
        calculate_foundation()
        generate_drawing_model()

        st.success(
            "Drawing package generated."
        )

    drawings = ensure_dict(
        st.session_state.get(
            "structural_drawing_model"
        )
    )

    if drawings:

        st.dataframe(
            drawings.get(
                "sheets",
                [],
            ),
            width="stretch",
        )

        if st.button(
            "GENERATE STRUCTURAL DXF",
            key="build22_generate_dxf",
        ):

            dxf = build_structural_dxf()

            if dxf:

                st.session_state[
                    "generated_files"
                ]["dxf"] = dxf

                st.download_button(
                    "DOWNLOAD STRUCTURAL DXF",
                    data=dxf,
                    file_name="RAZASTR_STRUCTURAL_DRAWING.dxf",
                    mime="application/dxf",
                    key="build22_download_dxf",
                )

            else:

                st.warning(
                    "DXF export unavailable. "
                    "Check ezdxf installation."
                )


# ============================================================
# FOUNDATION
# ============================================================

def page_foundation():

    st.title(
        "🧱 Foundation"
    )

    inp = st.session_state[
        "foundation_inputs"
    ]

    c1, c2 = st.columns(2)

    with c1:

        inp["sbc"] = st.number_input(
            "SBC kN/m²",
            value=safe_float(
                inp.get("sbc"),
                150,
            ),
            min_value=1.0,
            key="build22_sbc",
        )

        inp["foundation_depth"] = st.number_input(
            "Foundation Depth m",
            value=safe_float(
                inp.get("foundation_depth"),
                1.5,
            ),
            min_value=0.1,
            key="build22_foundation_depth",
        )

        inp["initial_thickness"] = st.number_input(
            "Initial Footing Thickness m",
            value=safe_float(
                inp.get("initial_thickness"),
                0.45,
            ),
            min_value=0.15,
            key="build22_foundation_thickness",
        )

    with c2:

        inp["min_footing_size"] = st.number_input(
            "Minimum Footing Size m",
            value=safe_float(
                inp.get("min_footing_size"),
                1.0,
            ),
            key="build22_min_footing",
        )

        inp["max_footing_size"] = st.number_input(
            "Maximum Footing Size m",
            value=safe_float(
                inp.get("max_footing_size"),
                3.5,
            ),
            key="build22_max_footing",
        )

    if st.button(
        "CALCULATE FOUNDATION",
        key="build22_calculate_foundation",
    ):

        if not st.session_state.get(
            "column_design_model"
        ):
            calculate_columns()

        result = calculate_foundation()

        st.success(
            "Foundation screening completed."
        )

        st.dataframe(
            result.get(
                "footings",
                [],
            ),
            width="stretch",
        )

    model = ensure_dict(
        st.session_state.get(
            "foundation_model"
        )
    )

    if model:

        st.metric(
            "Footings",
            model.get(
                "footing_count",
                0,
            ),
        )

        st.dataframe(
            model.get(
                "footings",
                [],
            ),
            width="stretch",
        )


# ============================================================
# QA PAGE
# ============================================================

def page_qa():

    st.title(
        "🧪 Structural QA"
    )

    if st.button(
        "RUN STRUCTURAL QA",
        key="build22_run_qa",
    ):

        try:

            result = run_qa()

            if result.get(
                "critical_count",
                0,
            ) == 0:

                st.success(
                    result.get(
                        "overall_status"
                    )
                )

            else:

                st.error(
                    result.get(
                        "overall_status"
                    )
                )

        except Exception:

            st.error(
                "QA runtime error."
            )

            st.code(
                traceback.format_exc()
            )

    qa = ensure_dict(
        st.session_state.get(
            "qa_model"
        )
    )

    if not qa:

        st.info(
            "QA has not been run."
        )
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "PASS",
        qa.get(
            "pass_count",
            0,
        ),
    )

    c2.metric(
        "WARNING",
        qa.get(
            "warning_count",
            0,
        ),
    )

    c3.metric(
        "CRITICAL",
        qa.get(
            "critical_count",
            0,
        ),
    )

    st.subheader(
        qa.get(
            "overall_status",
            "N/A",
        )
    )

    st.dataframe(
        qa.get(
            "checks",
            [],
        ),
        width="stretch",
    )


# ============================================================
# ENGINEER APPROVAL
# ============================================================

def page_engineer():

    st.title(
        "👷 Engineer Review & Approval Gate"
    )

    review = st.session_state[
        "engineer_review_data"
    ]

    name = st.text_input(
        "Engineer Name",
        value=safe_str(
            review.get(
                "engineer_name"
            )
        ),
        key="build22_engineer_name",
    )

    registration = st.text_input(
        "Engineer Registration",
        value=safe_str(
            review.get(
                "engineer_registration"
            )
        ),
        key="build22_engineer_registration",
    )

    remarks = st.text_area(
        "Review Remarks",
        value=safe_str(
            review.get(
                "remarks"
            )
        ),
        key="build22_engineer_remarks",
    )

    review["engineer_name"] = name
    review["engineer_registration"] = registration
    review["remarks"] = remarks

    st.subheader(
        "Engineer Checklist"
    )

    review[
        "approve_structural_model"
    ] = st.checkbox(
        "Structural Model Reviewed",
        value=safe_bool(
            review.get(
                "approve_structural_model"
            )
        ),
        key="build22_approve_structural",
    )

    review[
        "approve_bbs"
    ] = st.checkbox(
        "BBS Reviewed",
        value=safe_bool(
            review.get(
                "approve_bbs"
            )
        ),
        key="build22_approve_bbs",
    )

    review[
        "approve_boq"
    ] = st.checkbox(
        "BOQ Reviewed",
        value=safe_bool(
            review.get(
                "approve_boq"
            )
        ),
        key="build22_approve_boq",
    )

    review[
        "approve_drawings"
    ] = st.checkbox(
        "Drawings Reviewed",
        value=safe_bool(
            review.get(
                "approve_drawings"
            )
        ),
        key="build22_approve_drawings",
    )

    st.subheader(
        "Revision Reason"
    )

    revision_reason = st.text_input(
        "Reason for Revision",
        key="build22_revision_reason",
    )

    c1, c2 = st.columns(2)

    with c1:

        if st.button(
            "SAVE REVIEW",
            key="build22_save_review",
        ):

            review["review_date"] = (
                datetime.now().strftime(
                    "%Y-%m-%d"
                )
            )

            review["status"] = (
                "Reviewed - Approved for Further Documentation"
                if all([
                    review.get(
                        "approve_structural_model"
                    ),
                    review.get(
                        "approve_bbs"
                    ),
                    review.get(
                        "approve_boq"
                    ),
                    review.get(
                        "approve_drawings"
                    ),
                ])
                else
                "Reviewed - Revisions Required"
            )

            st.session_state[
                "engineer_review_data"
            ] = review

            st.session_state[
                "approval_history"
            ].append({
                "timestamp": now_string(),
                "engineer": name,
                "registration": registration,
                "status": review["status"],
                "remarks": remarks,
            })

            st.success(
                "Engineer review saved."
            )

    with c2:

        if st.button(
            "CREATE REVISION",
            key="build22_create_revision",
        ):

            reason = revision_reason.strip()

            if not reason:

                st.warning(
                    "Enter revision reason first."
                )

            else:

                st.session_state[
                    "revision_history"
                ].append({
                    "timestamp": now_string(),
                    "reason": reason,
                    "engineer": name,
                })

                review[
                    "status"
                ] = "Reviewed - Revisions Required"

                st.success(
                    "Revision recorded."
                )


# ============================================================
# FINAL PACKAGE PAGE
# ============================================================

def page_final_package():

    st.title(
        "📦 Final Package"
    )

    st.warning(
        "Final package is NEVER automatic construction approval."
    )

    if st.button(
        "VALIDATE FINAL PACKAGE",
        key="build22_validate_package",
    ):

        result = validate_final_package()

        if result.get("valid"):

            st.success(
                "FINAL PACKAGE VALIDATION PASSED"
            )

        else:

            st.error(
                "FINAL PACKAGE VALIDATION FAILED"
            )

    validation = ensure_dict(
        st.session_state.get(
            "final_package_validation"
        )
    )

    if validation:

        st.dataframe(
            validation.get(
                "checks",
                [],
            ),
            width="stretch",
        )

    if st.button(
        "BUILD FINAL PACKAGE",
        key="build22_build_package",
    ):

        package = build_final_package()

        st.success(
            "Final package generated."
        )

        st.json({
            "status": package.get(
                "status"
            ),
            "construction_status":
                package.get(
                    "construction_status"
                ),
            "version":
                package.get(
                    "version"
                ),
        })

    package = ensure_dict(
        st.session_state.get(
            "final_package"
        )
    )

    if package:

        json_data = json.dumps(
            package,
            indent=2,
            default=str,
        ).encode("utf-8")

        st.download_button(
            "DOWNLOAD FINAL JSON",
            data=json_data,
            file_name="RAZASTR_FINAL_PACKAGE.json",
            mime="application/json",
            key="build22_download_json",
        )

        pdf_data = build_pdf()

        if pdf_data:

            st.download_button(
                "DOWNLOAD FINAL PDF",
                data=pdf_data,
                file_name="RAZASTR_STRUCTURAL_REPORT.pdf",
                mime="application/pdf",
                key="build22_download_pdf",
            )

        zip_data = build_zip()

        st.download_button(
            "DOWNLOAD COMPLETE ZIP PACKAGE",
            data=zip_data,
            file_name="RAZASTR_FINAL_PACKAGE.zip",
            mime="application/zip",
            key="build22_download_zip",
        )


# ============================================================
# REPORT
# ============================================================

def page_report():

    st.title(
        "📋 Report"
    )

    package = ensure_dict(
        st.session_state.get(
            "final_package"
        )
    )

    qa = ensure_dict(
        st.session_state.get(
            "qa_model"
        )
    )

    review = ensure_dict(
        st.session_state.get(
            "engineer_review_data"
        )
    )

    if not package:

        st.info(
            "Build Final Package first."
        )

    st.markdown(
        f"""
## RAZASTR Structural Engineering Report

**Version:** {APP_VERSION}

**Project:** {safe_str(ensure_dict(current_project()).get("name", "N/A"))}

**QA Status:** {safe_str(qa.get("overall_status", "NOT RUN"))}

**Engineer:** {safe_str(review.get("engineer_name", "Pending"))}

**Registration:** {safe_str(review.get("engineer_registration", "Pending"))}

### Mandatory Status

**PRELIMINARY — ENGINEER VERIFICATION REQUIRED**

**NOT AUTOMATICALLY APPROVED FOR CONSTRUCTION**
"""
    )

    if qa:

        st.subheader(
            "QA Summary"
        )

        st.write(
            f"PASS: {qa.get('pass_count', 0)}"
        )

        st.write(
            f"WARNING: {qa.get('warning_count', 0)}"
        )

        st.write(
            f"CRITICAL: {qa.get('critical_count', 0)}"
        )


# ============================================================
# ABOUT
# ============================================================

def page_about():

    st.title(
        "ℹ️ About RAZASTR"
    )

    st.markdown(
        f"""
### {APP_VERSION}

RAZASTR is a preliminary structural engineering workflow platform.

### Workflow

Architecture Plan  
↓  
Geometry / DXF  
↓  
Grid  
↓  
Columns  
↓  
Beams  
↓  
Slabs  
↓  
Loads  
↓  
Preliminary Design Screening  
↓  
Foundation  
↓  
BBS  
↓  
BOQ  
↓  
Structural Drawings  
↓  
QA  
↓  
Engineer Review  
↓  
Final Documentation

### Important

This application does **not** replace a qualified structural engineer.

All structural calculations, assumptions, dimensions, reinforcement, drawings,
loads, soil parameters, code compliance and construction decisions require
independent professional verification.
"""
    )

    st.info(
        f"ezdxf available: {EZDXF_AVAILABLE}"
    )

    st.info(
        f"ReportLab available: {REPORTLAB_AVAILABLE}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    ensure_project()

    render_sidebar()

    pages = [
        "Dashboard",
        "Project",
        "Architecture / DXF",
        "Grid & Slab",
        "Structural Model",
        "Design / Calculation",
        "Foundation",
        "BBS & BOQ",
        "Structural Drawings",
        "Structural QA",
        "Engineer Review",
        "Final Package",
        "Report",
        "About",
    ]

    page = st.sidebar.radio(
        "NAVIGATION",
        pages,
        key="build22_navigation",
    )

    if page == "Dashboard":
        page_dashboard()

    elif page == "Project":
        page_project()

    elif page == "Architecture / DXF":
        page_architecture()

    elif page == "Grid & Slab":
        page_grid_slab()

    elif page == "Structural Model":
        page_structural()

    elif page == "Design / Calculation":
        page_design()

    elif page == "Foundation":
        page_foundation()

    elif page == "BBS & BOQ":
        page_bbs_boq()

    elif page == "Structural Drawings":
        page_drawings()

    elif page == "Structural QA":
        page_qa()

    elif page == "Engineer Review":
        page_engineer()

    elif page == "Final Package":
        page_final_package()

    elif page == "Report":
        page_report()

    elif page == "About":
        page_about()


# ============================================================
# RUNTIME ERROR HANDLER
# ============================================================

try:

    main()

except Exception as exc:

    st.session_state[
        "last_error"
    ] = traceback.format_exc()

    st.error(
        "RAZASTR RUNTIME ERROR"
    )

    st.warning(
        "The application reached the runtime error handler. "
        "The exact traceback is shown below."
    )

    with st.expander(
        "TECHNICAL TRACEBACK",
        expanded=True,
    ):

        st.code(
            traceback.format_exc(),
            language="text",
        )
