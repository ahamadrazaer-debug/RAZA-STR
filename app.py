import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import string

# =========================================================
# RAZASTR - BUILD 10 STABLE
# Structural Engineering Automation Platform
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

# =========================================================
# SAFE SESSION STATE
# =========================================================

DEFAULTS = {
    "projects": [],
    "current_project": None,
    "material_data": {
        "concrete_grade": "M25",
        "rebar_grade": "Fe500D",
        "structural_steel_grade": "E250",
        "cement_type": "OPC",
        "concrete_unit_weight": 25.0,
    },
    "soil_data": {
        "soil_type": "Sandy Soil",
        "sbc": 150.0,
        "groundwater_depth": 5.0,
        "friction_angle": 30.0,
        "cohesion": 0.0,
        "foundation_type": "Isolated Footing",
    },
    "architecture_files": [],
    "dxf_analysis": None,
    "architecture_detection_result": None,
    "structural_model": None,
    "grid_model": None,
    "column_model": None,
    "beam_model": None,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# SESSION STATE SANITIZATION
# =========================================================

def sanitize_session_state():
    # Projects must always be dictionaries
    clean_projects = []

    for item in st.session_state.get("projects", []):
        if isinstance(item, dict):
            clean_projects.append(item)

    st.session_state.projects = clean_projects

    # Architecture files must always be dictionaries
    clean_files = []

    for item in st.session_state.get("architecture_files", []):
        if isinstance(item, dict):
            clean_files.append(item)

    st.session_state.architecture_files = clean_files

    # Model objects must be dict or None
    model_keys = [
        "dxf_analysis",
        "architecture_detection_result",
        "structural_model",
        "grid_model",
        "column_model",
        "beam_model",
    ]

    for key in model_keys:
        value = st.session_state.get(key)

        if value is not None and not isinstance(value, dict):
            st.session_state[key] = None

    # Current project must be valid
    current_id = st.session_state.get("current_project")

    if current_id is not None:
        valid_ids = {
            p.get("id")
            for p in st.session_state.projects
            if isinstance(p, dict) and p.get("id")
        }

        if current_id not in valid_ids:
            st.session_state.current_project = None


sanitize_session_state()


# =========================================================
# PROJECT HELPERS
# =========================================================

def get_current_project():
    project_id = st.session_state.get("current_project")

    if not project_id:
        return None

    for project in st.session_state.projects:
        if not isinstance(project, dict):
            continue

        if project.get("id") == project_id:
            return project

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
    project_id = (
        datetime.now().strftime("%Y%m%d%H%M%S")
        + "-"
        + str(len(st.session_state.projects) + 1)
    )

    project = {
        "id": project_id,
        "name": name,
        "client": client,
        "location": location,
        "building_type": building_type,
        "floors": floors,
        "floor_height": floor_height,
        "status": "Project Created",
        "architecture_uploaded": False,
        "architecture_detected": False,
        "grid_created": False,
        "columns_created": False,
        "beams_created": False,
        "created_at": datetime.now().strftime("%d-%m-%Y %H:%M"),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project_id

    return project


# =========================================================
# FILE HELPERS
# =========================================================

def save_uploaded_dxf(uploaded_file):
    if uploaded_file is None:
        return None

    try:
        suffix = os.path.splitext(uploaded_file.name)[1]

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        ) as temp_file:
            temp_file.write(uploaded_file.getbuffer())
            return temp_file.name

    except Exception:
        return None


def get_latest_architecture_file():
    files = st.session_state.get("architecture_files", [])

    if not files:
        return None

    valid_files = [
        item for item in files
        if isinstance(item, dict)
    ]

    if not valid_files:
        return None

    return valid_files[-1]


# =========================================================
# DXF HELPERS
# =========================================================

def get_entity_layer(entity):
    try:
        return str(entity.dxf.layer).upper()
    except Exception:
        return ""


def get_text_value(entity):
    try:
        if hasattr(entity.dxf, "text"):
            return str(entity.dxf.text)

        if hasattr(entity.dxf, "plain_text"):
            return str(entity.dxf.plain_text())

    except Exception:
        pass

    return ""


def get_model_extents(doc):
    min_x = float("inf")
    min_y = float("inf")
    max_x = float("-inf")
    max_y = float("-inf")

    try:
        modelspace = doc.modelspace()

        for entity in modelspace:

            try:
                entity_type = entity.dxftype()

                if entity_type == "LINE":
                    points = [
                        entity.dxf.start,
                        entity.dxf.end,
                    ]

                elif entity_type == "LWPOLYLINE":
                    points = [
                        (p[0], p[1])
                        for p in entity.get_points()
                    ]

                elif entity_type == "POLYLINE":
                    points = [
                        (v.dxf.location.x, v.dxf.location.y)
                        for v in entity.vertices
                    ]

                elif entity_type == "CIRCLE":
                    center = entity.dxf.center
                    r = entity.dxf.radius

                    points = [
                        (center.x - r, center.y - r),
                        (center.x + r, center.y + r),
                    ]

                else:
                    continue

                for point in points:
                    if hasattr(point, "x"):
                        x = float(point.x)
                        y = float(point.y)
                    else:
                        x = float(point[0])
                        y = float(point[1])

                    min_x = min(min_x, x)
                    min_y = min(min_y, y)
                    max_x = max(max_x, x)
                    max_y = max(max_y, y)

            except Exception:
                continue

    except Exception:
        return {
            "min_x": 0.0,
            "min_y": 0.0,
            "max_x": 20.0,
            "max_y": 15.0,
            "width": 20.0,
            "depth": 15.0,
            "area": 300.0,
        }

    if min_x == float("inf"):
        min_x = 0.0
        min_y = 0.0
        max_x = 20.0
        max_y = 15.0

    width = max_x - min_x
    depth = max_y - min_y

    if width <= 0:
        width = 20.0

    if depth <= 0:
        depth = 15.0

    return {
        "min_x": min_x,
        "min_y": min_y,
        "max_x": max_x,
        "max_y": max_y,
        "width": width,
        "depth": depth,
        "area": width * depth,
    }


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(dxf_path):
    result = {
        "success": False,
        "walls": [],
        "doors": [],
        "windows": [],
        "stairs": [],
        "core_lift": [],
        "texts": [],
        "lines": 0,
        "polylines": 0,
        "circles": 0,
        "dimensions": 0,
        "total_entities": 0,
        "message": "",
    }

    if not dxf_path:
        result["message"] = "DXF file not available."
        return result

    try:
        import ezdxf

        doc = ezdxf.readfile(dxf_path)
        msp = doc.modelspace()

        for entity in msp:

            try:
                entity_type = entity.dxftype()
                layer = get_entity_layer(entity)
                text = get_text_value(entity)

                result["total_entities"] += 1

                if entity_type == "LINE":
                    result["lines"] += 1

                elif entity_type in ["LWPOLYLINE", "POLYLINE"]:
                    result["polylines"] += 1

                elif entity_type == "CIRCLE":
                    result["circles"] += 1

                elif entity_type in ["DIMENSION", "LEADER"]:
                    result["dimensions"] += 1

                if text:
                    result["texts"].append(text)

                combined = (
                    layer + " " + text
                ).upper()

                if any(
                    word in combined
                    for word in [
                        "WALL",
                        "WALLS",
                        "MASONRY",
                    ]
                ):
                    result["walls"].append({
                        "type": entity_type,
                        "layer": layer,
                    })

                if any(
                    word in combined
                    for word in [
                        "DOOR",
                        "D",
                    ]
                ):
                    result["doors"].append({
                        "type": entity_type,
                        "layer": layer,
                    })

                if any(
                    word in combined
                    for word in [
                        "WINDOW",
                        "WINDOWS",
                        "WIN",
                    ]
                ):
                    result["windows"].append({
                        "type": entity_type,
                        "layer": layer,
                    })

                if any(
                    word in combined
                    for word in [
                        "STAIR",
                        "STAIRS",
                    ]
                ):
                    result["stairs"].append({
                        "type": entity_type,
                        "layer": layer,
                    })

                if any(
                    word in combined
                    for word in [
                        "LIFT",
                        "ELEVATOR",
                        "CORE",
                    ]
                ):
                    result["core_lift"].append({
                        "type": entity_type,
                        "layer": layer,
                    })

            except Exception:
                continue

        result["success"] = True
        result["message"] = "DXF processed successfully."

        return result

    except ImportError:
        result["message"] = (
            "ezdxf is not installed. Add ezdxf to requirements.txt."
        )
        return result

    except Exception as exc:
        result["message"] = str(exc)
        return result


# =========================================================
# STRUCTURAL BUILDING MODEL
# =========================================================

def build_structural_model(project):
    latest_file = get_latest_architecture_file()

    extents = {
        "min_x": 0.0,
        "min_y": 0.0,
        "max_x": 20.0,
        "max_y": 15.0,
        "width": 20.0,
        "depth": 15.0,
        "area": 300.0,
    }

    if latest_file:
        saved_path = latest_file.get("saved_path")

        if saved_path and os.path.exists(saved_path):
            try:
                import ezdxf

                doc = ezdxf.readfile(saved_path)
                extents = get_model_extents(doc)

            except Exception:
                pass

    detection = st.session_state.get(
        "architecture_detection_result"
    )

    if not isinstance(detection, dict):
        detection = {}

    model = {
        "version": "BUILD 10",
        "project_id": project.get("id"),
        "project_name": project.get("name"),
        "building": {
            "type": project.get("building_type"),
            "floors": project.get("floors", 1),
            "floor_height": project.get(
                "floor_height",
                3.0,
            ),
        },
        "geometry": extents,
        "architecture": {
            "walls": len(detection.get("walls", [])),
            "doors": len(detection.get("doors", [])),
            "windows": len(detection.get("windows", [])),
            "stairs": len(detection.get("stairs", [])),
            "core_lift": len(
                detection.get("core_lift", [])
            ),
        },
        "structural": {
            "grid": [],
            "columns": [],
            "beams": [],
            "slabs": [],
            "stairs": [],
            "foundations": [],
        },
        "status": {
            "architecture": "READY",
            "grid": "PENDING",
            "columns": "PENDING",
            "beams": "PENDING",
            "slabs": "PENDING",
            "stairs": "PENDING",
            "foundations": "PENDING",
        },
    }

    return model


# =========================================================
# GRID ENGINE
# =========================================================

def create_grid_axis(start, end, spacing):
    values = []

    if spacing <= 0:
        spacing = 5.0

    current = start

    while current < end - 0.0001:
        values.append(round(current, 3))
        current += spacing

    if not values or abs(values[-1] - end) > 0.001:
        values.append(round(end, 3))

    return values


def grid_label(index):
    letters = string.ascii_uppercase

    if index < 26:
        return letters[index]

    first = letters[(index // 26) - 1]
    second = letters[index % 26]

    return first + second


def build_grid_model(
    structural_model,
    x_spacing,
    y_spacing,
):
    geometry = structural_model.get(
        "geometry",
        {},
    )

    min_x = geometry.get("min_x", 0.0)
    min_y = geometry.get("min_y", 0.0)
    max_x = geometry.get("max_x", 20.0)
    max_y = geometry.get("max_y", 15.0)

    x_values = create_grid_axis(
        min_x,
        max_x,
        x_spacing,
    )

    y_values = create_grid_axis(
        min_y,
        max_y,
        y_spacing,
    )

    x_grid = []
    y_grid = []
    intersections = []

    for i, x in enumerate(x_values):
        x_grid.append({
            "label": grid_label(i),
            "coordinate": x,
        })

    for i, y in enumerate(y_values):
        y_grid.append({
            "label": str(i + 1),
            "coordinate": y,
        })

    for x_item in x_grid:
        for y_item in y_grid:
            intersections.append({
                "grid_id": (
                    x_item["label"]
                    + y_item["label"]
                ),
                "x": x_item["coordinate"],
                "y": y_item["coordinate"],
            })

    return {
        "version": "BUILD 10",
        "x_grid": x_grid,
        "y_grid": y_grid,
        "intersections": intersections,
        "x_spacing": x_spacing,
        "y_spacing": y_spacing,
        "summary": {
            "x_axes": len(x_grid),
            "y_axes": len(y_grid),
            "intersections": len(intersections),
        },
        "status": "PROPOSED",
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
    last_x = x_count - 1
    last_y = y_count - 1

    if (
        x_index in [0, last_x]
        and y_index in [0, last_y]
    ):
        return "CORNER"

    if (
        x_index in [0, last_x]
        or y_index in [0, last_y]
    ):
        return "EDGE"

    return "INTERIOR"


def build_column_model(
    grid_model,
    column_size,
    skip_edge_columns,
):
    x_grid = grid_model.get("x_grid", [])
    y_grid = grid_model.get("y_grid", [])

    columns = []
    counter = 1

    for xi, x_item in enumerate(x_grid):

        for yi, y_item in enumerate(y_grid):

            column_type = calculate_column_type(
                xi,
                yi,
                len(x_grid),
                len(y_grid),
            )

            if (
                skip_edge_columns
                and column_type == "EDGE"
            ):
                continue

            columns.append({
                "column_id": f"C{counter}",
                "grid_id": (
                    x_item["label"]
                    + y_item["label"]
                ),
                "x": x_item["coordinate"],
                "y": y_item["coordinate"],
                "column_type": column_type,
                "size": column_size,
                "status": "PROPOSED",
            })

            counter += 1

    return {
        "version": "BUILD 10",
        "columns": columns,
        "column_size": column_size,
        "summary": {
            "total_columns": len(columns),
            "corner_columns": sum(
                1
                for c in columns
                if c["column_type"] == "CORNER"
            ),
            "edge_columns": sum(
                1
                for c in columns
                if c["column_type"] == "EDGE"
            ),
            "interior_columns": sum(
                1
                for c in columns
                if c["column_type"] == "INTERIOR"
            ),
        },
        "status": "PROPOSED",
    }


# =========================================================
# BEAM ENGINE
# =========================================================

def get_column_lookup(column_model):
    lookup = {}

    if not isinstance(column_model, dict):
        return lookup

    for column in column_model.get(
        "columns",
        [],
    ):
        if not isinstance(column, dict):
            continue

        grid_id = column.get("grid_id")

        if grid_id:
            lookup[grid_id] = column

    return lookup


def build_beam_model(
    grid_model,
    column_model,
    beam_size,
    include_edge_beams,
):
    columns = get_column_lookup(
        column_model
    )

    x_grid = grid_model.get("x_grid", [])
    y_grid = grid_model.get("y_grid", [])

    beams = []
    counter = 1

    # X-direction beams
    for y_item in y_grid:

        for i in range(len(x_grid) - 1):

            g1 = (
                x_grid[i]["label"]
                + y_item["label"]
            )

            g2 = (
                x_grid[i + 1]["label"]
                + y_item["label"]
            )

            c1 = columns.get(g1)
            c2 = columns.get(g2)

            if not c1 or not c2:
                continue

            if (
                not include_edge_beams
                and c1.get("column_type") == "EDGE"
                and c2.get("column_type") == "EDGE"
            ):
                continue

            span = math.sqrt(
                (
                    c2["x"] - c1["x"]
                ) ** 2
                +
                (
                    c2["y"] - c1["y"]
                ) ** 2
            )

            beams.append({
                "beam_id": f"B{counter}",
                "start_column": c1["column_id"],
                "end_column": c2["column_id"],
                "start_grid": g1,
                "end_grid": g2,
                "start_x": c1["x"],
                "start_y": c1["y"],
                "end_x": c2["x"],
                "end_y": c2["y"],
                "span": round(span, 3),
                "direction": "X",
                "beam_type": "PRIMARY",
                "suggested_size": beam_size,
                "levels": "All structural floors",
                "status": "PROPOSED",
            })

            counter += 1

    # Y-direction beams
    for x_item in x_grid:

        for i in range(len(y_grid) - 1):

            g1 = (
                x_item["label"]
                + y_grid[i]["label"]
            )

            g2 = (
                x_item["label"]
                + y_grid[i + 1]["label"]
            )

            c1 = columns.get(g1)
            c2 = columns.get(g2)

            if not c1 or not c2:
                continue

            if (
                not include_edge_beams
                and c1.get("column_type") == "EDGE"
                and c2.get("column_type") == "EDGE"
            ):
                continue

            span = math.sqrt(
                (
                    c2["x"] - c1["x"]
                ) ** 2
                +
                (
                    c2["y"] - c1["y"]
                ) ** 2
            )

            beams.append({
                "beam_id": f"B{counter}",
                "start_column": c1["column_id"],
                "end_column": c2["column_id"],
                "start_grid": g1,
                "end_grid": g2,
                "start_x": c1["x"],
                "start_y": c1["y"],
                "end_x": c2["x"],
                "end_y": c2["y"],
                "span": round(span, 3),
                "direction": "Y",
                "beam_type": "PRIMARY",
                "suggested_size": beam_size,
                "levels": "All structural floors",
                "status": "PROPOSED",
            })

            counter += 1

    spans = [
        b["span"]
        for b in beams
        if isinstance(
            b.get("span"),
            (int, float),
        )
    ]

    summary = {
        "total_beams": len(beams),
        "x_direction_beams": sum(
            1
            for b in beams
            if b.get("direction") == "X"
        ),
        "y_direction_beams": sum(
            1
            for b in beams
            if b.get("direction") == "Y"
        ),
        "minimum_span": (
            round(min(spans), 3)
            if spans
            else 0
        ),
        "maximum_span": (
            round(max(spans), 3)
            if spans
            else 0
        ),
        "average_span": (
            round(
                sum(spans) / len(spans),
                3,
            )
            if spans
            else 0
        ),
    }

    return {
        "version": "BUILD 10",
        "beams": beams,
        "beam_size": beam_size,
        "summary": summary,
        "status": "PROPOSED",
    }


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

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
        "Beam Engine",
        "Structural Design",
        "Calculations",
        "Engineer Review",
        "Reports & Drawings",
    ],
    key="build10_navigation",
)

st.sidebar.divider()

project = get_current_project()

if project:
    st.sidebar.success(
        f"Project: {project.get('name', 'Unnamed')}"
    )
else:
    st.sidebar.info("No project selected")


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.title("🏗️ RAZASTR")
    st.subheader(
        "Structural Engineering Automation Platform"
    )

    st.info(
        "Architecture Plan → Structural Proposal → "
        "Calculation → Engineer Approval → Final Drawings"
    )

    project = get_current_project()

    if project is None:
        st.warning(
            "No active project. Create a project first."
        )

    else:
        st.success(
            f"Active Project: {project.get('name', '-')}"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Architecture",
            "Uploaded"
            if project.get("architecture_uploaded")
            else "Pending",
        )

        c2.metric(
            "Grid",
            "Created"
            if project.get("grid_created")
            else "Pending",
        )

        c3.metric(
            "Columns",
            "Created"
            if project.get("columns_created")
            else "Pending",
        )

        c4.metric(
            "Beams",
            "Created"
            if project.get("beams_created")
            else "Pending",
        )

        st.divider()

        st.write("### Current Workflow")

        workflow = [
            ("1", "Architecture Plan", project.get(
                "architecture_uploaded"
            )),
            ("2", "Architecture Detection", project.get(
                "architecture_detected"
            )),
            ("3", "Structural Model", bool(
                st.session_state.structural_model
            )),
            ("4", "Grid", project.get(
                "grid_created"
            )),
            ("5", "Columns", project.get(
                "columns_created"
            )),
            ("6", "Beams", project.get(
                "beams_created"
            )),
        ]

        for number, name, done in workflow:
            status = "✅ READY" if done else "⏳ PENDING"
            st.write(
                f"**{number}. {name}** — {status}"
            )


# =========================================================
# NEW PROJECT
# =========================================================

elif page == "New Project":

    st.title("📁 New Project")

    with st.form(
        "build10_new_project_form"
    ):

        name = st.text_input(
            "Project Name"
        )

        client = st.text_input(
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

        submitted = st.form_submit_button(
            "Create Project",
            type="primary",
        )

    if submitted:

        if not name.strip():
            st.error(
                "Project Name is required."
            )

        else:
            new_project = create_project(
                name=name.strip(),
                client=client.strip(),
                location=location.strip(),
                building_type=building_type,
                floors=int(floors),
                floor_height=float(
                    floor_height
                ),
            )

            st.success(
                f"Project '{new_project['name']}' created."
            )


# =========================================================
# PROJECTS
# =========================================================

elif page == "Projects":

    st.title("📂 Projects")

    projects = st.session_state.projects

    if not projects:
        st.info("No projects created yet.")

    else:

        for p in projects:

            if not isinstance(p, dict):
                continue

            with st.container(
                border=True
            ):

                st.subheader(
                    p.get(
                        "name",
                        "Unnamed Project",
                    )
                )

                st.write(
                    f"Client: {p.get('client', '-')}"
                )

                st.write(
                    f"Location: {p.get('location', '-')}"
                )

                st.write(
                    f"Building: "
                    f"{p.get('building_type', '-')}"
                )

                if st.button(
                    "Select Project",
                    key=(
                        "build10_select_"
                        + str(p.get("id"))
                    ),
                ):
                    st.session_state.current_project = (
                        p.get("id")
                    )

                    st.rerun()


# =========================================================
# MATERIAL DATABASE
# =========================================================

elif page == "Material Database":

    st.title("🧱 Material Database")

    data = st.session_state.material_data

    concrete = st.selectbox(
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
        index=[
            "M20",
            "M25",
            "M30",
            "M35",
            "M40",
            "M45",
            "M50",
        ].index(data.get(
            "concrete_grade",
            "M25",
        )),
        key="build10_concrete_grade",
    )

    rebar = st.selectbox(
        "Rebar Grade",
        [
            "Fe415",
            "Fe500",
            "Fe500D",
            "Fe550",
            "Fe550D",
        ],
        index=[
            "Fe415",
            "Fe500",
            "Fe500D",
            "Fe550",
            "Fe550D",
        ].index(data.get(
            "rebar_grade",
            "Fe500D",
        )),
        key="build10_rebar_grade",
    )

    steel = st.selectbox(
        "Structural Steel",
        [
            "E250",
            "E350",
            "E410",
            "Other",
        ],
        index=[
            "E250",
            "E350",
            "E410",
            "Other",
        ].index(data.get(
            "structural_steel_grade",
            "E250",
        )),
        key="build10_structural_steel",
    )

    cement = st.selectbox(
        "Cement Type",
        [
            "OPC",
            "PPC",
            "PSC",
            "Other",
        ],
        key="build10_cement",
    )

    unit_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=float(
            data.get(
                "concrete_unit_weight",
                25.0,
            )
        ),
        step=0.5,
        key="build10_unit_weight",
    )

    if st.button(
        "Save Material Data",
        key="build10_save_material",
    ):

        st.session_state.material_data = {
            "concrete_grade": concrete,
            "rebar_grade": rebar,
            "structural_steel_grade": steel,
            "cement_type": cement,
            "concrete_unit_weight": unit_weight,
        }

        st.success(
            "Material data saved."
        )


# =========================================================
# SOIL
# =========================================================

elif page == "Soil & Foundation":

    st.title("🌍 Soil & Foundation")

    data = st.session_state.soil_data

    soil = st.selectbox(
        "Soil Type",
        [
            "Sandy Soil",
            "Clayey Soil",
            "Silty Soil",
            "Rock",
            "Filled Soil",
            "Other",
        ],
        key="build10_soil_type",
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=float(
            data.get("sbc", 150.0)
        ),
        step=5.0,
        key="build10_sbc",
    )

    gw = st.number_input(
        "Groundwater Depth (m)",
        min_value=0.0,
        max_value=100.0,
        value=float(
            data.get(
                "groundwater_depth",
                5.0,
            )
        ),
        step=0.5,
        key="build10_groundwater",
    )

    phi = st.number_input(
        "Friction Angle φ (degrees)",
        min_value=0.0,
        max_value=50.0,
        value=float(
            data.get(
                "friction_angle",
                30.0,
            )
        ),
        step=1.0,
        key="build10_phi",
    )

    cohesion = st.number_input(
        "Cohesion c (kN/m²)",
        min_value=0.0,
        max_value=500.0,
        value=float(
            data.get(
                "cohesion",
                0.0,
            )
        ),
        step=1.0,
        key="build10_cohesion",
    )

    foundation = st.selectbox(
        "Proposed Foundation Type",
        [
            "Isolated Footing",
            "Combined Footing",
            "Strip Footing",
            "Raft Foundation",
            "Pile Foundation",
            "Engineer Defined",
        ],
        key="build10_foundation",
    )

    if st.button(
        "Save Soil Data",
        key="build10_save_soil",
    ):

        st.session_state.soil_data = {
            "soil_type": soil,
            "sbc": sbc,
            "groundwater_depth": gw,
            "friction_angle": phi,
            "cohesion": cohesion,
            "foundation_type": foundation,
        }

        st.success(
            "Soil data saved."
        )


# =========================================================
# ARCHITECTURE PLAN
# =========================================================

elif page == "Architecture Plan":

    st.title("📐 Architecture Plan Upload")

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

    else:

        uploaded = st.file_uploader(
            "Upload Architecture Plan",
            type=[
                "pdf",
                "png",
                "jpg",
                "jpeg",
                "dxf",
            ],
            key="build10_architecture_uploader",
        )

        if uploaded is not None:

            file_key = (
                uploaded.name,
                uploaded.size,
            )

            existing = [
                (
                    item.get("name"),
                    item.get("size"),
                )
                for item in st.session_state.architecture_files
                if isinstance(item, dict)
            ]

            if file_key not in existing:

                saved_path = None

                if uploaded.name.lower().endswith(
                    ".dxf"
                ):
                    saved_path = save_uploaded_dxf(
                        uploaded
                    )

                file_info = {
                    "name": uploaded.name,
                    "size": uploaded.size,
                    "mime_type": uploaded.type,
                    "uploaded_at": (
                        datetime.now().strftime(
                            "%d-%m-%Y %H:%M:%S"
                        )
                    ),
                    "saved_path": saved_path,
                }

                st.session_state.architecture_files.append(
                    file_info
                )

                project["architecture_uploaded"] = True
                project["status"] = (
                    "Architecture Plan Uploaded"
                )

                st.success(
                    "Architecture plan uploaded."
                )

            else:
                st.info(
                    "This file is already uploaded."
                )

        st.divider()

        st.subheader(
            "Uploaded Architecture Files"
        )

        for item in st.session_state.architecture_files:

            if isinstance(item, dict):

                st.write(
                    f"📄 {item.get('name', '-')}"
                    f" — "
                    f"{item.get('size', 0)} bytes"
                )


# =========================================================
# DXF PROCESSING
# =========================================================

elif page == "DXF Processing":

    st.title("🧩 DXF Processing")

    uploaded = st.file_uploader(
        "Upload DXF",
        type=["dxf"],
        key="build10_dxf_processing_uploader",
    )

    if uploaded is not None:

        if st.button(
            "Process DXF",
            key="build10_process_dxf",
        ):

            path = save_uploaded_dxf(
                uploaded
            )

            if path is None:
                st.error(
                    "Unable to save DXF."
                )

            else:

                result = detect_architecture_elements(
                    path
                )

                result["file_name"] = uploaded.name
                result["saved_path"] = path

                st.session_state.dxf_analysis = result

                if result.get("success"):
                    st.success(
                        "DXF processed successfully."
                    )
                else:
                    st.error(
                        result.get(
                            "message",
                            "DXF processing failed.",
                        )
                    )

    data = st.session_state.dxf_analysis

    if isinstance(data, dict):

        st.subheader(
            "DXF Analysis"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Lines",
            data.get("lines", 0),
        )

        c2.metric(
            "Polylines",
            data.get("polylines", 0),
        )

        c3.metric(
            "Circles",
            data.get("circles", 0),
        )

        c4.metric(
            "Dimensions",
            data.get("dimensions", 0),
        )

        st.metric(
            "Total Entities",
            data.get(
                "total_entities",
                0,
            ),
        )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

elif page == "Architecture Detection":

    st.title("🔍 Architecture Element Detection")

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

    else:

        latest = get_latest_architecture_file()

        if not latest:

            st.warning(
                "Upload an architecture DXF first."
            )

        else:

            saved_path = latest.get(
                "saved_path"
            )

            if not saved_path or not os.path.exists(
                saved_path
            ):

                st.warning(
                    "The latest file does not have "
                    "a usable DXF path."
                )

            else:

                if st.button(
                    "Detect Architecture Elements",
                    key=(
                        "build10_detect_architecture"
                    ),
                    type="primary",
                ):

                    result = detect_architecture_elements(
                        saved_path
                    )

                    # IMPORTANT:
                    # Never store result in a widget key.
                    st.session_state[
                        "architecture_detection_result"
                    ] = result

                    if result.get("success"):

                        project[
                            "architecture_detected"
                        ] = True

                        project["status"] = (
                            "Architecture Detected"
                        )

                        st.success(
                            "Architecture detection completed."
                        )

                    else:

                        st.error(
                            result.get(
                                "message",
                                "Detection failed.",
                            )
                        )

                detection = st.session_state.get(
                    "architecture_detection_result"
                )

                if isinstance(
                    detection,
                    dict,
                ) and detection.get("success"):

                    st.subheader(
                        "Detected Elements"
                    )

                    c1, c2, c3, c4, c5 = (
                        st.columns(5)
                    )

                    c1.metric(
                        "Walls",
                        len(
                            detection.get(
                                "walls",
                                [],
                            )
                        ),
                    )

                    c2.metric(
                        "Doors",
                        len(
                            detection.get(
                                "doors",
                                [],
                            )
                        ),
                    )

                    c3.metric(
                        "Windows",
                        len(
                            detection.get(
                                "windows",
                                [],
                            )
                        ),
                    )

                    c4.metric(
                        "Stairs",
                        len(
                            detection.get(
                                "stairs",
                                [],
                            )
                        ),
                    )

                    c5.metric(
                        "Core/Lift",
                        len(
                            detection.get(
                                "core_lift",
                                [],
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

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

    else:

        st.write(
            f"Project: **{project.get('name', '-') }**"
        )

        if st.button(
            "Generate Structural Building Model",
            key="build10_generate_model",
            type="primary",
        ):

            model = build_structural_model(
                project
            )

            st.session_state.structural_model = model

            project["status"] = (
                "Structural Model Ready"
            )

            st.success(
                "Structural Building Model generated."
            )

        model = st.session_state.structural_model

        if isinstance(model, dict):

            geometry = model.get(
                "geometry",
                {},
            )

            st.subheader(
                "Building Geometry"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Width",
                f"{geometry.get('width', 0):.2f} m",
            )

            c2.metric(
                "Depth",
                f"{geometry.get('depth', 0):.2f} m",
            )

            c3.metric(
                "Area",
                f"{geometry.get('area', 0):.2f} m²",
            )

            st.subheader(
                "Architecture Candidates"
            )

            arch = model.get(
                "architecture",
                {},
            )

            c1, c2, c3, c4, c5 = (
                st.columns(5)
            )

            c1.metric(
                "Walls",
                arch.get("walls", 0),
            )

            c2.metric(
                "Doors",
                arch.get("doors", 0),
            )

            c3.metric(
                "Windows",
                arch.get("windows", 0),
            )

            c4.metric(
                "Stairs",
                arch.get("stairs", 0),
            )

            c5.metric(
                "Core/Lift",
                arch.get("core_lift", 0),
            )


# =========================================================
# GRID ENGINE
# =========================================================

elif page == "Grid Engine":

    st.title("📏 Grid Engine")

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

    elif not st.session_state.structural_model:

        st.warning(
            "Generate Structural Building Model first."
        )

    else:

        c1, c2 = st.columns(2)

        with c1:
            x_spacing = st.number_input(
                "X Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="build10_x_spacing",
            )

        with c2:
            y_spacing = st.number_input(
                "Y Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="build10_y_spacing",
            )

        if st.button(
            "Generate Grid Proposal",
            key="build10_generate_grid",
            type="primary",
        ):

            grid = build_grid_model(
                st.session_state.structural_model,
                x_spacing,
                y_spacing,
            )

            st.session_state.grid_model = grid

            st.session_state.structural_model[
                "structural"
            ]["grid"] = grid

            st.session_state.structural_model[
                "status"
            ]["grid"] = "PROPOSED"

            project["grid_created"] = True
            project["status"] = (
                "Structural Grid Proposed"
            )

            st.success(
                "Grid proposal generated."
            )

        grid = st.session_state.grid_model

        if isinstance(grid, dict):

            summary = grid.get(
                "summary",
                {},
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "X Axes",
                summary.get("x_axes", 0),
            )

            c2.metric(
                "Y Axes",
                summary.get("y_axes", 0),
            )

            c3.metric(
                "Intersections",
                summary.get(
                    "intersections",
                    0,
                ),
            )

            st.subheader(
                "Grid Intersections"
            )

            st.dataframe(
                grid.get(
                    "intersections",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# COLUMN ENGINE
# =========================================================

elif page == "Column Engine":

    st.title(
        "🏗️ Intelligent Column Engine"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

    elif not st.session_state.grid_model:

        st.warning(
            "Generate Grid first."
        )

    else:

        column_size = st.selectbox(
            "Preliminary Column Size",
            [
                "230x230 mm",
                "300x300 mm",
                "300x450 mm",
                "300x600 mm",
                "450x450 mm",
                "450x600 mm",
                "600x600 mm",
                "Engineer Defined",
            ],
            key="build10_column_size",
        )

        skip_edge = st.checkbox(
            "Skip selected edge columns",
            value=False,
            key="build10_skip_edge_columns",
        )

        if st.button(
            "Generate Column Proposal",
            key="build10_generate_columns",
            type="primary",
        ):

            columns = build_column_model(
                st.session_state.grid_model,
                column_size,
                skip_edge,
            )

            st.session_state.column_model = (
                columns
            )

            st.session_state.structural_model[
                "structural"
            ]["columns"] = columns

            st.session_state.structural_model[
                "status"
            ]["columns"] = "PROPOSED"

            project["columns_created"] = True
            project["status"] = (
                "Column Proposal Created"
            )

            st.success(
                "Column proposal generated."
            )

        model = st.session_state.column_model

        if isinstance(model, dict):

            summary = model.get(
                "summary",
                {},
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Total",
                summary.get(
                    "total_columns",
                    0,
                ),
            )

            c2.metric(
                "Corner",
                summary.get(
                    "corner_columns",
                    0,
                ),
            )

            c3.metric(
                "Edge",
                summary.get(
                    "edge_columns",
                    0,
                ),
            )

            c4.metric(
                "Interior",
                summary.get(
                    "interior_columns",
                    0,
                ),
            )

            st.dataframe(
                model.get(
                    "columns",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# BEAM ENGINE
# =========================================================

elif page == "Beam Engine":

    st.title(
        "🔩 Intelligent Beam Engine"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

    elif not st.session_state.grid_model:

        st.warning(
            "Generate Grid first."
        )

    elif not st.session_state.column_model:

        st.warning(
            "Generate Column Proposal first."
        )

    else:

        beam_size = st.selectbox(
            "Preliminary Beam Size",
            [
                "230x300 mm",
                "230x450 mm",
                "230x500 mm",
                "300x450 mm",
                "300x500 mm",
                "300x600 mm",
                "300x750 mm",
                "Engineer Defined",
            ],
            key="build10_beam_size",
        )

        include_edge = st.checkbox(
            "Include Edge Beams",
            value=True,
            key="build10_include_edge_beams",
        )

        if st.button(
            "Generate Beam Proposal",
            key="build10_generate_beams",
            type="primary",
        ):

            beams = build_beam_model(
                st.session_state.grid_model,
                st.session_state.column_model,
                beam_size,
                include_edge,
            )

            st.session_state.beam_model = (
                beams
            )

            st.session_state.structural_model[
                "structural"
            ]["beams"] = beams

            st.session_state.structural_model[
                "status"
            ]["beams"] = "PROPOSED"

            project["beams_created"] = True
            project["status"] = (
                "Beam Proposal Created"
            )

            st.success(
                "Beam proposal generated."
            )

        model = st.session_state.beam_model

        if isinstance(model, dict):

            summary = model.get(
                "summary",
                {},
            )

            st.subheader(
                "Beam Summary"
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Total Beams",
                summary.get(
                    "total_beams",
                    0,
                ),
            )

            c2.metric(
                "X Direction",
                summary.get(
                    "x_direction_beams",
                    0,
                ),
            )

            c3.metric(
                "Y Direction",
                summary.get(
                    "y_direction_beams",
                    0,
                ),
            )

            c4.metric(
                "Average Span",
                f"{summary.get('average_span', 0):.2f} m",
            )

            st.subheader(
                "Beam Schedule"
            )

            st.dataframe(
                model.get(
                    "beams",
                    [],
                ),
                width="stretch",
            )

            st.warning(
                "Beam sizes are preliminary proposals. "
                "Final beam design requires loads, "
                "structural analysis, code checks and "
                "engineer approval."
            )


# =========================================================
# STRUCTURAL DESIGN
# =========================================================

elif page == "Structural Design":

    st.title(
        "🏗️ Structural Design"
    )

    st.info(
        "Structural Design Engine will connect "
        "Grid + Columns + Beams + Slabs + Stairs "
        "+ Foundation in the next stages."
    )

    model = st.session_state.structural_model

    if isinstance(model, dict):

        structural = model.get(
            "structural",
            {},
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Grid",
            "Ready"
            if structural.get("grid")
            else "Pending",
        )

        c2.metric(
            "Columns",
            "Ready"
            if structural.get("columns")
            else "Pending",
        )

        c3.metric(
            "Beams",
            "Ready"
            if structural.get("beams")
            else "Pending",
        )

        c4.metric(
            "Slabs",
            "Pending",
        )


# =========================================================
# CALCULATIONS
# =========================================================

elif page == "Calculations":

    st.title("🧮 Calculations")

    st.info(
        "Calculation Engine is reserved for "
        "loads, analysis, design and code checks."
    )

    st.write(
        "Current stage: Structural Proposal"
    )

    st.write(
        "Next major engine: Load Calculation "
        "and Structural Analysis."
    )


# =========================================================
# ENGINEER REVIEW
# =========================================================

elif page == "Engineer Review":

    st.title("👷 Engineer Review")

    st.subheader(
        "RAZASTR Approval Workflow"
    )

    st.info(
        "AI/Automation Proposal → "
        "Engineer Review → Engineer Approval → "
        "Final Structural Output"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "No active project."
        )

    else:

        st.write(
            f"Project: **{project.get('name', '-') }**"
        )

        model = st.session_state.structural_model

        if isinstance(model, dict):

            st.success(
                "Structural model available for review."
            )

            st.json({
                "grid": bool(
                    st.session_state.grid_model
                ),
                "columns": bool(
                    st.session_state.column_model
                ),
                "beams": bool(
                    st.session_state.beam_model
                ),
            })

        st.warning(
            "Do not treat preliminary proposals "
            "as construction-ready structural design."
        )

        if st.button(
            "Mark Proposal Reviewed",
            key="build10_reviewed",
        ):

            project["status"] = (
                "Engineer Review Completed"
            )

            st.success(
                "Proposal marked as reviewed."
            )


# =========================================================
# REPORTS & DRAWINGS
# =========================================================

elif page == "Reports & Drawings":

    st.title(
        "📄 Reports & Drawings"
    )

    st.info(
        "Final outputs will include:"
    )

    outputs = [
        "Structural Drawings",
        "Column Layout",
        "Beam Layout",
        "Slab Layout",
        "Foundation Layout",
        "BBS",
        "BOQ",
        "PDF",
        "DXF",
        "DWG (future)",
    ]

    for item in outputs:
        st.write(
            f"⏳ {item}"
        )

    st.warning(
        "Final drawing generation will be enabled "
        "after calculation and engineer approval engines."
    )


# =========================================================
# FOOTER
# =========================================================

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR BUILD 10 — Stable Structural Workflow"
)

st.sidebar.caption(
    "AI Proposal → Engineer Review → Approval → Output"
)
