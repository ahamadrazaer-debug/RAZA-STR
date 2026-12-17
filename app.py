import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import csv
import io

# =========================================================
# RAZASTR
# BUILD 19 - ENGINEER APPROVAL GATE
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

APP_VERSION = "BUILD 19 - ENGINEER APPROVAL GATE"

WARNING_TEXT = "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"

FINAL_WARNING = (
    "THIS PACKAGE IS NOT CONSTRUCTION APPROVAL. FINAL STRUCTURAL DESIGN, "
    "DRAWINGS, BBS, BOQ, LOADS, ANALYSIS, CODE COMPLIANCE AND SITE CONDITIONS "
    "MUST BE VERIFIED AND APPROVED BY A QUALIFIED STRUCTURAL ENGINEER."
)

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

DEFAULT_ENGINEER_APPROVAL = {
    "engineer_name": "",
    "registration_no": "",
    "organization": "",
    "review_date": datetime.now().strftime("%Y-%m-%d"),
    "approval_status": "Pending Engineer Approval",

    "structural_model_reviewed": False,
    "analysis_reviewed": False,
    "design_reviewed": False,
    "drawings_reviewed": False,
    "bbs_reviewed": False,
    "boq_reviewed": False,
    "soil_site_reviewed": False,
    "code_compliance_reviewed": False,

    "critical_issues_closed": False,
    "warnings_reviewed": False,
    "final_declaration": False,

    "remarks": "",
}

# =========================================================
# SESSION STATE
# =========================================================

def init_state():
    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": {},
        "soil_data": {},

        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),

        "bbs_inputs": DEFAULT_BBS_INPUTS.copy(),
        "boq_inputs": DEFAULT_BOQ_INPUTS.copy(),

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

        "bbs_model": None,
        "boq_model": None,

        "qa_model": None,
        "qa_history": [],

        "engineer_review_data": DEFAULT_ENGINEER_APPROVAL.copy(),
        "engineer_review_history": [],

        "final_package": None,
        "final_package_locked": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():
    if not isinstance(st.session_state.get("projects"), list):
        st.session_state.projects = []

    cleaned_projects = []
    for p in st.session_state.projects:
        if isinstance(p, dict):
            cleaned_projects.append(p)
    st.session_state.projects = cleaned_projects

    if st.session_state.current_project is not None:
        if not isinstance(st.session_state.current_project, dict):
            st.session_state.current_project = None

    files = st.session_state.get("architecture_files", [])
    if not isinstance(files, list):
        files = []

    cleaned_files = []
    for item in files:
        if isinstance(item, dict):
            cleaned_files.append(item)

    st.session_state.architecture_files = cleaned_files


init_state()
sanitize_state()

# =========================================================
# HELPERS
# =========================================================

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


def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_current_project():
    project = st.session_state.get("current_project")

    if isinstance(project, dict):
        return project

    projects = st.session_state.get("projects", [])

    if projects and isinstance(projects[0], dict):
        st.session_state.current_project = projects[0]
        return projects[0]

    return None


def create_project(name):
    project = {
        "id": f"PRJ-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": name,
        "created_at": now_string(),
        "status": "PRELIMINARY",
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project

    return project


def model_list(model, key):
    if not isinstance(model, dict):
        return []

    value = model.get(key, [])

    if isinstance(value, list):
        return value

    return []


def model_count(model, key):
    return len(model_list(model, key))


def steel_weight_per_m(diameter_mm):
    d = safe_float(diameter_mm)
    return (d * d) / 162.0


def ensure_project():
    project = get_current_project()

    if project is None:
        project = create_project("RAZASTR PROJECT")

    return project


# =========================================================
# PROJECT ENGINE
# =========================================================

def page_project():

    st.header("📁 Project")

    project = get_current_project()

    if project:
        st.success(
            f"Current Project: {project.get('name', 'Unnamed')} "
            f"| ID: {project.get('id', '-')}"
        )

    name = st.text_input(
        "Project Name",
        value=project.get("name", "") if project else "",
        key="build19_project_name",
    )

    if st.button(
        "CREATE / UPDATE PROJECT",
        key="build19_create_project",
        width="stretch",
    ):
        if not name.strip():
            st.error("Project name required.")
        elif project:
            project["name"] = name.strip()
            st.session_state.current_project = project
            st.success("Project updated.")
        else:
            create_project(name.strip())
            st.success("Project created.")

    st.divider()

    if st.session_state.projects:
        st.subheader("Projects")

        for p in st.session_state.projects:
            st.write(
                f"**{p.get('name', '-')}** | "
                f"{p.get('id', '-')} | "
                f"{p.get('status', '-')}"
            )


# =========================================================
# MATERIAL / SOIL
# =========================================================

def page_material_soil():

    st.header("🧱 Material & Soil")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Material")

        concrete = st.selectbox(
            "Concrete Grade",
            ["M20", "M25", "M30", "M35", "M40"],
            index=1,
            key="build19_concrete_grade",
        )

        steel = st.selectbox(
            "Steel Grade",
            ["Fe415", "Fe500", "Fe550"],
            index=1,
            key="build19_steel_grade",
        )

        st.session_state.material_data = {
            "concrete_grade": concrete,
            "steel_grade": steel,
        }

    with col2:
        st.subheader("Soil")

        sbc = st.number_input(
            "Safe Bearing Capacity (kN/m²)",
            min_value=50.0,
            max_value=1000.0,
            value=safe_float(
                st.session_state.foundation_inputs.get("sbc", 150)
            ),
            step=10.0,
            key="build19_sbc",
        )

        st.session_state.soil_data = {
            "sbc": sbc,
        }

        st.session_state.foundation_inputs["sbc"] = sbc


# =========================================================
# ARCHITECTURE UPLOAD
# =========================================================

def page_architecture():

    st.header("🏠 Architecture Plan")

    st.warning(WARNING_TEXT)

    uploaded = st.file_uploader(
        "Upload Architecture Plan",
        type=["dxf", "dwg", "pdf", "png", "jpg", "jpeg"],
        key="build19_architecture_upload",
    )

    if uploaded is not None:

        suffix = os.path.splitext(uploaded.name)[1]

        try:
            fd, path = tempfile.mkstemp(
                suffix=suffix,
                prefix="razastr_",
            )

            with os.fdopen(fd, "wb") as f:
                f.write(uploaded.getbuffer())

            metadata = {
                "name": uploaded.name,
                "size": uploaded.size,
                "type": uploaded.type,
                "temp_path": path,
                "uploaded_at": now_string(),
            }

            st.session_state.architecture_files.append(metadata)

            st.success(
                f"Uploaded successfully: {uploaded.name}"
            )

        except Exception as exc:
            st.error(f"Upload failed: {exc}")

    if st.session_state.architecture_files:
        st.subheader("Uploaded Files")

        for item in st.session_state.architecture_files:
            st.write(
                f"• {item.get('name', '-')}"
                f" | {item.get('type', '-')}"
                f" | {item.get('size', 0)} bytes"
            )


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def ensure_structural_model():

    if isinstance(st.session_state.structural_model, dict):
        return st.session_state.structural_model

    st.session_state.structural_model = {
        "building_type": "RC Framed Building",
        "number_of_floors": safe_int(
            st.session_state.design_inputs.get(
                "number_of_floors", 2
            ),
            2,
        ),
        "levels": [
            {
                "level": "GROUND",
                "elevation": 0.0,
            }
        ],
        "status": "PRELIMINARY",
    }

    return st.session_state.structural_model


def page_structural_model():

    st.header("🏗️ Structural Model")

    model = ensure_structural_model()

    st.json(model)


# =========================================================
# GRID ENGINE
# =========================================================

def ensure_grid_model():

    if isinstance(st.session_state.grid_model, dict):
        return st.session_state.grid_model

    spacing_x = [4.0, 4.0, 4.0]
    spacing_y = [4.0, 4.0]

    grid_x = []
    grid_y = []

    x = 0.0

    for i, spacing in enumerate(spacing_x):
        grid_x.append({
            "label": grid_label(i),
            "coordinate": round(x, 3),
        })
        x += spacing

    grid_x.append({
        "label": grid_label(len(spacing_x)),
        "coordinate": round(x, 3),
    })

    for i in range(len(spacing_y) + 1):
        y = sum(spacing_y[:i])

        grid_y.append({
            "label": str(i + 1),
            "coordinate": round(y, 3),
        })

    grid_lines = []

    for gx in grid_x:
        grid_lines.append({
            "direction": "X",
            "label": gx["label"],
            "coordinate": gx["coordinate"],
        })

    for gy in grid_y:
        grid_lines.append({
            "direction": "Y",
            "label": gy["label"],
            "coordinate": gy["coordinate"],
        })

    st.session_state.grid_model = {
        "grid_x": grid_x,
        "grid_y": grid_y,
        "grid_lines": grid_lines,
        "status": "PRELIMINARY",
    }

    return st.session_state.grid_model


def page_grid():

    st.header("📐 Grid Engine")

    model = ensure_grid_model()

    st.subheader("Grid X")

    if model.get("grid_x"):
        st.dataframe(
            model["grid_x"],
            width="stretch",
        )

    st.subheader("Grid Y")

    if model.get("grid_y"):
        st.dataframe(
            model["grid_y"],
            width="stretch",
        )


# =========================================================
# COLUMN ENGINE
# =========================================================

def ensure_column_model():

    if isinstance(st.session_state.column_model, dict):
        return st.session_state.column_model

    grid = ensure_grid_model()

    columns = []

    for gx in grid.get("grid_x", []):
        for gy in grid.get("grid_y", []):

            columns.append({
                "id": f"C-{gx['label']}{gy['label']}",
                "grid": f"{gx['label']}-{gy['label']}",
                "x": gx["coordinate"],
                "y": gy["coordinate"],
                "size": "300x300 mm",
                "status": "PRELIMINARY",
            })

    st.session_state.column_model = {
        "columns": columns,
        "count": len(columns),
        "status": "PRELIMINARY",
    }

    return st.session_state.column_model


def page_columns():

    st.header("🧱 Column Engine")

    model = ensure_column_model()

    st.metric(
        "Column Count",
        len(model.get("columns", [])),
    )

    if model.get("columns"):
        st.dataframe(
            model["columns"],
            width="stretch",
        )


# =========================================================
# BEAM ENGINE
# =========================================================

def ensure_beam_model():

    if isinstance(st.session_state.beam_model, dict):
        return st.session_state.beam_model

    grid = ensure_grid_model()

    beams = []

    grid_x = grid.get("grid_x", [])
    grid_y = grid.get("grid_y", [])

    for gy in grid_y:
        for i in range(len(grid_x) - 1):

            a = grid_x[i]
            b = grid_x[i + 1]

            beams.append({
                "id": f"B-X-{a['label']}{gy['label']}",
                "direction": "X",
                "start_grid": f"{a['label']}-{gy['label']}",
                "end_grid": f"{b['label']}-{gy['label']}",
                "span": round(
                    b["coordinate"] - a["coordinate"],
                    3,
                ),
                "width": 0.23,
                "depth": 0.45,
                "status": "PRELIMINARY",
            })

    for gx in grid_x:
        for i in range(len(grid_y) - 1):

            a = grid_y[i]
            b = grid_y[i + 1]

            beams.append({
                "id": f"B-Y-{gx['label']}{a['label']}",
                "direction": "Y",
                "start_grid": f"{gx['label']}-{a['label']}",
                "end_grid": f"{gx['label']}-{b['label']}",
                "span": round(
                    b["coordinate"] - a["coordinate"],
                    3,
                ),
                "width": 0.23,
                "depth": 0.45,
                "status": "PRELIMINARY",
            })

    st.session_state.beam_model = {
        "beams": beams,
        "count": len(beams),
        "status": "PRELIMINARY",
    }

    return st.session_state.beam_model


def page_beams():

    st.header("🏗️ Beam Engine")

    model = ensure_beam_model()

    st.metric(
        "Beam Count",
        len(model.get("beams", [])),
    )

    if model.get("beams"):
        st.dataframe(
            model["beams"],
            width="stretch",
        )


# =========================================================
# LOAD / SLAB / DESIGN
# =========================================================

def ensure_load_model():

    if isinstance(st.session_state.load_model, dict):
        return st.session_state.load_model

    d = st.session_state.design_inputs

    slab_self_weight = (
        safe_float(d.get("cover_slab_thickness", 0.125))
        * safe_float(d.get("unit_weight_rc", 25))
    )

    dl = (
        slab_self_weight
        + safe_float(d.get("floor_finish_load", 1))
        + safe_float(d.get("ceiling_services_load", 0.25))
    )

    ll = safe_float(d.get("live_load", 2))

    st.session_state.load_model = {
        "slab_self_weight": slab_self_weight,
        "dead_load": dl,
        "live_load": ll,
        "service_load": dl + ll,
        "factored_gravity_load": 1.5 * (dl + ll),
        "status": "PRELIMINARY",
    }

    return st.session_state.load_model


def ensure_slab_model():

    if isinstance(st.session_state.slab_model, dict):
        return st.session_state.slab_model

    grid = ensure_grid_model()

    xs = grid.get("grid_x", [])
    ys = grid.get("grid_y", [])

    spans_x = []

    for i in range(len(xs) - 1):
        spans_x.append(
            xs[i + 1]["coordinate"]
            - xs[i]["coordinate"]
        )

    spans_y = []

    for i in range(len(ys) - 1):
        spans_y.append(
            ys[i + 1]["coordinate"]
            - ys[i]["coordinate"]
        )

    lx = max(spans_x) if spans_x else 4.0
    ly = max(spans_y) if spans_y else 4.0

    long_span = max(lx, ly)
    short_span = min(lx, ly)

    ratio = (
        long_span / short_span
        if short_span > 0
        else 99
    )

    system = (
        "ONE-WAY"
        if ratio >= 2.0
        else "TWO-WAY"
    )

    st.session_state.slab_model = {
        "long_span": long_span,
        "short_span": short_span,
        "aspect_ratio": ratio,
        "system": system,
        "thickness": 0.125,
        "status": "PRELIMINARY",
    }

    return st.session_state.slab_model


def page_design():

    st.header("📊 Structural Design")

    load = ensure_load_model()
    slab = ensure_slab_model()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Dead Load",
            f"{load['dead_load']:.2f} kN/m²",
        )

    with col2:
        st.metric(
            "Live Load",
            f"{load['live_load']:.2f} kN/m²",
        )

    with col3:
        st.metric(
            "Factored Load",
            f"{load['factored_gravity_load']:.2f} kN/m²",
        )

    st.subheader("Slab Classification")

    st.write(
        f"System: **{slab['system']}**"
    )

    st.write(
        f"Aspect Ratio: **{slab['aspect_ratio']:.2f}**"
    )

    st.warning(WARNING_TEXT)


# =========================================================
# FOUNDATION ENGINE
# =========================================================

def ensure_foundation_model():

    if isinstance(st.session_state.foundation_model, dict):
        return st.session_state.foundation_model

    columns = ensure_column_model()
    foundation = st.session_state.foundation_inputs
    load = ensure_load_model()

    sbc = max(
        safe_float(foundation.get("sbc", 150)),
        1.0,
    )

    column_load = (
        load["factored_gravity_load"]
        * 16.0
        * safe_float(
            st.session_state.design_inputs.get(
                "number_of_floors",
                2,
            ),
            2,
        )
    )

    design_load = column_load * 1.10

    area = design_load / sbc

    side = math.sqrt(area)

    min_size = safe_float(
        foundation.get("min_footing_size", 1.0)
    )

    max_size = safe_float(
        foundation.get("max_footing_size", 3.5)
    )

    side = max(min_size, min(side, max_size))

    footing_area = side * side

    pressure = design_load / footing_area

    footings = []

    for column in columns.get("columns", []):

        footings.append({
            "id": f"F-{column.get('id', '-')}",
            "column": column.get("id", "-"),
            "length": round(side, 2),
            "width": round(side, 2),
            "thickness": safe_float(
                foundation.get(
                    "initial_thickness",
                    0.45,
                )
            ),
            "design_load": round(
                design_load,
                2,
            ),
            "soil_pressure": round(
                pressure,
                2,
            ),
            "sbc": sbc,
            "sbc_status": (
                "PASS"
                if pressure <= sbc
                else "FAIL"
            ),
            "status": "PRELIMINARY",
        })

    st.session_state.foundation_model = {
        "footings": footings,
        "sbc": sbc,
        "design_load": design_load,
        "status": "PRELIMINARY",
    }

    return st.session_state.foundation_model


def page_foundation():

    st.header("🧱 Foundation Engine")

    model = ensure_foundation_model()

    st.metric(
        "Footings",
        len(model.get("footings", [])),
    )

    st.dataframe(
        model.get("footings", []),
        width="stretch",
    )

    st.warning(WARNING_TEXT)


# =========================================================
# DRAWING ENGINE
# =========================================================

def ensure_structural_drawing_model():

    if isinstance(
        st.session_state.structural_drawing_model,
        dict,
    ):
        return st.session_state.structural_drawing_model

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

    st.session_state.structural_drawing_model = {
        "sheets": sheets,
        "status": "PRELIMINARY",
        "notes": [
            "IS 456",
            "IS 875",
            "IS 1893 where applicable",
            "IS 13920 where applicable",
            "IS 1904",
        ],
    }

    return st.session_state.structural_drawing_model


def page_drawings():

    st.header("📐 Structural Drawings")

    model = ensure_structural_drawing_model()

    st.dataframe(
        model.get("sheets", []),
        width="stretch",
    )

    st.warning(WARNING_TEXT)


# =========================================================
# BBS ENGINE
# =========================================================

def ensure_bbs_model():

    if isinstance(st.session_state.bbs_model, dict):
        return st.session_state.bbs_model

    beams = ensure_beam_model()
    columns = ensure_column_model()

    bars = []

    mark = 1

    main_dia = safe_float(
        st.session_state.bbs_inputs.get(
            "beam_main_dia",
            16,
        )
    )

    for beam in beams.get("beams", []):

        span = safe_float(
            beam.get("span", 4)
        )

        length = span + 0.60

        number = 2

        unit_weight = steel_weight_per_m(
            main_dia
        )

        total_length = length * number

        bars.append({
            "mark": f"B{mark}",
            "member_type": "BEAM",
            "member_id": beam.get("id", "-"),
            "diameter_mm": main_dia,
            "quantity": number,
            "cut_length_m": round(length, 3),
            "total_length_m": round(
                total_length,
                3,
            ),
            "unit_weight_kg_m": round(
                unit_weight,
                3,
            ),
            "total_weight_kg": round(
                total_length * unit_weight,
                3,
            ),
            "remarks": "PRELIMINARY",
        })

        mark += 1

    column_dia = safe_float(
        st.session_state.bbs_inputs.get(
            "column_main_dia",
            16,
        )
    )

    for column in columns.get("columns", []):

        height = 3.0
        number = 4

        unit_weight = steel_weight_per_m(
            column_dia
        )

        total_length = height * number

        bars.append({
            "mark": f"C{mark}",
            "member_type": "COLUMN",
            "member_id": column.get("id", "-"),
            "diameter_mm": column_dia,
            "quantity": number,
            "cut_length_m": height,
            "total_length_m": round(
                total_length,
                3,
            ),
            "unit_weight_kg_m": round(
                unit_weight,
                3,
            ),
            "total_weight_kg": round(
                total_length * unit_weight,
                3,
            ),
            "remarks": "PRELIMINARY",
        })

        mark += 1

    total_steel = sum(
        safe_float(
            bar.get("total_weight_kg", 0)
        )
        for bar in bars
    )

    st.session_state.bbs_model = {
        "bars": bars,
        "total_steel_kg": round(
            total_steel,
            3,
        ),
        "status": "PRELIMINARY",
    }

    return st.session_state.bbs_model


def page_bbs():

    st.header("🔩 BBS")

    model = ensure_bbs_model()

    st.metric(
        "Total Steel",
        f"{model.get('total_steel_kg', 0):,.2f} kg",
    )

    st.dataframe(
        model.get("bars", []),
        width="stretch",
    )

    st.warning(WARNING_TEXT)


# =========================================================
# BOQ ENGINE
# =========================================================

def ensure_boq_model():

    if isinstance(st.session_state.boq_model, dict):
        return st.session_state.boq_model

    beams = ensure_beam_model()
    columns = ensure_column_model()
    foundation = ensure_foundation_model()
    bbs = ensure_bbs_model()

    items = []

    concrete_rate = safe_float(
        st.session_state.boq_inputs.get(
            "concrete_rate",
            7500,
        )
    )

    formwork_rate = safe_float(
        st.session_state.boq_inputs.get(
            "formwork_rate",
            900,
        )
    )

    steel_rate = safe_float(
        st.session_state.boq_inputs.get(
            "steel_rate",
            75000,
        )
    )

    beam_concrete = 0.0
    beam_formwork = 0.0

    for beam in beams.get("beams", []):

        b = safe_float(beam.get("width", 0.23))
        d = safe_float(beam.get("depth", 0.45))
        L = safe_float(beam.get("span", 4.0))

        beam_concrete += b * d * L
        beam_formwork += (2 * d + b) * L

    if beam_concrete > 0:
        items.append({
            "item": "BOQ-01",
            "description": "Beam Concrete",
            "unit": "m3",
            "quantity": round(
                beam_concrete,
                3,
            ),
            "rate": concrete_rate,
            "amount": round(
                beam_concrete * concrete_rate,
                2,
            ),
        })

        items.append({
            "item": "BOQ-02",
            "description": "Beam Formwork",
            "unit": "m2",
            "quantity": round(
                beam_formwork,
                3,
            ),
            "rate": formwork_rate,
            "amount": round(
                beam_formwork * formwork_rate,
                2,
            ),
        })

    column_concrete = 0.0

    for column in columns.get("columns", []):

        column_concrete += (
            0.30 * 0.30 * 3.0
        )

    if column_concrete > 0:
        items.append({
            "item": "BOQ-03",
            "description": "Column Concrete",
            "unit": "m3",
            "quantity": round(
                column_concrete,
                3,
            ),
            "rate": concrete_rate,
            "amount": round(
                column_concrete * concrete_rate,
                2,
            ),
        })

    foundation_concrete = 0.0
    excavation = 0.0

    for footing in foundation.get("footings", []):

        L = safe_float(
            footing.get("length", 1)
        )
        B = safe_float(
            footing.get("width", 1)
        )
        T = safe_float(
            footing.get("thickness", 0.45)
        )

        foundation_concrete += L * B * T

        depth = safe_float(
            st.session_state.foundation_inputs.get(
                "foundation_depth",
                1.5,
            )
        )

        excavation += (
            (L + 0.6)
            * (B + 0.6)
            * depth
        )

    if foundation_concrete > 0:
        items.append({
            "item": "BOQ-04",
            "description": "Foundation Concrete",
            "unit": "m3",
            "quantity": round(
                foundation_concrete,
                3,
            ),
            "rate": concrete_rate,
            "amount": round(
                foundation_concrete * concrete_rate,
                2,
            ),
        })

    if excavation > 0:
        excavation_rate = safe_float(
            st.session_state.boq_inputs.get(
                "excavation_rate",
                350,
            )
        )

        items.append({
            "item": "BOQ-05",
            "description": "Foundation Excavation",
            "unit": "m3",
            "quantity": round(
                excavation,
                3,
            ),
            "rate": excavation_rate,
            "amount": round(
                excavation * excavation_rate,
                2,
            ),
        })

    steel = safe_float(
        bbs.get("total_steel_kg", 0)
    )

    if steel > 0:
        items.append({
            "item": "BOQ-06",
            "description": "Reinforcement Steel",
            "unit": "kg",
            "quantity": round(
                steel,
                3,
            ),
            "rate": steel_rate,
            "amount": round(
                steel * steel_rate,
                2,
            ),
        })

    total = sum(
        safe_float(
            item.get("amount", 0)
        )
        for item in items
    )

    st.session_state.boq_model = {
        "items": items,
        "total_cost": round(total, 2),
        "status": "PRELIMINARY",
    }

    return st.session_state.boq_model


def page_boq():

    st.header("📋 BOQ")

    model = ensure_boq_model()

    st.metric(
        "Estimated Cost",
        f"₹ {model.get('total_cost', 0):,.2f}",
    )

    st.dataframe(
        model.get("items", []),
        width="stretch",
    )

    st.warning(WARNING_TEXT)


# =========================================================
# BUILD 18 QA ENGINE
# =========================================================

def run_qa_engine():

    issues = []

    def add(
        severity,
        category,
        check,
        message,
    ):
        issues.append({
            "severity": severity,
            "category": category,
            "check": check,
            "message": message,
        })

    structural = ensure_structural_model()
    grid = ensure_grid_model()
    columns = ensure_column_model()
    beams = ensure_beam_model()
    slab = ensure_slab_model()
    foundation = ensure_foundation_model()
    drawings = ensure_structural_drawing_model()
    bbs = ensure_bbs_model()
    boq = ensure_boq_model()

    # -----------------------------------------------------
    # MODEL PRESENCE
    # -----------------------------------------------------

    models = {
        "Structural Model": structural,
        "Grid Model": grid,
        "Column Model": columns,
        "Beam Model": beams,
        "Slab Model": slab,
        "Foundation Model": foundation,
        "Drawing Model": drawings,
        "BBS Model": bbs,
        "BOQ Model": boq,
    }

    for name, model in models.items():
        if not isinstance(model, dict):
            add(
                "CRITICAL",
                "MODEL",
                "MODEL_PRESENT",
                f"{name} is missing.",
            )

    # -----------------------------------------------------
    # GRID
    # -----------------------------------------------------

    grid_x = grid.get("grid_x", [])
    grid_y = grid.get("grid_y", [])

    if len(grid_x) < 2:
        add(
            "CRITICAL",
            "GRID",
            "GRID_X",
            "Insufficient X grid lines.",
        )

    if len(grid_y) < 2:
        add(
            "CRITICAL",
            "GRID",
            "GRID_Y",
            "Insufficient Y grid lines.",
        )

    # -----------------------------------------------------
    # COLUMNS
    # -----------------------------------------------------

    column_list = columns.get("columns", [])

    if not column_list:
        add(
            "CRITICAL",
            "COLUMN",
            "COLUMN_COUNT",
            "No columns found.",
        )

    ids = [
        c.get("id")
        for c in column_list
        if isinstance(c, dict)
    ]

    if len(ids) != len(set(ids)):
        add(
            "CRITICAL",
            "COLUMN",
            "UNIQUE_ID",
            "Duplicate column IDs detected.",
        )

    # -----------------------------------------------------
    # BEAMS
    # -----------------------------------------------------

    beam_list = beams.get("beams", [])

    if not beam_list:
        add(
            "CRITICAL",
            "BEAM",
            "BEAM_COUNT",
            "No beams found.",
        )

    for beam in beam_list:

        span = safe_float(
            beam.get("span", 0)
        )

        if span <= 0:
            add(
                "CRITICAL",
                "BEAM",
                "SPAN",
                f"Invalid span for {beam.get('id', '-')}.",
            )

    # -----------------------------------------------------
    # SLAB
    # -----------------------------------------------------

    slab_system = slab.get("system")

    if slab_system not in [
        "ONE-WAY",
        "TWO-WAY",
    ]:
        add(
            "CRITICAL",
            "SLAB",
            "CLASSIFICATION",
            "Slab system classification missing.",
        )

    # -----------------------------------------------------
    # FOUNDATION
    # -----------------------------------------------------

    sbc = safe_float(
        foundation.get("sbc", 0)
    )

    if sbc <= 0:
        add(
            "CRITICAL",
            "FOUNDATION",
            "SBC",
            "Valid SBC is required.",
        )

    for footing in foundation.get(
        "footings",
        [],
    ):

        pressure = safe_float(
            footing.get("soil_pressure", 0)
        )

        if pressure > sbc:
            add(
                "CRITICAL",
                "FOUNDATION",
                "SBC_CHECK",
                f"{footing.get('id', '-')}: "
                f"soil pressure exceeds SBC.",
            )

    # -----------------------------------------------------
    # DRAWINGS
    # -----------------------------------------------------

    drawing_sheets = drawings.get(
        "sheets",
        [],
    )

    if len(drawing_sheets) < 4:
        add(
            "WARNING",
            "DRAWING",
            "SHEET_COUNT",
            "Expected structural drawing sheets are incomplete.",
        )

    # -----------------------------------------------------
    # BBS
    # -----------------------------------------------------

    bars = bbs.get("bars", [])

    if not bars:
        add(
            "CRITICAL",
            "BBS",
            "BAR_SCHEDULE",
            "No reinforcement bars found.",
        )

    calculated_steel = sum(
        safe_float(
            bar.get("total_weight_kg", 0)
        )
        for bar in bars
    )

    reported_steel = safe_float(
        bbs.get("total_steel_kg", 0)
    )

    if abs(
        calculated_steel - reported_steel
    ) > 0.01:
        add(
            "CRITICAL",
            "BBS",
            "STEEL_TOTAL",
            "BBS total steel does not match bar schedule.",
        )

    # -----------------------------------------------------
    # BOQ
    # -----------------------------------------------------

    boq_items = boq.get("items", [])

    if not boq_items:
        add(
            "CRITICAL",
            "BOQ",
            "BOQ_ITEMS",
            "No BOQ items found.",
        )

    for item in boq_items:

        quantity = safe_float(
            item.get("quantity", 0)
        )

        amount = safe_float(
            item.get("amount", 0)
        )

        if quantity < 0:
            add(
                "CRITICAL",
                "BOQ",
                "NEGATIVE_QUANTITY",
                f"Negative quantity in {item.get('item', '-')}.",
            )

        if amount < 0:
            add(
                "CRITICAL",
                "BOQ",
                "NEGATIVE_AMOUNT",
                f"Negative amount in {item.get('item', '-')}.",
            )

    # -----------------------------------------------------
    # BBS ↔ BOQ
    # -----------------------------------------------------

    boq_steel = 0.0

    for item in boq_items:

        if "steel" in str(
            item.get("description", "")
        ).lower():

            boq_steel += safe_float(
                item.get("quantity", 0)
            )

    if bars and boq_steel > 0:

        tolerance = max(
            1.0,
            reported_steel * 0.01,
        )

        if abs(
            boq_steel - reported_steel
        ) > tolerance:

            add(
                "CRITICAL",
                "CONSISTENCY",
                "BBS_BOQ_STEEL",
                "BBS steel and BOQ steel quantity mismatch.",
            )

    # -----------------------------------------------------
    # MATERIAL
    # -----------------------------------------------------

    material = st.session_state.get(
        "material_data",
        {},
    )

    if not material.get("concrete_grade"):
        add(
            "WARNING",
            "MATERIAL",
            "CONCRETE_GRADE",
            "Concrete grade not explicitly recorded.",
        )

    if not material.get("steel_grade"):
        add(
            "WARNING",
            "MATERIAL",
            "STEEL_GRADE",
            "Steel grade not explicitly recorded.",
        )

    # -----------------------------------------------------
    # ENGINEER APPROVAL
    # -----------------------------------------------------

    approval = st.session_state.engineer_review_data

    if approval.get(
        "approval_status"
    ) == "Engineer Approved":

        required = [
            "engineer_name",
            "registration_no",
            "organization",
        ]

        for field in required:
            if not str(
                approval.get(field, "")
            ).strip():

                add(
                    "CRITICAL",
                    "APPROVAL",
                    field.upper(),
                    f"Required approval field missing: {field}.",
                )

    passed = max(
        0,
        1,
    )

    total_checks = max(
        len(issues) + passed,
        1,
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

    passed_checks = total_checks - len(issues)

    score = (
        passed_checks
        / total_checks
        * 100
    )

    if critical > 0:
        overall = "BLOCKED — CRITICAL ISSUES"
    elif warnings > 0:
        overall = "CONDITIONAL — REVIEW WARNINGS"
    else:
        overall = "PASS — NO AUTOMATED QA WARNINGS"

    result = {
        "timestamp": now_string(),
        "overall": overall,
        "score": round(score, 2),
        "total_checks": total_checks,
        "passed": passed_checks,
        "warnings": warnings,
        "critical": critical,
        "issues": issues,
    }

    st.session_state.qa_model = result
    st.session_state.qa_history.append(result)

    return result


def page_qa():

    st.header("🔎 BUILD 18 — STRUCTURAL QA")

    st.warning(WARNING_TEXT)

    if st.button(
        "RUN STRUCTURAL QA",
        key="build19_run_qa",
        width="stretch",
    ):
        result = run_qa_engine()

        if result["critical"] == 0:
            st.success(
                f"QA COMPLETE — {result['overall']}"
            )
        else:
            st.error(
                f"QA BLOCKED — "
                f"{result['critical']} critical issue(s)"
            )

    result = st.session_state.get(
        "qa_model"
    )

    if not isinstance(result, dict):
        st.info(
            "Run Structural QA before Engineer Approval."
        )
        return

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "QA Score",
            f"{result.get('score', 0):.1f}%",
        )

    with col2:
        st.metric(
            "Passed",
            result.get("passed", 0),
        )

    with col3:
        st.metric(
            "Warnings",
            result.get("warnings", 0),
        )

    with col4:
        st.metric(
            "Critical",
            result.get("critical", 0),
        )

    if result.get("critical", 0) == 0:
        st.success(result.get("overall", "-"))
    else:
        st.error(result.get("overall", "-"))

    issues = result.get("issues", [])

    if issues:
        st.subheader("QA Findings")

        st.dataframe(
            issues,
            width="stretch",
        )
    else:
        st.success(
            "No automated QA warnings found."
        )


# =========================================================
# BUILD 19 ENGINEER APPROVAL
# =========================================================

def approval_gate_status():

    approval = st.session_state.engineer_review_data
    qa = st.session_state.get("qa_model")

    if not isinstance(qa, dict):
        return False, [
            "BUILD 18 Structural QA has not been executed."
        ]

    blockers = []

    if safe_int(
        qa.get("critical", 0)
    ) > 0:
        blockers.append(
            "Critical QA issues are still open."
        )

    required_fields = {
        "engineer_name": "Engineer Name",
        "registration_no": "Registration / License No.",
        "review_date": "Review Date",
    }

    for key, label in required_fields.items():

        if not str(
            approval.get(key, "")
        ).strip():

            blockers.append(
                f"{label} is required."
            )

    checklist = [
        (
            "structural_model_reviewed",
            "Structural Model",
        ),
        (
            "analysis_reviewed",
            "Structural Analysis",
        ),
        (
            "design_reviewed",
            "Structural Design",
        ),
        (
            "drawings_reviewed",
            "Structural Drawings",
        ),
        (
            "bbs_reviewed",
            "BBS",
        ),
        (
            "boq_reviewed",
            "BOQ",
        ),
        (
            "soil_site_reviewed",
            "Soil / Site Conditions",
        ),
        (
            "code_compliance_reviewed",
            "Code Compliance",
        ),
    ]

    for key, label in checklist:

        if not approval.get(key, False):
            blockers.append(
                f"{label} review is not checked."
            )

    if not approval.get(
        "critical_issues_closed",
        False,
    ):
        blockers.append(
            "Critical QA issues closure declaration is required."
        )

    if not approval.get(
        "warnings_reviewed",
        False,
    ):
        blockers.append(
            "QA warnings review declaration is required."
        )

    if not approval.get(
        "final_declaration",
        False,
    ):
        blockers.append(
            "Final engineer declaration is required."
        )

    return len(blockers) == 0, blockers


def save_engineer_review():

    approval = st.session_state.engineer_review_data.copy()

    approval["saved_at"] = now_string()

    st.session_state.engineer_review_history.append(
        approval
    )

    return approval


def page_engineer_approval():

    st.header("👷 BUILD 19 — ENGINEER APPROVAL GATE")

    st.error(FINAL_WARNING)

    st.markdown(
        "### 🔐 FINAL APPROVAL IS ENGINEER CONTROLLED"
    )

    st.info(
        "BUILD 18 QA PASS does not automatically approve the project. "
        "Final approval requires qualified structural engineer review."
    )

    qa = st.session_state.get("qa_model")

    if not isinstance(qa, dict):

        st.warning(
            "First run BUILD 18 Structural QA."
        )

        if st.button(
            "GO TO QA",
            key="build19_go_qa",
            width="stretch",
        ):
            st.session_state.build19_page_jump = (
                "BUILD 18 QA"
            )
            st.rerun()

        return

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "QA Score",
            f"{safe_float(qa.get('score', 0)):.1f}%",
        )

    with col2:
        st.metric(
            "Critical Issues",
            safe_int(qa.get("critical", 0)),
        )

    with col3:
        st.metric(
            "Warnings",
            safe_int(qa.get("warnings", 0)),
        )

    if safe_int(
        qa.get("critical", 0)
    ) > 0:

        st.error(
            "APPROVAL BLOCKED — Critical QA issues must be closed."
        )

    else:

        st.success(
            "QA GATE: No critical automated QA issues."
        )

    st.divider()

    approval = st.session_state.engineer_review_data

    st.subheader("1. Engineer Details")

    c1, c2 = st.columns(2)

    with c1:

        approval["engineer_name"] = st.text_input(
            "Engineer Name *",
            value=approval.get(
                "engineer_name",
                "",
            ),
            key="build19_engineer_name",
        )

        approval["registration_no"] = st.text_input(
            "Registration / License No. *",
            value=approval.get(
                "registration_no",
                "",
            ),
            key="build19_registration",
        )

    with c2:

        approval["organization"] = st.text_input(
            "Organization / Consultancy",
            value=approval.get(
                "organization",
                "",
            ),
            key="build19_organization",
        )

        approval["review_date"] = st.date_input(
            "Review Date *",
            key="build19_review_date",
        ).strftime("%Y-%m-%d")

    st.divider()

    st.subheader("2. Engineer Review Checklist")

    approval["structural_model_reviewed"] = st.checkbox(
        "I have reviewed the Structural Model.",
        value=approval.get(
            "structural_model_reviewed",
            False,
        ),
        key="build19_check_structural",
    )

    approval["analysis_reviewed"] = st.checkbox(
        "I have reviewed the Structural Analysis / Load Path.",
        value=approval.get(
            "analysis_reviewed",
            False,
        ),
        key="build19_check_analysis",
    )

    approval["design_reviewed"] = st.checkbox(
        "I have reviewed the Structural Design / Member Checks.",
        value=approval.get(
            "design_reviewed",
            False,
        ),
        key="build19_check_design",
    )

    approval["drawings_reviewed"] = st.checkbox(
        "I have reviewed the Structural Drawings.",
        value=approval.get(
            "drawings_reviewed",
            False,
        ),
        key="build19_check_drawings",
    )

    approval["bbs_reviewed"] = st.checkbox(
        "I have reviewed the BBS / Reinforcement Schedule.",
        value=approval.get(
            "bbs_reviewed",
            False,
        ),
        key="build19_check_bbs",
    )

    approval["boq_reviewed"] = st.checkbox(
        "I have reviewed the BOQ / Quantity Estimate.",
        value=approval.get(
            "boq_reviewed",
            False,
        ),
        key="build19_check_boq",
    )

    approval["soil_site_reviewed"] = st.checkbox(
        "I have verified Soil / SBC / Site Conditions.",
        value=approval.get(
            "soil_site_reviewed",
            False,
        ),
        key="build19_check_soil",
    )

    approval["code_compliance_reviewed"] = st.checkbox(
        "I have verified applicable IS Code compliance.",
        value=approval.get(
            "code_compliance_reviewed",
            False,
        ),
        key="build19_check_code",
    )

    st.divider()

    st.subheader("3. QA Closure")

    approval["critical_issues_closed"] = st.checkbox(
        "All critical automated QA issues have been reviewed and closed.",
        value=approval.get(
            "critical_issues_closed",
            False,
        ),
        key="build19_check_critical",
    )

    approval["warnings_reviewed"] = st.checkbox(
        "All remaining QA warnings have been reviewed by me.",
        value=approval.get(
            "warnings_reviewed",
            False,
        ),
        key="build19_check_warnings",
    )

    st.divider()

    st.subheader("4. Engineer Remarks")

    approval["remarks"] = st.text_area(
        "Review Remarks",
        value=approval.get(
            "remarks",
            "",
        ),
        height=140,
        key="build19_engineer_remarks",
    )

    st.divider()

    st.subheader("5. Final Engineer Declaration")

    st.warning(
        "By enabling the declaration, the qualified engineer confirms "
        "that the submitted project information has been reviewed "
        "professionally and that required corrections have been addressed."
    )

    approval["final_declaration"] = st.checkbox(
        "I confirm that I have personally reviewed the above structural package and accept professional responsibility for my approval decision.",
        value=approval.get(
            "final_declaration",
            False,
        ),
        key="build19_final_declaration",
    )

    st.session_state.engineer_review_data = approval

    st.divider()

    gate_ok, blockers = approval_gate_status()

    if gate_ok:

        st.success(
            "✅ ALL APPROVAL GATE CONDITIONS SATISFIED"
        )

        if not st.session_state.final_package_locked:

            if st.button(
                "🔒 FINAL ENGINEER APPROVE & LOCK PACKAGE",
                key="build19_final_approve",
                width="stretch",
            ):

                approval = st.session_state.engineer_review_data.copy()

                approval["approval_status"] = (
                    "Engineer Approved"
                )

                approval["approved_at"] = now_string()

                st.session_state.engineer_review_data = approval

                save_engineer_review()

                st.session_state.final_package_locked = True

                st.session_state.final_package = {
                    "application": "RAZASTR",
                    "version": APP_VERSION,
                    "project": get_current_project(),
                    "status": "ENGINEER APPROVED",
                    "approved_at": now_string(),
                    "engineer": approval,
                    "qa": st.session_state.qa_model,
                    "warning": FINAL_WARNING,
                    "locked": True,
                }

                st.success(
                    "🟢 FINAL ENGINEER APPROVAL RECORDED."
                )

                st.balloons()

        else:

            st.success(
                "🔒 FINAL PACKAGE IS LOCKED."
            )

    else:

        st.error(
            "❌ APPROVAL BLOCKED"
        )

        for blocker in blockers:
            st.write(
                f"• {blocker}"
            )


# =========================================================
# FINAL PACKAGE
# =========================================================

def build_final_package():

    qa = st.session_state.get(
        "qa_model"
    )

    approval = st.session_state.get(
        "engineer_review_data",
        {},
    )

    project = get_current_project()

    return {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": now_string(),

        "project": project,

        "status": (
            "ENGINEER APPROVED"
            if st.session_state.final_package_locked
            else "PRELIMINARY"
        ),

        "mandatory_warning": FINAL_WARNING,

        "engineer_approval": approval,

        "qa": qa,

        "design_inputs":
            st.session_state.design_inputs,

        "foundation_inputs":
            st.session_state.foundation_inputs,

        "material_data":
            st.session_state.material_data,

        "soil_data":
            st.session_state.soil_data,

        "structural_model":
            st.session_state.structural_model,

        "grid_model":
            st.session_state.grid_model,

        "column_model":
            st.session_state.column_model,

        "beam_model":
            st.session_state.beam_model,

        "load_model":
            st.session_state.load_model,

        "slab_model":
            st.session_state.slab_model,

        "foundation_model":
            st.session_state.foundation_model,

        "structural_drawing_model":
            st.session_state.structural_drawing_model,

        "bbs_model":
            st.session_state.bbs_model,

        "boq_model":
            st.session_state.boq_model,

        "locked":
            st.session_state.final_package_locked,
    }


def page_final_package():

    st.header("📦 FINAL DOCUMENTATION PACKAGE")

    if st.session_state.final_package_locked:

        st.success(
            "🟢 ENGINEER APPROVED — FINAL PACKAGE LOCKED"
        )

    else:

        st.warning(
            WARNING_TEXT
        )

    st.error(FINAL_WARNING)

    package = build_final_package()

    st.json({
        "application": package["application"],
        "version": package["version"],
        "status": package["status"],
        "generated_at": package["generated_at"],
        "locked": package["locked"],
    })

    json_data = json.dumps(
        package,
        indent=2,
        default=str,
    )

    st.download_button(
        "⬇️ DOWNLOAD FINAL PACKAGE JSON",
        data=json_data,
        file_name="RAZASTR_FINAL_PACKAGE.json",
        mime="application/json",
        key="build19_download_json",
        width="stretch",
    )


# =========================================================
# REPORT
# =========================================================

def page_report():

    st.header("📄 Project Report")

    project = get_current_project()

    approval = st.session_state.engineer_review_data

    st.write(
        f"**Project:** "
        f"{project.get('name', '-') if project else '-'}"
    )

    st.write(
        f"**Application:** RAZASTR"
    )

    st.write(
        f"**Version:** {APP_VERSION}"
    )

    st.write(
        f"**Status:** "
        f"{'ENGINEER APPROVED' if st.session_state.final_package_locked else 'PRELIMINARY'}"
    )

    st.divider()

    st.error(FINAL_WARNING)

    st.subheader("Engineer")

    st.write(
        f"Name: {approval.get('engineer_name', '-')}"
    )

    st.write(
        f"Registration: {approval.get('registration_no', '-')}"
    )

    st.write(
        f"Organization: {approval.get('organization', '-')}"
    )

    st.write(
        f"Approval Status: "
        f"{approval.get('approval_status', '-')}"
    )

    st.write(
        f"Remarks: {approval.get('remarks', '-')}"
    )


# =========================================================
# ABOUT
# =========================================================

def page_about():

    st.header("ℹ️ About RAZASTR")

    st.markdown(
        """
### RAZASTR

Architecture → Structural Model → Design → Foundation →
Drawings → BBS → BOQ → QA → Engineer Approval → Final Package

**BUILD 19 introduces the Engineer Approval Gate.**

The application does not replace a qualified structural engineer.

All automated engineering outputs are preliminary and require
professional verification.
"""
    )

    st.error(FINAL_WARNING)


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(APP_VERSION)

if st.session_state.final_package_locked:

    st.sidebar.success(
        "🔒 FINAL PACKAGE LOCKED"
    )

else:

    st.sidebar.warning(
        "PRELIMINARY"
    )

navigation = [
    "Project",
    "Material & Soil",
    "Architecture",
    "Structural Model",
    "Grid Engine",
    "Column Engine",
    "Beam Engine",
    "Structural Design",
    "Foundation Engine",
    "Structural Drawings",
    "BBS",
    "BOQ",
    "BUILD 18 QA",
    "BUILD 19 Engineer Approval",
    "Final Package",
    "Report",
    "About",
]

page = st.sidebar.radio(
    "Navigation",
    navigation,
    key="build19_navigation",
)

st.sidebar.divider()

if st.sidebar.button(
    "RESET PROJECT",
    key="build19_reset_project",
    width="stretch",
):

    preserved = {
        "projects": [],
        "current_project": None,
        "material_data": {},
        "soil_data": {},
        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),
        "bbs_inputs": DEFAULT_BBS_INPUTS.copy(),
        "boq_inputs": DEFAULT_BOQ_INPUTS.copy(),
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
        "bbs_model": None,
        "boq_model": None,
        "qa_model": None,
        "qa_history": [],
        "engineer_review_data": DEFAULT_ENGINEER_APPROVAL.copy(),
        "engineer_review_history": [],
        "final_package": None,
        "final_package_locked": False,
    }

    for key, value in preserved.items():
        st.session_state[key] = value

    st.rerun()


# =========================================================
# PAGE ROUTER
# =========================================================

if page == "Project":
    page_project()

elif page == "Material & Soil":
    page_material_soil()

elif page == "Architecture":
    page_architecture()

elif page == "Structural Model":
    page_structural_model()

elif page == "Grid Engine":
    page_grid()

elif page == "Column Engine":
    page_columns()

elif page == "Beam Engine":
    page_beams()

elif page == "Structural Design":
    page_design()

elif page == "Foundation Engine":
    page_foundation()

elif page == "Structural Drawings":
    page_drawings()

elif page == "BBS":
    page_bbs()

elif page == "BOQ":
    page_boq()

elif page == "BUILD 18 QA":
    page_qa()

elif page == "BUILD 19 Engineer Approval":
    page_engineer_approval()

elif page == "Final Package":
    page_final_package()

elif page == "Report":
    page_report()

elif page == "About":
    page_about()


# =========================================================
# GLOBAL FOOTER
# =========================================================

st.divider()

st.caption(
    f"{APP_VERSION} | {WARNING_TEXT}"
)
