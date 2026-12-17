import streamlit as st
from datetime import datetime


# ============================================================
# RAZASTR - BUILD 4
# Architecture Plan Upload Engine
# ============================================================

st.set_page_config(
    page_title="RAZASTR",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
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
    st.session_state.architecture_files = {}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_current_project():
    """Return the currently selected project."""

    project_id = st.session_state.current_project

    if project_id is None:
        return None

    for project in st.session_state.projects:
        if project["id"] == project_id:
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
    """Create and store a new project."""

    project_id = datetime.now().strftime(
        "%Y%m%d%H%M%S%f"
    )

    project = {
        "id": project_id,
        "name": name,
        "client": client,
        "location": location,
        "building_type": building_type,
        "floors": floors,
        "floor_height": floor_height,
        "status": "Created",
        "architecture_uploaded": False,
        "created_at": datetime.now().strftime(
            "%d-%m-%Y %H:%M"
        ),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project_id


def save_material_data(
    project_id,
    concrete_grade,
    rebar_grade,
    structural_steel_grade,
    cement_type,
    density,
):
    """Save material information."""

    st.session_state.material_data[project_id] = {
        "concrete_grade": concrete_grade,
        "rebar_grade": rebar_grade,
        "structural_steel_grade": structural_steel_grade,
        "cement_type": cement_type,
        "density": density,
        "updated_at": datetime.now().strftime(
            "%d-%m-%Y %H:%M"
        ),
    }


def save_soil_data(
    project_id,
    soil_type,
    sbc,
    foundation_type,
    water_table,
    friction_angle,
    cohesion,
):
    """Save soil and foundation information."""

    st.session_state.soil_data[project_id] = {
        "soil_type": soil_type,
        "sbc": sbc,
        "foundation_type": foundation_type,
        "water_table": water_table,
        "friction_angle": friction_angle,
        "cohesion": cohesion,
        "updated_at": datetime.now().strftime(
            "%d-%m-%Y %H:%M"
        ),
    }


# ============================================================
# HEADER
# ============================================================

st.title("🏗️ RAZASTR")

st.subheader(
    "Structural Engineering Automation Platform"
)

st.caption(
    "Architecture Plan → Structural Design → "
    "Engineering Checks → Engineer Approval → "
    "Final Drawings"
)

st.divider()


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(
    "Structural Engineering Platform"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "New Project",
        "Projects",
        "Material Database",
        "Soil & Foundation",
        "Architecture Plan",
        "Structural Design",
        "Calculations",
        "Engineer Review",
        "Reports & Drawings",
    ],
)

st.sidebar.divider()

current_project = get_current_project()

if current_project:

    st.sidebar.success(
        "Current Project\n\n"
        + current_project["name"]
    )

else:

    st.sidebar.info(
        "No project selected."
    )

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR BUILD 4"
)


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.header("📊 Dashboard")

    st.markdown(
        """
        ## Welcome to RAZASTR 👷‍♂️

        RAZASTR is being developed to automate the
        structural engineering workflow from an
        architectural plan to final structural documents.
        """
    )

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Projects",
            len(st.session_state.projects),
        )

    with col2:
        architecture_count = sum(
            1
            for project in st.session_state.projects
            if project["architecture_uploaded"]
        )

        st.metric(
            "Architecture Plans",
            architecture_count,
        )

    with col3:
        st.metric(
            "Material Profiles",
            len(st.session_state.material_data),
        )

    with col4:
        st.metric(
            "Soil Profiles",
            len(st.session_state.soil_data),
        )

    st.divider()

    if current_project:

        st.subheader("Current Project")

        col1, col2 = st.columns(2)

        with col1:

            st.write(
                f"**Project:** "
                f"{current_project['name']}"
            )

            st.write(
                f"**Client:** "
                f"{current_project['client'] or 'Not specified'}"
            )

            st.write(
                f"**Location:** "
                f"{current_project['location'] or 'Not specified'}"
            )

        with col2:

            st.write(
                f"**Building Type:** "
                f"{current_project['building_type']}"
            )

            st.write(
                f"**Floors:** "
                f"{current_project['floors']}"
            )

            st.write(
                f"**Floor Height:** "
                f"{current_project['floor_height']} m"
            )

        st.success(
            "Project Status: "
            + current_project["status"]
        )

    else:

        st.info(
            "No project selected. "
            "Create a project from 'New Project'."
        )


# ============================================================
# NEW PROJECT
# ============================================================

elif page == "New Project":

    st.header("➕ Create New Project")

    with st.form("new_project_form"):

        project_name = st.text_input(
            "Project Name *",
            placeholder=(
                "Example: G+2 Residential Building"
            ),
        )

        client_name = st.text_input(
            "Client Name",
            placeholder="Enter client name",
        )

        location = st.text_input(
            "Project Location",
            placeholder=(
                "Example: Varanasi, Uttar Pradesh"
            ),
        )

        building_type = st.selectbox(
            "Building Type",
            [
                "Residential",
                "Commercial",
                "Industrial",
                "Institutional",
                "Mixed Use",
                "Other",
            ],
        )

        number_of_floors = st.number_input(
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
            "🏗️ Create Project"
        )

    if submitted:

        if not project_name.strip():

            st.error(
                "Please enter a Project Name."
            )

        else:

            create_project(
                project_name.strip(),
                client_name.strip(),
                location.strip(),
                building_type,
                int(number_of_floors),
                float(floor_height),
            )

            st.success(
                "Project created successfully!"
            )


# ============================================================
# PROJECTS
# ============================================================

elif page == "Projects":

    st.header("📁 Project Manager")

    if not st.session_state.projects:

        st.info(
            "No projects found. "
            "Create your first project."
        )

    else:

        st.subheader(
            f"Total Projects: "
            f"{len(st.session_state.projects)}"
        )

        for project in st.session_state.projects:

            with st.container(border=True):

                col1, col2, col3 = st.columns(
                    [4, 2, 2]
                )

                with col1:

                    st.markdown(
                        f"### {project['name']}"
                    )

                    st.write(
                        "Client: "
                        + (
                            project["client"]
                            or "Not specified"
                        )
                    )

                    st.write(
                        "Location: "
                        + (
                            project["location"]
                            or "Not specified"
                        )
                    )

                with col2:

                    st.write(
                        f"**Type:** "
                        f"{project['building_type']}"
                    )

                    st.write(
                        f"**Floors:** "
                        f"{project['floors']}"
                    )

                with col3:

                    st.write(
                        f"**Status:** "
                        f"{project['status']}"
                    )

                    if (
                        st.session_state.current_project
                        == project["id"]
                    ):

                        st.success("ACTIVE")

                    else:

                        if st.button(
                            "Open Project",
                            key=f"open_{project['id']}",
                        ):

                            st.session_state.current_project = (
                                project["id"]
                            )

                            st.rerun()


# ============================================================
# MATERIAL DATABASE
# ============================================================

elif page == "Material Database":

    st.header("🧱 Material Database")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        project_id = current_project["id"]

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        existing = st.session_state.material_data.get(
            project_id,
            {},
        )

        concrete_grades = [
            "M20",
            "M25",
            "M30",
            "M35",
            "M40",
            "M45",
            "M50",
        ]

        concrete_default = existing.get(
            "concrete_grade",
            "M25",
        )

        concrete_grade = st.selectbox(
            "Concrete Grade",
            concrete_grades,
            index=concrete_grades.index(
                concrete_default
            ),
        )

        rebar_grades = [
            "Fe415",
            "Fe500",
            "Fe500D",
            "Fe550",
            "Fe550D",
        ]

        rebar_default = existing.get(
            "rebar_grade",
            "Fe500D",
        )

        rebar_grade = st.selectbox(
            "Rebar Grade",
            rebar_grades,
            index=rebar_grades.index(
                rebar_default
            ),
        )

        steel_grades = [
            "E250",
            "E350",
            "E410",
            "Other",
        ]

        steel_default = existing.get(
            "structural_steel_grade",
            "E250",
        )

        steel_grade = st.selectbox(
            "Structural Steel Grade",
            steel_grades,
            index=steel_grades.index(
                steel_default
            ),
        )

        cement_types = [
            "OPC",
            "PPC",
            "PSC",
            "Other",
        ]

        cement_default = existing.get(
            "cement_type",
            "OPC",
        )

        cement_type = st.selectbox(
            "Cement Type",
            cement_types,
            index=cement_types.index(
                cement_default
            ),
        )

        density = st.number_input(
            "Concrete Unit Weight (kN/m³)",
            min_value=10.0,
            max_value=30.0,
            value=float(
                existing.get(
                    "density",
                    25.0,
                )
            ),
            step=0.5,
        )

        if st.button(
            "💾 Save Material Profile"
        ):

            save_material_data(
                project_id,
                concrete_grade,
                rebar_grade,
                steel_grade,
                cement_type,
                density,
            )

            st.success(
                "Material profile saved successfully."
            )

        if project_id in st.session_state.material_data:

            st.divider()

            data = st.session_state.material_data[
                project_id
            ]

            st.subheader(
                "Saved Material Profile"
            )

            col1, col2 = st.columns(2)

            with col1:

                st.write(
                    "**Concrete:** "
                    + data["concrete_grade"]
                )

                st.write(
                    "**Rebar:** "
                    + data["rebar_grade"]
                )

                st.write(
                    "**Structural Steel:** "
                    + data["structural_steel_grade"]
                )

            with col2:

                st.write(
                    "**Cement:** "
                    + data["cement_type"]
                )

                st.write(
                    "**Concrete Unit Weight:** "
                    f"{data['density']} kN/m³"
                )

                st.write(
                    "**Updated:** "
                    + data["updated_at"]
                )


# ============================================================
# SOIL & FOUNDATION
# ============================================================

elif page == "Soil & Foundation":

    st.header("🌍 Soil & Foundation Database")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        project_id = current_project["id"]

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        existing = st.session_state.soil_data.get(
            project_id,
            {},
        )

        soil_types = [
            "Rock",
            "Gravel",
            "Sand",
            "Silty Soil",
            "Clay",
            "Black Cotton Soil",
            "Filled Soil",
            "Other",
        ]

        soil_default = existing.get(
            "soil_type",
            "Sand",
        )

        soil_type = st.selectbox(
            "Soil Type",
            soil_types,
            index=soil_types.index(
                soil_default
            ),
        )

        sbc = st.number_input(
            "Safe Bearing Capacity - SBC (kN/m²)",
            min_value=20.0,
            max_value=1000.0,
            value=float(
                existing.get(
                    "sbc",
                    150.0,
                )
            ),
            step=5.0,
        )

        water_table = st.number_input(
            "Ground Water Table Depth (m)",
            min_value=0.0,
            max_value=100.0,
            value=float(
                existing.get(
                    "water_table",
                    5.0,
                )
            ),
            step=0.5,
        )

        friction_angle = st.number_input(
            "Approx. Friction Angle φ (degrees)",
            min_value=0.0,
            max_value=45.0,
            value=float(
                existing.get(
                    "friction_angle",
                    30.0,
                )
            ),
            step=1.0,
        )

        cohesion = st.number_input(
            "Cohesion c (kN/m²)",
            min_value=0.0,
            max_value=500.0,
            value=float(
                existing.get(
                    "cohesion",
                    0.0,
                )
            ),
            step=5.0,
        )

        foundation_types = [
            "Isolated Footing",
            "Combined Footing",
            "Strip Footing",
            "Raft Foundation",
            "Pile Foundation",
            "To Be Determined",
        ]

        foundation_default = existing.get(
            "foundation_type",
            "To Be Determined",
        )

        foundation_type = st.selectbox(
            "Proposed Foundation Type",
            foundation_types,
            index=foundation_types.index(
                foundation_default
            ),
        )

        if st.button(
            "💾 Save Soil & Foundation Profile"
        ):

            save_soil_data(
                project_id,
                soil_type,
                sbc,
                foundation_type,
                water_table,
                friction_angle,
                cohesion,
            )

            st.success(
                "Soil & foundation profile saved successfully."
            )

        if project_id in st.session_state.soil_data:

            st.divider()

            data = st.session_state.soil_data[
                project_id
            ]

            st.subheader(
                "Saved Soil & Foundation Profile"
            )

            col1, col2 = st.columns(2)

            with col1:

                st.write(
                    "**Soil Type:** "
                    + data["soil_type"]
                )

                st.write(
                    "**SBC:** "
                    f"{data['sbc']} kN/m²"
                )

                st.write(
                    "**Water Table:** "
                    f"{data['water_table']} m"
                )

            with col2:

                st.write(
                    "**Friction Angle:** "
                    f"{data['friction_angle']}°"
                )

                st.write(
                    "**Cohesion:** "
                    f"{data['cohesion']} kN/m²"
                )

                st.write(
                    "**Foundation:** "
                    + data["foundation_type"]
                )


# ============================================================
# ARCHITECTURE PLAN
# ============================================================

elif page == "Architecture Plan":

    st.header("📐 Architecture Plan")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        project_id = current_project["id"]

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        st.divider()

        st.subheader(
            "1. Upload Architecture Plan"
        )

        st.write(
            "Upload the architectural drawing for this project."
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
            accept_multiple_files=False,
        )

        if uploaded_file is not None:

            file_name = uploaded_file.name
            file_size = uploaded_file.size

            st.session_state.architecture_files[
                project_id
            ] = {
                "name": file_name,
                "size": file_size,
                "type": uploaded_file.type,
                "uploaded_at": datetime.now().strftime(
                    "%d-%m-%Y %H:%M"
                ),
            }

            current_project["architecture_uploaded"] = True
            current_project["status"] = (
                "Architecture Plan Uploaded"
            )

            st.success(
                "Architecture plan uploaded successfully."
            )

            st.divider()

            st.subheader(
                "Uploaded File Information"
            )

            col1, col2, col3 = st.columns(3)

            with col1:

                st.write(
                    f"**File:** {file_name}"
                )

            with col2:

                st.write(
                    f"**Size:** "
                    f"{file_size / 1024:.1f} KB"
                )

            with col3:

                st.write(
                    f"**Type:** "
                    f"{uploaded_file.type or 'Unknown'}"
                )

            st.divider()

            # ------------------------------------------------
            # IMAGE PREVIEW
            # ------------------------------------------------

            file_extension = (
                file_name.lower().split(".")[-1]
            )

            if file_extension in [
                "png",
                "jpg",
                "jpeg",
            ]:

                st.subheader(
                    "Architecture Plan Preview"
                )

                st.image(
                    uploaded_file,
                    caption=file_name,
                    use_container_width=True,
                )

            elif file_extension == "pdf":

                st.info(
                    "PDF uploaded successfully. "
                    "PDF visual extraction will be added "
                    "in the plan-analysis engine."
                )

            elif file_extension == "dxf":

                st.info(
                    "DXF uploaded successfully. "
                    "CAD entity extraction will be added "
                    "in the DXF analysis engine."
                )

            st.divider()

            st.subheader(
                "2. Plan Analysis Status"
            )

            st.info(
                "UPLOAD COMPLETE"
            )

            st.warning(
                "Automatic architecture understanding is "
                "not active yet. The next development stage "
                "will extract walls, rooms, dimensions, "
                "doors, windows, stairs and other plan elements."
            )

        else:

            st.info(
                "No architecture plan uploaded yet."
            )

        st.divider()

        st.subheader(
            "Supported Architecture Inputs"
        )

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown("### 📄 PDF")
            st.caption("Architectural PDF drawings")

        with col2:
            st.markdown("### 🖼️ IMAGE")
            st.caption("PNG / JPG / JPEG")

        with col3:
            st.markdown("### 📐 DXF")
            st.caption("CAD exchange drawing")

        with col4:
            st.markdown("### 🧠 AI")
            st.caption(
                "Plan understanding — upcoming"
            )


# ============================================================
# STRUCTURAL DESIGN
# ============================================================

elif page == "Structural Design":

    st.header("🏗️ Structural Design")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        modules = [
            "Grid Generation",
            "Column Layout",
            "Beam Layout",
            "Slab Design",
            "Stair Design",
            "Foundation Design",
        ]

        for module in modules:

            st.checkbox(
                module,
                value=False,
                disabled=True,
            )

        st.info(
            "Structural proposal engines will be "
            "activated after architecture plan analysis."
        )


# ============================================================
# CALCULATIONS
# ============================================================

elif page == "Calculations":

    st.header("🧮 Structural Calculations")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        calculation_modules = [
            "Dead Load",
            "Live Load",
            "Wall Load",
            "Load Combinations",
            "Structural Analysis",
            "RCC Design",
            "Foundation Checks",
            "Serviceability Checks",
            "Seismic / Wind Checks",
        ]

        for module in calculation_modules:

            st.checkbox(
                module,
                value=False,
                disabled=True,
            )

        st.info(
            "Calculation engine will be developed "
            "after the structural model is generated."
        )


# ============================================================
# ENGINEER REVIEW
# ============================================================

elif page == "Engineer Review":

    st.header("👨‍🔧 Engineer Review")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("PASS", "0")

        with col2:
            st.metric("WARNING", "0")

        with col3:
            st.metric("FAIL", "0")

        st.divider()

        st.info(
            "Engineer approval will be activated "
            "after design and calculation modules "
            "are available."
        )

        st.button(
            "✅ Approve Structural Design",
            disabled=True,
        )


# ============================================================
# REPORTS & DRAWINGS
# ============================================================

elif page == "Reports & Drawings":

    st.header("📄 Reports & Drawings")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        st.success(
            "Active Project: "
            + current_project["name"]
        )

        outputs = [
            "Structural GA Drawing",
            "Column Layout",
            "Beam Layout",
            "Slab Layout",
            "Staircase Drawing",
            "Foundation Layout",
            "Reinforcement Drawing",
            "BBS",
            "BOQ",
            "Calculation Report",
            "PDF",
            "DXF",
            "DWG",
        ]

        for output in outputs:

            st.checkbox(
                output,
                value=False,
                disabled=True,
            )

        st.info(
            "Drawing and report generation will be "
            "activated in later builds."
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "RAZASTR • BUILD 4 • "
    "Architecture Plan Upload Engine"
)
