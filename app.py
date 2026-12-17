import streamlit as st
from datetime import datetime
import tempfile
import os
import math

# =========================================================
# RAZASTR - BUILD 9
# INTELLIGENT COLUMN ENGINE
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)


# =========================================================
# SESSION STATE
# =========================================================

if "projects" not in st.session_state:
    st.session_state.projects = []

if "current_project" not in st.session_state:
    st.session_state.current_project = None

if "material_data" not in st.session_state:
    st.session_state.material_data = {
        "concrete_grade": "M25",
        "rebar_grade": "Fe500D",
        "structural_steel_grade": "E250",
        "cement_type": "OPC",
        "concrete_unit_weight": 25.0,
    }

if "soil_data" not in st.session_state:
    st.session_state.soil_data = {
        "soil_type": "Sandy Soil",
        "sbc": 150.0,
        "groundwater_depth": 5.0,
        "friction_angle": 30.0,
        "cohesion": 0.0,
        "foundation_type": "Isolated Footing",
    }

if "architecture_files" not in st.session_state:
    st.session_state.architecture_files = []

if "dxf_analysis" not in st.session_state:
    st.session_state.dxf_analysis = None

if "architecture_detection" not in st.session_state:
    st.session_state.architecture_detection = None

if "structural_model" not in st.session_state:
    st.session_state.structural_model = None

if "grid_model" not in st.session_state:
    st.session_state.grid_model = None

if "column_model" not in st.session_state:
    st.session_state.column_model = None


# =========================================================
# PROJECT HELPERS
# =========================================================

def get_current_project():
    project_id = st.session_state.current_project

    if project_id is None:
        return None

    repaired_projects = []

    for index, project in enumerate(
        st.session_state.projects
    ):

        if not isinstance(project, dict):
            continue

        # Repair old project records
        if "id" not in project:
            project["id"] = index + 1

        # Repair commonly required fields
        if "name" not in project:
            project["name"] = "Unnamed Project"

        if "client" not in project:
            project["client"] = ""

        if "location" not in project:
            project["location"] = ""

        if "building_type" not in project:
            project["building_type"] = "Residential"

        if "floors" not in project:
            project["floors"] = 1

        if "floor_height" not in project:
            project["floor_height"] = 3.0

        if "status" not in project:
            project["status"] = "Project Created"

        if "architecture_uploaded" not in project:
            project["architecture_uploaded"] = False

        if "grid_created" not in project:
            project["grid_created"] = False

        if "columns_created" not in project:
            project["columns_created"] = False

        repaired_projects.append(project)

    st.session_state.projects = repaired_projects

    for project in st.session_state.projects:

        if project.get("id") == project_id:
            return project

    # Current project does not exist
    st.session_state.current_project = None

    return None


def create_project(
    name,
    client,
    location,
    building_type,
    floors,
    floor_height,
):

    existing_ids = []

    for project in st.session_state.projects:

        if isinstance(project, dict):

            project_id = project.get("id")

            if isinstance(project_id, int):
                existing_ids.append(project_id)

    next_id = (
        max(existing_ids, default=0) + 1
    )

    project = {
        "id": next_id,
        "name": name,
        "client": client,
        "location": location,
        "building_type": building_type,
        "floors": int(floors),
        "floor_height": float(floor_height),
        "created_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "status": "Project Created",
        "architecture_uploaded": False,
        "grid_created": False,
        "columns_created": False,
    }

    st.session_state.projects.append(project)

    st.session_state.current_project = next_id

    return project


# =========================================================
# FILE HELPERS
# =========================================================

def save_uploaded_dxf(uploaded_file):

    suffix = os.path.splitext(
        uploaded_file.name
    )[1]

    temp_file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=suffix,
    )

    temp_file.write(
        uploaded_file.getbuffer()
    )

    temp_file.close()

    return temp_file.name


def get_entity_layer(entity):

    try:
        return entity.dxf.layer
    except Exception:
        return ""


def get_text_value(entity):

    try:
        return entity.dxf.text
    except Exception:
        return ""


def point_distance(
    x1,
    y1,
    x2,
    y2,
):

    return math.sqrt(
        (x2 - x1) ** 2 +
        (y2 - y1) ** 2
    )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(
    dxf_path
):

    result = {
        "walls": [],
        "doors": [],
        "windows": [],
        "stairs": [],
        "core_lift": [],
        "other": [],
        "entity_count": 0,
    }

    try:

        import ezdxf

        doc = ezdxf.readfile(
            dxf_path
        )

        modelspace = doc.modelspace()

        for entity in modelspace:

            result["entity_count"] += 1

            layer = get_entity_layer(
                entity
            ).lower()

            text = get_text_value(
                entity
            ).lower()

            combined = (
                f"{layer} {text}"
            )

            if any(
                word in combined
                for word in [
                    "wall",
                    "walls",
                    "masonry",
                ]
            ):

                result["walls"].append(
                    entity.dxftype()
                )

            elif any(
                word in combined
                for word in [
                    "door",
                    "doors",
                ]
            ):

                result["doors"].append(
                    entity.dxftype()
                )

            elif any(
                word in combined
                for word in [
                    "window",
                    "windows",
                ]
            ):

                result["windows"].append(
                    entity.dxftype()
                )

            elif any(
                word in combined
                for word in [
                    "stair",
                    "stairs",
                    "staircase",
                ]
            ):

                result["stairs"].append(
                    entity.dxftype()
                )

            elif any(
                word in combined
                for word in [
                    "lift",
                    "core",
                    "elevator",
                ]
            ):

                result["core_lift"].append(
                    entity.dxftype()
                )

            else:

                result["other"].append(
                    entity.dxftype()
                )

        return result

    except Exception as error:

        return {
            "error": str(error),
            "walls": [],
            "doors": [],
            "windows": [],
            "stairs": [],
            "core_lift": [],
            "other": [],
            "entity_count": 0,
        }


# =========================================================
# DXF EXTENTS
# =========================================================

def get_model_extents(
    dxf_path
):

    try:

        import ezdxf

        doc = ezdxf.readfile(
            dxf_path
        )

        modelspace = doc.modelspace()

        xs = []
        ys = []

        for entity in modelspace:

            try:

                entity_type = (
                    entity.dxftype()
                )

                if entity_type == "LINE":

                    xs.extend(
                        [
                            entity.dxf.start.x,
                            entity.dxf.end.x,
                        ]
                    )

                    ys.extend(
                        [
                            entity.dxf.start.y,
                            entity.dxf.end.y,
                        ]
                    )

                elif entity_type == "LWPOLYLINE":

                    for point in entity.get_points():

                        xs.append(
                            point[0]
                        )

                        ys.append(
                            point[1]
                        )

                elif entity_type == "POLYLINE":

                    for vertex in entity.vertices:

                        xs.append(
                            vertex.dxf.location.x
                        )

                        ys.append(
                            vertex.dxf.location.y
                        )

                elif entity_type == "CIRCLE":

                    xs.extend(
                        [
                            entity.dxf.center.x
                            - entity.dxf.radius,

                            entity.dxf.center.x
                            + entity.dxf.radius,
                        ]
                    )

                    ys.extend(
                        [
                            entity.dxf.center.y
                            - entity.dxf.radius,

                            entity.dxf.center.y
                            + entity.dxf.radius,
                        ]
                    )

            except Exception:
                continue

        if not xs or not ys:
            return None

        min_x = min(xs)
        max_x = max(xs)

        min_y = min(ys)
        max_y = max(ys)

        return {
            "min_x": min_x,
            "max_x": max_x,
            "min_y": min_y,
            "max_y": max_y,
            "width": max_x - min_x,
            "depth": max_y - min_y,
            "area": (
                (max_x - min_x)
                *
                (max_y - min_y)
            ),
        }

    except Exception:
        return None


# =========================================================
# STRUCTURAL BUILDING MODEL
# =========================================================

def build_structural_model():

    project = get_current_project()

    if project is None:
        return None

    geometry = None

    architecture = (
        st.session_state.architecture_detection
    )

    if st.session_state.architecture_files:

        latest_file = (
            st.session_state.architecture_files[-1]
        )

        if latest_file.get(
            "saved_path"
        ):

            geometry = get_model_extents(
                latest_file[
                    "saved_path"
                ]
            )

    if geometry is None:

        geometry = {
            "min_x": 0.0,
            "max_x": 20.0,
            "min_y": 0.0,
            "max_y": 15.0,
            "width": 20.0,
            "depth": 15.0,
            "area": 300.0,
        }

    architecture_counts = {
        "walls": 0,
        "doors": 0,
        "windows": 0,
        "stairs": 0,
        "core_lift": 0,
    }

    if architecture:

        for key in architecture_counts:

            architecture_counts[key] = len(
                architecture.get(
                    key,
                    []
                )
            )

    model = {

        "model_version": "BUILD 7",

        "project_id": project[
            "id"
        ],

        "project_name": project[
            "name"
        ],

        "building": {

            "type": project[
                "building_type"
            ],

            "floors": project[
                "floors"
            ],

            "floor_height": project[
                "floor_height"
            ],
        },

        "geometry": geometry,

        "architecture_candidates":
            architecture_counts,

        "structural": {

            "grid": [],

            "columns": [],

            "beams": [],

            "slabs": [],

            "stairs": [],

            "foundations": [],
        },

        "status": {

            "architecture_model":
                "READY",

            "grid":
                "PENDING",

            "columns":
                "PENDING",

            "beams":
                "PENDING",

            "slabs":
                "PENDING",

            "stairs":
                "PENDING",

            "foundations":
                "PENDING",
        },
    }

    return model


# =========================================================
# GRID ENGINE
# =========================================================

def create_grid_axis(
    start,
    end,
    spacing
):

    if spacing <= 0:
        spacing = 5.0

    values = []

    current = start

    safety_counter = 0

    while current < end:

        values.append(
            round(
                current,
                3
            )
        )

        current += spacing

        safety_counter += 1

        if safety_counter > 1000:
            break

    if (
        not values
        or
        abs(
            values[-1] - end
        ) > 0.001
    ):

        values.append(
            round(
                end,
                3
            )
        )

    return values


def build_grid_model(
    structural_model,
    x_spacing,
    y_spacing,
):

    geometry = (
        structural_model[
            "geometry"
        ]
    )

    x_values = create_grid_axis(
        geometry["min_x"],
        geometry["max_x"],
        x_spacing,
    )

    y_values = create_grid_axis(
        geometry["min_y"],
        geometry["max_y"],
        y_spacing,
    )

    x_grids = []
    y_grids = []
    intersections = []

    for index, value in enumerate(
        x_values
    ):

        # Supports A-Z, then AA, AB...
        if index < 26:

            label = chr(
                65 + index
            )

        else:

            first = (
                chr(
                    65
                    +
                    ((index - 26) // 26)
                )
            )

            second = (
                chr(
                    65
                    +
                    ((index - 26) % 26)
                )
            )

            label = (
                first + second
            )

        x_grids.append(
            {
                "id": label,
                "coordinate": value,
            }
        )

    for index, value in enumerate(
        y_values
    ):

        label = str(
            index + 1
        )

        y_grids.append(
            {
                "id": label,
                "coordinate": value,
            }
        )

    for x_grid in x_grids:

        for y_grid in y_grids:

            intersections.append(
                {
                    "grid_id":
                        f"{x_grid['id']}"
                        f"{y_grid['id']}",

                    "x_grid":
                        x_grid["id"],

                    "y_grid":
                        y_grid["id"],

                    "x":
                        x_grid[
                            "coordinate"
                        ],

                    "y":
                        y_grid[
                            "coordinate"
                        ],
                }
            )

    return {

        "model_version":
            "BUILD 8",

        "method":
            "Preliminary geometry-based grid",

        "x_spacing":
            x_spacing,

        "y_spacing":
            y_spacing,

        "x_grids":
            x_grids,

        "y_grids":
            y_grids,

        "intersections":
            intersections,

        "summary": {

            "x_grid_count":
                len(x_grids),

            "y_grid_count":
                len(y_grids),

            "intersection_count":
                len(intersections),
        },
    }


# =========================================================
# COLUMN ENGINE
# =========================================================

def calculate_column_type(
    x_index,
    y_index,
    x_count,
    y_count,
):

    x_boundary = (
        x_index == 0
        or
        x_index == x_count - 1
    )

    y_boundary = (
        y_index == 0
        or
        y_index == y_count - 1
    )

    if (
        x_boundary
        and
        y_boundary
    ):

        return "CORNER"

    if (
        x_boundary
        or
        y_boundary
    ):

        return "EDGE"

    return "INTERIOR"


def build_column_model(
    structural_model,
    grid_model,
    column_size,
    auto_skip_edge_columns=False,
):

    x_grids = (
        grid_model[
            "x_grids"
        ]
    )

    y_grids = (
        grid_model[
            "y_grids"
        ]
    )

    columns = []
    skipped_columns = []

    column_number = 1

    for x_index, x_grid in enumerate(
        x_grids
    ):

        for y_index, y_grid in enumerate(
            y_grids
        ):

            location_type = (
                calculate_column_type(
                    x_index,
                    y_index,
                    len(x_grids),
                    len(y_grids),
                )
            )

            grid_id = (
                f"{x_grid['id']}"
                f"{y_grid['id']}"
            )

            if (
                auto_skip_edge_columns
                and
                location_type == "EDGE"
            ):

                skipped_columns.append(
                    {
                        "grid_id":
                            grid_id,

                        "reason":
                            "Automatic "
                            "edge-column "
                            "filtering",
                    }
                )

                continue

            column = {

                "column_id":
                    f"C{column_number}",

                "grid_id":
                    grid_id,

                "x_grid":
                    x_grid["id"],

                "y_grid":
                    y_grid["id"],

                "x":
                    x_grid[
                        "coordinate"
                    ],

                "y":
                    y_grid[
                        "coordinate"
                    ],

                "location_type":
                    location_type,

                "suggested_size":
                    column_size,

                "levels":
                    "All structural floors",

                "status":
                    "PROPOSED",
            }

            columns.append(
                column
            )

            column_number += 1

    summary = {

        "total_columns":
            len(columns),

        "corner_columns":
            sum(
                1
                for column in columns
                if column[
                    "location_type"
                ] == "CORNER"
            ),

        "edge_columns":
            sum(
                1
                for column in columns
                if column[
                    "location_type"
                ] == "EDGE"
            ),

        "interior_columns":
            sum(
                1
                for column in columns
                if column[
                    "location_type"
                ] == "INTERIOR"
            ),

        "skipped_columns":
            len(
                skipped_columns
            ),
    }

    return {

        "model_version":
            "BUILD 9",

        "method":
            "Grid-intersection based "
            "preliminary column proposal",

        "column_size":
            column_size,

        "columns":
            columns,

        "skipped_columns":
            skipped_columns,

        "summary":
            summary,
    }


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title(
    "🏗️ RAZASTR"
)

st.sidebar.caption(
    "AI-Assisted Structural Engineering Platform"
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
        "Architecture Detection",
        "Structural Building Model",
        "Grid Engine",
        "Column Engine",
        "Structural Design",
        "Calculations",
        "Engineer Review",
        "Reports & Drawings",
    ],
)


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.title(
        "🏗️ RAZASTR Dashboard"
    )

    project = (
        get_current_project()
    )

    if project:

        st.success(
            f"Current Project: "
            f"{project.get('name', 'Unnamed Project')}"
        )

        col1, col2, col3, col4 = (
            st.columns(4)
        )

        with col1:

            st.metric(
                "Projects",
                len(
                    st.session_state.projects
                ),
            )

        with col2:

            st.metric(
                "Floors",
                project.get(
                    "floors",
                    0
                ),
            )

        with col3:

            st.metric(
                "Grid",
                "Created"
                if st.session_state.grid_model
                else "Pending",
            )

        with col4:

            st.metric(
                "Columns",
                "Proposed"
                if st.session_state.column_model
                else "Pending",
            )

    else:

        st.info(
            "No active project. "
            "Create a project first."
        )

    st.divider()

    st.subheader(
        "RAZASTR Workflow"
    )

    workflow = [

        "1. Project",

        "2. Architecture Plan",

        "3. DXF / Plan Processing",

        "4. Architecture Detection",

        "5. Structural Building Model",

        "6. Grid Engine",

        "7. Column Engine",

        "8. Beam Engine",

        "9. Slab Engine",

        "10. Stair Engine",

        "11. Foundation Engine",

        "12. Load Analysis",

        "13. Structural Design",

        "14. Engineer Review",

        "15. Final Drawings / BBS / BOQ / PDF / DXF",
    ]

    for item in workflow:

        st.write(item)


# =========================================================
# NEW PROJECT
# =========================================================

elif page == "New Project":

    st.title(
        "📁 New Project"
    )

    with st.form(
        "new_project_form"
    ):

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
            value=2,
            step=1,
        )

        floor_height = st.number_input(
            "Typical Floor Height (m)",
            min_value=2.0,
            max_value=10.0,
            value=3.0,
            step=0.1,
        )

        submit = st.form_submit_button(
            "Create Project"
        )

        if submit:

            if not project_name.strip():

                st.error(
                    "Please enter Project Name."
                )

            else:

                project = create_project(
                    project_name,
                    client_name,
                    location,
                    building_type,
                    floors,
                    floor_height,
                )

                st.success(
                    f"Project "
                    f"'{project['name']}' "
                    f"created successfully."
                )


# =========================================================
# PROJECTS
# =========================================================

elif page == "Projects":

    st.title(
        "📂 Projects"
    )

    # Repair old project records before displaying
    get_current_project()

    if not st.session_state.projects:

        st.info(
            "No projects created yet."
        )

    else:

        for index, project in enumerate(
            st.session_state.projects
        ):

            if not isinstance(
                project,
                dict
            ):
                continue

            project_id = project.get(
                "id",
                index + 1
            )

            project_name = project.get(
                "name",
                "Unnamed Project"
            )

            with st.container():

                st.subheader(
                    project_name
                )

                st.write(
                    f"Client: "
                    f"{project.get('client', '')}"
                )

                st.write(
                    f"Location: "
                    f"{project.get('location', '')}"
                )

                st.write(
                    f"Building Type: "
                    f"{project.get('building_type', '')}"
                )

                st.write(
                    f"Floors: "
                    f"{project.get('floors', 1)}"
                )

                st.write(
                    f"Status: "
                    f"{project.get('status', 'Project Created')}"
                )

                if st.button(
                    "Select Project",
                    key=f"select_project_{project_id}",
                ):

                    st.session_state.current_project = (
                        project_id
                    )

                    st.success(
                        "Project selected."
                    )


# =========================================================
# MATERIAL DATABASE
# =========================================================

elif page == "Material Database":

    st.title(
        "🧱 Material Database"
    )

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
        index=1,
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
        index=2,
    )

    structural_steel_grade = st.selectbox(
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

    unit_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=25.0,
        step=0.5,
    )

    if st.button(
        "Save Material Data",
        key="save_material_data",
    ):

        st.session_state.material_data = {

            "concrete_grade":
                concrete_grade,

            "rebar_grade":
                rebar_grade,

            "structural_steel_grade":
                structural_steel_grade,

            "cement_type":
                cement_type,

            "concrete_unit_weight":
                unit_weight,
        }

        st.success(
            "Material data saved."
        )


# =========================================================
# SOIL & FOUNDATION
# =========================================================

elif page == "Soil & Foundation":

    st.title(
        "🌍 Soil & Foundation Database"
    )

    soil_type = st.selectbox(
        "Soil Type",
        [
            "Sandy Soil",
            "Clayey Soil",
            "Silty Soil",
            "Gravel",
            "Rock",
            "Mixed Soil",
            "Other",
        ],
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=20.0,
        max_value=1000.0,
        value=150.0,
        step=5.0,
    )

    groundwater_depth = st.number_input(
        "Groundwater Table Depth (m)",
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
            "Isolated Footing",
            "Combined Footing",
            "Strip Footing",
            "Raft Foundation",
            "Pile Foundation",
            "Engineer Defined",
        ],
    )

    if st.button(
        "Save Soil Data",
        key="save_soil_data",
    ):

        st.session_state.soil_data = {

            "soil_type":
                soil_type,

            "sbc":
                sbc,

            "groundwater_depth":
                groundwater_depth,

            "friction_angle":
                friction_angle,

            "cohesion":
                cohesion,

            "foundation_type":
                foundation_type,
        }

        st.success(
            "Soil and foundation data saved."
        )

    st.warning(
        "These values are preliminary. "
        "Final structural design requires "
        "verified geotechnical data."
    )


# =========================================================
# ARCHITECTURE PLAN
# =========================================================

elif page == "Architecture Plan":

    st.title(
        "📐 Architecture Plan Upload"
    )

    project = (
        get_current_project()
    )

    if project is None:

        st.warning(
            "Please create/select "
            "a project first."
        )

    else:

        uploaded_file = st.file_uploader(
            "Upload Architecture Plan",
            type=[
                "pdf",
                "png",
                "jpg",
                "jpeg",
                "dxf",
            ],
            key="architecture_upload",
        )

        if uploaded_file:

            file_info = {

                "name":
                    uploaded_file.name,

                "size":
                    uploaded_file.size,

                "type":
                    uploaded_file.type,

                "uploaded_at":
                    datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
            }

            if uploaded_file.name.lower().endswith(
                ".dxf"
            ):

                saved_path = (
                    save_uploaded_dxf(
                        uploaded_file
                    )
                )

                file_info[
                    "saved_path"
                ] = saved_path

            st.session_state.architecture_files.append(
                file_info
            )

            project[
                "architecture_uploaded"
            ] = True

            project[
                "status"
            ] = (
                "Architecture Plan Uploaded"
            )

            st.success(
                "Architecture plan uploaded successfully."
            )

            st.write(
                f"File: "
                f"{uploaded_file.name}"
            )

            if uploaded_file.type.startswith(
                "image/"
            ):

                st.image(
                    uploaded_file,
                    caption="Architecture Plan",
                    use_container_width=True,
                )


# =========================================================
# DXF PROCESSING
# =========================================================

elif page == "DXF Processing":

    st.title(
        "📄 DXF Processing"
    )

    project = (
        get_current_project()
    )

    if project is None:

        st.warning(
            "Please create/select "
            "a project first."
        )

    else:

        uploaded_file = st.file_uploader(
            "Upload DXF",
            type=["dxf"],
            key="dxf_processing_upload",
        )

        if uploaded_file:

            if st.button(
                "Process DXF",
                key="process_dxf",
            ):

                path = (
                    save_uploaded_dxf(
                        uploaded_file
                    )
                )

                try:

                    import ezdxf

                    doc = ezdxf.readfile(
                        path
                    )

                    modelspace = (
                        doc.modelspace()
                    )

                    layer_counts = {}
                    entity_counts = {}

                    lines = []
                    polylines = []
                    circles = []
                    texts = []
                    dimensions = []

                    for entity in modelspace:

                        layer = (
                            get_entity_layer(
                                entity
                            )
                        )

                        entity_type = (
                            entity.dxftype()
                        )

                        layer_counts[
                            layer
                        ] = (
                            layer_counts.get(
                                layer,
                                0
                            ) + 1
                        )

                        entity_counts[
                            entity_type
                        ] = (
                            entity_counts.get(
                                entity_type,
                                0
                            ) + 1
                        )

                        if entity_type == "LINE":

                            lines.append(
                                entity
                            )

                        elif entity_type in [
                            "LWPOLYLINE",
                            "POLYLINE",
                        ]:

                            polylines.append(
                                entity
                            )

                        elif entity_type == "CIRCLE":

                            circles.append(
                                entity
                            )

                        elif entity_type in [
                            "TEXT",
                            "MTEXT",
                        ]:

                            texts.append(
                                entity
                            )

                        elif entity_type == "DIMENSION":

                            dimensions.append(
                                entity
                            )

                    st.session_state.dxf_analysis = {

                        "file_name":
                            uploaded_file.name,

                        "layer_counts":
                            layer_counts,

                        "entity_counts":
                            entity_counts,

                        "lines":
                            len(lines),

                        "polylines":
                            len(polylines),

                        "circles":
                            len(circles),

                        "texts":
                            len(texts),

                        "dimensions":
                            len(dimensions),

                        "saved_path":
                            path,
                    }

                    st.success(
                        "DXF processed successfully."
                    )

                except Exception as error:

                    st.error(
                        f"DXF processing error: "
                        f"{error}"
                    )

        if st.session_state.dxf_analysis:

            data = (
                st.session_state.dxf_analysis
            )

            st.subheader(
                "DXF Summary"
            )

            c1, c2, c3, c4 = (
                st.columns(4)
            )

            with c1:

                st.metric(
                    "Lines",
                    data["lines"],
                )

            with c2:

                st.metric(
                    "Polylines",
                    data["polylines"],
                )

            with c3:

                st.metric(
                    "Circles",
                    data["circles"],
                )

            with c4:

                st.metric(
                    "Text",
                    data["texts"],
                )

            st.subheader(
                "Layers"
            )

            st.json(
                data["layer_counts"]
            )

            st.subheader(
                "Entity Types"
            )

            st.json(
                data["entity_counts"]
            )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

elif page == "Architecture Detection":

    st.title(
        "🔍 Architecture Element Detection"
    )

    project = (
        get_current_project()
    )

    if project is None:

        st.warning(
            "Please create/select "
            "a project first."
        )

    elif not st.session_state.architecture_files:

        st.warning(
            "Upload an architecture "
            "plan first."
        )

    else:

        latest_file = (
            st.session_state.architecture_files[
                -1
            ]
        )

        st.write(
            f"Current file: "
            f"{latest_file['name']}"
        )

        if st.button(
            "Detect Architecture Elements",
            key="detect_architecture_elements_button",
        ):

            if latest_file.get(
                "saved_path"
            ):

                result = (
                    detect_architecture_elements(
                        latest_file[
                            "saved_path"
                        ]
                    )
                )

                st.session_state.architecture_detection = (
                    result
                )

                st.success(
                    "Architecture detection completed."
                )

            else:

                st.warning(
                    "For automatic detection, "
                    "a DXF file is required."
                )

        if (
            st.session_state
            .architecture_detection
        ):

            result = (
                st.session_state
                .architecture_detection
            )

            c1, c2, c3, c4, c5 = (
                st.columns(5)
            )

            with c1:

                st.metric(
                    "Walls",
                    len(
                        result.get(
                            "walls",
                            []
                        )
                    ),
                )

            with c2:

                st.metric(
                    "Doors",
                    len(
                        result.get(
                            "doors",
                            []
                        )
                    ),
                )

            with c3:

                st.metric(
                    "Windows",
                    len(
                        result.get(
                            "windows",
                            []
                        )
                    ),
                )

            with c4:

                st.metric(
                    "Stairs",
                    len(
                        result.get(
                            "stairs",
                            []
                        )
                    ),
                )

            with c5:

                st.metric(
                    "Core/Lift",
                    len(
                        result.get(
                            "core_lift",
                            []
                        )
                    ),
                )


# =========================================================
# STRUCTURAL BUILDING MODEL
# =========================================================

elif page == "Structural Building Model":

    st.title(
        "🏢 Structural Building Model"
    )

    project = (
        get_current_project()
    )

    if project is None:

        st.warning(
            "Please create/select "
            "a project first."
        )

    else:

        st.write(
            f"Project: "
            f"**{project['name']}**"
        )

        if st.button(
            "Generate Structural Building Model",
            key="generate_structural_model_button",
        ):

            model = (
                build_structural_model()
            )

            if model is not None:

                st.session_state.structural_model = (
                    model
                )

                project[
                    "status"
                ] = (
                    "Structural Building Model Ready"
                )

                st.success(
                    "Structural Building Model generated."
                )

            else:

                st.error(
                    "Unable to generate model."
                )

        if st.session_state.structural_model:

            model = (
                st.session_state
                .structural_model
            )

            geometry = (
                model["geometry"]
            )

            st.subheader(
                "Building Geometry"
            )

            c1, c2, c3 = (
                st.columns(3)
            )

            with c1:

                st.metric(
                    "Width",
                    f"{geometry['width']:.2f} m",
                )

            with c2:

                st.metric(
                    "Depth",
                    f"{geometry['depth']:.2f} m",
                )

            with c3:

                st.metric(
                    "Area",
                    f"{geometry['area']:.2f} m²",
                )

            st.subheader(
                "Structural Component Status"
            )

            st.json(
                model["status"]
            )


# =========================================================
# GRID ENGINE
# =========================================================

elif page == "Grid Engine":

    st.title(
        "📏 Grid Engine"
    )

    project = (
        get_current_project()
    )

    if project is None:

        st.warning(
            "Please create/select "
            "a project first."
        )

    elif (
        st.session_state.structural_model
        is None
    ):

        st.warning(
            "Generate Structural "
            "Building Model first."
        )

    else:

        model = (
            st.session_state
            .structural_model
        )

        geometry = (
            model["geometry"]
        )

        st.subheader(
            "Building Geometry"
        )

        c1, c2, c3 = (
            st.columns(3)
        )

        with c1:

            st.metric(
                "Width",
                f"{geometry['width']:.2f} m",
            )

        with c2:

            st.metric(
                "Depth",
                f"{geometry['depth']:.2f} m",
            )

        with c3:

            st.metric(
                "Area",
                f"{geometry['area']:.2f} m²",
            )

        st.divider()

        st.subheader(
            "Grid Spacing"
        )

        col1, col2 = (
            st.columns(2)
        )

        with col1:

            x_spacing = st.number_input(
                "X Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="grid_x_spacing_build9",
            )

        with col2:

            y_spacing = st.number_input(
                "Y Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="grid_y_spacing_build9",
            )

        if st.button(
            "📏 Generate Grid",
            key="generate_grid_button_build9",
        ):

            grid = build_grid_model(
                model,
                x_spacing,
                y_spacing,
            )

            st.session_state.grid_model = (
                grid
            )

            model[
                "structural"
            ][
                "grid"
            ] = (
                grid[
                    "intersections"
                ]
            )

            model[
                "status"
            ][
                "grid"
            ] = "PROPOSED"

            project[
                "grid_created"
            ] = True

            project[
                "status"
            ] = (
                "Structural Grid Proposed"
            )

            st.success(
                "Structural grid generated successfully."
            )

        if st.session_state.grid_model:

            grid = (
                st.session_state.grid_model
            )

            st.subheader(
                "Grid Summary"
            )

            c1, c2, c3 = (
                st.columns(3)
            )

            with c1:

                st.metric(
                    "X Grids",
                    grid[
                        "summary"
                    ][
                        "x_grid_count"
                    ],
                )

            with c2:

                st.metric(
                    "Y Grids",
                    grid[
                        "summary"
                    ][
                        "y_grid_count"
                    ],
                )

            with c3:

                st.metric(
                    "Intersections",
                    grid[
                        "summary"
                    ][
                        "intersection_count"
                    ],
                )

            st.subheader(
                "Grid Intersections"
            )

            st.dataframe(
                grid[
                    "intersections"
                ],
                use_container_width=True,
            )


# =========================================================
# COLUMN ENGINE
# =========================================================

elif page == "Column Engine":

    st.title(
        "🏗️ Intelligent Column Engine"
    )

    project = (
        get_current_project()
    )

    if project is None:

        st.warning(
            "Please create/select "
            "a project first."
        )

    elif (
        st.session_state.structural_model
        is None
    ):

        st.warning(
            "Please generate Structural "
            "Building Model first."
        )

    elif (
        st.session_state.grid_model
        is None
    ):

        st.warning(
            "Please generate Grid first."
        )

    else:

        st.success(
            "Structural Model + Grid available."
        )

        st.subheader(
            "Column Proposal Settings"
        )

        column_size = st.selectbox(
            "Preliminary Column Size",
            [
                "230 x 230 mm",
                "300 x 300 mm",
                "300 x 450 mm",
                "300 x 600 mm",
                "450 x 450 mm",
                "450 x 600 mm",
                "600 x 600 mm",
                "Engineer Defined",
            ],
            index=1,
            key="column_size_selector",
        )

        skip_edge = st.checkbox(
            "Skip edge columns automatically",
            value=False,
            key="skip_edge_columns_option",
        )

        grid = (
            st.session_state.grid_model
        )

        st.subheader(
            "Grid Information"
        )

        c1, c2, c3 = (
            st.columns(3)
        )

        with c1:

            st.metric(
                "X Grid Count",
                grid[
                    "summary"
                ][
                    "x_grid_count"
                ],
            )

        with c2:

            st.metric(
                "Y Grid Count",
                grid[
                    "summary"
                ][
                    "y_grid_count"
                ],
            )

        with c3:

            st.metric(
                "Grid Intersections",
                grid[
                    "summary"
                ][
                    "intersection_count"
                ],
            )

        st.divider()

        if st.button(
            "🏗️ Generate Column Proposal",
            key="generate_column_proposal_button",
        ):

            column_model = (
                build_column_model(
                    st.session_state.structural_model,
                    grid,
                    column_size,
                    skip_edge,
                )
            )

            st.session_state.column_model = (
                column_model
            )

            st.session_state.structural_model[
                "structural"
            ][
                "columns"
            ] = (
                column_model[
                    "columns"
                ]
            )

            st.session_state.structural_model[
                "status"
            ][
                "columns"
            ] = "PROPOSED"

            project[
                "columns_created"
            ] = True

            project[
                "status"
            ] = (
                "Column Proposal Created"
            )

            st.success(
                "Column proposal generated successfully."
            )

        if st.session_state.column_model:

            column_model = (
                st.session_state.column_model
            )

            st.subheader(
                "Column Summary"
            )

            summary = (
                column_model[
                    "summary"
                ]
            )

            c1, c2, c3, c4, c5 = (
                st.columns(5)
            )

            with c1:

                st.metric(
                    "Total",
                    summary[
                        "total_columns"
                    ],
                )

            with c2:

                st.metric(
                    "Corner",
                    summary[
                        "corner_columns"
                    ],
                )

            with c3:

                st.metric(
                    "Edge",
                    summary[
                        "edge_columns"
                    ],
                )

            with c4:

                st.metric(
                    "Interior",
                    summary[
                        "interior_columns"
                    ],
                )

            with c5:

                st.metric(
                    "Skipped",
                    summary[
                        "skipped_columns"
                    ],
                )

            st.subheader(
                "Column Schedule"
            )

            st.dataframe(
                column_model[
                    "columns"
                ],
                use_container_width=True,
            )

            if column_model[
                "skipped_columns"
            ]:

                st.subheader(
                    "Skipped Columns"
                )

                st.dataframe(
                    column_model[
                        "skipped_columns"
                    ],
                    use_container_width=True,
                )

            st.warning(
                "IMPORTANT: This is a preliminary "
                "column proposal based on grid intersections. "
                "Final column size, position and continuity "
                "must be verified by a structural engineer "
                "after load analysis and design checks."
            )


# =========================================================
# STRUCTURAL DESIGN
# =========================================================

elif page == "Structural Design":

    st.title(
        "🧮 Structural Design"
    )

    st.info(
        "Structural component engines "
        "are being developed sequentially."
    )

    status_table = {

        "BUILD 7":
            "Structural Building Model",

        "BUILD 8":
            "Grid Engine",

        "BUILD 9":
            "Column Engine",

        "BUILD 10":
            "Beam Engine - Pending",

        "BUILD 11":
            "Slab Engine - Pending",

        "BUILD 12":
            "Stair Engine - Pending",

        "BUILD 13":
            "Foundation Engine - Pending",
    }

    for build, name in (
        status_table.items()
    ):

        st.write(
            f"**{build}** → {name}"
        )


# =========================================================
# CALCULATIONS
# =========================================================

elif page == "Calculations":

    st.title(
        "🧮 Calculations"
    )

    st.info(
        "Load analysis, structural design "
        "and code checks will be connected "
        "after the structural component engines."
    )

    st.write(
        "Future calculation modules:"
    )

    calculation_modules = [

        "Dead Load",

        "Live Load",

        "Wind Load",

        "Seismic Load",

        "Load Combinations",

        "Structural Analysis",

        "RCC Design",

        "Steel Design",

        "Foundation Design",

        "Code Compliance Checks",
    ]

    for item in calculation_modules:

        st.write(
            f"- {item}"
        )


# =========================================================
# ENGINEER REVIEW
# =========================================================

elif page == "Engineer Review":

    st.title(
        "👷 Engineer Review"
    )

    st.subheader(
        "RAZASTR Approval Workflow"
    )

    workflow = [

        "Architecture Plan",

        "Architecture Detection",

        "Structural Building Model",

        "Grid Proposal",

        "Column Proposal",

        "Engineer Review",

        "Engineer Approval",

        "Final Structural Output",
    ]

    for index, step in enumerate(
        workflow,
        start=1
    ):

        st.write(
            f"{index}. {step}"
        )

    st.divider()

    if st.session_state.grid_model:

        st.success(
            "Grid Proposal Available"
        )

    else:

        st.warning(
            "Grid Proposal not available."
        )

    if st.session_state.column_model:

        st.success(
            "Column Proposal Available"
        )

    else:

        st.warning(
            "Column Proposal not available."
        )

    st.info(
        "Engineer approval will be implemented "
        "after the structural calculation engines."
    )


# =========================================================
# REPORTS & DRAWINGS
# =========================================================

elif page == "Reports & Drawings":

    st.title(
        "📑 Reports & Drawings"
    )

    st.info(
        "Final output generation will be added "
        "after structural design and engineer approval."
    )

    outputs = [

        "Structural Drawing",

        "Column Layout",

        "Beam Layout",

        "Slab Layout",

        "Foundation Layout",

        "Bar Bending Schedule (BBS)",

        "BOQ",

        "Design Calculation Report",

        "PDF",

        "DXF",

        "DWG - Future",
    ]

    for item in outputs:

        st.write(
            f"• {item}"
        )


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "RAZASTR BUILD 9 | Intelligent Column Engine | "
    "AI Proposal → Engineer Review → Engineer Approval"
)
