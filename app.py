import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR - BUILD 14
# STRUCTURAL DRAWING ENGINE
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

APP_VERSION = "BUILD 14 - STRUCTURAL DRAWING ENGINE"


# =========================================================
# DEFAULT DATA
# =========================================================

DEFAULT_MATERIAL_DATA = {
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
    "unit_weight_rc": 25.0,
    "unit_weight_masonry": 20.0,
}

DEFAULT_SOIL_DATA = {
    "soil_type": "Medium Dense Soil",
    "sbc": 150.0,
    "water_table": 2.0,
    "soil_density": 18.0,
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

        "engineer_review": [],
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():

    if not isinstance(st.session_state.projects, list):
        st.session_state.projects = []

    # Remove invalid legacy project objects
    st.session_state.projects = [
        p for p in st.session_state.projects
        if isinstance(p, dict)
    ]

    if not isinstance(st.session_state.architecture_files, list):
        st.session_state.architecture_files = []

    # Remove raw UploadedFile objects from state
    st.session_state.architecture_files = [
        f for f in st.session_state.architecture_files
        if isinstance(f, dict)
    ]

    dict_keys = [
        "material_data",
        "soil_data",
        "design_inputs",
        "foundation_inputs",
    ]

    for key in dict_keys:
        if not isinstance(st.session_state.get(key), dict):
            st.session_state[key] = {}

    model_keys = [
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
    ]

    for key in model_keys:
        value = st.session_state.get(key)
        if value is not None and not isinstance(value, dict):
            st.session_state[key] = None

    if not isinstance(st.session_state.engineer_review, list):
        st.session_state.engineer_review = []


init_state()
sanitize_state()


# =========================================================
# HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def make_project_id():
    return datetime.now().strftime("RAZA-%Y%m%d-%H%M%S")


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


def create_project(
    name,
    client,
    location,
    building_type,
    floors,
    floor_height,
):

    project = {
        "id": make_project_id(),
        "name": name,
        "client": client,
        "location": location,
        "building_type": building_type,
        "floors": floors,
        "floor_height": floor_height,

        "status": "Project Created",

        "architecture_uploaded": False,
        "architecture_detected": False,

        "structural_model_created": False,
        "grid_created": False,
        "columns_created": False,
        "beams_created": False,

        "slab_created": False,
        "stair_created": False,
        "foundation_created": False,

        "drawing_created": False,

        "created_at": now_string(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    try:
        suffix = os.path.splitext(uploaded_file.name)[1]

        temp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        )

        temp_file.write(uploaded_file.getbuffer())
        temp_file.close()

        metadata = {
            "name": uploaded_file.name,
            "type": uploaded_file.type,
            "size": uploaded_file.size,
            "path": temp_file.name,
            "saved_at": now_string(),
        }

        return metadata

    except Exception:
        return None


def latest_architecture_file():

    if not st.session_state.architecture_files:
        return None

    return st.session_state.architecture_files[-1]


# =========================================================
# DRAWING ENGINE
# =========================================================

def build_structural_drawing_model():

    project = get_current_project()

    if project is None:
        return {
            "success": False,
            "message": "No active project."
        }

    grid = st.session_state.get("grid_model") or {}
    columns = st.session_state.get("column_model") or {}
    beams = st.session_state.get("beam_model") or {}
    slabs = st.session_state.get("slab_model") or {}
    stairs = st.session_state.get("stair_model") or {}
    foundation = st.session_state.get("foundation_model") or {}

    drawing = {
        "success": True,
        "created_at": now_string(),

        "project": {
            "id": project.get("id"),
            "name": project.get("name"),
            "client": project.get("client"),
            "location": project.get("location"),
            "building_type": project.get("building_type"),
            "floors": project.get("floors"),
            "floor_height": project.get("floor_height"),
        },

        "general_notes": [
            "PRELIMINARY STRUCTURAL DRAWING",
            "ALL DIMENSIONS SHALL BE VERIFIED BEFORE CONSTRUCTION.",
            "FINAL STRUCTURAL DESIGN SHALL BE CHECKED BY A QUALIFIED STRUCTURAL ENGINEER.",
            "ARCHITECTURAL AND STRUCTURAL COORDINATION IS REQUIRED.",
            "FOUNDATION DESIGN SHALL BE VERIFIED AGAINST ACTUAL GEOTECHNICAL DATA.",
        ],

        "references": [
            "IS 456",
            "IS 875",
            "IS 1893 where applicable",
            "IS 13920 where applicable",
            "IS 1904",
            "Applicable geotechnical provisions",
        ],

        "grid": grid,
        "columns": columns,
        "beams": beams,
        "slabs": slabs,
        "stairs": stairs,
        "foundation": foundation,

        "sheets": [],
    }

    # -----------------------------------------------------
    # SHEET 01 - COLUMN LAYOUT
    # -----------------------------------------------------

    drawing["sheets"].append({
        "sheet_no": "S-01",
        "title": "COLUMN & GRID LAYOUT",
        "content": [
            "Grid lines",
            "Grid dimensions",
            "Column positions",
            "Column marks",
            "Column sizes",
        ],
    })

    # -----------------------------------------------------
    # SHEET 02 - BEAM LAYOUT
    # -----------------------------------------------------

    drawing["sheets"].append({
        "sheet_no": "S-02",
        "title": "BEAM LAYOUT",
        "content": [
            "Beam centerlines",
            "Beam marks",
            "Beam sizes",
            "Grid references",
        ],
    })

    # -----------------------------------------------------
    # SHEET 03 - SLAB LAYOUT
    # -----------------------------------------------------

    drawing["sheets"].append({
        "sheet_no": "S-03",
        "title": "SLAB LAYOUT",
        "content": [
            "Slab panels",
            "Slab marks",
            "One-way / two-way identification",
            "Preliminary thickness",
        ],
    })

    # -----------------------------------------------------
    # SHEET 04 - FOUNDATION
    # -----------------------------------------------------

    drawing["sheets"].append({
        "sheet_no": "S-04",
        "title": "FOUNDATION LAYOUT",
        "content": [
            "Footing positions",
            "Footing marks",
            "Footing dimensions",
            "Foundation depth",
            "Preliminary reinforcement information",
        ],
    })

    # -----------------------------------------------------
    # SHEET 05 - STAIR
    # -----------------------------------------------------

    drawing["sheets"].append({
        "sheet_no": "S-05",
        "title": "STAIR STRUCTURAL LAYOUT",
        "content": [
            "Stair geometry",
            "Flight arrangement",
            "Landing",
            "Preliminary stair reinforcement information",
        ],
    })

    return drawing


# =========================================================
# DRAWING STATISTICS
# =========================================================

def drawing_statistics(model):

    if not isinstance(model, dict):
        return {
            "grids": 0,
            "columns": 0,
            "beams": 0,
            "slabs": 0,
            "footings": 0,
            "stairs": 0,
        }

    grid = model.get("grid") or {}
    columns = model.get("columns") or {}
    beams = model.get("beams") or {}
    slabs = model.get("slabs") or {}
    foundation = model.get("foundation") or {}
    stairs = model.get("stairs") or {}

    return {
        "grids": len(grid.get("grid_lines", [])),
        "columns": len(columns.get("columns", [])),
        "beams": len(beams.get("beams", [])),
        "slabs": len(slabs.get("slabs", [])),
        "footings": len(foundation.get("footings", [])),
        "stairs": len(stairs.get("flights", [])),
    }


# =========================================================
# PAGE - DASHBOARD
# =========================================================

def page_dashboard():

    st.title("🏗️ RAZASTR")
    st.caption(APP_VERSION)

    project = get_current_project()

    if project is None:

        st.info("No active project.")

        st.markdown(
            """
            ### RAZASTR Structural Automation

            Architecture → Structural Model → Grid → Column → Beam →
            Slab → Stair → Foundation → Structural Drawing

            **BUILD 14:** Structural Drawing Engine
            """
        )

        return

    st.subheader("Active Project")

    st.write(
        f"**{project.get('name', 'Unnamed Project')}**"
    )

    st.write(
        f"{project.get('building_type', '-')}"
        f" | {project.get('floors', 0)} Floors"
        f" | {project.get('location', '-')}"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Architecture",
        "✓" if project.get("architecture_uploaded") else "—"
    )

    c2.metric(
        "Grid",
        "✓" if project.get("grid_created") else "—"
    )

    c3.metric(
        "Foundation",
        "✓" if project.get("foundation_created") else "—"
    )

    c4.metric(
        "Drawing",
        "✓" if project.get("drawing_created") else "—"
    )


# =========================================================
# PAGE - PROJECTS
# =========================================================

def page_projects():

    st.title("📁 Projects")

    with st.form("build14_project_form"):

        name = st.text_input(
            "Project Name",
            key="build14_project_name"
        )

        client = st.text_input(
            "Client",
            key="build14_client"
        )

        location = st.text_input(
            "Location",
            key="build14_location"
        )

        building_type = st.selectbox(
            "Building Type",
            [
                "Residential",
                "Commercial",
                "Industrial",
                "Institutional",
                "Other",
            ],
            key="build14_building_type"
        )

        floors = st.number_input(
            "Number of Floors",
            min_value=1,
            max_value=50,
            value=2,
            step=1,
            key="build14_floors"
        )

        floor_height = st.number_input(
            "Floor Height (m)",
            min_value=2.0,
            max_value=8.0,
            value=3.0,
            step=0.1,
            key="build14_floor_height"
        )

        submitted = st.form_submit_button(
            "Create Project",
            width="stretch"
        )

    if submitted:

        if not name.strip():

            st.error("Project name required.")

        else:

            project = create_project(
                name,
                client,
                location,
                building_type,
                floors,
                floor_height,
            )

            st.success(
                f"Project created: {project['name']}"
            )

            st.rerun()

    st.divider()

    if not st.session_state.projects:

        st.info("No projects created.")

        return

    for project in st.session_state.projects:

        if not isinstance(project, dict):
            continue

        pid = project.get("id", "")

        with st.container(border=True):

            st.write(
                f"### {project.get('name', 'Unnamed')}"
            )

            st.write(
                f"ID: {pid}"
            )

            st.write(
                f"{project.get('building_type', '-')}"
                f" | Floors: {project.get('floors', 0)}"
            )

            if st.button(
                "Set Active",
                key=f"build14_set_project_{pid}"
            ):

                st.session_state.current_project = pid

                st.success("Project selected.")
                st.rerun()


# =========================================================
# PAGE - MATERIALS
# =========================================================

def page_materials():

    st.title("🧱 Materials")

    material = st.session_state.material_data

    concrete_options = [
        "M20",
        "M25",
        "M30",
        "M35",
        "M40",
    ]

    steel_options = [
        "Fe415",
        "Fe500",
        "Fe550",
    ]

    current_concrete = material.get(
        "concrete_grade",
        "M25"
    )

    current_steel = material.get(
        "steel_grade",
        "Fe500"
    )

    concrete_index = (
        concrete_options.index(current_concrete)
        if current_concrete in concrete_options
        else 1
    )

    steel_index = (
        steel_options.index(current_steel)
        if current_steel in steel_options
        else 1
    )

    material["concrete_grade"] = st.selectbox(
        "Concrete Grade",
        concrete_options,
        index=concrete_index,
        key="build14_concrete_grade"
    )

    material["steel_grade"] = st.selectbox(
        "Steel Grade",
        steel_options,
        index=steel_index,
        key="build14_steel_grade"
    )

    material["unit_weight_rc"] = st.number_input(
        "RC Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=safe_float(
            material.get("unit_weight_rc"),
            25.0
        ),
        step=0.5,
        key="build14_rc_unit_weight"
    )

    material["unit_weight_masonry"] = st.number_input(
        "Masonry Unit Weight (kN/m³)",
        min_value=10.0,
        max_value=25.0,
        value=safe_float(
            material.get("unit_weight_masonry"),
            20.0
        ),
        step=0.5,
        key="build14_masonry_unit_weight"
    )


# =========================================================
# PAGE - SOIL
# =========================================================

def page_soil():

    st.title("🌍 Soil Data")

    soil = st.session_state.soil_data

    soil_options = [
        "Loose Soil",
        "Medium Dense Soil",
        "Dense Soil",
        "Rock / Very Dense",
    ]

    current_soil = soil.get(
        "soil_type",
        "Medium Dense Soil"
    )

    soil_index = (
        soil_options.index(current_soil)
        if current_soil in soil_options
        else 1
    )

    soil["soil_type"] = st.selectbox(
        "Soil Type",
        soil_options,
        index=soil_index,
        key="build14_soil_type"
    )

    soil["sbc"] = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            soil.get("sbc"),
            150.0
        ),
        step=5.0,
        key="build14_sbc"
    )

    soil["water_table"] = st.number_input(
        "Water Table Depth (m)",
        min_value=0.0,
        max_value=50.0,
        value=safe_float(
            soil.get("water_table"),
            2.0
        ),
        step=0.1,
        key="build14_water_table"
    )

    soil["soil_density"] = st.number_input(
        "Soil Density (kN/m³)",
        min_value=10.0,
        max_value=25.0,
        value=safe_float(
            soil.get("soil_density"),
            18.0
        ),
        step=0.5,
        key="build14_soil_density"
    )

    st.warning(
        "SBC must be verified from the actual geotechnical report."
    )


# =========================================================
# PAGE - ARCHITECTURE
# =========================================================

def page_architecture():

    st.title("🏠 Architecture Plan")

    project = get_current_project()

    if project is None:

        st.warning("Create/select a project first.")

        return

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
        key="build14_architecture_upload"
    )

    if uploaded is not None:

        if st.button(
            "Save Architecture File",
            key="build14_save_architecture"
        ):

            metadata = save_uploaded_file(uploaded)

            if metadata:

                st.session_state.architecture_files.append(
                    metadata
                )

                project["architecture_uploaded"] = True

                st.success(
                    f"Saved: {metadata['name']}"
                )

            else:

                st.error(
                    "Unable to save uploaded file."
                )

    latest = latest_architecture_file()

    if latest:

        st.success(
            f"Latest file: {latest.get('name', '-')}"
        )

        st.write(
            f"Size: {latest.get('size', 0)} bytes"
        )


# =========================================================
# PAGE - DXF ANALYSIS
# =========================================================

def page_dxf():

    st.title("📐 DXF Analysis")

    data = st.session_state.get(
        "dxf_analysis_result"
    )

    if not isinstance(data, dict):

        st.info(
            "No DXF analysis data available."
        )

        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Lines",
        safe_int(data.get("lines"))
    )

    c2.metric(
        "Polylines",
        safe_int(data.get("polylines"))
    )

    c3.metric(
        "Circles",
        safe_int(data.get("circles"))
    )

    c4.metric(
        "Layers",
        safe_int(data.get("layers"))
    )

    st.json(data)


# =========================================================
# PAGE - ARCHITECTURE DETECTION
# =========================================================

def page_detection():

    st.title("🔍 Architecture Element Detection")

    detection = st.session_state.get(
        "architecture_detection_result"
    )

    if not isinstance(detection, dict):

        st.info(
            "No architecture detection result."
        )

        return

    if not detection.get("success"):

        st.error(
            detection.get(
                "message",
                "Detection failed."
            )
        )

        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Walls",
        len(detection.get("walls", []))
    )

    c2.metric(
        "Doors",
        len(detection.get("doors", []))
    )

    c3.metric(
        "Windows",
        len(detection.get("windows", []))
    )

    c4.metric(
        "Rooms",
        len(detection.get("rooms", []))
    )

    st.json(detection)


# =========================================================
# PAGE - STRUCTURAL MODEL
# =========================================================

def page_structural_model():

    st.title("🏗️ Structural Building Model")

    model = st.session_state.get(
        "structural_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Structural model not available."
        )

        return

    st.json(model)


# =========================================================
# PAGE - GRID
# =========================================================

def page_grid():

    st.title("📏 Grid Engine")

    grid = st.session_state.get(
        "grid_model"
    )

    if not isinstance(grid, dict):

        st.info("Grid model not available.")

        return

    grid_lines = grid.get(
        "grid_lines",
        []
    )

    st.metric(
        "Grid Lines",
        len(grid_lines)
    )

    if grid_lines:

        st.dataframe(
            grid_lines,
            width="stretch"
        )

    st.json(grid)


# =========================================================
# PAGE - COLUMN
# =========================================================

def page_columns():

    st.title("🏢 Intelligent Column Engine")

    model = st.session_state.get(
        "column_model"
    )

    if not isinstance(model, dict):

        st.info("Column model not available.")

        return

    columns = model.get(
        "columns",
        []
    )

    st.metric(
        "Columns",
        len(columns)
    )

    if columns:

        st.dataframe(
            columns,
            width="stretch"
        )


# =========================================================
# PAGE - BEAM
# =========================================================

def page_beams():

    st.title("📏 Intelligent Beam Engine")

    model = st.session_state.get(
        "beam_model"
    )

    if not isinstance(model, dict):

        st.info("Beam model not available.")

        return

    beams = model.get(
        "beams",
        []
    )

    st.metric(
        "Beams",
        len(beams)
    )

    if beams:

        st.dataframe(
            beams,
            width="stretch"
        )


# =========================================================
# PAGE - DESIGN INPUTS
# =========================================================

def page_design_inputs():

    st.title("⚙️ Design Inputs")

    data = st.session_state.design_inputs

    data["floor_finish_load"] = st.number_input(
        "Floor Finish Load (kN/m²)",
        min_value=0.0,
        value=safe_float(
            data.get("floor_finish_load"),
            1.0
        ),
        step=0.1,
        key="build14_floor_finish"
    )

    data["ceiling_services_load"] = st.number_input(
        "Ceiling / Services Load (kN/m²)",
        min_value=0.0,
        value=safe_float(
            data.get("ceiling_services_load"),
            0.25
        ),
        step=0.05,
        key="build14_ceiling"
    )

    data["live_load"] = st.number_input(
        "Live Load (kN/m²)",
        min_value=0.0,
        value=safe_float(
            data.get("live_load"),
            2.0
        ),
        step=0.1,
        key="build14_live"
    )

    data["wall_load"] = st.number_input(
        "Wall Load (kN/m)",
        min_value=0.0,
        value=safe_float(
            data.get("wall_load"),
            8.0
        ),
        step=0.5,
        key="build14_wall"
    )


# =========================================================
# PAGE - LOAD ENGINE
# =========================================================

def page_load():

    st.title("⚖️ Load Engine")

    model = st.session_state.get(
        "load_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Load model not available."
        )

        return

    st.json(model)


# =========================================================
# PAGE - SLAB
# =========================================================

def page_slab():

    st.title("⬛ Slab Engine")

    model = st.session_state.get(
        "slab_model"
    )

    if not isinstance(model, dict):

        st.info("Slab model not available.")

        return

    slabs = model.get(
        "slabs",
        []
    )

    st.metric(
        "Slab Panels",
        len(slabs)
    )

    if slabs:

        st.dataframe(
            slabs,
            width="stretch"
        )


# =========================================================
# PAGE - BEAM DESIGN
# =========================================================

def page_beam_design():

    st.title("📊 Beam Design")

    model = st.session_state.get(
        "beam_design_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Beam design model not available."
        )

        return

    st.json(model)


# =========================================================
# PAGE - COLUMN DESIGN
# =========================================================

def page_column_design():

    st.title("📊 Column Design")

    model = st.session_state.get(
        "column_design_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Column design model not available."
        )

        return

    st.json(model)


# =========================================================
# PAGE - STAIR
# =========================================================

def page_stair():

    st.title("🪜 Stair Engine")

    model = st.session_state.get(
        "stair_model"
    )

    if not isinstance(model, dict):

        st.info("Stair model not available.")

        return

    st.json(model)


# =========================================================
# PAGE - FOUNDATION INPUTS
# =========================================================

def page_foundation_inputs():

    st.title("🧱 Foundation Inputs")

    data = st.session_state.foundation_inputs

    data["sbc"] = st.number_input(
        "SBC (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            data.get("sbc"),
            150.0
        ),
        step=5.0,
        key="build14_found_sbc"
    )

    data["foundation_depth"] = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        max_value=10.0,
        value=safe_float(
            data.get("foundation_depth"),
            1.5
        ),
        step=0.1,
        key="build14_found_depth"
    )

    data["initial_thickness"] = st.number_input(
        "Initial Footing Thickness (m)",
        min_value=0.15,
        max_value=1.50,
        value=safe_float(
            data.get("initial_thickness"),
            0.45
        ),
        step=0.05,
        key="build14_found_thickness"
    )


# =========================================================
# PAGE - FOUNDATION ENGINE
# =========================================================

def page_foundation():

    st.title("🧱 Foundation Engine")

    model = st.session_state.get(
        "foundation_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Foundation model not available."
        )

        return

    footings = model.get(
        "footings",
        []
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Footings",
        len(footings)
    )

    c2.metric(
        "SBC",
        model.get("sbc", "-")
    )

    c3.metric(
        "Status",
        model.get("status", "-")
    )

    if footings:

        st.dataframe(
            footings,
            width="stretch"
        )


# =========================================================
# PAGE - FOUNDATION SUMMARY
# =========================================================

def page_foundation_summary():

    st.title("📋 Foundation Summary")

    model = st.session_state.get(
        "foundation_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Foundation summary not available."
        )

        return

    st.json(model)


# =========================================================
# BUILD 14 DRAWING GENERATOR
# =========================================================

def page_drawing_engine():

    st.title("📐 Structural Drawing Engine")

    st.caption(
        "BUILD 14 — Preliminary Structural Drawing Generation"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Please create/select a project first."
        )

        return

    st.subheader(
        f"Project: {project.get('name', '-')}"
    )

    st.markdown(
        """
        ### Drawing Workflow

        **Architecture**
        ↓  
        **Grid**
        ↓  
        **Column**
        ↓  
        **Beam**
        ↓  
        **Slab**
        ↓  
        **Stair**
        ↓  
        **Foundation**
        ↓  
        **Structural Drawing Model**
        """
    )

    st.divider()

    stats = drawing_statistics(
        st.session_state.get(
            "structural_drawing_model"
        )
    )

    c1, c2, c3, c4, c5, c6 = st.columns(6)

    c1.metric(
        "Grids",
        stats["grids"]
    )

    c2.metric(
        "Columns",
        stats["columns"]
    )

    c3.metric(
        "Beams",
        stats["beams"]
    )

    c4.metric(
        "Slabs",
        stats["slabs"]
    )

    c5.metric(
        "Footings",
        stats["footings"]
    )

    c6.metric(
        "Stairs",
        stats["stairs"]
    )

    st.divider()

    if st.button(
        "🚀 GENERATE STRUCTURAL DRAWING MODEL",
        key="build14_generate_drawing",
        width="stretch"
    ):

        model = build_structural_drawing_model()

        st.session_state.structural_drawing_model = model

        if model.get("success"):

            project["drawing_created"] = True
            project["status"] = "Structural Drawing Model Generated"

            st.success(
                "Structural drawing model generated successfully."
            )

        else:

            st.error(
                model.get(
                    "message",
                    "Drawing generation failed."
                )
            )

    model = st.session_state.get(
        "structural_drawing_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Click the button above to generate the drawing model."
        )

        return

    if not model.get("success"):

        st.error(
            model.get(
                "message",
                "Drawing model failed."
            )
        )

        return

    st.divider()

    st.subheader("📄 Drawing Sheets")

    for sheet in model.get("sheets", []):

        with st.container(border=True):

            st.markdown(
                f"### {sheet.get('sheet_no', '-')}"
                f" — {sheet.get('title', '-')}"
            )

            for item in sheet.get(
                "content",
                []
            ):

                st.write(
                    f"• {item}"
                )

    st.divider()

    st.subheader("📝 General Structural Notes")

    for note in model.get(
        "general_notes",
        []
    ):

        st.write(
            f"• {note}"
        )

    st.subheader("📚 Reference Standards")

    for ref in model.get(
        "references",
        []
    ):

        st.write(
            f"• {ref}"
        )

    st.divider()

    st.subheader("🔎 Structural Drawing Data")

    drawing_json = json.dumps(
        model,
        indent=2,
        default=str
    )

    st.download_button(
        "⬇️ Download Drawing Model JSON",
        data=drawing_json,
        file_name="RAZASTR_BUILD14_STRUCTURAL_DRAWING.json",
        mime="application/json",
        key="build14_download_json",
        width="stretch"
    )


# =========================================================
# PAGE - ENGINEER REVIEW
# =========================================================

def page_review():

    st.title("👷 Engineer Review")

    st.subheader(
        "RAZASTR Approval Workflow"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "No active project."
        )

        return

    model = st.session_state.get(
        "structural_drawing_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Generate the structural drawing model first."
        )

        return

    stats = drawing_statistics(model)

    st.write(
        "### Automated Pre-Review"
    )

    checks = [
        (
            "Grid model available",
            stats["grids"] > 0
        ),
        (
            "Column model available",
            stats["columns"] > 0
        ),
        (
            "Beam model available",
            stats["beams"] > 0
        ),
        (
            "Slab model available",
            stats["slabs"] > 0
        ),
        (
            "Foundation model available",
            stats["footings"] > 0
        ),
    ]

    for name, status in checks:

        if status:
            st.success(
                f"✓ {name}"
            )
        else:
            st.warning(
                f"⚠ {name}"
            )

    st.divider()

    st.warning(
        """
        FINAL STRUCTURAL APPROVAL IS NOT AUTOMATED.

        The generated model is preliminary and must be verified by
        a qualified structural engineer against structural analysis,
        applicable IS codes, actual site conditions, geotechnical data,
        architectural coordination, serviceability and constructability.
        """
    )

    engineer_name = st.text_input(
        "Engineer / Reviewer Name",
        key="build14_engineer_name"
    )

    remarks = st.text_area(
        "Review Remarks",
        key="build14_review_remarks"
    )

    if st.button(
        "Save Review",
        key="build14_save_review",
        width="stretch"
    ):

        review = {
            "project_id": project.get("id"),
            "engineer": engineer_name,
            "remarks": remarks,
            "date": now_string(),
            "status": "Pending Final Engineering Approval",
        }

        st.session_state.engineer_review.append(
            review
        )

        st.success(
            "Review saved."
        )


# =========================================================
# PAGE - REPORT
# =========================================================

def page_report():

    st.title("📑 Structural Report")

    project = get_current_project()

    if project is None:

        st.warning(
            "No active project."
        )

        return

    model = st.session_state.get(
        "structural_drawing_model"
    )

    if not isinstance(model, dict):

        st.info(
            "Generate structural drawing model first."
        )

        return

    stats = drawing_statistics(model)

    report = {
        "application": "RAZASTR",
        "version": APP_VERSION,

        "project": project,

        "drawing_statistics": stats,

        "material": st.session_state.material_data,

        "soil": st.session_state.soil_data,

        "design_inputs": st.session_state.design_inputs,

        "foundation_inputs": st.session_state.foundation_inputs,

        "drawing_model": model,

        "engineer_review":
            st.session_state.engineer_review,

        "generated_at": now_string(),
    }

    st.subheader("Project Summary")

    st.write(
        f"**Project:** {project.get('name', '-')}"
    )

    st.write(
        f"**Client:** {project.get('client', '-')}"
    )

    st.write(
        f"**Location:** {project.get('location', '-')}"
    )

    st.write(
        f"**Floors:** {project.get('floors', '-')}"
    )

    st.divider()

    st.subheader(
        "Structural Drawing Statistics"
    )

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "Grid",
        stats["grids"]
    )

    c2.metric(
        "Columns",
        stats["columns"]
    )

    c3.metric(
        "Beams",
        stats["beams"]
    )

    c4.metric(
        "Slabs",
        stats["slabs"]
    )

    c5.metric(
        "Footings",
        stats["footings"]
    )

    st.divider()

    report_json = json.dumps(
        report,
        indent=2,
        default=str
    )

    st.download_button(
        "⬇️ Download Structural Report JSON",
        data=report_json,
        file_name="RAZASTR_BUILD14_REPORT.json",
        mime="application/json",
        key="build14_report_download",
        width="stretch"
    )


# =========================================================
# PAGE - ABOUT / SAFETY
# =========================================================

def page_about():

    st.title("ℹ️ RAZASTR")

    st.write(
        f"**Version:** {APP_VERSION}"
    )

    st.markdown(
        """
        ### Current Workflow

        Architecture Plan  
        ↓  
        Architecture Detection  
        ↓  
        Structural Model  
        ↓  
        Grid Engine  
        ↓  
        Column Engine  
        ↓  
        Beam Engine  
        ↓  
        Load / Slab / Design  
        ↓  
        Stair Engine  
        ↓  
        Foundation Engine  
        ↓  
        **Structural Drawing Engine**
        """
    )

    st.divider()

    st.warning(
        """
        RAZASTR provides preliminary engineering automation.

        It does NOT replace:
        - Structural analysis
        - Site investigation
        - Geotechnical report
        - Applicable IS code checks
        - Architectural coordination
        - Seismic checks
        - Detailed reinforcement design
        - Engineer's professional review
        """
    )


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(APP_VERSION)

project = get_current_project()

if project:

    st.sidebar.success(
        f"Active: {project.get('name', '-')}"
    )

else:

    st.sidebar.info(
        "No active project"
    )


menu = st.sidebar.radio(
    "Navigation",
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
        "Report",
        "About",
    ],
    key="build14_navigation"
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
    page_dxf()

elif menu == "Architecture Detection":
    page_detection()

elif menu == "Structural Model":
    page_structural_model()

elif menu == "Grid Engine":
    page_grid()

elif menu == "Column Engine":
    page_columns()

elif menu == "Beam Engine":
    page_beams()

elif menu == "Design Inputs":
    page_design_inputs()

elif menu == "Load Engine":
    page_load()

elif menu == "Slab Engine":
    page_slab()

elif menu == "Beam Design":
    page_beam_design()

elif menu == "Column Design":
    page_column_design()

elif menu == "Stair Engine":
    page_stair()

elif menu == "Foundation Inputs":
    page_foundation_inputs()

elif menu == "Foundation Engine":
    page_foundation()

elif menu == "Foundation Summary":
    page_foundation_summary()

elif menu == "Structural Drawing Engine":
    page_drawing_engine()

elif menu == "Engineer Review":
    page_review()

elif menu == "Report":
    page_report()

elif menu == "About":
    page_about()


# =========================================================
# RESET
# =========================================================

st.sidebar.divider()

if st.sidebar.button(
    "🔄 Reset Session",
    key="build14_reset_session",
    width="stretch"
):

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    init_state()

    st.rerun()
