import streamlit as st
from datetime import datetime
import tempfile
import os

# ============================================================
# RAZASTR - BUILD 5
# DXF PROCESSING ENGINE
# ============================================================

st.set_page_config(
    page_title="RAZASTR",
    page_icon="🏗️",
    layout="wide",
)

# ============================================================
# SESSION STATE
# ============================================================

if "projects" not in st.session_state:
    st.session_state.projects = []

if "current_project" not in st.session_state:
    st.session_state.current_project = None

if "material_data" not in st.session_state:
    st.session_state.material_data = {}

if "soil_data" not in st.session_state:
    st.session_state.soil_data = {}

if "architecture_files" not in st.session_state:
    st.session_state.architecture_files = []

if "dxf_analysis" not in st.session_state:
    st.session_state.dxf_analysis = None


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_current_project():
    project_name = st.session_state.current_project

    if not project_name:
        return None

    for project in st.session_state.projects:
        if project["name"] == project_name:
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
        "name": name,
        "client": client,
        "location": location,
        "building_type": building_type,
        "floors": floors,
        "floor_height": floor_height,
        "status": "Project Created",
        "architecture_uploaded": False,
        "dxf_processed": False,
        "created_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = name


def process_dxf(uploaded_file):
    """
    Reads the uploaded DXF using ezdxf.
    """

    try:
        import ezdxf
    except ImportError:
        return {
            "success": False,
            "error": (
                "ezdxf library is not installed. "
                "Please check requirements.txt."
            ),
        }

    temp_path = None

    try:
        # ----------------------------------------------------
        # Save uploaded DXF temporarily
        # ----------------------------------------------------

        file_bytes = uploaded_file.getvalue()

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".dxf",
        ) as temp_file:

            temp_file.write(file_bytes)
            temp_path = temp_file.name

        # ----------------------------------------------------
        # Read DXF
        # ----------------------------------------------------

        doc = ezdxf.readfile(temp_path)

        modelspace = doc.modelspace()

        # ----------------------------------------------------
        # Layers
        # ----------------------------------------------------

        layers = []

        for layer in doc.layers:
            layers.append(layer.dxf.name)

        layers = sorted(layers)

        # ----------------------------------------------------
        # Entity counts
        # ----------------------------------------------------

        entity_counts = {}

        total_entities = 0

        for entity in modelspace:

            entity_type = entity.dxftype()

            if entity_type not in entity_counts:
                entity_counts[entity_type] = 0

            entity_counts[entity_type] += 1
            total_entities += 1

        # ----------------------------------------------------
        # Basic geometry information
        # ----------------------------------------------------

        geometry_entities = [
            "LINE",
            "LWPOLYLINE",
            "POLYLINE",
            "CIRCLE",
            "ARC",
            "ELLIPSE",
            "SPLINE",
        ]

        geometry_count = 0

        for entity_type in geometry_entities:

            geometry_count += entity_counts.get(
                entity_type,
                0,
            )

        # ----------------------------------------------------
        # Text entities
        # ----------------------------------------------------

        text_count = (
            entity_counts.get("TEXT", 0)
            + entity_counts.get("MTEXT", 0)
        )

        # ----------------------------------------------------
        # Result
        # ----------------------------------------------------

        result = {
            "success": True,
            "file_name": uploaded_file.name,
            "file_size": uploaded_file.size,
            "layers": layers,
            "entity_counts": dict(
                sorted(entity_counts.items())
            ),
            "total_entities": total_entities,
            "geometry_count": geometry_count,
            "text_count": text_count,
        }

        return result

    except Exception as error:

        return {
            "success": False,
            "error": str(error),
        }

    finally:

        if temp_path and os.path.exists(temp_path):

            try:
                os.remove(temp_path)
            except Exception:
                pass


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(
    "Structural Engineering Automation Platform"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "New Project",
        "Projects",
        "Material Database",
        "Soil & Foundation",
        "Architecture Plan",
        "DXF Processing",
        "Structural Design",
        "Calculations",
        "Engineer Review",
        "Reports & Drawings",
    ],
)


# ============================================================
# CURRENT PROJECT
# ============================================================

current_project = get_current_project()


# ============================================================
# HEADER
# ============================================================

st.title("🏗️ RAZASTR")

st.caption(
    "Architecture → Structural Engineering → "
    "Design → Review → Drawings"
)


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.subheader("Project Dashboard")

    if current_project:

        st.success(
            f"Active Project: {current_project['name']}"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Projects",
            len(st.session_state.projects),
        )

        col2.metric(
            "Floors",
            current_project["floors"],
        )

        col3.metric(
            "Architecture Files",
            len(st.session_state.architecture_files),
        )

        col4.metric(
            "DXF Status",
            "Processed"
            if current_project.get("dxf_processed")
            else "Pending",
        )

        st.divider()

        st.subheader("Current Project")

        st.write(
            f"**Project:** {current_project['name']}"
        )

        st.write(
            f"**Client:** {current_project['client']}"
        )

        st.write(
            f"**Location:** {current_project['location']}"
        )

        st.write(
            f"**Building Type:** "
            f"{current_project['building_type']}"
        )

        st.write(
            f"**Floors:** {current_project['floors']}"
        )

        st.write(
            f"**Floor Height:** "
            f"{current_project['floor_height']} m"
        )

        st.write(
            f"**Status:** {current_project['status']}"
        )

    else:

        st.info(
            "No active project. "
            "Create a project from New Project."
        )


# ============================================================
# NEW PROJECT
# ============================================================

elif page == "New Project":

    st.subheader("Create New Project")

    with st.form("new_project_form"):

        project_name = st.text_input(
            "Project Name"
        )

        client_name = st.text_input(
            "Client Name"
        )

        location = st.text_input(
            "Project Location"
        )

        building_type = st.selectbox(
            "Building Type",
            [
                "Residential",
                "Commercial",
                "Institutional",
                "Industrial",
                "Mixed Use",
                "Other",
            ],
        )

        floors = st.number_input(
            "Number of Floors",
            min_value=1,
            max_value=100,
            value=1,
            step=1,
        )

        floor_height = st.number_input(
            "Typical Floor Height (m)",
            min_value=2.0,
            max_value=10.0,
            value=3.0,
            step=0.1,
        )

        submitted = st.form_submit_button(
            "Create Project"
        )

        if submitted:

            if not project_name.strip():

                st.error(
                    "Project Name is required."
                )

            else:

                create_project(
                    project_name.strip(),
                    client_name.strip(),
                    location.strip(),
                    building_type,
                    floors,
                    floor_height,
                )

                st.success(
                    f"Project '{project_name}' created."
                )


# ============================================================
# PROJECTS
# ============================================================

elif page == "Projects":

    st.subheader("Projects")

    if not st.session_state.projects:

        st.info(
            "No projects available."
        )

    else:

        for project in st.session_state.projects:

            with st.container(border=True):

                st.write(
                    f"### {project['name']}"
                )

                col1, col2, col3 = st.columns(3)

                col1.write(
                    f"**Client:** {project['client']}"
                )

                col2.write(
                    f"**Location:** {project['location']}"
                )

                col3.write(
                    f"**Status:** {project['status']}"
                )

                if st.button(
                    "Open Project",
                    key="open_" + project["name"],
                ):

                    st.session_state.current_project = (
                        project["name"]
                    )

                    st.success(
                        "Project opened."
                    )


# ============================================================
# MATERIAL DATABASE
# ============================================================

elif page == "Material Database":

    st.subheader("Material Database")

    concrete_grade = st.selectbox(
        "Concrete Grade",
        [
            "M20",
            "M25",
            "M30",
            "M35",
            "M40",
            "M45",
            "M50",
        ],
    )

    rebar_grade = st.selectbox(
        "Rebar Grade",
        [
            "Fe415",
            "Fe500",
            "Fe500D",
            "Fe550",
            "Fe550D",
        ],
    )

    steel_grade = st.selectbox(
        "Structural Steel Grade",
        [
            "E250",
            "E350",
            "E410",
            "Other",
        ],
    )

    cement_type = st.selectbox(
        "Cement Type",
        [
            "OPC",
            "PPC",
            "PSC",
            "Other",
        ],
    )

    concrete_unit_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=15.0,
        max_value=30.0,
        value=25.0,
        step=0.5,
    )

    if st.button("Save Material Data"):

        st.session_state.material_data = {
            "concrete": concrete_grade,
            "rebar": rebar_grade,
            "steel": steel_grade,
            "cement": cement_type,
            "unit_weight": concrete_unit_weight,
        }

        st.success(
            "Material data saved."
        )


# ============================================================
# SOIL & FOUNDATION
# ============================================================

elif page == "Soil & Foundation":

    st.subheader("Soil & Foundation Database")

    soil_type = st.selectbox(
        "Soil Type",
        [
            "Unknown",
            "Dense Sand",
            "Medium Dense Sand",
            "Loose Sand",
            "Hard Clay",
            "Medium Clay",
            "Soft Clay",
            "Rock",
            "Fill Soil",
            "Other",
        ],
    )

    sbc = st.number_input(
        "Allowable SBC (kN/m²)",
        min_value=0.0,
        max_value=2000.0,
        value=150.0,
        step=10.0,
    )

    groundwater = st.number_input(
        "Groundwater Depth (m)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=0.5,
    )

    friction_angle = st.number_input(
        "Friction Angle φ (degrees)",
        min_value=0.0,
        max_value=50.0,
        value=30.0,
        step=1.0,
    )

    cohesion = st.number_input(
        "Cohesion c (kN/m²)",
        min_value=0.0,
        max_value=500.0,
        value=0.0,
        step=5.0,
    )

    foundation_type = st.selectbox(
        "Proposed Foundation Type",
        [
            "Not Selected",
            "Isolated Footing",
            "Combined Footing",
            "Strip Footing",
            "Raft Foundation",
            "Pile Foundation",
        ],
    )

    if st.button("Save Soil Data"):

        st.session_state.soil_data = {
            "soil_type": soil_type,
            "sbc": sbc,
            "groundwater": groundwater,
            "friction_angle": friction_angle,
            "cohesion": cohesion,
            "foundation_type": foundation_type,
        }

        st.success(
            "Soil and foundation data saved."
        )


# ============================================================
# ARCHITECTURE PLAN
# ============================================================

elif page == "Architecture Plan":

    st.subheader("Architecture Plan Upload")

    if not current_project:

        st.warning(
            "Please create/open a project first."
        )

    else:

        st.write(
            f"**Active Project:** "
            f"{current_project['name']}"
        )

        uploaded_file = st.file_uploader(
            "Choose Architecture Plan",
            type=[
                "pdf",
                "png",
                "jpg",
                "jpeg",
                "dxf",
            ],
        )

        if uploaded_file:

            file_record = {
                "name": uploaded_file.name,
                "size": uploaded_file.size,
                "type": uploaded_file.type,
                "uploaded_at": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
            }

            existing = False

            for item in st.session_state.architecture_files:

                if item["name"] == uploaded_file.name:
                    existing = True
                    break

            if not existing:

                st.session_state.architecture_files.append(
                    file_record
                )

            current_project[
                "architecture_uploaded"
            ] = True

            current_project[
                "status"
            ] = "Architecture Plan Uploaded"

            st.success(
                "UPLOAD COMPLETE"
            )

            st.write(
                f"**File:** {uploaded_file.name}"
            )

            st.write(
                f"**Size:** "
                f"{uploaded_file.size / 1024:.2f} KB"
            )

            extension = (
                uploaded_file.name
                .lower()
                .split(".")[-1]
            )

            if extension in [
                "png",
                "jpg",
                "jpeg",
            ]:

                st.image(
                    uploaded_file,
                    caption="Architecture Plan",
                    use_container_width=True,
                )

            elif extension == "pdf":

                st.info(
                    "PDF uploaded successfully. "
                    "PDF geometry extraction will be added "
                    "in the next processing stages."
                )

            elif extension == "dxf":

                st.info(
                    "DXF uploaded successfully. "
                    "Go to DXF Processing."
                )


# ============================================================
# DXF PROCESSING
# ============================================================

elif page == "DXF Processing":

    st.subheader("🔍 DXF Processing Engine")

    if not current_project:

        st.warning(
            "Please create/open a project first."
        )

    else:

        st.write(
            f"**Active Project:** "
            f"{current_project['name']}"
        )

        st.info(
            "BUILD 5: DXF structure analysis. "
            "Architecture elements will be detected "
            "in the next build."
        )

        dxf_file = st.file_uploader(
            "Upload DXF for Processing",
            type=["dxf"],
            key="dxf_processor",
        )

        if dxf_file:

            st.success(
                f"DXF selected: {dxf_file.name}"
            )

            if st.button(
                "⚙️ Process DXF",
                key="process_dxf",
            ):

                with st.spinner(
                    "Reading and analyzing DXF..."
                ):

                    result = process_dxf(
                        dxf_file
                    )

                if result["success"]:

                    st.session_state.dxf_analysis = (
                        result
                    )

                    current_project[
                        "dxf_processed"
                    ] = True

                    current_project[
                        "status"
                    ] = "DXF Processed"

                    st.success(
                        "✅ DXF PROCESSING COMPLETE"
                    )

                else:

                    st.error(
                        "DXF processing failed."
                    )

                    st.code(
                        result["error"]
                    )

        # ----------------------------------------------------
        # SHOW RESULT
        # ----------------------------------------------------

        result = st.session_state.dxf_analysis

        if result and result.get("success"):

            st.divider()

            st.subheader(
                "DXF Analysis Summary"
            )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Layers",
                len(result["layers"]),
            )

            col2.metric(
                "Total Entities",
                result["total_entities"],
            )

            col3.metric(
                "Geometry",
                result["geometry_count"],
            )

            col4.metric(
                "Text",
                result["text_count"],
            )

            st.divider()

            st.subheader(
                "Entity Types"
            )

            if result["entity_counts"]:

                for entity_type, count in (
                    result["entity_counts"].items()
                ):

                    st.write(
                        f"**{entity_type}:** {count}"
                    )

            else:

                st.info(
                    "No entities detected."
                )

            st.divider()

            st.subheader(
                "DXF Layers"
            )

            if result["layers"]:

                for layer_name in result["layers"]:

                    st.write(
                        f"• {layer_name}"
                    )

            else:

                st.info(
                    "No layers detected."
                )

            st.divider()

            st.success(
                "DXF data is ready for "
                "Architecture Element Detection."
            )


# ============================================================
# STRUCTURAL DESIGN
# ============================================================

elif page == "Structural Design":

    st.subheader("Structural Design")

    st.info(
        "Structural Design Engine will be developed "
        "after Architecture Element Detection."
    )

    st.write(
        "Planned sequence:"
    )

    st.write(
        "1. Grid Engine"
    )

    st.write(
        "2. Column Engine"
    )

    st.write(
        "3. Beam Engine"
    )

    st.write(
        "4. Slab Engine"
    )

    st.write(
        "5. Stair Engine"
    )

    st.write(
        "6. Foundation Engine"
    )


# ============================================================
# CALCULATIONS
# ============================================================

elif page == "Calculations":

    st.subheader("Calculations")

    st.info(
        "Load analysis, structural design and "
        "code checks will be added in later builds."
    )


# ============================================================
# ENGINEER REVIEW
# ============================================================

elif page == "Engineer Review":

    st.subheader("Engineer Review")

    st.info(
        "Structural proposals will require "
        "engineer review and approval."
    )

    st.write(
        "AI Proposal → Engineer Review → "
        "Engineer Approval → Final Output"
    )


# ============================================================
# REPORTS & DRAWINGS
# ============================================================

elif page == "Reports & Drawings":

    st.subheader("Reports & Drawings")

    st.info(
        "Final Structural Drawings, BBS, BOQ, PDF "
        "and DXF generation will be added after "
        "the design engine is developed."
    )


# ============================================================
# FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR BUILD 5"
)

st.sidebar.caption(
    "DXF Processing Engine"
)
