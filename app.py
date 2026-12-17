import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR - BUILD 13
# FOUNDATION ENGINE
# BUILD 1-12 FEATURES PRESERVED / HARDENED
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

# =========================================================
# OPTIONAL DXF LIBRARY
# =========================================================

try:
    import ezdxf
    EZDXF_AVAILABLE = True
except Exception:
    EZDXF_AVAILABLE = False


# =========================================================
# CONSTANTS
# =========================================================

APP_VERSION = "BUILD 13 - FOUNDATION ENGINE"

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

        "architecture_files": [],

        # IMPORTANT:
        # Never use "architecture_detection" as a widget key.
        "architecture_detection_result": None,

        "dxf_analysis_result": None,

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

        "stair_model": None,

        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),
        "foundation_model": None,

        "engineer_review": [],
        "last_action": "",
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_projects():
    """
    Repairs old project records from previous builds.

    Prevents:
    KeyError: 'id'
    """

    projects = st.session_state.get("projects", [])

    if not isinstance(projects, list):
        st.session_state.projects = []
        return

    cleaned = []

    for index, project in enumerate(projects):

        if not isinstance(project, dict):
            continue

        project = dict(project)

        if not project.get("id"):
            project["id"] = (
                "PRJ-RECOVERED-"
                + datetime.now().strftime("%Y%m%d%H%M%S")
                + f"-{index}"
            )

        if not project.get("name"):
            project["name"] = "Recovered Project"

        if not project.get("client"):
            project["client"] = ""

        if not project.get("created"):
            project["created"] = now_string()

        if not project.get("updated"):
            project["updated"] = now_string()

        cleaned.append(project)

    st.session_state.projects = cleaned

    current_project = st.session_state.get("current_project")

    if current_project:
        valid_ids = {
            project.get("id")
            for project in cleaned
            if isinstance(project, dict)
        }

        if current_project not in valid_ids:
            st.session_state.current_project = (
                cleaned[0].get("id")
                if cleaned
                else None
            )


def sanitize_architecture_files():
    """
    IMPORTANT:
    Raw Streamlit UploadedFile objects are never allowed
    inside architecture_files.

    This repairs old session state where UploadedFile was stored.
    """

    files = st.session_state.get("architecture_files", [])

    if not isinstance(files, list):
        st.session_state.architecture_files = []
        return

    cleaned = []

    for item in files:

        # Only dictionaries are valid stored metadata.
        if not isinstance(item, dict):
            continue

        path = item.get("path")

        if not path:
            continue

        cleaned.append(
            {
                "name": str(
                    item.get("name", "Architecture File")
                ),
                "path": str(path),
                "size": safe_int(
                    item.get("size", 0),
                    0
                ),
                "uploaded": str(
                    item.get(
                        "uploaded",
                        now_string()
                    )
                ),
            }
        )

    st.session_state.architecture_files = cleaned


def sanitize_dict_state():

    dict_keys = [
        "material_data",
        "soil_data",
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
        "stair_model",
        "foundation_inputs",
        "foundation_model",
    ]

    for key in dict_keys:

        value = st.session_state.get(key)

        if value is not None and not isinstance(value, dict):
            st.session_state[key] = None


def sanitize_state():
    """
    Central recovery layer.

    This is deliberately called on every Streamlit rerun.
    """

    sanitize_dict_state()

    if not isinstance(
        st.session_state.get("engineer_review"),
        list
    ):
        st.session_state.engineer_review = []

    sanitize_projects()
    sanitize_architecture_files()


init_state()


# =========================================================
# BASIC HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime(
        "%d-%m-%Y %H:%M:%S"
    )


def make_project_id():
    return (
        "PRJ-"
        + datetime.now().strftime(
            "%Y%m%d-%H%M%S-%f"
        )[:-3]
    )


def safe_float(value, default=0.0):
    try:
        if value is None:
            return default

        if isinstance(value, bool):
            return default

        return float(value)

    except Exception:
        return default


def safe_int(value, default=0):
    try:
        if value is None:
            return default

        if isinstance(value, bool):
            return default

        return int(value)

    except Exception:
        return default


def safe_dict(value):
    if isinstance(value, dict):
        return value

    return {}


def grid_label(index):
    """
    Excel-style labels:
    A ... Z
    AA ... AZ
    BA ...
    """

    try:
        n = int(index)
    except Exception:
        n = 0

    if n < 0:
        n = 0

    result = ""

    while True:

        n, remainder = divmod(
            n,
            26
        )

        result = (
            chr(65 + remainder)
            + result
        )

        if n == 0:
            break

        n -= 1

    return result


# =========================================================
# RUN SANITIZATION AFTER HELPERS EXIST
# =========================================================

sanitize_state()


# =========================================================
# PROJECT HELPERS
# =========================================================

def get_current_project():

    project_id = st.session_state.get(
        "current_project"
    )

    if not project_id:
        return None

    projects = st.session_state.get(
        "projects",
        []
    )

    if not isinstance(projects, list):
        return None

    for project in projects:

        if not isinstance(project, dict):
            continue

        if project.get("id") == project_id:
            return project

    return None


def create_project(
    name,
    client=""
):

    project = {
        "id": make_project_id(),
        "name": (
            name.strip()
            if isinstance(name, str)
            else "Untitled Project"
        ),
        "client": (
            client.strip()
            if isinstance(client, str)
            else ""
        ),
        "created": now_string(),
        "updated": now_string(),
    }

    if not project["name"]:
        project["name"] = "Untitled Project"

    st.session_state.projects.append(
        project
    )

    st.session_state.current_project = (
        project["id"]
    )

    return project


# =========================================================
# FILE ENGINE
# =========================================================

def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    try:

        # Streamlit UploadedFile is accepted ONLY here.
        file_name = str(
            getattr(
                uploaded_file,
                "name",
                "uploaded_file"
            )
        )

        suffix = os.path.splitext(
            file_name
        )[1]

        temp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        )

        file_bytes = uploaded_file.getbuffer()

        temp.write(file_bytes)
        temp.close()

        metadata = {
            "name": file_name,
            "path": temp.name,
            "size": len(file_bytes),
            "uploaded": now_string(),
        }

        # ONLY metadata goes into session state.
        st.session_state.architecture_files.append(
            metadata
        )

        return metadata

    except Exception as exc:

        st.error(
            f"File save error: {exc}"
        )

        return None


def latest_architecture_file():

    files = st.session_state.get(
        "architecture_files",
        []
    )

    if not isinstance(files, list):
        return None

    valid_files = []

    for item in files:

        if not isinstance(item, dict):
            continue

        path = item.get("path")

        if not path:
            continue

        if not os.path.exists(path):
            continue

        valid_files.append(item)

    if not valid_files:
        return None

    return valid_files[-1]


# =========================================================
# DASHBOARD
# =========================================================

def page_dashboard():

    st.title("🏗️ RAZASTR")

    st.caption(APP_VERSION)

    project = get_current_project()

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Projects",
            len(
                st.session_state.get(
                    "projects",
                    []
                )
            )
        )

    with col2:

        st.metric(
            "Architecture Files",
            len(
                st.session_state.get(
                    "architecture_files",
                    []
                )
            )
        )

    with col3:

        column_model = safe_dict(
            st.session_state.get(
                "column_model"
            )
        )

        st.metric(
            "Columns",
            len(
                column_model.get(
                    "columns",
                    []
                )
            )
        )

    with col4:

        foundation_model = safe_dict(
            st.session_state.get(
                "foundation_model"
            )
        )

        st.metric(
            "Foundation Footings",
            len(
                foundation_model.get(
                    "footings",
                    []
                )
            )
        )

    st.divider()

    if project:

        st.success(
            "Current Project: "
            + str(
                project.get(
                    "name",
                    "Unnamed"
                )
            )
        )

    else:

        st.info(
            "No project selected. "
            "Create a project from Project page."
        )

    st.markdown(
        """
### RAZASTR Structural Workflow

**Architecture → Detection → Structural Model → Grid → Column → Beam
→ Load → Slab → Stair → Foundation → Engineer Review**

All automated design outputs are **preliminary engineering calculations**.
Final structural design requires engineer verification.
"""
    )


# =========================================================
# PROJECT PAGE
# =========================================================

def page_projects():

    st.title("📁 Project Management")

    with st.form(
        "build13_create_project"
    ):

        name = st.text_input(
            "Project Name",
            key="build13_project_name"
        )

        client = st.text_input(
            "Client",
            key="build13_project_client"
        )

        submit = st.form_submit_button(
            "Create Project",
            width="stretch"
        )

    if submit:

        project = create_project(
            name,
            client
        )

        st.success(
            "Project created: "
            + project["name"]
        )

    st.divider()

    projects = st.session_state.get(
        "projects",
        []
    )

    if projects:

        for index, project in enumerate(
            projects
        ):

            if not isinstance(
                project,
                dict
            ):
                continue

            pid = project.get(
                "id",
                f"recovered-{index}"
            )

            pname = project.get(
                "name",
                "Unnamed"
            )

            col1, col2 = st.columns(
                [4, 1]
            )

            with col1:

                st.write(
                    f"**{pname}**  \n"
                    f"Client: "
                    f"{project.get('client', '-')}"
                )

            with col2:

                if st.button(
                    "Select",
                    key=f"build13_select_{pid}"
                ):

                    st.session_state.current_project = (
                        pid
                    )

                    st.success(
                        "Project selected."
                    )

    else:

        st.info(
            "No projects created yet."
        )


# =========================================================
# MATERIAL PAGE
# =========================================================

def page_materials():

    st.title("🧱 Material Database")

    material = safe_dict(
        st.session_state.get(
            "material_data"
        )
    )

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
        "Fe500D",
        "Fe550",
    ]

    current_concrete = material.get(
        "concrete_grade",
        "M25"
    )

    if current_concrete not in concrete_options:
        current_concrete = "M25"

    current_steel = material.get(
        "steel_grade",
        "Fe500"
    )

    if current_steel not in steel_options:
        current_steel = "Fe500"

    concrete_grade = st.selectbox(
        "Concrete Grade",
        concrete_options,
        index=concrete_options.index(
            current_concrete
        ),
        key="build13_concrete_grade"
    )

    steel_grade = st.selectbox(
        "Steel Grade",
        steel_options,
        index=steel_options.index(
            current_steel
        ),
        key="build13_steel_grade"
    )

    unit_weight_rc = st.number_input(
        "RCC Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=safe_float(
            material.get(
                "unit_weight_rc",
                25.0
            ),
            25.0
        ),
        step=0.5,
        key="build13_rc_weight"
    )

    if st.button(
        "Save Material Data",
        key="build13_save_material",
        width="stretch"
    ):

        st.session_state.material_data = {
            "concrete_grade": concrete_grade,
            "steel_grade": steel_grade,
            "unit_weight_rc": unit_weight_rc,
            "unit_weight_masonry": safe_float(
                material.get(
                    "unit_weight_masonry",
                    20.0
                ),
                20.0
            ),
        }

        st.success(
            "Material data saved."
        )


# =========================================================
# SOIL PAGE
# =========================================================

def page_soil():

    st.title("🌍 Soil Database")

    soil = safe_dict(
        st.session_state.get(
            "soil_data"
        )
    )

    soil_options = [
        "Soft Soil",
        "Medium Dense Soil",
        "Dense Soil",
        "Rock",
    ]

    current_soil = soil.get(
        "soil_type",
        "Medium Dense Soil"
    )

    if current_soil not in soil_options:
        current_soil = "Medium Dense Soil"

    soil_type = st.selectbox(
        "Soil Type",
        soil_options,
        index=soil_options.index(
            current_soil
        ),
        key="build13_soil_type"
    )

    sbc = st.number_input(
        "Safe Bearing Capacity - SBC (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            soil.get(
                "sbc",
                150.0
            ),
            150.0
        ),
        step=10.0,
        key="build13_sbc"
    )

    water_table = st.number_input(
        "Water Table Depth (m)",
        min_value=0.0,
        max_value=50.0,
        value=safe_float(
            soil.get(
                "water_table",
                2.0
            ),
            2.0
        ),
        step=0.1,
        key="build13_water_table"
    )

    soil_density = st.number_input(
        "Soil Density (kN/m³)",
        min_value=10.0,
        max_value=25.0,
        value=safe_float(
            soil.get(
                "soil_density",
                18.0
            ),
            18.0
        ),
        step=0.5,
        key="build13_soil_density"
    )

    if st.button(
        "Save Soil Data",
        key="build13_save_soil",
        width="stretch"
    ):

        st.session_state.soil_data = {
            "soil_type": soil_type,
            "sbc": sbc,
            "water_table": water_table,
            "soil_density": soil_density,
        }

        st.success(
            "Soil data saved."
        )


# =========================================================
# ARCHITECTURE UPLOAD
# =========================================================

def page_architecture():

    st.title("📐 Architecture Plan")

    uploaded = st.file_uploader(
        "Upload Architecture Plan",
        type=[
            "dxf",
            "dwg",
            "pdf",
            "png",
            "jpg",
            "jpeg"
        ],
        key="build13_arch_upload"
    )

    if uploaded is not None:

        if st.button(
            "Save Architecture File",
            key="build13_save_arch",
            width="stretch"
        ):

            metadata = save_uploaded_file(
                uploaded
            )

            if metadata:

                st.success(
                    "Saved: "
                    + metadata["name"]
                )

    st.divider()

    files = st.session_state.get(
        "architecture_files",
        []
    )

    valid_count = 0

    for index, item in enumerate(
        files
    ):

        if not isinstance(
            item,
            dict
        ):
            continue

        valid_count += 1

        st.write(
            f"**{item.get('name', 'Unknown')}**  "
            f"({item.get('size', 0)} bytes)"
        )

    if valid_count == 0:

        st.info(
            "No architecture file uploaded."
        )


# =========================================================
# DXF PROCESSOR
# =========================================================

def process_dxf(uploaded_file):

    if not EZDXF_AVAILABLE:

        return {
            "status": "error",
            "message": (
                "ezdxf is not installed. "
                "Add ezdxf to requirements.txt."
            ),
        }

    metadata = save_uploaded_file(
        uploaded_file
    )

    if not metadata:

        return {
            "status": "error",
            "message": "Unable to save DXF.",
        }

    path = metadata.get("path")

    try:

        doc = ezdxf.readfile(path)

        modelspace = doc.modelspace()

        entity_counts = {}

        for entity in modelspace:

            try:
                entity_type = entity.dxftype()
            except Exception:
                entity_type = "UNKNOWN"

            entity_counts[entity_type] = (
                entity_counts.get(
                    entity_type,
                    0
                )
                + 1
            )

        result = {
            "status": "success",
            "file": metadata.get(
                "name",
                "DXF"
            ),
            "path": path,
            "entity_counts": entity_counts,
            "total_entities": sum(
                entity_counts.values()
            ),
            "lines": entity_counts.get(
                "LINE",
                0
            ),
            "polylines": (
                entity_counts.get(
                    "LWPOLYLINE",
                    0
                )
                + entity_counts.get(
                    "POLYLINE",
                    0
                )
            ),
            "circles": entity_counts.get(
                "CIRCLE",
                0
            ),
            "text": (
                entity_counts.get(
                    "TEXT",
                    0
                )
                + entity_counts.get(
                    "MTEXT",
                    0
                )
            ),
            "processed": now_string(),
        }

        st.session_state.dxf_analysis_result = (
            result
        )

        return result

    except Exception as exc:

        result = {
            "status": "error",
            "message": str(exc),
            "lines": 0,
            "polylines": 0,
            "circles": 0,
            "text": 0,
        }

        st.session_state.dxf_analysis_result = (
            result
        )

        return result


def page_dxf():

    st.title("📄 DXF Analysis")

    uploaded = st.file_uploader(
        "Upload DXF",
        type=["dxf"],
        key="build13_dxf_upload"
    )

    if uploaded is not None:

        if st.button(
            "Analyze DXF",
            key="build13_analyze_dxf",
            width="stretch"
        ):

            result = process_dxf(
                uploaded
            )

            if result.get(
                "status"
            ) == "success":

                st.success(
                    "DXF processed successfully."
                )

            else:

                st.error(
                    result.get(
                        "message",
                        "DXF processing failed."
                    )
                )

    result = safe_dict(
        st.session_state.get(
            "dxf_analysis_result"
        )
    )

    if result:

        st.subheader(
            "DXF Result"
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "Lines",
                result.get(
                    "lines",
                    0
                )
            )

        with c2:
            st.metric(
                "Polylines",
                result.get(
                    "polylines",
                    0
                )
            )

        with c3:
            st.metric(
                "Circles",
                result.get(
                    "circles",
                    0
                )
            )

        with c4:
            st.metric(
                "Text",
                result.get(
                    "text",
                    0
                )
            )

        st.json(result)


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(
    dxf_path
):

    result = {
        "success": False,
        "walls": 0,
        "lines": 0,
        "polylines": 0,
        "circles": 0,
        "text": 0,
        "doors": 0,
        "windows": 0,
        "stairs": 0,
        "rooms": 0,
    }

    if not EZDXF_AVAILABLE:
        result["message"] = (
            "ezdxf is not installed."
        )
        return result

    if not dxf_path:
        result["message"] = (
            "DXF path is empty."
        )
        return result

    if not os.path.exists(dxf_path):
        result["message"] = (
            "DXF file does not exist."
        )
        return result

    try:

        doc = ezdxf.readfile(
            dxf_path
        )

        msp = doc.modelspace()

        for entity in msp:

            try:
                etype = entity.dxftype()
            except Exception:
                etype = ""

            if etype == "LINE":

                result["lines"] += 1

            elif etype == "LWPOLYLINE":

                result["polylines"] += 1

            elif etype == "POLYLINE":

                result["polylines"] += 1

            elif etype == "CIRCLE":

                result["circles"] += 1

            elif etype in [
                "TEXT",
                "MTEXT"
            ]:

                result["text"] += 1

            try:
                layer = str(
                    getattr(
                        entity.dxf,
                        "layer",
                        ""
                    )
                ).lower()
            except Exception:
                layer = ""

            if "door" in layer:
                result["doors"] += 1

            if "window" in layer:
                result["windows"] += 1

            if "stair" in layer:
                result["stairs"] += 1

            if "wall" in layer:
                result["walls"] += 1

        result["success"] = True
        result["message"] = (
            "Architecture detection completed."
        )

        return result

    except Exception as exc:

        result["message"] = str(exc)

        return result


def page_detection():

    st.title(
        "🔍 Architecture Detection"
    )

    latest = latest_architecture_file()

    if latest is None:

        st.info(
            "Upload an architecture DXF first."
        )

        return

    path = latest.get(
        "path"
    )

    if not path or not os.path.exists(path):

        st.warning(
            "Architecture file path is unavailable."
        )

        return

    if st.button(
        "Detect Architecture",
        key="build13_detect_architecture",
        width="stretch"
    ):

        result = detect_architecture_elements(
            path
        )

        # IMPORTANT:
        # Never use st.session_state.architecture_detection
        # because that can collide with a widget key.
        st.session_state.architecture_detection_result = (
            result
        )

        if result.get(
            "success",
            False
        ):

            st.success(
                "Architecture detection completed."
            )

        else:

            st.error(
                result.get(
                    "message",
                    "Architecture detection failed."
                )
            )

    result = safe_dict(
        st.session_state.get(
            "architecture_detection_result"
        )
    )

    if result:

        st.subheader(
            "Detection Result"
        )

        st.json(result)


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def build_structural_model():

    detection = safe_dict(
        st.session_state.get(
            "architecture_detection_result"
        )
    )

    design = safe_dict(
        st.session_state.get(
            "design_inputs"
        )
    )

    model = {
        "building_type": (
            "Residential / General Building"
        ),
        "levels": safe_int(
            design.get(
                "number_of_floors",
                2
            ),
            2
        ),
        "walls": safe_int(
            detection.get(
                "walls",
                0
            )
        ),
        "doors": safe_int(
            detection.get(
                "doors",
                0
            )
        ),
        "windows": safe_int(
            detection.get(
                "windows",
                0
            )
        ),
        "stairs": safe_int(
            detection.get(
                "stairs",
                0
            )
        ),
        "created": now_string(),
    }

    st.session_state.structural_model = model

    return model


def page_structural_model():

    st.title(
        "🏢 Structural Model"
    )

    if st.button(
        "Build Structural Model",
        key="build13_structural_model",
        width="stretch"
    ):

        model = build_structural_model()

        st.success(
            "Structural model generated."
        )

        st.json(model)

    elif isinstance(
        st.session_state.get(
            "structural_model"
        ),
        dict
    ):

        st.json(
            st.session_state.structural_model
        )


# =========================================================
# GRID ENGINE
# =========================================================

def create_grid_axis(
    start,
    end,
    spacing
):

    start = safe_float(
        start
    )

    end = safe_float(
        end
    )

    spacing = safe_float(
        spacing,
        5.0
    )

    if spacing <= 0:
        spacing = 5.0

    if end <= start:
        end = (
            start
            + spacing
        )

    values = []

    current = start

    guard = 0

    while (
        current <= end + 1e-9
        and guard < 500
    ):

        values.append(
            round(
                current,
                3
            )
        )

        current += spacing
        guard += 1

    if not values:
        values = [start]

    return values


def build_grid_model(
    structural_model,
    x_spacing=5.0,
    y_spacing=5.0,
    x_length=20.0,
    y_length=15.0,
):

    x_axis = create_grid_axis(
        0.0,
        x_length,
        x_spacing
    )

    y_axis = create_grid_axis(
        0.0,
        y_length,
        y_spacing
    )

    x_grids = [
        {
            "label": grid_label(i),
            "coordinate": value,
        }
        for i, value in enumerate(
            x_axis
        )
    ]

    y_grids = [
        {
            "label": str(i + 1),
            "coordinate": value,
        }
        for i, value in enumerate(
            y_axis
        )
    ]

    return {
        "x_grids": x_grids,
        "y_grids": y_grids,
        "x_spacing": safe_float(
            x_spacing,
            5.0
        ),
        "y_spacing": safe_float(
            y_spacing,
            5.0
        ),
        "x_length": safe_float(
            x_length,
            20.0
        ),
        "y_length": safe_float(
            y_length,
            15.0
        ),
        "created": now_string(),
    }


def page_grid():

    st.title(
        "📏 Grid Engine"
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:

        x_spacing = st.number_input(
            "X Spacing (m)",
            2.0,
            15.0,
            5.0,
            0.5,
            key="build13_x_spacing"
        )

    with c2:

        y_spacing = st.number_input(
            "Y Spacing (m)",
            2.0,
            15.0,
            5.0,
            0.5,
            key="build13_y_spacing"
        )

    with c3:

        x_length = st.number_input(
            "X Length (m)",
            5.0,
            100.0,
            20.0,
            1.0,
            key="build13_x_length"
        )

    with c4:

        y_length = st.number_input(
            "Y Length (m)",
            5.0,
            100.0,
            15.0,
            1.0,
            key="build13_y_length"
        )

    if st.button(
        "Generate Grid",
        key="build13_generate_grid",
        width="stretch"
    ):

        model = build_grid_model(
            st.session_state.get(
                "structural_model"
            ) or {},
            x_spacing,
            y_spacing,
            x_length,
            y_length
        )

        st.session_state.grid_model = model

        st.success(
            "Grid generated."
        )

    model = st.session_state.get(
        "grid_model"
    )

    if isinstance(
        model,
        dict
    ):

        st.write(
            "### X Grid"
        )

        st.json(
            model.get(
                "x_grids",
                []
            )
        )

        st.write(
            "### Y Grid"
        )

        st.json(
            model.get(
                "y_grids",
                []
            )
        )


# =========================================================
# COLUMN ENGINE
# =========================================================

def build_column_model(
    grid_model
):

    if not isinstance(
        grid_model,
        dict
    ):

        return {
            "columns": [],
            "count": 0,
        }

    x_grids = grid_model.get(
        "x_grids",
        []
    )

    y_grids = grid_model.get(
        "y_grids",
        []
    )

    if not isinstance(
        x_grids,
        list
    ):
        x_grids = []

    if not isinstance(
        y_grids,
        list
    ):
        y_grids = []

    columns = []

    for ix, x in enumerate(
        x_grids
    ):

        if not isinstance(
            x,
            dict
        ):
            continue

        for iy, y in enumerate(
            y_grids
        ):

            if not isinstance(
                y,
                dict
            ):
                continue

            label = (
                f"C{ix + 1}"
                f"{iy + 1}"
            )

            if (
                ix in [
                    0,
                    len(x_grids) - 1
                ]
                or iy in [
                    0,
                    len(y_grids) - 1
                ]
            ):

                ctype = "Edge"

            else:

                ctype = "Interior"

            columns.append(
                {
                    "id": label,
                    "x": safe_float(
                        x.get(
                            "coordinate",
                            0.0
                        )
                    ),
                    "y": safe_float(
                        y.get(
                            "coordinate",
                            0.0
                        )
                    ),
                    "grid_x": x.get(
                        "label",
                        ""
                    ),
                    "grid_y": y.get(
                        "label",
                        ""
                    ),
                    "type": ctype,
                    "size": (
                        "300 x 300 mm"
                    ),
                }
            )

    return {
        "columns": columns,
        "count": len(columns),
        "created": now_string(),
    }


def page_columns():

    st.title(
        "🧱 Column Engine"
    )

    if st.button(
        "Generate Columns",
        key="build13_generate_columns",
        width="stretch"
    ):

        model = build_column_model(
            st.session_state.get(
                "grid_model"
            )
        )

        st.session_state.column_model = model

        st.success(
            f"{model.get('count', 0)} "
            "columns generated."
        )

    model = st.session_state.get(
        "column_model"
    )

    if isinstance(
        model,
        dict
    ):

        st.dataframe(
            model.get(
                "columns",
                []
            ),
            width="stretch"
        )


# =========================================================
# BEAM ENGINE
# =========================================================

def build_beam_model(
    grid_model
):

    if not isinstance(
        grid_model,
        dict
    ):

        return {
            "beams": [],
            "count": 0,
        }

    x_grids = grid_model.get(
        "x_grids",
        []
    )

    y_grids = grid_model.get(
        "y_grids",
        []
    )

    beams = []

    for iy, y in enumerate(
        y_grids
    ):

        if not isinstance(
            y,
            dict
        ):
            continue

        for ix in range(
            max(
                0,
                len(x_grids) - 1
            )
        ):

            beams.append(
                {
                    "id": (
                        f"BX{iy + 1}-"
                        f"{ix + 1}"
                    ),
                    "type": "X Beam",
                    "grid": y.get(
                        "label",
                        ""
                    ),
                    "span": safe_float(
                        grid_model.get(
                            "x_spacing",
                            5.0
                        ),
                        5.0
                    ),
                    "size": (
                        "230 x 450 mm"
                    ),
                }
            )

    for ix, x in enumerate(
        x_grids
    ):

        if not isinstance(
            x,
            dict
        ):
            continue

        for iy in range(
            max(
                0,
                len(y_grids) - 1
            )
        ):

            beams.append(
                {
                    "id": (
                        f"BY{ix + 1}-"
                        f"{iy + 1}"
                    ),
                    "type": "Y Beam",
                    "grid": x.get(
                        "label",
                        ""
                    ),
                    "span": safe_float(
                        grid_model.get(
                            "y_spacing",
                            5.0
                        ),
                        5.0
                    ),
                    "size": (
                        "230 x 450 mm"
                    ),
                }
            )

    return {
        "beams": beams,
        "count": len(beams),
        "created": now_string(),
    }


def page_beams():

    st.title(
        "📐 Beam Engine"
    )

    if st.button(
        "Generate Beams",
        key="build13_generate_beams",
        width="stretch"
    ):

        model = build_beam_model(
            st.session_state.get(
                "grid_model"
            )
        )

        st.session_state.beam_model = model

        st.success(
            f"{model.get('count', 0)} "
            "beams generated."
        )

    model = st.session_state.get(
        "beam_model"
    )

    if isinstance(
        model,
        dict
    ):

        st.dataframe(
            model.get(
                "beams",
                []
            ),
            width="stretch"
        )


# =========================================================
# DESIGN INPUTS
# =========================================================

def page_design_inputs():

    st.title(
        "⚙️ Design Inputs"
    )

    data = safe_dict(
        st.session_state.get(
            "design_inputs"
        )
    )

    c1, c2 = st.columns(2)

    with c1:

        floor_finish = st.number_input(
            "Floor Finish Load (kN/m²)",
            0.0,
            10.0,
            safe_float(
                data.get(
                    "floor_finish_load",
                    1.0
                ),
                1.0
            ),
            0.1,
            key="build13_floor_finish"
        )

        ceiling = st.number_input(
            "Ceiling / Services Load (kN/m²)",
            0.0,
            5.0,
            safe_float(
                data.get(
                    "ceiling_services_load",
                    0.25
                ),
                0.25
            ),
            0.05,
            key="build13_ceiling"
        )

        live_load = st.number_input(
            "Live Load (kN/m²)",
            0.0,
            10.0,
            safe_float(
                data.get(
                    "live_load",
                    2.0
                ),
                2.0
            ),
            0.1,
            key="build13_live_load"
        )

        wall_load = st.number_input(
            "Wall Load (kN/m)",
            0.0,
            30.0,
            safe_float(
                data.get(
                    "wall_load",
                    8.0
                ),
                8.0
            ),
            0.5,
            key="build13_wall_load"
        )

    with c2:

        slab_thickness = st.number_input(
            "Slab Thickness (m)",
            0.08,
            0.30,
            safe_float(
                data.get(
                    "cover_slab_thickness",
                    0.125
                ),
                0.125
            ),
            0.005,
            key="build13_slab_thickness"
        )

        beam_width = st.number_input(
            "Beam Width (m)",
            0.15,
            0.60,
            safe_float(
                data.get(
                    "beam_width",
                    0.23
                ),
                0.23
            ),
            0.01,
            key="build13_beam_width"
        )

        beam_depth = st.number_input(
            "Beam Depth (m)",
            0.25,
            1.20,
            safe_float(
                data.get(
                    "beam_depth",
                    0.45
                ),
                0.45
            ),
            0.01,
            key="build13_beam_depth"
        )

        floors = st.number_input(
            "Number of Floors",
            1,
            20,
            safe_int(
                data.get(
                    "number_of_floors",
                    2
                ),
                2
            ),
            1,
            key="build13_number_floors"
        )

    if st.button(
        "Save Design Inputs",
        key="build13_save_design_inputs",
        width="stretch"
    ):

        st.session_state.design_inputs = {
            **data,
            "floor_finish_load": floor_finish,
            "ceiling_services_load": ceiling,
            "live_load": live_load,
            "wall_load": wall_load,
            "cover_slab_thickness": slab_thickness,
            "beam_width": beam_width,
            "beam_depth": beam_depth,
            "number_of_floors": floors,
            "unit_weight_rc": safe_float(
                st.session_state.material_data.get(
                    "unit_weight_rc",
                    25.0
                ),
                25.0
            ),
        }

        st.success(
            "Design inputs saved."
        )


# =========================================================
# LOAD ENGINE
# =========================================================

def build_load_model():

    design = safe_dict(
        st.session_state.get(
            "design_inputs"
        )
    )

    material = safe_dict(
        st.session_state.get(
            "material_data"
        )
    )

    unit_weight = safe_float(
        material.get(
            "unit_weight_rc",
            25.0
        ),
        25.0
    )

    slab_thickness = safe_float(
        design.get(
            "cover_slab_thickness",
            0.125
        ),
        0.125
    )

    slab_self_weight = (
        slab_thickness
        * unit_weight
    )

    floor_finish = safe_float(
        design.get(
            "floor_finish_load",
            1.0
        ),
        1.0
    )

    ceiling = safe_float(
        design.get(
            "ceiling_services_load",
            0.25
        ),
        0.25
    )

    live = safe_float(
        design.get(
            "live_load",
            2.0
        ),
        2.0
    )

    dead_load = (
        slab_self_weight
        + floor_finish
        + ceiling
    )

    service_load = (
        dead_load
        + live
    )

    factored_gravity = (
        1.5
        * service_load
    )

    combinations = {
        "1.5(DL + LL)": (
            1.5
            * service_load
        ),
        "1.2(DL + LL)": (
            1.2
            * service_load
        ),
        "1.5DL + 1.5LL": (
            1.5
            * dead_load
            + 1.5
            * live
        ),
    }

    model = {
        "slab_self_weight": round(
            slab_self_weight,
            3
        ),
        "floor_finish": floor_finish,
        "ceiling_services": ceiling,
        "dead_load": round(
            dead_load,
            3
        ),
        "live_load": live,
        "service_load": round(
            service_load,
            3
        ),
        "factored_gravity_load": round(
            factored_gravity,
            3
        ),
        "combinations": combinations,
        "created": now_string(),
    }

    st.session_state.load_model = model

    st.session_state.load_combination_model = (
        combinations
    )

    return model


def page_loads():

    st.title(
        "⚖️ Load Engine"
    )

    if st.button(
        "Generate Load Model",
        key="build13_generate_loads",
        width="stretch"
    ):

        model = build_load_model()

        st.success(
            "Load model generated."
        )

        st.dataframe(
            [
                {
                    "Parameter": (
                        "Slab Self Weight"
                    ),
                    "Value": model.get(
                        "slab_self_weight",
                        0
                    ),
                    "Unit": "kN/m²",
                },
                {
                    "Parameter": (
                        "Dead Load"
                    ),
                    "Value": model.get(
                        "dead_load",
                        0
                    ),
                    "Unit": "kN/m²",
                },
                {
                    "Parameter": (
                        "Live Load"
                    ),
                    "Value": model.get(
                        "live_load",
                        0
                    ),
                    "Unit": "kN/m²",
                },
                {
                    "Parameter": (
                        "Service Load"
                    ),
                    "Value": model.get(
                        "service_load",
                        0
                    ),
                    "Unit": "kN/m²",
                },
                {
                    "Parameter": (
                        "Factored Gravity Load"
                    ),
                    "Value": model.get(
                        "factored_gravity_load",
                        0
                    ),
                    "Unit": "kN/m²",
                },
            ],
            width="stretch"
        )

    load_model = safe_dict(
        st.session_state.get(
            "load_model"
        )
    )

    if load_model:

        st.subheader(
            "Load Combinations"
        )

        st.json(
            load_model.get(
                "combinations",
                {}
            )
        )


# =========================================================
# SLAB ENGINE
# =========================================================

def build_slab_model():

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    if not grid:

        return {
            "panels": [],
            "count": 0,
        }

    x_grids = grid.get(
        "x_grids",
        []
    )

    y_grids = grid.get(
        "y_grids",
        []
    )

    panels = []

    for ix in range(
        max(
            0,
            len(x_grids) - 1
        )
    ):

        if not isinstance(
            x_grids[ix],
            dict
        ) or not isinstance(
            x_grids[ix + 1],
            dict
        ):
            continue

        for iy in range(
            max(
                0,
                len(y_grids) - 1
            )
        ):

            if not isinstance(
                y_grids[iy],
                dict
            ) or not isinstance(
                y_grids[iy + 1],
                dict
            ):
                continue

            lx = (
                safe_float(
                    x_grids[ix + 1].get(
                        "coordinate",
                        0
                    )
                )
                - safe_float(
                    x_grids[ix].get(
                        "coordinate",
                        0
                    )
                )
            )

            ly = (
                safe_float(
                    y_grids[iy + 1].get(
                        "coordinate",
                        0
                    )
                )
                - safe_float(
                    y_grids[iy].get(
                        "coordinate",
                        0
                    )
                )
            )

            short_span = min(
                lx,
                ly
            )

            long_span = max(
                lx,
                ly
            )

            ratio = (
                long_span
                / short_span
                if short_span > 0
                else 0.0
            )

            slab_type = (
                "One-Way"
                if ratio >= 2.0
                else "Two-Way"
            )

            suggested_thickness = max(
                0.100,
                min(
                    0.200,
                    short_span / 30.0
                )
            )

            panel_id = (
                f"Panel-"
                f"{x_grids[ix].get('label', '')}"
                f"{y_grids[iy].get('label', '')}-"
                f"{x_grids[ix + 1].get('label', '')}"
                f"{y_grids[iy + 1].get('label', '')}"
            )

            panels.append(
                {
                    "id": panel_id,
                    "short_span_m": round(
                        short_span,
                        3
                    ),
                    "long_span_m": round(
                        long_span,
                        3
                    ),
                    "aspect_ratio": round(
                        ratio,
                        3
                    ),
                    "type": slab_type,
                    "suggested_thickness_m": round(
                        suggested_thickness,
                        3
                    ),
                }
            )

    return {
        "panels": panels,
        "count": len(panels),
        "created": now_string(),
    }


def page_slabs():

    st.title(
        "🟦 Slab Engine"
    )

    if st.button(
        "Generate Slab Panels",
        key="build13_generate_slabs",
        width="stretch"
    ):

        model = build_slab_model()

        st.session_state.slab_model = model

        st.success(
            f"{model.get('count', 0)} "
            "slab panels generated."
        )

    model = st.session_state.get(
        "slab_model"
    )

    if isinstance(
        model,
        dict
    ):

        st.dataframe(
            model.get(
                "panels",
                []
            ),
            width="stretch"
        )


# =========================================================
# BEAM PRELIMINARY DESIGN
# =========================================================

def build_beam_design_model():

    beam_model = safe_dict(
        st.session_state.get(
            "beam_model"
        )
    )

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    loads = safe_dict(
        st.session_state.get(
            "load_model"
        )
    )

    if not beam_model:

        return {
            "beams": [],
            "count": 0,
        }

    if not loads:

        loads = build_load_model()

    beams = []

    slab_load = safe_float(
        loads.get(
            "factored_gravity_load",
            0.0
        )
    )

    design = safe_dict(
        st.session_state.get(
            "design_inputs"
        )
    )

    material = safe_dict(
        st.session_state.get(
            "material_data"
        )
    )

    wall_load = safe_float(
        design.get(
            "wall_load",
            8.0
        ),
        8.0
    )

    unit_weight = safe_float(
        material.get(
            "unit_weight_rc",
            25.0
        ),
        25.0
    )

    beam_width = safe_float(
        design.get(
            "beam_width",
            0.23
        ),
        0.23
    )

    beam_depth = safe_float(
        design.get(
            "beam_depth",
            0.45
        ),
        0.45
    )

    beam_self_weight = (
        beam_width
        * beam_depth
        * unit_weight
        * 1.5
    )

    tributary_width = safe_float(
        grid.get(
            "y_spacing",
            5.0
        ),
        5.0
    )

    for beam in beam_model.get(
        "beams",
        []
    ):

        if not isinstance(
            beam,
            dict
        ):
            continue

        span = safe_float(
            beam.get(
                "span",
                5.0
            ),
            5.0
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

        beams.append(
            {
                "id": beam.get(
                    "id",
                    ""
                ),
                "span_m": round(
                    span,
                    3
                ),
                "tributary_width_m": round(
                    tributary_width,
                    3
                ),
                "factored_line_load_kN_m": round(
                    total_line_load,
                    3
                ),
                "preliminary_Mu_kNm": round(
                    moment,
                    3
                ),
                "preliminary_Vu_kN": round(
                    shear,
                    3
                ),
                "status": (
                    "ENGINEER CHECK REQUIRED"
                ),
            }
        )

    model = {
        "beams": beams,
        "count": len(beams),
        "method": (
            "Preliminary simply-supported screening"
        ),
        "created": now_string(),
    }

    st.session_state.beam_design_model = model

    return model


def page_beam_design():

    st.title(
        "📐 Beam Preliminary Design"
    )

    if st.button(
        "Run Beam Design Screening",
        key="build13_generate_beam_design",
        width="stretch"
    ):

        model = build_beam_design_model()

        st.success(
            "Beam preliminary design generated."
        )

        st.dataframe(
            model.get(
                "beams",
                []
            ),
            width="stretch"
        )

    elif isinstance(
        st.session_state.get(
            "beam_design_model"
        ),
        dict
    ):

        st.dataframe(
            st.session_state.beam_design_model.get(
                "beams",
                []
            ),
            width="stretch"
        )


# =========================================================
# COLUMN PRELIMINARY DESIGN
# =========================================================

def build_column_design_model():

    column_model = safe_dict(
        st.session_state.get(
            "column_model"
        )
    )

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    loads = safe_dict(
        st.session_state.get(
            "load_model"
        )
    )

    design = safe_dict(
        st.session_state.get(
            "design_inputs"
        )
    )

    if not column_model:

        return {
            "columns": [],
            "count": 0,
        }

    if not loads:

        loads = build_load_model()

    floors = max(
        1,
        safe_int(
            design.get(
                "number_of_floors",
                2
            ),
            2
        )
    )

    factored_area_load = safe_float(
        loads.get(
            "factored_gravity_load",
            0.0
        )
    )

    x_spacing = safe_float(
        grid.get(
            "x_spacing",
            5.0
        ),
        5.0
    )

    y_spacing = safe_float(
        grid.get(
            "y_spacing",
            5.0
        ),
        5.0
    )

    tributary_area = (
        x_spacing
        * y_spacing
    )

    columns = []

    for column in column_model.get(
        "columns",
        []
    ):

        if not isinstance(
            column,
            dict
        ):
            continue

        axial_load = (
            factored_area_load
            * tributary_area
            * floors
        )

        columns.append(
            {
                "id": column.get(
                    "id",
                    ""
                ),
                "type": column.get(
                    "type",
                    ""
                ),
                "tributary_area_m2": round(
                    tributary_area,
                    3
                ),
                "floors_considered": floors,
                "preliminary_axial_load_kN": round(
                    axial_load,
                    3
                ),
                "suggested_size": column.get(
                    "size",
                    "300 x 300 mm"
                ),
                "status": (
                    "ENGINEER CHECK REQUIRED"
                ),
            }
        )

    model = {
        "columns": columns,
        "count": len(columns),
        "method": (
            "Preliminary tributary-area "
            "axial load screening"
        ),
        "created": now_string(),
    }

    st.session_state.column_design_model = model

    return model


def page_column_design():

    st.title(
        "🧱 Column Preliminary Design"
    )

    if st.button(
        "Run Column Design Screening",
        key="build13_generate_column_design",
        width="stretch"
    ):

        model = build_column_design_model()

        st.success(
            "Column preliminary design generated."
        )

        st.dataframe(
            model.get(
                "columns",
                []
            ),
            width="stretch"
        )

    elif isinstance(
        st.session_state.get(
            "column_design_model"
        ),
        dict
    ):

        st.dataframe(
            st.session_state.column_design_model.get(
                "columns",
                []
            ),
            width="stretch"
        )


# =========================================================
# STAIR ENGINE
# =========================================================

def build_stair_model():

    floor_height = 3.0
    riser = 0.16
    tread = 0.27

    risers = max(
        1,
        math.ceil(
            floor_height
            / riser
        )
    )

    actual_riser = (
        floor_height
        / risers
    )

    going = (
        risers
        * tread
    )

    two_riser_tread = (
        2
        * actual_riser
        + tread
    )

    if (
        550
        <= two_riser_tread * 1000
        <= 700
    ):

        comfort = (
            "Comfortable range"
        )

    else:

        comfort = (
            "Engineer review required"
        )

    model = {
        "floor_height_m": floor_height,
        "number_of_risers": risers,
        "actual_riser_m": round(
            actual_riser,
            4
        ),
        "tread_m": tread,
        "horizontal_going_m": round(
            going,
            3
        ),
        "2R+T_mm": round(
            two_riser_tread * 1000,
            1
        ),
        "comfort_check": comfort,
        "status": "PRELIMINARY",
        "created": now_string(),
    }

    st.session_state.stair_model = model

    return model


def page_stair():

    st.title(
        "🪜 Stair Engine"
    )

    st.info(
        "BUILD 12 Stair Engine - "
        "preliminary stair geometry."
    )

    if st.button(
        "Generate Stair",
        key="build13_generate_stair",
        width="stretch"
    ):

        model = build_stair_model()

        st.success(
            "Stair model generated."
        )

        st.json(model)

    elif isinstance(
        st.session_state.get(
            "stair_model"
        ),
        dict
    ):

        st.json(
            st.session_state.stair_model
        )


# =========================================================
# FOUNDATION ENGINE
# =========================================================

def calculate_footing_size(
    column_load,
    sbc,
    min_size=1.0,
    max_size=3.5,
):

    sbc = safe_float(
        sbc,
        0.0
    )

    min_size = safe_float(
        min_size,
        1.0
    )

    max_size = safe_float(
        max_size,
        3.5
    )

    if sbc <= 0:

        return {
            "area": 0.0,
            "size": min_size,
            "pressure": 0.0,
        }

    required_area = (
        safe_float(
            column_load,
            0.0
        )
        / sbc
    )

    required_side = math.sqrt(
        max(
            required_area,
            0.01
        )
    )

    side = max(
        min_size,
        required_side
    )

    side = (
        math.ceil(
            side * 10
        )
        / 10.0
    )

    side = min(
        side,
        max_size
    )

    area = (
        side
        * side
    )

    pressure = (
        safe_float(
            column_load,
            0.0
        )
        / area
        if area > 0
        else 0.0
    )

    return {
        "area": area,
        "size": side,
        "pressure": pressure,
    }


def estimate_footing_thickness(
    column_width,
    column_depth,
    footing_size,
    initial_thickness,
):

    projection_x = (
        footing_size
        - column_width
    ) / 2.0

    projection_y = (
        footing_size
        - column_depth
    ) / 2.0

    projection = max(
        projection_x,
        projection_y,
        0.0
    )

    thickness = max(
        initial_thickness,
        min(
            0.75,
            0.30
            + 0.15
            * projection
        )
    )

    return thickness


def build_foundation_model():

    column_model = safe_dict(
        st.session_state.get(
            "column_design_model"
        )
    )

    if not column_model:

        column_model = (
            build_column_design_model()
        )

    inputs = safe_dict(
        st.session_state.get(
            "foundation_inputs"
        )
    )

    design = safe_dict(
        st.session_state.get(
            "design_inputs"
        )
    )

    sbc = safe_float(
        inputs.get(
            "sbc",
            150.0
        ),
        150.0
    )

    min_size = safe_float(
        inputs.get(
            "min_footing_size",
            1.0
        ),
        1.0
    )

    max_size = safe_float(
        inputs.get(
            "max_footing_size",
            3.5
        ),
        3.5
    )

    if max_size < min_size:
        max_size = min_size

    initial_thickness = safe_float(
        inputs.get(
            "initial_thickness",
            0.45
        ),
        0.45
    )

    clear_cover = safe_float(
        inputs.get(
            "clear_cover",
            0.05
        ),
        0.05
    )

    column_width = safe_float(
        design.get(
            "column_width",
            0.30
        ),
        0.30
    )

    column_depth = safe_float(
        design.get(
            "column_depth",
            0.30
        ),
        0.30
    )

    footings = []

    columns = column_model.get(
        "columns",
        []
    )

    if not isinstance(
        columns,
        list
    ):
        columns = []

    for column in columns:

        if not isinstance(
            column,
            dict
        ):
            continue

        axial_load = safe_float(
            column.get(
                "preliminary_axial_load_kN",
                0.0
            )
        )

        design_load = (
            axial_load
            * 1.10
        )

        sizing = calculate_footing_size(
            design_load,
            sbc,
            min_size,
            max_size
        )

        side = safe_float(
            sizing.get(
                "size",
                min_size
            ),
            min_size
        )

        thickness = estimate_footing_thickness(
            column_width,
            column_depth,
            side,
            initial_thickness
        )

        area = safe_float(
            sizing.get(
                "area",
                0.0
            )
        )

        pressure = (
            design_load
            / area
            if area > 0
            else 0.0
        )

        sbc_check = (
            "PASS"
            if pressure <= sbc
            else "FAIL"
        )

        projection = max(
            (
                side
                - column_width
            ) / 2.0,
            (
                side
                - column_depth
            ) / 2.0
        )

        effective_depth = max(
            0.10,
            thickness
            - clear_cover
            - 0.012
        )

        critical_side_x = (
            column_width
            + effective_depth
        )

        critical_side_y = (
            column_depth
            + effective_depth
        )

        punching_area = max(
            0.0,
            (
                side
                * side
                - critical_side_x
                * critical_side_y
            )
        )

        punching_shear_force = (
            design_load
            - pressure
            * punching_area
        )

        punching_perimeter = (
            2.0
            * (
                critical_side_x
                + critical_side_y
            )
        )

        denominator = (
            punching_perimeter
            * effective_depth
        )

        punching_shear = (
            punching_shear_force
            / denominator
            if denominator > 0
            else 0.0
        )

        steel_ratio = 0.0015

        steel_area = (
            steel_ratio
            * side
            * 1000.0
            * thickness
            * 1000.0
        )

        footing = {
            "footing_id": (
                "F-"
                + str(
                    column.get(
                        "id",
                        ""
                    )
                )
            ),
            "column_id": column.get(
                "id",
                ""
            ),
            "column_type": column.get(
                "type",
                ""
            ),
            "design_load_kN": round(
                design_load,
                2
            ),
            "required_area_m2": round(
                sizing.get(
                    "area",
                    0.0
                ),
                3
            ),
            "footing_size_m": round(
                side,
                2
            ),
            "footing_area_m2": round(
                area,
                3
            ),
            "soil_pressure_kN_m2": round(
                pressure,
                2
            ),
            "sbc_kN_m2": round(
                sbc,
                2
            ),
            "sbc_check": sbc_check,
            "preliminary_thickness_m": round(
                thickness,
                3
            ),
            "effective_depth_m": round(
                effective_depth,
                3
            ),
            "projection_m": round(
                projection,
                3
            ),
            "punching_shear_screening": round(
                punching_shear,
                3
            ),
            "preliminary_steel_area_mm2": round(
                steel_area,
                0
            ),
            "status": (
                "ENGINEER CHECK REQUIRED"
            ),
        }

        footings.append(
            footing
        )

    failed = [
        f
        for f in footings
        if f.get(
            "sbc_check"
        ) == "FAIL"
    ]

    model = {
        "footings": footings,
        "count": len(footings),
        "failed_sbc_checks": len(
            failed
        ),
        "sbc": sbc,
        "foundation_depth_m": safe_float(
            inputs.get(
                "foundation_depth",
                1.50
            ),
            1.50
        ),
        "footing_type": inputs.get(
            "footing_type",
            "Isolated Footing"
        ),
        "method": (
            "Preliminary isolated footing "
            "tributary-load screening"
        ),
        "created": now_string(),
        "engineer_verification_required": True,
    }

    st.session_state.foundation_model = model

    return model


# =========================================================
# FOUNDATION INPUTS
# =========================================================

def page_foundation_inputs():

    st.title(
        "🌍 Foundation Inputs"
    )

    data = safe_dict(
        st.session_state.get(
            "foundation_inputs"
        )
    )

    soil = safe_dict(
        st.session_state.get(
            "soil_data"
        )
    )

    c1, c2 = st.columns(2)

    with c1:

        sbc = st.number_input(
            "SBC (kN/m²)",
            min_value=25.0,
            max_value=1000.0,
            value=safe_float(
                data.get(
                    "sbc",
                    soil.get(
                        "sbc",
                        150.0
                    )
                ),
                150.0
            ),
            step=10.0,
            key="build13_foundation_sbc"
        )

        depth = st.number_input(
            "Foundation Depth (m)",
            min_value=0.50,
            max_value=10.0,
            value=safe_float(
                data.get(
                    "foundation_depth",
                    1.50
                ),
                1.50
            ),
            step=0.10,
            key="build13_foundation_depth"
        )

        footing_options = [
            "Isolated Footing",
            "Combined Footing",
            "Strip Footing",
            "Raft Foundation",
        ]

        current_type = data.get(
            "footing_type",
            "Isolated Footing"
        )

        if current_type not in footing_options:
            current_type = (
                "Isolated Footing"
            )

        footing_type = st.selectbox(
            "Foundation Type",
            footing_options,
            index=footing_options.index(
                current_type
            ),
            key="build13_foundation_type"
        )

        load_factor = st.number_input(
            "Preliminary Load Factor",
            min_value=1.0,
            max_value=2.0,
            value=safe_float(
                data.get(
                    "load_factor",
                    1.50
                ),
                1.50
            ),
            step=0.05,
            key="build13_foundation_factor"
        )

    with c2:

        min_size = st.number_input(
            "Minimum Footing Size (m)",
            min_value=0.60,
            max_value=2.0,
            value=safe_float(
                data.get(
                    "min_footing_size",
                    1.0
                ),
                1.0
            ),
            step=0.05,
            key="build13_min_footing"
        )

        max_size = st.number_input(
            "Maximum Footing Size (m)",
            min_value=1.50,
            max_value=6.0,
            value=max(
                safe_float(
                    data.get(
                        "max_footing_size",
                        3.5
                    ),
                    3.5
                ),
                min_size
            ),
            step=0.10,
            key="build13_max_footing"
        )

        thickness = st.number_input(
            "Initial Footing Thickness (m)",
            min_value=0.25,
            max_value=1.0,
            value=safe_float(
                data.get(
                    "initial_thickness",
                    0.45
                ),
                0.45
            ),
            step=0.025,
            key="build13_initial_thickness"
        )

        cover = st.number_input(
            "Clear Cover (m)",
            min_value=0.025,
            max_value=0.100,
            value=safe_float(
                data.get(
                    "clear_cover",
                    0.05
                ),
                0.05
            ),
            step=0.005,
            key="build13_footing_cover"
        )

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
        "Fe500D",
        "Fe550",
    ]

    current_concrete = data.get(
        "concrete_grade",
        "M25"
    )

    if current_concrete not in concrete_options:
        current_concrete = "M25"

    current_steel = data.get(
        "steel_grade",
        "Fe500"
    )

    if current_steel not in steel_options:
        current_steel = "Fe500"

    concrete_grade = st.selectbox(
        "Concrete Grade",
        concrete_options,
        index=concrete_options.index(
            current_concrete
        ),
        key="build13_foundation_concrete"
    )

    steel_grade = st.selectbox(
        "Steel Grade",
        steel_options,
        index=steel_options.index(
            current_steel
        ),
        key="build13_foundation_steel"
    )

    if st.button(
        "Save Foundation Inputs",
        key="build13_save_foundation_inputs",
        width="stretch"
    ):

        st.session_state.foundation_inputs = {
            "sbc": sbc,
            "foundation_depth": depth,
            "footing_type": footing_type,
            "load_factor": load_factor,
            "min_footing_size": min_size,
            "max_footing_size": max_size,
            "initial_thickness": thickness,
            "clear_cover": cover,
            "concrete_grade": concrete_grade,
            "steel_grade": steel_grade,
        }

        st.success(
            "Foundation inputs saved."
        )


# =========================================================
# FOUNDATION PAGE
# =========================================================

def page_foundation():

    st.title(
        "🏗️ Foundation Engine - BUILD 13"
    )

    st.warning(
        "PRELIMINARY FOUNDATION DESIGN ONLY — "
        "ENGINEER VERIFICATION REQUIRED."
    )

    if not isinstance(
        st.session_state.get(
            "column_design_model"
        ),
        dict
    ):

        st.info(
            "First generate Column "
            "Preliminary Design."
        )

    if not isinstance(
        st.session_state.get(
            "grid_model"
        ),
        dict
    ):

        st.info(
            "Grid model is required "
            "for tributary area."
        )

    if st.button(
        "GENERATE FOUNDATION DESIGN",
        key="build13_generate_foundation",
        width="stretch"
    ):

        model = build_foundation_model()

        st.success(
            f"{model.get('count', 0)} "
            "footing designs generated."
        )

        if model.get(
            "failed_sbc_checks",
            0
        ) > 0:

            st.error(
                "Some footing sizes exceed "
                "the entered SBC. "
                "Review foundation inputs."
            )

    model = st.session_state.get(
        "foundation_model"
    )

    if isinstance(
        model,
        dict
    ):

        st.divider()

        c1, c2, c3 = st.columns(3)

        with c1:

            st.metric(
                "Footings",
                model.get(
                    "count",
                    0
                )
            )

        with c2:

            st.metric(
                "SBC",
                f"{safe_float(model.get('sbc', 0)):.1f} "
                "kN/m²"
            )

        with c3:

            st.metric(
                "SBC Failures",
                model.get(
                    "failed_sbc_checks",
                    0
                )
            )

        st.subheader(
            "Footing Schedule"
        )

        st.dataframe(
            model.get(
                "footings",
                []
            ),
            width="stretch"
        )

        st.subheader(
            "Foundation Summary"
        )

        st.write(
            "**Foundation Type:** "
            + str(
                model.get(
                    "footing_type",
                    "-"
                )
            )
        )

        st.write(
            "**Foundation Depth:** "
            + f"{safe_float(model.get('foundation_depth_m', 0)):.2f} m"
        )

        st.write(
            "**Status:** Engineer "
            "Verification Required"
        )


# =========================================================
# FOUNDATION SUMMARY
# =========================================================

def page_foundation_summary():

    st.title(
        "📋 Foundation Design Summary"
    )

    model = safe_dict(
        st.session_state.get(
            "foundation_model"
        )
    )

    if not model:

        st.info(
            "Generate the foundation model first."
        )

        return

    footings = model.get(
        "footings",
        []
    )

    if not footings:

        st.info(
            "No footing data available."
        )

        return

    st.subheader(
        "Footing Schedule"
    )

    rows = []

    for footing in footings:

        if not isinstance(
            footing,
            dict
        ):
            continue

        rows.append(
            {
                "Footing": footing.get(
                    "footing_id",
                    ""
                ),
                "Column": footing.get(
                    "column_id",
                    ""
                ),
                "Load kN": footing.get(
                    "design_load_kN",
                    0
                ),
                "Size m": footing.get(
                    "footing_size_m",
                    0
                ),
                "Pressure kN/m²": footing.get(
                    "soil_pressure_kN_m2",
                    0
                ),
                "SBC": footing.get(
                    "sbc_kN_m2",
                    0
                ),
                "SBC Check": footing.get(
                    "sbc_check",
                    ""
                ),
                "Thickness m": footing.get(
                    "preliminary_thickness_m",
                    0
                ),
                "Status": footing.get(
                    "status",
                    ""
                ),
            }
        )

    st.dataframe(
        rows,
        width="stretch"
    )

    st.divider()

    st.error(
        """
FINAL STRUCTURAL ENGINEER CHECK REQUIRED

Verify:
• Geotechnical report / actual SBC
• Settlement
• Eccentricity
• One-way shear
• Punching shear
• Flexure
• Development length
• Reinforcement spacing
• Column-footing interface
• Seismic requirements
• Existing structural analysis
• Applicable IS codes
"""
    )


# =========================================================
# ENGINEER REVIEW
# =========================================================

def build_engineer_review():

    review = []

    if not st.session_state.get(
        "grid_model"
    ):

        review.append(
            "Grid model not generated."
        )

    if not st.session_state.get(
        "column_model"
    ):

        review.append(
            "Column model not generated."
        )

    if not st.session_state.get(
        "beam_model"
    ):

        review.append(
            "Beam model not generated."
        )

    if not st.session_state.get(
        "load_model"
    ):

        review.append(
            "Load model not generated."
        )

    if not st.session_state.get(
        "slab_model"
    ):

        review.append(
            "Slab model not generated."
        )

    if not st.session_state.get(
        "stair_model"
    ):

        review.append(
            "Stair model not generated."
        )

    if not st.session_state.get(
        "foundation_model"
    ):

        review.append(
            "Foundation model not generated."
        )

    foundation = safe_dict(
        st.session_state.get(
            "foundation_model"
        )
    )

    failed = safe_int(
        foundation.get(
            "failed_sbc_checks",
            0
        ),
        0
    )

    if failed > 0:

        review.append(
            f"{failed} footing(s) "
            "failed SBC screening."
        )

    review.append(
        "All automated structural results "
        "require engineer verification."
    )

    st.session_state.engineer_review = review

    return review


def page_review():

    st.title(
        "👷 Engineer Review"
    )

    if st.button(
        "Run Engineer Review",
        key="build13_engineer_review",
        width="stretch"
    ):

        review = build_engineer_review()

        st.success(
            "Review generated."
        )

        for item in review:

            st.warning(item)

    elif st.session_state.get(
        "engineer_review"
    ):

        for item in st.session_state.engineer_review:

            st.warning(item)

    st.divider()

    st.markdown(
        """
### Required Final Verification

- IS 456
- IS 875
- IS 1893
- IS 13920 where applicable
- IS 1904
- IS 6403 / applicable geotechnical provisions
- Project-specific geotechnical report
- Actual structural analysis
- Architectural coordination
- Serviceability
- Constructability
"""
    )


# =========================================================
# REPORT
# =========================================================

def page_report():

    st.title(
        "📑 Structural Report"
    )

    project = get_current_project()

    report = {
        "application": "RAZASTR",
        "build": APP_VERSION,
        "generated": now_string(),
        "project": (
            project.get(
                "name",
                "No Project"
            )
            if project
            else "No Project"
        ),
        "grid": st.session_state.get(
            "grid_model"
        ),
        "columns": st.session_state.get(
            "column_model"
        ),
        "beams": st.session_state.get(
            "beam_model"
        ),
        "loads": st.session_state.get(
            "load_model"
        ),
        "slabs": st.session_state.get(
            "slab_model"
        ),
        "stairs": st.session_state.get(
            "stair_model"
        ),
        "foundation": st.session_state.get(
            "foundation_model"
        ),
    }

    st.json(report)

    report_text = json.dumps(
        report,
        indent=2,
        default=str
    )

    st.download_button(
        "Download Preliminary JSON Report",
        data=report_text,
        file_name=(
            "razastr_build13_report.json"
        ),
        mime="application/json",
        key="build13_download_report",
        width="stretch"
    )


# =========================================================
# RESET
# =========================================================

def reset_application():

    for key in list(
        st.session_state.keys()
    ):

        del st.session_state[key]

    init_state()

    # Re-run sanitization after reset.
    sanitize_state()


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title(
    "RAZASTR"
)

st.sidebar.caption(
    APP_VERSION
)

project = get_current_project()

if project:

    st.sidebar.success(
        "Project: "
        + str(
            project.get(
                "name",
                "Unnamed"
            )
        )
    )

else:

    st.sidebar.info(
        "No active project"
    )

st.sidebar.divider()

page = st.sidebar.radio(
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
        "Engineer Review",
        "Report",
    ],
    key="build13_navigation"
)

st.sidebar.divider()

if st.sidebar.button(
    "Reset Session",
    key="build13_reset_session",
    width="stretch"
):

    reset_application()

    st.rerun()


# =========================================================
# PAGE ROUTER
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

    page_dxf()

elif page == "Architecture Detection":

    page_detection()

elif page == "Structural Model":

    page_structural_model()

elif page == "Grid Engine":

    page_grid()

elif page == "Column Engine":

    page_columns()

elif page == "Beam Engine":

    page_beams()

elif page == "Design Inputs":

    page_design_inputs()

elif page == "Load Engine":

    page_loads()

elif page == "Slab Engine":

    page_slabs()

elif page == "Beam Design":

    page_beam_design()

elif page == "Column Design":

    page_column_design()

elif page == "Stair Engine":

    page_stair()

elif page == "Foundation Inputs":

    page_foundation_inputs()

elif page == "Foundation Engine":

    page_foundation()

elif page == "Foundation Summary":

    page_foundation_summary()

elif page == "Engineer Review":

    page_review()

elif page == "Report":

    page_report()


# =========================================================
# FOOTER
# =========================================================

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR • Preliminary Structural Engineering Automation"
)
