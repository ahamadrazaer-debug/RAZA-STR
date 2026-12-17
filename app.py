import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import csv
import io

# =========================================================
# RAZASTR - BUILD 17
# FINAL DOCUMENTATION + ENGINEER APPROVAL ENGINE
# =========================================================

APP_VERSION = "BUILD 17 - FINAL DOCUMENTATION & ENGINEER APPROVAL"

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

# =========================================================
# CONSTANTS
# =========================================================

PRELIMINARY_NOTE = (
    "PRELIMINARY — ENGINEER VERIFICATION REQUIRED. "
    "This software does not replace structural analysis, "
    "engineering judgement, code compliance review, "
    "site investigation, or approval by a qualified structural engineer."
)

DEFAULT_MATERIALS = {
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
    "unit_weight_rc": 25.0,
}

DEFAULT_SOIL = {
    "sbc": 150.0,
    "soil_type": "Medium Dense Soil",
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

DEFAULT_ENGINEER_REVIEW = {
    "engineer_name": "",
    "engineer_registration": "",
    "review_date": "",
    "status": "Pending Engineer Review",
    "remarks": "",
    "approve_structural_model": False,
    "approve_bbs": False,
    "approve_boq": False,
    "approve_drawings": False,
}

# =========================================================
# STATE
# =========================================================

def init_state():
    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": dict(DEFAULT_MATERIALS),
        "soil_data": dict(DEFAULT_SOIL),
        "design_inputs": dict(DEFAULT_DESIGN_INPUTS),
        "foundation_inputs": dict(DEFAULT_FOUNDATION_INPUTS),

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

        "bbs_inputs": dict(DEFAULT_BBS_INPUTS),
        "bbs_model": None,

        "boq_inputs": dict(DEFAULT_BOQ_INPUTS),
        "boq_model": None,

        "engineer_review": [],
        "engineer_review_data": dict(DEFAULT_ENGINEER_REVIEW),

        "final_package": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():
    if not isinstance(st.session_state.get("projects"), list):
        st.session_state.projects = []

    clean_projects = []
    for project in st.session_state.projects:
        if isinstance(project, dict):
            clean_projects.append(project)
    st.session_state.projects = clean_projects

    if not isinstance(st.session_state.get("architecture_files"), list):
        st.session_state.architecture_files = []

    clean_files = []
    for item in st.session_state.architecture_files:
        if isinstance(item, dict):
            clean_files.append(item)
    st.session_state.architecture_files = clean_files

    dict_defaults = [
        ("material_data", DEFAULT_MATERIALS),
        ("soil_data", DEFAULT_SOIL),
        ("design_inputs", DEFAULT_DESIGN_INPUTS),
        ("foundation_inputs", DEFAULT_FOUNDATION_INPUTS),
        ("bbs_inputs", DEFAULT_BBS_INPUTS),
        ("boq_inputs", DEFAULT_BOQ_INPUTS),
        ("engineer_review_data", DEFAULT_ENGINEER_REVIEW),
    ]

    for key, default in dict_defaults:
        if not isinstance(st.session_state.get(key), dict):
            st.session_state[key] = dict(default)

    if not isinstance(st.session_state.get("engineer_review"), list):
        st.session_state.engineer_review = []


init_state()
sanitize_state()

# =========================================================
# HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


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


def make_project_id():
    return "RAZA-" + datetime.now().strftime("%Y%m%d%H%M%S")


def get_current_project():
    current_id = st.session_state.get("current_project")

    if current_id:
        for project in st.session_state.projects:
            if isinstance(project, dict) and project.get("id") == current_id:
                return project

    return None


def create_project(name):
    project = {
        "id": make_project_id(),
        "name": name.strip() if name else "Untitled Project",
        "created": now_string(),
        "updated": now_string(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]
    return project


def project_name():
    project = get_current_project()

    if isinstance(project, dict):
        return str(project.get("name", "RAZASTR Project"))

    return "RAZASTR Project"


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


def steel_unit_weight(diameter_mm):
    d = safe_float(diameter_mm)
    return (d * d) / 162.0


def json_bytes(data):
    return json.dumps(
        data,
        indent=2,
        default=str
    ).encode("utf-8")


def csv_bytes(rows):
    if not rows:
        return b""

    output = io.StringIO()

    if isinstance(rows[0], dict):
        fieldnames = list(rows[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            writer.writerow(row)

    return output.getvalue().encode("utf-8")


def model_count(model, key):
    if not isinstance(model, dict):
        return 0

    value = model.get(key, [])

    if isinstance(value, list):
        return len(value)

    return safe_int(value, 0)


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.title("🏗️ RAZASTR")

    st.caption(APP_VERSION)

    st.warning(PRELIMINARY_NOTE)

    st.divider()

    page = st.radio(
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
            "Engineer Review",
            "BBS Inputs",
            "BBS Engine",
            "BBS Summary",
            "BOQ Inputs",
            "BOQ Engine",
            "BOQ Summary",
            "Final Documentation",
            "Report",
            "About",
        ],
        key="build17_navigation",
    )

    st.divider()

    if st.button(
        "🔄 Reset Current Build State",
        key="build17_reset_state",
        width="stretch",
    ):
        st.session_state.bbs_model = None
        st.session_state.boq_model = None
        st.session_state.final_package = None
        st.session_state.engineer_review = []
        st.session_state.engineer_review_data = dict(
            DEFAULT_ENGINEER_REVIEW
        )
        st.success("Build 17 output state reset.")


# =========================================================
# DASHBOARD
# =========================================================

def page_dashboard():

    st.title("🏠 RAZASTR Dashboard")

    st.warning(PRELIMINARY_NOTE)

    project = get_current_project()

    if project:
        st.success(
            f"Current Project: **{project.get('name', 'Untitled')}**"
        )
    else:
        st.info("No project selected.")

    st.divider()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Projects",
        len(st.session_state.projects)
    )

    c2.metric(
        "Architecture Files",
        len(st.session_state.architecture_files)
    )

    c3.metric(
        "BBS Bars",
        model_count(
            st.session_state.bbs_model,
            "bars"
        )
    )

    c4.metric(
        "BOQ Items",
        model_count(
            st.session_state.boq_model,
            "items"
        )
    )

    st.divider()

    st.subheader("BUILD 17 Workflow")

    workflow = [
        "1. Architecture",
        "2. Structural Model",
        "3. Design / Loads",
        "4. Foundation",
        "5. Structural Drawings",
        "6. BBS",
        "7. BOQ",
        "8. Engineer Review",
        "9. Final Documentation",
    ]

    for item in workflow:
        st.write("✅ " + item)

    st.info(
        "BUILD 17 adds the final engineering-documentation gate. "
        "Approval remains a human engineer decision."
    )


# =========================================================
# PROJECTS
# =========================================================

def page_projects():

    st.title("📁 Projects")

    st.subheader("Create Project")

    name = st.text_input(
        "Project Name",
        key="build17_project_name"
    )

    if st.button(
        "Create Project",
        key="build17_create_project",
        width="stretch",
    ):
        if name.strip():
            project = create_project(name)
            st.success(
                f"Project created: {project['name']}"
            )
        else:
            st.error("Enter project name.")

    st.divider()

    if not st.session_state.projects:
        st.info("No projects created yet.")
        return

    project_names = {
        p.get("id"): p.get("name", "Untitled")
        for p in st.session_state.projects
        if isinstance(p, dict)
    }

    ids = list(project_names.keys())

    if ids:

        current = st.session_state.current_project

        default_index = 0

        if current in ids:
            default_index = ids.index(current)

        selected_id = st.selectbox(
            "Select Current Project",
            ids,
            index=default_index,
            format_func=lambda x: project_names.get(
                x,
                "Untitled"
            ),
            key="build17_current_project_select",
        )

        if st.button(
            "Set Current Project",
            key="build17_set_project",
            width="stretch",
        ):
            st.session_state.current_project = selected_id
            st.success("Current project updated.")

    st.divider()

    for p in st.session_state.projects:

        if not isinstance(p, dict):
            continue

        with st.expander(
            str(p.get("name", "Untitled"))
        ):
            st.write("Project ID:", p.get("id", ""))
            st.write("Created:", p.get("created", ""))
            st.write("Updated:", p.get("updated", ""))


# =========================================================
# MATERIALS
# =========================================================

def page_materials():

    st.title("🧱 Materials")

    st.session_state.material_data["concrete_grade"] = st.selectbox(
        "Concrete Grade",
        ["M20", "M25", "M30", "M35", "M40"],
        index=(
            ["M20", "M25", "M30", "M35", "M40"].index(
                st.session_state.material_data.get(
                    "concrete_grade",
                    "M25"
                )
            )
            if st.session_state.material_data.get(
                "concrete_grade",
                "M25"
            ) in ["M20", "M25", "M30", "M35", "M40"]
            else 1
        ),
        key="build17_concrete_grade",
    )

    st.session_state.material_data["steel_grade"] = st.selectbox(
        "Steel Grade",
        ["Fe415", "Fe500", "Fe550"],
        index=(
            ["Fe415", "Fe500", "Fe550"].index(
                st.session_state.material_data.get(
                    "steel_grade",
                    "Fe500"
                )
            )
            if st.session_state.material_data.get(
                "steel_grade",
                "Fe500"
            ) in ["Fe415", "Fe500", "Fe550"]
            else 1
        ),
        key="build17_steel_grade",
    )

    st.session_state.material_data["unit_weight_rc"] = st.number_input(
        "RCC Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=safe_float(
            st.session_state.material_data.get(
                "unit_weight_rc",
                25.0
            ),
            25.0
        ),
        key="build17_rc_unit_weight",
    )

    st.success("Material database updated.")


# =========================================================
# SOIL
# =========================================================

def page_soil():

    st.title("🌍 Soil Data")

    st.session_state.soil_data["sbc"] = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            st.session_state.soil_data.get(
                "sbc",
                150.0
            ),
            150.0
        ),
        key="build17_sbc",
    )

    st.session_state.soil_data["soil_type"] = st.text_input(
        "Soil Type",
        value=str(
            st.session_state.soil_data.get(
                "soil_type",
                "Medium Dense Soil"
            )
        ),
        key="build17_soil_type",
    )

    st.session_state.soil_data["foundation_depth"] = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        max_value=10.0,
        value=safe_float(
            st.session_state.soil_data.get(
                "foundation_depth",
                1.5
            ),
            1.5
        ),
        key="build17_foundation_depth",
    )

    st.info(PRELIMINARY_NOTE)


# =========================================================
# ARCHITECTURE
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
        key="build17_architecture_upload",
    )

    if uploaded:

        suffix = os.path.splitext(
            uploaded.name
        )[1]

        try:
            temp_dir = tempfile.gettempdir()

            file_path = os.path.join(
                temp_dir,
                "RAZASTR_" + uploaded.name
            )

            with open(file_path, "wb") as f:
                f.write(uploaded.getbuffer())

            metadata = {
                "name": uploaded.name,
                "size": uploaded.size,
                "type": uploaded.type,
                "path": file_path,
                "uploaded": now_string(),
            }

            st.session_state.architecture_files.append(
                metadata
            )

            st.success(
                f"Uploaded: {uploaded.name}"
            )

        except Exception as exc:
            st.error(
                f"Upload failed: {exc}"
            )

    if st.session_state.architecture_files:

        st.subheader("Uploaded Files")

        for item in st.session_state.architecture_files:

            if not isinstance(item, dict):
                continue

            st.write(
                f"📄 {item.get('name', 'Unknown')} "
                f"| {item.get('size', 0)} bytes"
            )


# =========================================================
# DXF ANALYSIS
# =========================================================

def page_dxf_analysis():

    st.title("📐 DXF Analysis")

    latest = None

    if st.session_state.architecture_files:
        latest = st.session_state.architecture_files[-1]

    if not isinstance(latest, dict):
        st.info("Upload a DXF file first.")
        return

    path = latest.get("path", "")

    if not path.lower().endswith(".dxf"):
        st.info("Latest architecture file is not DXF.")
        return

    if not os.path.exists(path):
        st.warning("DXF file path is unavailable.")
        return

    try:
        import ezdxf

        doc = ezdxf.readfile(path)
        modelspace = doc.modelspace()

        counts = {
            "lines": 0,
            "polylines": 0,
            "circles": 0,
            "arcs": 0,
            "text": 0,
            "dimensions": 0,
            "blocks": 0,
        }

        extents = []

        for entity in modelspace:

            etype = entity.dxftype()

            if etype == "LINE":
                counts["lines"] += 1

                try:
                    extents.append(
                        (
                            entity.dxf.start.x,
                            entity.dxf.start.y
                        )
                    )
                    extents.append(
                        (
                            entity.dxf.end.x,
                            entity.dxf.end.y
                        )
                    )
                except Exception:
                    pass

            elif etype in ["LWPOLYLINE", "POLYLINE"]:
                counts["polylines"] += 1

            elif etype == "CIRCLE":
                counts["circles"] += 1

            elif etype == "ARC":
                counts["arcs"] += 1

            elif etype in ["TEXT", "MTEXT"]:
                counts["text"] += 1

            elif etype == "DIMENSION":
                counts["dimensions"] += 1

            elif etype == "INSERT":
                counts["blocks"] += 1

        result = {
            "file": latest.get("name", ""),
            "counts": counts,
            "lines": counts["lines"],
            "polylines": counts["polylines"],
            "circles": counts["circles"],
            "arcs": counts["arcs"],
            "text": counts["text"],
            "dimensions": counts["dimensions"],
            "blocks": counts["blocks"],
        }

        if extents:

            xs = [p[0] for p in extents]
            ys = [p[1] for p in extents]

            result["extents"] = {
                "min_x": min(xs),
                "max_x": max(xs),
                "min_y": min(ys),
                "max_y": max(ys),
            }

        st.session_state.dxf_analysis_result = result

        st.success("DXF analyzed.")

        st.json(result)

    except ImportError:
        st.warning(
            "ezdxf is not installed. "
            "DXF analysis will be available after dependency installation."
        )

    except Exception as exc:
        st.error(
            f"DXF processing error: {exc}"
        )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def page_architecture_detection():

    st.title("🔍 Architecture Detection")

    dxf = st.session_state.dxf_analysis_result

    if not isinstance(dxf, dict):
        st.info("Run DXF Analysis first.")
        return

    counts = dxf.get("counts", {})

    detection = {
        "walls": safe_int(counts.get("lines", 0)),
        "possible_openings": safe_int(
            counts.get("blocks", 0)
        ),
        "possible_text_labels": safe_int(
            counts.get("text", 0)
        ),
        "possible_dimensions": safe_int(
            counts.get("dimensions", 0)
        ),
        "status": "Preliminary Detection",
    }

    st.session_state.architecture_detection_result = detection

    st.metric(
        "Possible Wall/Line Entities",
        detection["walls"]
    )

    st.metric(
        "Possible Text Labels",
        detection["possible_text_labels"]
    )

    st.warning(PRELIMINARY_NOTE)


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def page_structural_model():

    st.title("🏗️ Structural Model")

    if not isinstance(
        st.session_state.structural_model,
        dict
    ):
        st.info(
            "Structural model is not generated in this state. "
            "Use the existing Grid / Column / Beam engines."
        )

        if st.button(
            "Create Basic Structural Model",
            key="build17_create_basic_structural_model",
            width="stretch",
        ):

            st.session_state.structural_model = {
                "status": "Preliminary",
                "floors": safe_int(
                    st.session_state.design_inputs.get(
                        "number_of_floors",
                        2
                    ),
                    2
                ),
                "columns": [],
                "beams": [],
                "slabs": [],
                "stairs": [],
                "foundations": [],
            }

            st.success("Basic structural model initialized.")

    else:
        st.json(
            st.session_state.structural_model
        )


# =========================================================
# GENERIC LEGACY MODEL PAGES
# =========================================================

def page_generic_model(title, state_key):

    st.title(title)

    model = st.session_state.get(state_key)

    if isinstance(model, dict):

        st.json(model)

        st.download_button(
            "Download Model JSON",
            data=json_bytes(model),
            file_name=f"{state_key}.json",
            mime="application/json",
            key=f"build17_download_{state_key}",
            width="stretch",
        )

    else:

        st.info(
            "No model data is currently available. "
            "Generate this model using the corresponding engine."
        )


# =========================================================
# DESIGN INPUTS
# =========================================================

def page_design_inputs():

    st.title("📊 Design Inputs")

    d = st.session_state.design_inputs

    d["floor_finish_load"] = st.number_input(
        "Floor Finish Load (kN/m²)",
        value=safe_float(d.get("floor_finish_load", 1.0)),
        key="build17_floor_finish",
    )

    d["ceiling_services_load"] = st.number_input(
        "Ceiling + Services Load (kN/m²)",
        value=safe_float(d.get("ceiling_services_load", 0.25)),
        key="build17_ceiling_services",
    )

    d["live_load"] = st.number_input(
        "Live Load (kN/m²)",
        value=safe_float(d.get("live_load", 2.0)),
        key="build17_live_load",
    )

    d["wall_load"] = st.number_input(
        "Wall Load (kN/m)",
        value=safe_float(d.get("wall_load", 8.0)),
        key="build17_wall_load",
    )

    d["number_of_floors"] = st.number_input(
        "Number of Floors",
        min_value=1,
        max_value=100,
        value=safe_int(d.get("number_of_floors", 2), 2),
        key="build17_number_floors",
    )

    st.success("Design inputs updated.")


# =========================================================
# FOUNDATION INPUTS
# =========================================================

def page_foundation_inputs():

    st.title("🪨 Foundation Inputs")

    f = st.session_state.foundation_inputs

    f["sbc"] = st.number_input(
        "SBC (kN/m²)",
        min_value=25.0,
        value=safe_float(f.get("sbc", 150.0), 150.0),
        key="build17_foundation_sbc",
    )

    f["foundation_depth"] = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        value=safe_float(
            f.get("foundation_depth", 1.5),
            1.5
        ),
        key="build17_foundation_depth_input",
    )

    f["initial_thickness"] = st.number_input(
        "Initial Footing Thickness (m)",
        min_value=0.15,
        value=safe_float(
            f.get("initial_thickness", 0.45),
            0.45
        ),
        key="build17_footing_thickness",
    )


# =========================================================
# BBS INPUTS
# =========================================================

def page_bbs_inputs():

    st.title("🔩 BBS Inputs")

    st.warning(
        "These reinforcement values are PRELIMINARY scheduling inputs, "
        "not final structural reinforcement design."
    )

    b = st.session_state.bbs_inputs

    st.subheader("Beam")

    c1, c2, c3 = st.columns(3)

    b["beam_main_dia"] = c1.number_input(
        "Beam Main Bar Ø (mm)",
        min_value=8,
        max_value=40,
        value=safe_int(b.get("beam_main_dia", 16), 16),
        key="build17_bbs_beam_main_dia",
    )

    b["beam_stirrup_dia"] = c2.number_input(
        "Beam Stirrup Ø (mm)",
        min_value=6,
        max_value=16,
        value=safe_int(b.get("beam_stirrup_dia", 8), 8),
        key="build17_bbs_beam_stirrup_dia",
    )

    b["beam_stirrup_spacing"] = c3.number_input(
        "Beam Stirrup Spacing (mm)",
        min_value=75,
        max_value=400,
        value=safe_int(b.get("beam_stirrup_spacing", 150), 150),
        key="build17_bbs_beam_spacing",
    )

    st.subheader("Column")

    c1, c2, c3 = st.columns(3)

    b["column_main_dia"] = c1.number_input(
        "Column Main Ø",
        min_value=8,
        max_value=40,
        value=safe_int(b.get("column_main_dia", 16), 16),
        key="build17_bbs_column_main_dia",
    )

    b["column_tie_dia"] = c2.number_input(
        "Column Tie Ø",
        min_value=6,
        max_value=16,
        value=safe_int(b.get("column_tie_dia", 8), 8),
        key="build17_bbs_column_tie_dia",
    )

    b["column_tie_spacing"] = c3.number_input(
        "Column Tie Spacing",
        min_value=75,
        max_value=400,
        value=safe_int(b.get("column_tie_spacing", 150), 150),
        key="build17_bbs_column_spacing",
    )

    st.subheader("Slab")

    c1, c2, c3, c4 = st.columns(4)

    b["slab_main_dia"] = c1.number_input(
        "Slab Main Ø",
        min_value=6,
        max_value=20,
        value=safe_int(b.get("slab_main_dia", 10), 10),
        key="build17_bbs_slab_main_dia",
    )

    b["slab_distribution_dia"] = c2.number_input(
        "Slab Distribution Ø",
        min_value=6,
        max_value=20,
        value=safe_int(b.get("slab_distribution_dia", 8), 8),
        key="build17_bbs_slab_distribution_dia",
    )

    b["slab_main_spacing"] = c3.number_input(
        "Main Spacing",
        min_value=75,
        max_value=400,
        value=safe_int(b.get("slab_main_spacing", 150), 150),
        key="build17_bbs_slab_main_spacing",
    )

    b["slab_distribution_spacing"] = c4.number_input(
        "Distribution Spacing",
        min_value=75,
        max_value=400,
        value=safe_int(
            b.get("slab_distribution_spacing", 200),
            200
        ),
        key="build17_bbs_slab_distribution_spacing",
    )

    st.subheader("Stair")

    c1, c2 = st.columns(2)

    b["stair_main_dia"] = c1.number_input(
        "Stair Main Ø",
        min_value=8,
        max_value=25,
        value=safe_int(b.get("stair_main_dia", 12), 12),
        key="build17_bbs_stair_main_dia",
    )

    b["stair_distribution_dia"] = c2.number_input(
        "Stair Distribution Ø",
        min_value=6,
        max_value=20,
        value=safe_int(
            b.get("stair_distribution_dia", 8),
            8
        ),
        key="build17_bbs_stair_distribution_dia",
    )

    st.subheader("Foundation")

    c1, c2, c3 = st.columns(3)

    b["footing_main_dia"] = c1.number_input(
        "Footing Main Ø",
        min_value=8,
        max_value=25,
        value=safe_int(
            b.get("footing_main_dia", 12),
            12
        ),
        key="build17_bbs_footing_main_dia",
    )

    b["footing_distribution_dia"] = c2.number_input(
        "Footing Distribution Ø",
        min_value=8,
        max_value=25,
        value=safe_int(
            b.get("footing_distribution_dia", 10),
            10
        ),
        key="build17_bbs_footing_distribution_dia",
    )

    b["footing_spacing"] = c3.number_input(
        "Footing Spacing",
        min_value=75,
        max_value=400,
        value=safe_int(
            b.get("footing_spacing", 150),
            150
        ),
        key="build17_bbs_footing_spacing",
    )


# =========================================================
# BBS ENGINE
# =========================================================

def build_bbs_model():

    b = st.session_state.bbs_inputs

    bars = []

    mark_counter = 1

    def add_bar(
        member_type,
        member_id,
        diameter,
        spacing,
        cut_length,
        quantity,
        remarks,
    ):

        nonlocal mark_counter

        diameter = safe_float(diameter)
        spacing = safe_float(spacing)
        cut_length = max(
            safe_float(cut_length),
            0.0
        )
        quantity = max(
            safe_int(quantity),
            0
        )

        unit_weight = steel_unit_weight(
            diameter
        )

        total_length = (
            quantity * cut_length
        )

        total_weight = (
            total_length * unit_weight
        )

        bars.append({
            "mark": f"B{mark_counter:03d}",
            "member_type": member_type,
            "member_id": str(member_id),
            "diameter_mm": diameter,
            "spacing_mm": spacing,
            "cut_length_m": round(cut_length, 3),
            "number_of_bars": quantity,
            "total_length_m": round(
                total_length,
                3
            ),
            "unit_weight_kg_m": round(
                unit_weight,
                3
            ),
            "total_weight_kg": round(
                total_weight,
                3
            ),
            "remarks": remarks,
        })

        mark_counter += 1

    beam_model = st.session_state.beam_model

    if isinstance(beam_model, dict):

        beams = beam_model.get(
            "beams",
            beam_model.get("items", [])
        )

        if isinstance(beams, list):

            for i, beam in enumerate(beams):

                if not isinstance(beam, dict):
                    continue

                beam_id = beam.get(
                    "id",
                    f"B{i + 1}"
                )

                length = safe_float(
                    beam.get(
                        "length",
                        beam.get(
                            "span",
                            4.0
                        )
                    ),
                    4.0
                )

                quantity = 2

                add_bar(
                    "Beam",
                    beam_id,
                    b["beam_main_dia"],
                    0,
                    length,
                    quantity,
                    "Preliminary top/bottom main reinforcement",
                )

    column_model = st.session_state.column_model

    if isinstance(column_model, dict):

        columns = column_model.get(
            "columns",
            column_model.get("items", [])
        )

        if isinstance(columns, list):

            for i, column in enumerate(columns):

                if not isinstance(column, dict):
                    continue

                column_id = column.get(
                    "id",
                    f"C{i + 1}"
                )

                height = safe_float(
                    column.get(
                        "height",
                        column.get(
                            "storey_height",
                            3.0
                        )
                    ),
                    3.0
                )

                main_qty = 4

                add_bar(
                    "Column",
                    column_id,
                    b["column_main_dia"],
                    0,
                    height,
                    main_qty,
                    "Preliminary longitudinal reinforcement",
                )

                tie_qty = max(
                    2,
                    math.ceil(
                        height * 1000 /
                        safe_float(
                            b["column_tie_spacing"],
                            150
                        )
                    ) + 1
                )

                tie_length = 2.0

                add_bar(
                    "Column Tie",
                    column_id,
                    b["column_tie_dia"],
                    b["column_tie_spacing"],
                    tie_length,
                    tie_qty,
                    "Preliminary tie schedule",
                )

    slab_model = st.session_state.slab_model

    if isinstance(slab_model, dict):

        slabs = slab_model.get(
            "slabs",
            slab_model.get("items", [])
        )

        if isinstance(slabs, list):

            for i, slab in enumerate(slabs):

                if not isinstance(slab, dict):
                    continue

                slab_id = slab.get(
                    "id",
                    f"S{i + 1}"
                )

                length = safe_float(
                    slab.get(
                        "length",
                        4.0
                    ),
                    4.0
                )

                width = safe_float(
                    slab.get(
                        "width",
                        4.0
                    ),
                    4.0
                )

                main_qty = max(
                    1,
                    math.ceil(
                        width * 1000 /
                        safe_float(
                            b["slab_main_spacing"],
                            150
                        )
                    ) + 1
                )

                dist_qty = max(
                    1,
                    math.ceil(
                        length * 1000 /
                        safe_float(
                            b["slab_distribution_spacing"],
                            200
                        )
                    ) + 1
                )

                add_bar(
                    "Slab Main",
                    slab_id,
                    b["slab_main_dia"],
                    b["slab_main_spacing"],
                    length,
                    main_qty,
                    "Preliminary slab main reinforcement",
                )

                add_bar(
                    "Slab Distribution",
                    slab_id,
                    b["slab_distribution_dia"],
                    b["slab_distribution_spacing"],
                    width,
                    dist_qty,
                    "Preliminary slab distribution reinforcement",
                )

    foundation_model = st.session_state.foundation_model

    if isinstance(foundation_model, dict):

        footings = foundation_model.get(
            "footings",
            foundation_model.get("items", [])
        )

        if isinstance(footings, list):

            for i, footing in enumerate(footings):

                if not isinstance(footing, dict):
                    continue

                footing_id = footing.get(
                    "id",
                    f"F{i + 1}"
                )

                size = safe_float(
                    footing.get(
                        "size",
                        footing.get(
                            "length",
                            1.8
                        )
                    ),
                    1.8
                )

                qty = max(
                    2,
                    math.ceil(
                        size * 1000 /
                        safe_float(
                            b["footing_spacing"],
                            150
                        )
                    ) + 1
                )

                add_bar(
                    "Footing Main",
                    footing_id,
                    b["footing_main_dia"],
                    b["footing_spacing"],
                    size,
                    qty,
                    "Preliminary footing main reinforcement",
                )

                add_bar(
                    "Footing Distribution",
                    footing_id,
                    b["footing_distribution_dia"],
                    b["footing_spacing"],
                    size,
                    qty,
                    "Preliminary footing distribution reinforcement",
                )

    stair_model = st.session_state.stair_model

    if isinstance(stair_model, dict):

        stairs = stair_model.get(
            "stairs",
            stair_model.get("items", [])
        )

        if isinstance(stairs, list):

            for i, stair in enumerate(stairs):

                if not isinstance(stair, dict):
                    continue

                stair_id = stair.get(
                    "id",
                    f"ST{i + 1}"
                )

                length = safe_float(
                    stair.get(
                        "length",
                        3.0
                    ),
                    3.0
                )

                width = safe_float(
                    stair.get(
                        "width",
                        1.2
                    ),
                    1.2
                )

                qty = max(
                    2,
                    math.ceil(
                        width * 1000 /
                        safe_float(
                            b["stair_main_spacing"],
                            150
                        )
                    ) + 1
                )

                add_bar(
                    "Stair Main",
                    stair_id,
                    b["stair_main_dia"],
                    b["stair_main_spacing"],
                    length,
                    qty,
                    "Preliminary stair main reinforcement",
                )

                add_bar(
                    "Stair Distribution",
                    stair_id,
                    b["stair_distribution_dia"],
                    b["stair_distribution_spacing"],
                    width,
                    qty,
                    "Preliminary stair distribution reinforcement",
                )

    total_weight = sum(
        safe_float(x.get("total_weight_kg", 0))
        for x in bars
        if isinstance(x, dict)
    )

    by_type = {}

    for item in bars:

        key = item.get(
            "member_type",
            "Other"
        )

        by_type[key] = (
            by_type.get(key, 0.0)
            + safe_float(
                item.get("total_weight_kg", 0)
            )
        )

    by_diameter = {}

    for item in bars:

        key = safe_float(
            item.get("diameter_mm", 0)
        )

        by_diameter[key] = (
            by_diameter.get(key, 0.0)
            + safe_float(
                item.get("total_weight_kg", 0)
            )
        )

    return {
        "status": "PRELIMINARY",
        "created": now_string(),
        "project": project_name(),
        "bars": bars,
        "total_bars": len(bars),
        "total_steel_kg": round(
            total_weight,
            3
        ),
        "total_steel_tonne": round(
            total_weight / 1000.0,
            3
        ),
        "weight_by_member_type": by_type,
        "weight_by_diameter": by_diameter,
        "note": PRELIMINARY_NOTE,
    }


def page_bbs_engine():

    st.title("🔩 BBS Engine")

    st.warning(
        "PRELIMINARY BBS — NOT FOR DIRECT CONSTRUCTION USE"
    )

    if st.button(
        "⚙️ Generate Preliminary BBS",
        key="build17_generate_bbs",
        width="stretch",
    ):

        st.session_state.bbs_model = build_bbs_model()

        st.success(
            "Preliminary BBS generated."
        )

    model = st.session_state.bbs_model

    if not isinstance(model, dict):
        st.info(
            "Click Generate Preliminary BBS."
        )
        return

    st.metric(
        "Total Steel",
        f"{model.get('total_steel_kg', 0):,.1f} kg"
    )

    st.metric(
        "Steel",
        f"{model.get('total_steel_tonne', 0):,.3f} tonne"
    )

    bars = model.get("bars", [])

    if bars:

        st.dataframe(
            bars,
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download BBS JSON",
            data=json_bytes(model),
            file_name="RAZASTR_PRELIMINARY_BBS.json",
            mime="application/json",
            key="build17_bbs_json",
            width="stretch",
        )

        st.download_button(
            "Download BBS CSV",
            data=csv_bytes(bars),
            file_name="RAZASTR_PRELIMINARY_BBS.csv",
            mime="text/csv",
            key="build17_bbs_csv",
            width="stretch",
        )


# =========================================================
# BBS SUMMARY
# =========================================================

def page_bbs_summary():

    st.title("📋 BBS Summary")

    model = st.session_state.bbs_model

    if not isinstance(model, dict):
        st.info("Generate BBS first.")
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Bar Schedule Rows",
        model.get("total_bars", 0)
    )

    c2.metric(
        "Steel kg",
        f"{model.get('total_steel_kg', 0):,.1f}"
    )

    c3.metric(
        "Steel tonne",
        f"{model.get('total_steel_tonne', 0):,.3f}"
    )

    st.subheader("Steel by Member Type")

    member_summary = [
        {
            "member_type": key,
            "weight_kg": round(value, 2)
        }
        for key, value
        in model.get(
            "weight_by_member_type",
            {}
        ).items()
    ]

    if member_summary:
        st.dataframe(
            member_summary,
            width="stretch",
            hide_index=True,
        )

    st.subheader("Steel by Diameter")

    diameter_summary = [
        {
            "diameter_mm": key,
            "weight_kg": round(value, 2)
        }
        for key, value
        in model.get(
            "weight_by_diameter",
            {}
        ).items()
    ]

    if diameter_summary:
        st.dataframe(
            diameter_summary,
            width="stretch",
            hide_index=True,
        )


# =========================================================
# BOQ INPUTS
# =========================================================

def page_boq_inputs():

    st.title("💰 BOQ Rate Inputs")

    q = st.session_state.boq_inputs

    q["concrete_rate"] = st.number_input(
        "Concrete Rate (₹/m³)",
        min_value=0.0,
        value=safe_float(
            q.get("concrete_rate", 7500.0),
            7500.0
        ),
        key="build17_rate_concrete",
    )

    q["steel_rate"] = st.number_input(
        "Steel Rate (₹/tonne)",
        min_value=0.0,
        value=safe_float(
            q.get("steel_rate", 75000.0),
            75000.0
        ),
        key="build17_rate_steel",
    )

    q["formwork_rate"] = st.number_input(
        "Formwork Rate (₹/m²)",
        min_value=0.0,
        value=safe_float(
            q.get("formwork_rate", 900.0),
            900.0
        ),
        key="build17_rate_formwork",
    )

    q["excavation_rate"] = st.number_input(
        "Excavation Rate (₹/m³)",
        min_value=0.0,
        value=safe_float(
            q.get("excavation_rate", 350.0),
            350.0
        ),
        key="build17_rate_excavation",
    )

    q["backfill_rate"] = st.number_input(
        "Backfill Rate (₹/m³)",
        min_value=0.0,
        value=safe_float(
            q.get("backfill_rate", 250.0),
            250.0
        ),
        key="build17_rate_backfill",
    )

    q["masonry_rate"] = st.number_input(
        "Masonry Rate (₹/m³)",
        min_value=0.0,
        value=safe_float(
            q.get("masonry_rate", 8500.0),
            8500.0
        ),
        key="build17_rate_masonry",
    )


# =========================================================
# BOQ ENGINE
# =========================================================

def build_boq_model():

    rows = []

    rates = st.session_state.boq_inputs

    def add_item(
        code,
        description,
        unit,
        quantity,
        rate,
        source,
    ):

        quantity = max(
            safe_float(quantity),
            0.0
        )

        rate = max(
            safe_float(rate),
            0.0
        )

        rows.append({
            "item_code": code,
            "description": description,
            "unit": unit,
            "quantity": round(quantity, 3),
            "rate": round(rate, 2),
            "amount": round(
                quantity * rate,
                2
            ),
            "source": source,
        })

    # -----------------------------------------------------
    # BEAMS
    # -----------------------------------------------------

    beam_concrete = 0.0
    beam_formwork = 0.0

    beam_model = st.session_state.beam_model

    if isinstance(beam_model, dict):

        beams = beam_model.get(
            "beams",
            beam_model.get("items", [])
        )

        if isinstance(beams, list):

            for beam in beams:

                if not isinstance(beam, dict):
                    continue

                b = safe_float(
                    beam.get(
                        "width",
                        st.session_state.design_inputs.get(
                            "beam_width",
                            0.23
                        )
                    ),
                    0.23
                )

                d = safe_float(
                    beam.get(
                        "depth",
                        st.session_state.design_inputs.get(
                            "beam_depth",
                            0.45
                        )
                    ),
                    0.45
                )

                length = safe_float(
                    beam.get(
                        "length",
                        beam.get(
                            "span",
                            0.0
                        )
                    )
                )

                volume = b * d * length

                formwork = (
                    (2.0 * d) + b
                ) * length

                beam_concrete += volume
                beam_formwork += formwork

    if beam_concrete > 0:

        add_item(
            "CON-BM",
            "RCC Beam Concrete",
            "m³",
            beam_concrete,
            rates["concrete_rate"],
            "Beam Model",
        )

        add_item(
            "FW-BM",
            "Beam Formwork",
            "m²",
            beam_formwork,
            rates["formwork_rate"],
            "Beam Model",
        )

    # -----------------------------------------------------
    # COLUMNS
    # -----------------------------------------------------

    column_concrete = 0.0
    column_formwork = 0.0

    column_model = st.session_state.column_model

    if isinstance(column_model, dict):

        columns = column_model.get(
            "columns",
            column_model.get("items", [])
        )

        if isinstance(columns, list):

            for column in columns:

                if not isinstance(column, dict):
                    continue

                b = safe_float(
                    column.get(
                        "width",
                        st.session_state.design_inputs.get(
                            "column_width",
                            0.30
                        )
                    ),
                    0.30
                )

                d = safe_float(
                    column.get(
                        "depth",
                        st.session_state.design_inputs.get(
                            "column_depth",
                            0.30
                        )
                    ),
                    0.30
                )

                height = safe_float(
                    column.get(
                        "height",
                        column.get(
                            "storey_height",
                            3.0
                        )
                    ),
                    3.0
                )

                column_concrete += (
                    b * d * height
                )

                column_formwork += (
                    2.0 * (b + d) * height
                )

    if column_concrete > 0:

        add_item(
            "CON-COL",
            "RCC Column Concrete",
            "m³",
            column_concrete,
            rates["concrete_rate"],
            "Column Model",
        )

        add_item(
            "FW-COL",
            "Column Formwork",
            "m²",
            column_formwork,
            rates["formwork_rate"],
            "Column Model",
        )

    # -----------------------------------------------------
    # SLABS
    # -----------------------------------------------------

    slab_concrete = 0.0
    slab_formwork = 0.0

    slab_model = st.session_state.slab_model

    if isinstance(slab_model, dict):

        slabs = slab_model.get(
            "slabs",
            slab_model.get("items", [])
        )

        if isinstance(slabs, list):

            for slab in slabs:

                if not isinstance(slab, dict):
                    continue

                area = safe_float(
                    slab.get("area", 0.0)
                )

                if area <= 0:

                    length = safe_float(
                        slab.get("length", 0.0)
                    )

                    width = safe_float(
                        slab.get("width", 0.0)
                    )

                    area = length * width

                thickness = safe_float(
                    slab.get(
                        "thickness",
                        0.125
                    ),
                    0.125
                )

                slab_concrete += (
                    area * thickness
                )

                slab_formwork += area

    if slab_concrete > 0:

        add_item(
            "CON-SLAB",
            "RCC Slab Concrete",
            "m³",
            slab_concrete,
            rates["concrete_rate"],
            "Slab Model",
        )

        add_item(
            "FW-SLAB",
            "Slab Formwork",
            "m²",
            slab_formwork,
            rates["formwork_rate"],
            "Slab Model",
        )

    # -----------------------------------------------------
    # FOUNDATION
    # -----------------------------------------------------

    foundation_concrete = 0.0
    excavation = 0.0

    foundation_model = st.session_state.foundation_model

    if isinstance(foundation_model, dict):

        footings = foundation_model.get(
            "footings",
            foundation_model.get("items", [])
        )

        if isinstance(footings, list):

            for footing in footings:

                if not isinstance(footing, dict):
                    continue

                length = safe_float(
                    footing.get(
                        "length",
                        footing.get(
                            "size",
                            0.0
                        )
                    )
                )

                width = safe_float(
                    footing.get(
                        "width",
                        footing.get(
                            "size",
                            length
                        )
                    ),
                    length
                )

                thickness = safe_float(
                    footing.get(
                        "thickness",
                        0.45
                    ),
                    0.45
                )

                depth = safe_float(
                    footing.get(
                        "depth",
                        st.session_state.foundation_inputs.get(
                            "foundation_depth",
                            1.5
                        )
                    ),
                    1.5
                )

                foundation_concrete += (
                    length *
                    width *
                    thickness
                )

                excavation += (
                    (length + 0.60) *
                    (width + 0.60) *
                    depth
                )

    if foundation_concrete > 0:

        add_item(
            "CON-FDN",
            "RCC Foundation Concrete",
            "m³",
            foundation_concrete,
            rates["concrete_rate"],
            "Foundation Model",
        )

    if excavation > 0:

        add_item(
            "EXC-FDN",
            "Foundation Excavation",
            "m³",
            excavation,
            rates["excavation_rate"],
            "Foundation Model",
        )

        backfill = max(
            excavation - foundation_concrete,
            0.0
        )

        add_item(
            "BF-FDN",
            "Foundation Backfilling",
            "m³",
            backfill,
            rates["backfill_rate"],
            "Foundation Model",
        )

    # -----------------------------------------------------
    # STEEL
    # -----------------------------------------------------

    bbs = st.session_state.bbs_model

    steel_kg = 0.0

    if isinstance(bbs, dict):

        steel_kg = safe_float(
            bbs.get(
                "total_steel_kg",
                0.0
            )
        )

    if steel_kg > 0:

        steel_tonne = steel_kg / 1000.0

        add_item(
            "STEEL",
            "Reinforcement Steel",
            "tonne",
            steel_tonne,
            rates["steel_rate"],
            "BBS",
        )

    # -----------------------------------------------------
    # TOTAL
    # -----------------------------------------------------

    total_amount = sum(
        safe_float(
            item.get("amount", 0)
        )
        for item in rows
        if isinstance(item, dict)
    )

    concrete_qty = sum(
        safe_float(item.get("quantity", 0))
        for item in rows
        if isinstance(item, dict)
        and item.get("item_code", "").startswith("CON")
    )

    formwork_qty = sum(
        safe_float(item.get("quantity", 0))
        for item in rows
        if isinstance(item, dict)
        and item.get("item_code", "").startswith("FW")
    )

    return {
        "status": "PRELIMINARY",
        "created": now_string(),
        "project": project_name(),
        "items": rows,
        "total_items": len(rows),
        "total_amount": round(
            total_amount,
            2
        ),
        "concrete_m3": round(
            concrete_qty,
            3
        ),
        "formwork_m2": round(
            formwork_qty,
            3
        ),
        "reinforcement_kg": round(
            steel_kg,
            3
        ),
        "reinforcement_tonne": round(
            steel_kg / 1000.0,
            3
        ),
        "note": PRELIMINARY_NOTE,
    }


def page_boq_engine():

    st.title("💰 BOQ Engine")

    st.warning(
        "PRELIMINARY BOQ / ESTIMATE — NOT A CONTRACTUAL QUANTITY"
    )

    if st.button(
        "⚙️ Generate Preliminary BOQ",
        key="build17_generate_boq",
        width="stretch",
    ):

        st.session_state.boq_model = build_boq_model()

        st.success(
            "Preliminary BOQ generated."
        )

    model = st.session_state.boq_model

    if not isinstance(model, dict):
        st.info("Generate BOQ first.")
        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Concrete",
        f"{model.get('concrete_m3', 0):,.2f} m³"
    )

    c2.metric(
        "Steel",
        f"{model.get('reinforcement_tonne', 0):,.3f} t"
    )

    c3.metric(
        "Formwork",
        f"{model.get('formwork_m2', 0):,.2f} m²"
    )

    c4.metric(
        "Estimated Amount",
        f"₹ {model.get('total_amount', 0):,.0f}"
    )

    st.divider()

    items = model.get("items", [])

    if items:

        st.dataframe(
            items,
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download BOQ JSON",
            data=json_bytes(model),
            file_name="RAZASTR_PRELIMINARY_BOQ.json",
            mime="application/json",
            key="build17_boq_json",
            width="stretch",
        )

        st.download_button(
            "Download BOQ CSV",
            data=csv_bytes(items),
            file_name="RAZASTR_PRELIMINARY_BOQ.csv",
            mime="text/csv",
            key="build17_boq_csv",
            width="stretch",
        )


# =========================================================
# BOQ SUMMARY
# =========================================================

def page_boq_summary():

    st.title("📊 BOQ Summary")

    model = st.session_state.boq_model

    if not isinstance(model, dict):
        st.info("Generate BOQ first.")
        return

    c1, c2 = st.columns(2)

    c1.metric(
        "Estimated Cost",
        f"₹ {model.get('total_amount', 0):,.0f}"
    )

    c2.metric(
        "BOQ Items",
        model.get("total_items", 0)
    )

    st.subheader("Quantity Summary")

    summary = [
        {
            "Item": "Concrete",
            "Quantity": model.get(
                "concrete_m3",
                0
            ),
            "Unit": "m³",
        },
        {
            "Item": "Reinforcement",
            "Quantity": model.get(
                "reinforcement_kg",
                0
            ),
            "Unit": "kg",
        },
        {
            "Item": "Reinforcement",
            "Quantity": model.get(
                "reinforcement_tonne",
                0
            ),
            "Unit": "tonne",
        },
        {
            "Item": "Formwork",
            "Quantity": model.get(
                "formwork_m2",
                0
            ),
            "Unit": "m²",
        },
    ]

    st.dataframe(
        summary,
        width="stretch",
        hide_index=True,
    )


# =========================================================
# ENGINEER REVIEW
# =========================================================

def page_engineer_review():

    st.title("👷 Engineer Review & Approval")

    st.warning(
        "FINAL ENGINEERING APPROVAL MUST BE PERFORMED BY A QUALIFIED "
        "STRUCTURAL ENGINEER. RAZASTR DOES NOT AUTOMATICALLY APPROVE "
        "A STRUCTURE FOR CONSTRUCTION."
    )

    r = st.session_state.engineer_review_data

    r["engineer_name"] = st.text_input(
        "Engineer Name",
        value=str(
            r.get("engineer_name", "")
        ),
        key="build17_engineer_name",
    )

    r["engineer_registration"] = st.text_input(
        "Registration / License No.",
        value=str(
            r.get("engineer_registration", "")
        ),
        key="build17_engineer_registration",
    )

    r["review_date"] = st.date_input(
        "Review Date",
        key="build17_review_date",
    ).isoformat()

    r["status"] = st.selectbox(
        "Review Status",
        [
            "Pending Engineer Review",
            "Reviewed - Revisions Required",
            "Reviewed - Approved for Further Documentation",
        ],
        index=(
            [
                "Pending Engineer Review",
                "Reviewed - Revisions Required",
                "Reviewed - Approved for Further Documentation",
            ].index(
                r.get(
                    "status",
                    "Pending Engineer Review"
                )
            )
            if r.get(
                "status",
                "Pending Engineer Review"
            ) in [
                "Pending Engineer Review",
                "Reviewed - Revisions Required",
                "Reviewed - Approved for Further Documentation",
            ]
            else 0
        ),
        key="build17_review_status",
    )

    st.subheader("Approval Checklist")

    r["approve_structural_model"] = st.checkbox(
        "Structural Model Reviewed",
        value=bool(
            r.get(
                "approve_structural_model",
                False
            )
        ),
        key="build17_approve_model",
    )

    r["approve_bbs"] = st.checkbox(
        "BBS Reviewed",
        value=bool(
            r.get(
                "approve_bbs",
                False
            )
        ),
        key="build17_approve_bbs",
    )

    r["approve_boq"] = st.checkbox(
        "BOQ Reviewed",
        value=bool(
            r.get(
                "approve_boq",
                False
            )
        ),
        key="build17_approve_boq",
    )

    r["approve_drawings"] = st.checkbox(
        "Structural Drawings Reviewed",
        value=bool(
            r.get(
                "approve_drawings",
                False
            )
        ),
        key="build17_approve_drawings",
    )

    r["remarks"] = st.text_area(
        "Engineer Remarks",
        value=str(
            r.get("remarks", "")
        ),
        key="build17_engineer_remarks",
    )

    if st.button(
        "💾 Save Engineer Review",
        key="build17_save_review",
        width="stretch",
    ):

        review_record = {
            "timestamp": now_string(),
            **r,
        }

        st.session_state.engineer_review.append(
            review_record
        )

        st.success(
            "Engineer review record saved."
        )

    st.divider()

    checklist_ok = all([
        r.get(
            "approve_structural_model",
            False
        ),
        r.get(
            "approve_bbs",
            False
        ),
        r.get(
            "approve_boq",
            False
        ),
        r.get(
            "approve_drawings",
            False
        ),
    ])

    if checklist_ok:
        st.success(
            "Engineer checklist marked complete."
        )
    else:
        st.info(
            "Engineer checklist is not complete."
        )


# =========================================================
# STRUCTURAL DRAWING ENGINE
# =========================================================

def page_structural_drawing():

    st.title("📐 Structural Drawing Engine")

    model = st.session_state.structural_drawing_model

    if isinstance(model, dict):

        st.json(model)

    else:

        if st.button(
            "Generate Structural Drawing Model",
            key="build17_generate_drawing_model",
            width="stretch",
        ):

            model = {
                "status": "PRELIMINARY",
                "created": now_string(),
                "project": project_name(),
                "sheets": [
                    "S-01 COLUMN & GRID LAYOUT",
                    "S-02 BEAM LAYOUT",
                    "S-03 SLAB LAYOUT",
                    "S-04 FOUNDATION LAYOUT",
                    "S-05 STAIR STRUCTURAL LAYOUT",
                ],
                "notes": [
                    "All dimensions shall be verified before construction.",
                    "Structural design shall be checked by qualified engineer.",
                    "Architectural and structural drawings shall be coordinated.",
                    "Actual site conditions shall be verified.",
                ],
                "references": [
                    "IS 456",
                    "IS 875",
                    "IS 1893 where applicable",
                    "IS 13920 where applicable",
                    "IS 1904",
                ],
            }

            st.session_state.structural_drawing_model = model

            st.success(
                "Structural drawing model generated."
            )


# =========================================================
# FINAL DOCUMENTATION
# =========================================================

def build_final_package():

    package = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated": now_string(),
        "project": project_name(),
        "status": "PRELIMINARY / ENGINEER VERIFICATION REQUIRED",
        "warning": PRELIMINARY_NOTE,

        "project_data": get_current_project(),

        "materials": st.session_state.material_data,
        "soil": st.session_state.soil_data,
        "design_inputs": st.session_state.design_inputs,
        "foundation_inputs": st.session_state.foundation_inputs,

        "dxf_analysis": st.session_state.dxf_analysis_result,
        "architecture_detection":
            st.session_state.architecture_detection_result,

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

        "beam_design":
            st.session_state.beam_design_model,

        "column_design":
            st.session_state.column_design_model,

        "stair_model":
            st.session_state.stair_model,

        "foundation_model":
            st.session_state.foundation_model,

        "structural_drawing":
            st.session_state.structural_drawing_model,

        "bbs":
            st.session_state.bbs_model,

        "boq":
            st.session_state.boq_model,

        "engineer_review":
            st.session_state.engineer_review_data,

        "review_history":
            st.session_state.engineer_review,

    }

    return package


def page_final_documentation():

    st.title("📦 Final Documentation")

    st.warning(
        "FINAL PACKAGE = DOCUMENTATION PACKAGE ONLY. "
        "It is NOT construction approval."
    )

    if st.button(
        "📦 Build Final Documentation Package",
        key="build17_build_final_package",
        width="stretch",
    ):

        if not isinstance(
            st.session_state.bbs_model,
            dict
        ):
            st.warning(
                "BBS has not been generated."
            )

        if not isinstance(
            st.session_state.boq_model,
            dict
        ):
            st.warning(
                "BOQ has not been generated."
            )

        st.session_state.final_package = (
            build_final_package()
        )

        st.success(
            "Final documentation package assembled."
        )

    package = st.session_state.final_package

    if not isinstance(package, dict):
        st.info(
            "Build the final documentation package first."
        )
        return

    st.subheader("Package Status")

    st.error(
        "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
    )

    st.write(
        "Project:",
        package.get("project", "")
    )

    st.write(
        "Generated:",
        package.get("generated", "")
    )

    st.divider()

    st.subheader("Package Contents")

    contents = [
        "Project Data",
        "Material Data",
        "Soil Data",
        "Design Inputs",
        "DXF Analysis",
        "Architecture Detection",
        "Structural Model",
        "Grid Model",
        "Column Model",
        "Beam Model",
        "Load Model",
        "Slab Model",
        "Beam Design",
        "Column Design",
        "Stair Model",
        "Foundation Model",
        "Structural Drawing Model",
        "BBS",
        "BOQ",
        "Engineer Review",
    ]

    for item in contents:
        st.write("✓", item)

    st.divider()

    st.download_button(
        "⬇️ Download Complete JSON Package",
        data=json_bytes(package),
        file_name="RAZASTR_BUILD17_FINAL_PACKAGE.json",
        mime="application/json",
        key="build17_download_final_package",
        width="stretch",
    )


# =========================================================
# REPORT
# =========================================================

def page_report():

    st.title("📄 Project Report")

    package = build_final_package()

    st.error(
        "PRELIMINARY REPORT — ENGINEER VERIFICATION REQUIRED"
    )

    project = get_current_project()

    st.subheader("Project Information")

    if isinstance(project, dict):

        st.write(
            "Project Name:",
            project.get(
                "name",
                "Untitled"
            )
        )

        st.write(
            "Project ID:",
            project.get(
                "id",
                ""
            )
        )

    st.subheader("Engineering Status")

    review = st.session_state.engineer_review_data

    st.write(
        "Engineer:",
        review.get(
            "engineer_name",
            ""
        )
    )

    st.write(
        "Registration:",
        review.get(
            "engineer_registration",
            ""
        )
    )

    st.write(
        "Review Status:",
        review.get(
            "status",
            "Pending Engineer Review"
        )
    )

    st.divider()

    bbs = st.session_state.bbs_model
    boq = st.session_state.boq_model

    st.subheader("BBS")

    if isinstance(bbs, dict):

        st.write(
            "Total Steel:",
            f"{bbs.get('total_steel_kg', 0):,.2f} kg"
        )

        st.write(
            "Steel:",
            f"{bbs.get('total_steel_tonne', 0):,.3f} tonne"
        )

    else:
        st.info("BBS not generated.")

    st.subheader("BOQ")

    if isinstance(boq, dict):

        st.write(
            "Concrete:",
            f"{boq.get('concrete_m3', 0):,.3f} m³"
        )

        st.write(
            "Formwork:",
            f"{boq.get('formwork_m2', 0):,.3f} m²"
        )

        st.write(
            "Estimated Amount:",
            f"₹ {boq.get('total_amount', 0):,.2f}"
        )

    else:
        st.info("BOQ not generated.")

    st.divider()

    st.subheader("Applicable References")

    references = [
        "IS 456 — Plain and Reinforced Concrete",
        "IS 875 — Design Loads",
        "IS 1893 — Earthquake Resistant Design where applicable",
        "IS 13920 — Ductile Detailing where applicable",
        "IS 1904 — Foundations",
        "Applicable geotechnical recommendations",
        "Project architectural drawings",
    ]

    for ref in references:
        st.write("•", ref)

    st.divider()

    st.download_button(
        "Download Report JSON",
        data=json_bytes(package),
        file_name="RAZASTR_BUILD17_REPORT.json",
        mime="application/json",
        key="build17_report_json",
        width="stretch",
    )


# =========================================================
# ABOUT
# =========================================================

def page_about():

    st.title("ℹ️ About RAZASTR")

    st.header("RAZASTR")

    st.write(
        "Structural Engineering Automation Workflow"
    )

    st.write(
        "Architecture → Structural Model → Design → "
        "Foundation → Drawing → BBS → BOQ → "
        "Engineer Review → Documentation"
    )

    st.warning(PRELIMINARY_NOTE)

    st.subheader("BUILD 17")

    st.write(
        "Final Documentation + Engineer Approval workflow."
    )

    st.subheader("Engineering Principle")

    st.write(
        "Automation assists the engineer; it does not replace "
        "engineering judgement, structural analysis, site verification, "
        "code compliance, or statutory approval."
    )


# =========================================================
# ROUTER
# =========================================================

if page == "Dashboard":
    page_dashboard()

elif page == "Projects":
    page_projects()

elif page == "Materials":
    page_materials()

elif page == "Soil":
    page_soil()

elif page == "Architecture":
    page_architecture()

elif page == "DXF Analysis":
    page_dxf_analysis()

elif page == "Architecture Detection":
    page_architecture_detection()

elif page == "Structural Model":
    page_structural_model()

elif page == "Grid Engine":
    page_generic_model(
        "📏 Grid Engine",
        "grid_model"
    )

elif page == "Column Engine":
    page_generic_model(
        "🏛️ Column Engine",
        "column_model"
    )

elif page == "Beam Engine":
    page_generic_model(
        "📐 Beam Engine",
        "beam_model"
    )

elif page == "Design Inputs":
    page_design_inputs()

elif page == "Load Engine":
    page_generic_model(
        "⚖️ Load Engine",
        "load_model"
    )

elif page == "Slab Engine":
    page_generic_model(
        "▦ Slab Engine",
        "slab_model"
    )

elif page == "Beam Design":
    page_generic_model(
        "📐 Beam Design",
        "beam_design_model"
    )

elif page == "Column Design":
    page_generic_model(
        "🏛️ Column Design",
        "column_design_model"
    )

elif page == "Stair Engine":
    page_generic_model(
        "🪜 Stair Engine",
        "stair_model"
    )

elif page == "Foundation Inputs":
    page_foundation_inputs()

elif page == "Foundation Engine":
    page_generic_model(
        "🪨 Foundation Engine",
        "foundation_model"
    )

elif page == "Foundation Summary":
    page_generic_model(
        "🪨 Foundation Summary",
        "foundation_model"
    )

elif page == "Structural Drawing Engine":
    page_structural_drawing()

elif page == "Engineer Review":
    page_engineer_review()

elif page == "BBS Inputs":
    page_bbs_inputs()

elif page == "BBS Engine":
    page_bbs_engine()

elif page == "BBS Summary":
    page_bbs_summary()

elif page == "BOQ Inputs":
    page_boq_inputs()

elif page == "BOQ Engine":
    page_boq_engine()

elif page == "BOQ Summary":
    page_boq_summary()

elif page == "Final Documentation":
    page_final_documentation()

elif page == "Report":
    page_report()

elif page == "About":
    page_about()
