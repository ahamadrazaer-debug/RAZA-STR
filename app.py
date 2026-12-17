import streamlit as st
from datetime import datetime
import tempfile
import os
import math

# ============================================================
# RAZASTR - BUILD 7
# STRUCTURAL BUILDING MODEL ENGINE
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

if "architecture_detection_upload" not in st.session_state:
    st.session_state.architecture_detection_upload = None

if "structural_model" not in st.session_state:
    st.session_state.structural_model = None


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
        "architecture_detected": False,
        "structural_model_created": False,
        "created_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = name


def save_uploaded_dxf(uploaded_file):
    try:
        file_bytes = uploaded_file.getvalue()

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".dxf",
        ) as temp_file:

            temp_file.write(file_bytes)
            return temp_file.name

    except Exception:
        return None


def get_entity_layer(entity):
    try:
        return entity.dxf.layer
    except Exception:
        return "UNKNOWN"


def get_text_value(entity):
    try:

        if entity.dxftype() == "TEXT":
            return entity.dxf.text

        if entity.dxftype() == "MTEXT":
            return entity.text

    except Exception:
        pass

    return ""


def point_distance(p1, p2):
    try:
        return math.sqrt(
            (p2[0] - p1[0]) ** 2
            + (p2[1] - p1[1]) ** 2
        )
    except Exception:
        return 0.0


def detect_architecture_elements(uploaded_file):
    """
    BUILD 6 compatible DXF detector.
    """

    try:
        import ezdxf
    except ImportError:

        return {
            "success": False,
            "error": (
                "ezdxf is not installed. "
                "Check requirements.txt."
            ),
        }

    temp_path = save_uploaded_dxf(
        uploaded_file
    )

    if not temp_path:

        return {
            "success": False,
            "error": "Unable to save DXF.",
        }

    try:

        doc = ezdxf.readfile(temp_path)
        modelspace = doc.modelspace()

        layers = set()

        lines = []
        polylines = []
        circles = []
        texts = []
        dimensions = []

        wall_candidates = []
        door_candidates = []
        window_candidates = []
        stair_candidates = []
        core_candidates = []

        for entity in modelspace:

            entity_type = entity.dxftype()
            layer = get_entity_layer(entity)

            layers.add(layer)

            # ------------------------------------------------
            # LINE
            # ------------------------------------------------

            if entity_type == "LINE":

                try:

                    start = entity.dxf.start
                    end = entity.dxf.end

                    p1 = (
                        float(start.x),
                        float(start.y),
                    )

                    p2 = (
                        float(end.x),
                        float(end.y),
                    )

                    length = point_distance(
                        p1,
                        p2,
                    )

                    lines.append(
                        {
                            "layer": layer,
                            "start": p1,
                            "end": p2,
                            "length": round(
                                length,
                                3,
                            ),
                        }
                    )

                except Exception:
                    pass

            # ------------------------------------------------
            # POLYLINE
            # ------------------------------------------------

            elif entity_type in [
                "LWPOLYLINE",
                "POLYLINE",
            ]:

                try:

                    points = []

                    if entity_type == "LWPOLYLINE":

                        for point in entity.get_points():

                            points.append(
                                (
                                    float(point[0]),
                                    float(point[1]),
                                )
                            )

                        closed = bool(
                            entity.closed
                        )

                    else:

                        for vertex in entity.vertices:

                            location = (
                                vertex.dxf.location
                            )

                            points.append(
                                (
                                    float(location.x),
                                    float(location.y),
                                )
                            )

                        closed = bool(
                            entity.is_closed
                        )

                    polylines.append(
                        {
                            "layer": layer,
                            "points": points,
                            "closed": closed,
                        }
                    )

                except Exception:
                    pass

            # ------------------------------------------------
            # CIRCLE
            # ------------------------------------------------

            elif entity_type == "CIRCLE":

                try:

                    center = entity.dxf.center

                    circles.append(
                        {
                            "layer": layer,
                            "center": (
                                float(center.x),
                                float(center.y),
                            ),
                            "radius": float(
                                entity.dxf.radius
                            ),
                        }
                    )

                except Exception:
                    pass

            # ------------------------------------------------
            # TEXT / MTEXT
            # ------------------------------------------------

            elif entity_type in [
                "TEXT",
                "MTEXT",
            ]:

                text_value = get_text_value(
                    entity
                )

                text_value = str(
                    text_value
                ).strip()

                if text_value:

                    text_record = {
                        "layer": layer,
                        "text": text_value,
                    }

                    texts.append(
                        text_record
                    )

                    upper_text = (
                        text_value.upper()
                    )

                    if any(
                        word in upper_text
                        for word in [
                            "DOOR",
                            "DR",
                        ]
                    ):

                        door_candidates.append(
                            text_record
                        )

                    if any(
                        word in upper_text
                        for word in [
                            "WINDOW",
                            "WIN",
                        ]
                    ):

                        window_candidates.append(
                            text_record
                        )

                    if any(
                        word in upper_text
                        for word in [
                            "STAIR",
                            "STAIRCASE",
                            "STAIRWAY",
                        ]
                    ):

                        stair_candidates.append(
                            text_record
                        )

                    if any(
                        word in upper_text
                        for word in [
                            "LIFT",
                            "ELEVATOR",
                            "CORE",
                            "SHAFT",
                        ]
                    ):

                        core_candidates.append(
                            text_record
                        )

            # ------------------------------------------------
            # DIMENSION
            # ------------------------------------------------

            elif entity_type in [
                "DIMENSION",
                "LEADER",
                "MLEADER",
            ]:

                dimensions.append(
                    {
                        "layer": layer,
                        "type": entity_type,
                    }
                )

        # ====================================================
        # LAYER DETECTION
        # ====================================================

        for layer_name in layers:

            upper_layer = layer_name.upper()

            if any(
                word in upper_layer
                for word in [
                    "WALL",
                    "WALLS",
                    "BRICK",
                    "MASONRY",
                    "PARTITION",
                ]
            ):

                wall_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": (
                            "Wall-related layer"
                        ),
                    }
                )

            if any(
                word in upper_layer
                for word in [
                    "DOOR",
                    "DOORS",
                ]
            ):

                door_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": (
                            "Door-related layer"
                        ),
                    }
                )

            if any(
                word in upper_layer
                for word in [
                    "WINDOW",
                    "WINDOWS",
                ]
            ):

                window_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": (
                            "Window-related layer"
                        ),
                    }
                )

            if any(
                word in upper_layer
                for word in [
                    "STAIR",
                    "STAIRS",
                    "STAIRCASE",
                ]
            ):

                stair_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": (
                            "Stair-related layer"
                        ),
                    }
                )

            if any(
                word in upper_layer
                for word in [
                    "LIFT",
                    "ELEVATOR",
                    "CORE",
                    "SHAFT",
                ]
            ):

                core_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": (
                            "Core/lift-related layer"
                        ),
                    }
                )

        # ====================================================
        # ENTITY COUNTS
        # ====================================================

        entity_counts = {}

        for entity in modelspace:

            entity_type = entity.dxftype()

            entity_counts[entity_type] = (
                entity_counts.get(
                    entity_type,
                    0,
                )
                + 1
            )

        return {
            "success": True,
            "file_name": uploaded_file.name,
            "layers": sorted(layers),
            "entity_counts": dict(
                sorted(
                    entity_counts.items()
                )
            ),
            "line_count": len(lines),
            "polyline_count": len(
                polylines
            ),
            "circle_count": len(circles),
            "text_count": len(texts),
            "dimension_count": len(
                dimensions
            ),
            "lines": lines,
            "polylines": polylines,
            "circles": circles,
            "text_entities": texts,
            "wall_candidates": wall_candidates,
            "door_candidates": door_candidates,
            "window_candidates": window_candidates,
            "stair_candidates": stair_candidates,
            "core_candidates": core_candidates,
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error),
        }

    finally:

        if temp_path and os.path.exists(
            temp_path
        ):

            try:
                os.remove(temp_path)
            except Exception:
                pass


def get_model_extents(detection):
    """
    Calculates approximate XY extents from
    detected lines, polylines and circles.
    """

    x_values = []
    y_values = []

    for line in detection.get(
        "lines",
        [],
    ):

        x_values.append(
            line["start"][0]
        )

        x_values.append(
            line["end"][0]
        )

        y_values.append(
            line["start"][1]
        )

        y_values.append(
            line["end"][1]
        )

    for polyline in detection.get(
        "polylines",
        [],
    ):

        for point in polyline.get(
            "points",
            [],
        ):

            x_values.append(
                point[0]
            )

            y_values.append(
                point[1]
            )

    for circle in detection.get(
        "circles",
        [],
    ):

        center = circle["center"]
        radius = circle["radius"]

        x_values.append(
            center[0] - radius
        )

        x_values.append(
            center[0] + radius
        )

        y_values.append(
            center[1] - radius
        )

        y_values.append(
            center[1] + radius
        )

    if not x_values or not y_values:

        return {
            "min_x": 0.0,
            "max_x": 0.0,
            "min_y": 0.0,
            "max_y": 0.0,
            "width": 0.0,
            "depth": 0.0,
        }

    min_x = min(x_values)
    max_x = max(x_values)
    min_y = min(y_values)
    max_y = max(y_values)

    return {
        "min_x": round(min_x, 3),
        "max_x": round(max_x, 3),
        "min_y": round(min_y, 3),
        "max_y": round(max_y, 3),
        "width": round(
            max_x - min_x,
            3,
        ),
        "depth": round(
            max_y - min_y,
            3,
        ),
    }


def build_structural_model(
    detection,
    project,
):
    """
    Converts architecture detection into
    a structured building model.

    BUILD 7 deliberately does NOT generate
    structural columns/beams/grid.
    """

    extents = get_model_extents(
        detection
    )

    floors = int(
        project.get(
            "floors",
            1,
        )
    )

    floor_height = float(
        project.get(
            "floor_height",
            3.0,
        )
    )

    total_height = (
        floors * floor_height
    )

    wall_count = len(
        detection.get(
            "wall_candidates",
            [],
        )
    )

    door_count = len(
        detection.get(
            "door_candidates",
            [],
        )
    )

    window_count = len(
        detection.get(
            "window_candidates",
            [],
        )
    )

    stair_count = len(
        detection.get(
            "stair_candidates",
            [],
        )
    )

    core_count = len(
        detection.get(
            "core_candidates",
            [],
        )
    )

    model = {
        "model_version": "BUILD 7",
        "created_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "project_name": project["name"],
        "building": {
            "type": project[
                "building_type"
            ],
            "floors": floors,
            "floor_height_m": floor_height,
            "estimated_total_height_m": round(
                total_height,
                3,
            ),
        },
        "geometry": {
            "min_x": extents["min_x"],
            "max_x": extents["max_x"],
            "min_y": extents["min_y"],
            "max_y": extents["max_y"],
            "width": extents["width"],
            "depth": extents["depth"],
            "area": round(
                extents["width"]
                * extents["depth"],
                3,
            ),
        },
        "architecture": {
            "wall_candidates": wall_count,
            "door_candidates": door_count,
            "window_candidates": window_count,
            "stair_candidates": stair_count,
            "core_candidates": core_count,
            "closed_spaces": 0,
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
            "architecture_model": "READY",
            "grid": "PENDING",
            "columns": "PENDING",
            "beams": "PENDING",
            "slabs": "PENDING",
            "stairs": "PENDING",
            "foundations": "PENDING",
        },
    }

    return model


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
        "Architecture Detection",
        "Structural Building Model",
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
            f"Active Project: "
            f"{current_project['name']}"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Projects",
            len(
                st.session_state.projects
            ),
        )

        col2.metric(
            "Floors",
            current_project["floors"],
        )

        col3.metric(
            "Architecture Files",
            len(
                st.session_state.architecture_files
            ),
        )

        col4.metric(
            "Structural Model",
            "Ready"
            if current_project.get(
                "structural_model_created"
            )
            else "Pending",
        )

        st.divider()

        st.subheader(
            "Project Status"
        )

        st.write(
            f"**Project:** "
            f"{current_project['name']}"
        )

        st.write(
            f"**Client:** "
            f"{current_project['client']}"
        )

        st.write(
            f"**Location:** "
            f"{current_project['location']}"
        )

        st.write(
            f"**Building Type:** "
            f"{current_project['building_type']}"
        )

        st.write(
            f"**Floors:** "
            f"{current_project['floors']}"
        )

        st.write(
            f"**Status:** "
            f"{current_project['status']}"
        )

    else:

        st.info(
            "No active project. "
            "Create a project first."
        )


# ============================================================
# NEW PROJECT
# ============================================================

elif page == "New Project":

    st.subheader(
        "Create New Project"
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
                    "Project created successfully."
                )


# ============================================================
# PROJECTS
# ============================================================

elif page == "Projects":

    st.subheader(
        "Projects"
    )

    if not st.session_state.projects:

        st.info(
            "No projects available."
        )

    else:

        for project in (
            st.session_state.projects
        ):

            with st.container(
                border=True
            ):

                st.write(
                    f"### {project['name']}"
                )

                col1, col2, col3 = (
                    st.columns(3)
                )

                col1.write(
                    f"**Client:** "
                    f"{project['client']}"
                )

                col2.write(
                    f"**Location:** "
                    f"{project['location']}"
                )

                col3.write(
                    f"**Status:** "
                    f"{project['status']}"
                )

                if st.button(
                    "Open Project",
                    key=(
                        "open_"
                        + project["name"]
                    ),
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

    st.subheader(
        "Material Database"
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

    concrete_unit_weight = (
        st.number_input(
            "Concrete Unit Weight (kN/m³)",
            min_value=15.0,
            max_value=30.0,
            value=25.0,
            step=0.5,
        )
    )

    if st.button(
        "Save Material Data"
    ):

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

    st.subheader(
        "Soil & Foundation Database"
    )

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

    if st.button(
        "Save Soil Data"
    ):

        st.session_state.soil_data = {
            "soil_type": soil_type,
            "sbc": sbc,
            "groundwater": groundwater,
            "friction_angle": friction_angle,
            "cohesion": cohesion,
            "foundation_type": foundation_type,
        }

        st.success(
            "Soil data saved."
        )


# ============================================================
# ARCHITECTURE PLAN
# ============================================================

elif page == "Architecture Plan":

    st.subheader(
        "Architecture Plan Upload"
    )

    if not current_project:

        st.warning(
            "Please create/open a project first."
        )

    else:

        uploaded_file = st.file_uploader(
            "Choose Architecture Plan",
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

            current_project[
                "architecture_uploaded"
            ] = True

            current_project[
                "status"
            ] = "Architecture Plan Uploaded"

            existing = False

            for item in (
                st.session_state.architecture_files
            ):

                if (
                    item["name"]
                    == uploaded_file.name
                ):

                    existing = True
                    break

            if not existing:

                st.session_state.architecture_files.append(
                    {
                        "name": uploaded_file.name,
                        "size": uploaded_file.size,
                        "type": uploaded_file.type,
                        "uploaded_at": (
                            datetime.now().strftime(
                                "%Y-%m-%d %H:%M:%S"
                            )
                        ),
                    }
                )

            st.success(
                "UPLOAD COMPLETE"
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
                    "PDF uploaded successfully."
                )

            elif extension == "dxf":

                st.info(
                    "DXF uploaded successfully."
                )


# ============================================================
# DXF PROCESSING
# ============================================================

elif page == "DXF Processing":

    st.subheader(
        "DXF Processing Engine"
    )

    if not current_project:

        st.warning(
            "Please create/open a project first."
        )

    else:

        dxf_file = st.file_uploader(
            "Upload DXF for Processing",
            type=["dxf"],
            key="dxf_processing",
        )

        if dxf_file:

            if st.button(
                "Process DXF",
                key="process_dxf",
            ):

                with st.spinner(
                    "Reading DXF..."
                ):

                    result = (
                        detect_architecture_elements(
                            dxf_file
                        )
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
                        "DXF PROCESSING COMPLETE"
                    )

                else:

                    st.error(
                        result["error"]
                    )

        result = (
            st.session_state.dxf_analysis
        )

        if result and result.get(
            "success"
        ):

            col1, col2, col3, col4 = (
                st.columns(4)
            )

            col1.metric(
                "Layers",
                len(result["layers"]),
            )

            col2.metric(
                "Lines",
                result["line_count"],
            )

            col3.metric(
                "Polylines",
                result["polyline_count"],
            )

            col4.metric(
                "Text",
                result["text_count"],
            )


# ============================================================
# ARCHITECTURE DETECTION
# ============================================================

elif page == "Architecture Detection":

    st.subheader(
        "Architecture Element Detection"
    )

    if not current_project:

        st.warning(
            "Please create/open a project first."
        )

    else:

        st.info(
            "BUILD 6: Detect architecture "
            "elements from DXF."
        )

        dxf_file = st.file_uploader(
            "Upload DXF",
            type=["dxf"],
            key="architecture_detection",
        )

        if dxf_file:

            if st.button(
                "Detect Architecture Elements"
            ):

                with st.spinner(
                    "Detecting elements..."
                ):

                    result = (
                        detect_architecture_elements(
                            dxf_file
                        )
                    )

                if result["success"]:

                    st.session_state.architecture_detection = (
                        result
                    )

                    current_project[
                        "architecture_detected"
                    ] = True

                    current_project[
                        "status"
                    ] = (
                        "Architecture Elements Detected"
                    )

                    st.success(
                        "ARCHITECTURE DETECTION COMPLETE"
                    )

                else:

                    st.error(
                        result["error"]
                    )

        detection = (
            st.session_state.architecture_detection
        )

        if (
            detection
            and detection.get("success")
        ):

            col1, col2, col3, col4 = (
                st.columns(4)
            )

            col1.metric(
                "Walls",
                len(
                    detection[
                        "wall_candidates"
                    ]
                ),
            )

            col2.metric(
                "Doors",
                len(
                    detection[
                        "door_candidates"
                    ]
                ),
            )

            col3.metric(
                "Windows",
                len(
                    detection[
                        "window_candidates"
                    ]
                ),
            )

            col4.metric(
                "Stairs",
                len(
                    detection[
                        "stair_candidates"
                    ]
                ),
            )

            st.success(
                "Architecture detection data is ready."
            )


# ============================================================
# STRUCTURAL BUILDING MODEL
# ============================================================

elif page == "Structural Building Model":

    st.subheader(
        "🏗️ Structural Building Model"
    )

    if not current_project:

        st.warning(
            "Please create/open a project first."
        )

    elif not st.session_state.architecture_detection:

        st.warning(
            "Architecture Detection is not available."
        )

        st.info(
            "First complete BUILD 6 from "
            "Architecture Detection."
        )

    else:

        detection = (
            st.session_state.architecture_detection
        )

        if not detection.get("success"):

            st.error(
                "Architecture detection data is invalid."
            )

        else:

            st.info(
                "BUILD 7 converts architecture "
                "information into a structured "
                "building model."
            )

            st.write(
                "Current project:"
            )

            st.write(
                f"**{current_project['name']}**"
            )

            st.divider()

            # ------------------------------------------------
            # BUILD MODEL
            # ------------------------------------------------

            if st.button(
                "🏗️ Generate Structural Building Model"
            ):

                with st.spinner(
                    "Building engineering model..."
                ):

                    model = build_structural_model(
                        detection,
                        current_project,
                    )

                st.session_state.structural_model = (
                    model
                )

                current_project[
                    "structural_model_created"
                ] = True

                current_project[
                    "status"
                ] = (
                    "Structural Building Model Created"
                )

                st.success(
                    "✅ STRUCTURAL BUILDING MODEL CREATED"
                )

            model = (
                st.session_state.structural_model
            )

            if model:

                st.divider()

                st.subheader(
                    "Building Information"
                )

                col1, col2, col3, col4 = (
                    st.columns(4)
                )

                col1.metric(
                    "Floors",
                    model[
                        "building"
                    ]["floors"],
                )

                col2.metric(
                    "Floor Height",
                    (
                        str(
                            model[
                                "building"
                            ][
                                "floor_height_m"
                            ]
                        )
                        + " m"
                    ),
                )

                col3.metric(
                    "Total Height",
                    (
                        str(
                            model[
                                "building"
                            ][
                                "estimated_total_height_m"
                            ]
                        )
                        + " m"
                    ),
                )

                col4.metric(
                    "Building Type",
                    model[
                        "building"
                    ]["type"],
                )

                st.divider()

                # ------------------------------------------------
                # GEOMETRY
                # ------------------------------------------------

                st.subheader(
                    "📐 Building Geometry"
                )

                geometry = model[
                    "geometry"
                ]

                col1, col2, col3 = (
                    st.columns(3)
                )

                col1.metric(
                    "Width",
                    (
                        str(
                            geometry["width"]
                        )
                        + " drawing units"
                    ),
                )

                col2.metric(
                    "Depth",
                    (
                        str(
                            geometry["depth"]
                        )
                        + " drawing units"
                    ),
                )

                col3.metric(
                    "Bounding Area",
                    (
                        str(
                            geometry["area"]
                        )
                        + " square units"
                    ),
                )

                st.caption(
                    "DXF drawing units are retained as "
                    "drawing units until project units "
                    "are confirmed."
                )

                st.divider()

                # ------------------------------------------------
                # ARCHITECTURE MODEL
                # ------------------------------------------------

                st.subheader(
                    "🏠 Architecture Model"
                )

                architecture = model[
                    "architecture"
                ]

                col1, col2, col3 = (
                    st.columns(3)
                )

                col1.metric(
                    "Wall Candidates",
                    architecture[
                        "wall_candidates"
                    ],
                )

                col2.metric(
                    "Door Candidates",
                    architecture[
                        "door_candidates"
                    ],
                )

                col3.metric(
                    "Window Candidates",
                    architecture[
                        "window_candidates"
                    ],
                )

                col1, col2 = (
                    st.columns(2)
                )

                col1.metric(
                    "Stair Candidates",
                    architecture[
                        "stair_candidates"
                    ],
                )

                col2.metric(
                    "Core/Lift Candidates",
                    architecture[
                        "core_candidates"
                    ],
                )

                st.divider()

                # ------------------------------------------------
                # STRUCTURAL MODEL STATUS
                # ------------------------------------------------

                st.subheader(
                    "🔧 Structural Model Status"
                )

                status = model[
                    "status"
                ]

                for item, value in status.items():

                    st.write(
                        f"**{item.replace('_', ' ').title()}:** "
                        f"{value}"
                    )

                st.divider()

                st.subheader(
                    "Structural Components"
                )

                structural = model[
                    "structural"
                ]

                col1, col2, col3 = (
                    st.columns(3)
                )

                col1.metric(
                    "Grid",
                    len(
                        structural["grid"]
                    ),
                )

                col2.metric(
                    "Columns",
                    len(
                        structural["columns"]
                    ),
                )

                col3.metric(
                    "Beams",
                    len(
                        structural["beams"]
                    ),
                )

                col1, col2, col3 = (
                    st.columns(3)
                )

                col1.metric(
                    "Slabs",
                    len(
                        structural["slabs"]
                    ),
                )

                col2.metric(
                    "Stairs",
                    len(
                        structural["stairs"]
                    ),
                )

                col3.metric(
                    "Foundations",
                    len(
                        structural["foundations"]
                    ),
                )

                st.success(
                    "BUILD 7 model is ready for "
                    "Grid Engine."
                )

                st.warning(
                    "Engineering note: BUILD 7 creates "
                    "a preliminary structured model. "
                    "It does not constitute a final "
                    "structural design or safety approval."
                )


# ============================================================
# STRUCTURAL DESIGN
# ============================================================

elif page == "Structural Design":

    st.subheader(
        "Structural Design"
    )

    st.info(
        "Structural Design Engine will be built "
        "after the Structural Building Model."
    )

    st.write(
        "BUILD 8 → Grid Engine"
    )

    st.write(
        "BUILD 9 → Column Engine"
    )

    st.write(
        "BUILD 10 → Beam Engine"
    )

    st.write(
        "BUILD 11 → Slab Engine"
    )

    st.write(
        "BUILD 12 → Stair Engine"
    )

    st.write(
        "BUILD 13 → Foundation Engine"
    )


# ============================================================
# CALCULATIONS
# ============================================================

elif page == "Calculations":

    st.subheader(
        "Calculations"
    )

    st.info(
        "Load analysis and structural design "
        "checks will be developed after the "
        "structural model."
    )


# ============================================================
# ENGINEER REVIEW
# ============================================================

elif page == "Engineer Review":

    st.subheader(
        "Engineer Review"
    )

    st.info(
        "Automated proposals require qualified "
        "engineer review and approval."
    )

    st.write(
        "Architecture"
    )

    st.write(
        "↓"
    )

    st.write(
        "Structural Model"
    )

    st.write(
        "↓"
    )

    st.write(
        "Engineering Proposal"
    )

    st.write(
        "↓"
    )

    st.write(
        "Engineer Review"
    )

    st.write(
        "↓"
    )

    st.write(
        "Engineer Approval"
    )


# ============================================================
# REPORTS & DRAWINGS
# ============================================================

elif page == "Reports & Drawings":

    st.subheader(
        "Reports & Drawings"
    )

    st.info(
        "Final Structural Drawings, BBS, BOQ, PDF "
        "and DXF generation will be added later."
    )


# ============================================================
# FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR BUILD 7"
)

st.sidebar.caption(
    "Structural Building Model Engine"
)
