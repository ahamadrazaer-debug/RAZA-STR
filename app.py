import streamlit as st
from datetime import datetime


# ============================================================
# RAZASTR - BUILD 2
# Structural Engineering Automation Platform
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

    project_id = (
        datetime.now().strftime("%Y%m%d%H%M%S")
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

st.sidebar.caption("Structural Engineering Platform")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "New Project",
        "Projects",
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
        f"Current Project\n\n"
        f"{current_project['name']}"
    )

else:

    st.sidebar.info(
        "No project selected."
    )

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR BUILD 2"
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
            "Structural Designs",
            0,
        )

    with col4:
        st.metric(
            "Approved Designs",
            0,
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
            f"Project Status: "
            f"{current_project['status']}"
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

    st.write(
        "Enter the basic information of the building project."
    )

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

            st.info(
                "The new project is now the active project."
            )


# ============================================================
# PROJECTS
# ============================================================

elif page == "Projects":

    st.header("📁 Project Manager")

    if not st.session_state.projects:

        st.info(
            "No projects found. "
            "Create your first project from "
            "'New Project'."
        )

    else:

        st.subheader(
            f"Total Projects: "
            f"{len(st.session_state.projects)}"
        )

        for index, project in enumerate(
            st.session_state.projects
        ):

            with st.container(border=True):

                col1, col2, col3 = st.columns(
                    [4, 2, 2]
                )

                with col1:

                    st.markdown(
                        f"### {project['name']}"
                    )

                    st.write(
                        f"Client: "
                        f"{project['client'] or 'Not specified'}"
                    )

                    st.write(
                        f"Location: "
                        f"{project['location'] or 'Not specified'}"
                    )

                with col2:

                    st.write(
                        f"**Type**\n"
                        f"{project['building_type']}"
                    )

                    st.write(
                        f"**Floors**\n"
                        f"{project['floors']}"
                    )

                with col3:

                    st.write(
                        f"**Status**\n"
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
# ARCHITECTURE PLAN
# ============================================================

elif page == "Architecture Plan":

    st.header("📐 Architecture Plan")

    if not current_project:

        st.warning(
            "Please create or select a project first."
        )

    else:

        st.success(
            f"Active Project: "
            f"{current_project['name']}"
        )

        st.divider()

        st.subheader(
            "Architecture Plan Module"
        )

        st.info(
            "Architecture plan upload will be activated "
            "in the upcoming build."
        )

        st.markdown(
            """
            ### Planned Inputs

            - PDF
            - Image
            - DXF
            - CAD drawing

            ### Planned Plan Understanding

            - Walls
            - Rooms
            - Doors
            - Windows
            - Staircase
            - Lift/Core
            - Dimensions
            - Openings
            - Building perimeter
            """
        )

        st.warning(
            "BUILD 2: Plan processing is not active yet."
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
            f"Active Project: "
            f"{current_project['name']}"
        )

        st.info(
            "Structural design engines will be added "
            "progressively."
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
            f"Active Project: "
            f"{current_project['name']}"
        )

        st.info(
            "Calculation engine will be developed "
            "in future builds."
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
            f"Active Project: "
            f"{current_project['name']}"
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
            "Engineer approval workflow will be activated "
            "after structural calculations are available."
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
            f"Active Project: "
            f"{current_project['name']}"
        )

        st.info(
            "Drawing and report generation will be "
            "activated in future builds."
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


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "RAZASTR • BUILD 2 • "
    "Structural Engineering Automation Platform"
)
