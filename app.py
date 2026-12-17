import streamlit as st
from datetime import datetime
import tempfile
import os
import math

# ============================================================
# RAZASTR - BUILD 6
# ARCHITECTURE ELEMENT DETECTION ENGINE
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

if "architecture_detection" not in st.session_state:
    st.session_state.architecture_detection = None


# ============================================================
# HELPERS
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
        "created_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = name


def save_uploaded_dxf(uploaded_file):
    """
    Save uploaded DXF temporarily and return its path.
    """

    temp_path = None

    try:
        file_bytes = uploaded_file.getvalue()

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".dxf",
        ) as temp_file:

            temp_file.write(file_bytes)
            temp_path = temp_file.name

        return temp_path

    except Exception:
        return None


def get_text_value(entity):
    """
    Safely extract TEXT / MTEXT content.
    """

    try:
        entity_type = entity.dxftype()

        if entity_type == "TEXT":
            return entity.dxf.text

        if entity_type == "MTEXT":
            return entity.text

    except Exception:
        pass

    return ""


def get_entity_layer(entity):
    """
    Safely extract entity layer.
    """

    try:
        return entity.dxf.layer
    except Exception:
        return "UNKNOWN"


def point_distance(p1, p2):
    """
    2D distance between two points.
    """

    try:
        return math.sqrt(
            (p2[0] - p1[0]) ** 2
            + (p2[1] - p1[1]) ** 2
        )
    except Exception:
        return 0.0


def detect_architecture_elements(uploaded_file):
    """
    BUILD 6:
    Detect candidate architectural elements from DXF.

    This is a preliminary geometry/layer/text detector.
    It does NOT perform final structural interpretation.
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

    temp_path = save_uploaded_dxf(uploaded_file)

    if not temp_path:
        return {
            "success": False,
            "error": "Unable to save DXF temporarily.",
        }

    try:
        doc = ezdxf.readfile(temp_path)
        modelspace = doc.modelspace()

        # ----------------------------------------------------
        # Storage
        # ----------------------------------------------------

        layers = set()

        lines = []
        polylines = []
        circles = []
        arcs = []
        texts = []
        dimensions = []

        closed_polylines = []

        # Candidate architecture categories
        wall_candidates = []
        door_candidates = []
        window_candidates = []
        stair_candidates = []
        core_candidates = []

        # ----------------------------------------------------
        # Analyze entities
        # ----------------------------------------------------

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

                    line_data = {
                        "layer": layer,
                        "start": p1,
                        "end": p2,
                        "length": round(length, 3),
                    }

                    lines.append(line_data)

                except Exception:
                    pass

            # ------------------------------------------------
            # LWPOLYLINE / POLYLINE
            # ------------------------------------------------

            elif entity_type in [
                "LWPOLYLINE",
                "POLYLINE",
            ]:

                try:
                    is_closed = bool(
                        entity.is_closed
                    )

                    points = []

                    if entity_type == "LWPOLYLINE":

                        for point in entity.get_points():

                            points.append(
                                (
                                    float(point[0]),
                                    float(point[1]),
                                )
                            )

                    else:

                        for vertex in entity.vertices:

                            location = vertex.dxf.location

                            points.append(
                                (
                                    float(location.x),
                                    float(location.y),
                                )
                            )

                    polyline_data = {
                        "layer": layer,
                        "points": points,
                        "closed": is_closed,
                    }

                    polylines.append(
                        polyline_data
                    )

                    if is_closed:

                        closed_polylines.append(
                            polyline_data
                        )

                except Exception:
                    pass

            # ------------------------------------------------
            # CIRCLE
            # ------------------------------------------------

            elif entity_type == "CIRCLE":

                try:
                    center = entity.dxf.center

                    circle_data = {
                        "layer": layer,
                        "center": (
                            float(center.x),
                            float(center.y),
                        ),
                        "radius": round(
                            float(entity.dxf.radius),
                            3,
                        ),
                    }

                    circles.append(
                        circle_data
                    )

                except Exception:
                    pass

            # ------------------------------------------------
            # ARC
            # ------------------------------------------------

            elif entity_type == "ARC":

                arcs.append(
                    {
                        "layer": layer
                    }
                )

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

                text_value = (
                    str(text_value).strip()
                )

                if text_value:

                    text_record = {
                        "layer": layer,
                        "text": text_value,
                    }

                    texts.append(
                        text_record
                    )

                    text_upper = (
                        text_value.upper()
                    )

                    # ----------------------------------------
                    # Door indication
                    # ----------------------------------------

                    door_keywords = [
                        "DOOR",
                        "D",
                        "DR",
                    ]

                    if any(
                        keyword in text_upper
                        for keyword in door_keywords
                    ):

                        door_candidates.append(
                            text_record
                        )

                    # ----------------------------------------
                    # Window indication
                    # ----------------------------------------

                    window_keywords = [
                        "WINDOW",
                        "W",
                        "WIN",
                    ]

                    if any(
                        keyword in text_upper
                        for keyword in window_keywords
                    ):

                        window_candidates.append(
                            text_record
                        )

                    # ----------------------------------------
                    # Stair indication
                    # ----------------------------------------

                    stair_keywords = [
                        "STAIR",
                        "STAIRCASE",
                        "STAIRWAY",
                    ]

                    if any(
                        keyword in text_upper
                        for keyword in stair_keywords
                    ):

                        stair_candidates.append(
                            text_record
                        )

                    # ----------------------------------------
                    # Core / Lift indication
                    # ----------------------------------------

                    core_keywords = [
                        "LIFT",
                        "ELEVATOR",
                        "CORE",
                        "SHAFT",
                    ]

                    if any(
                        keyword in text_upper
                        for keyword in core_keywords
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
        # LAYER BASED DETECTION
        # ====================================================

        for layer_name in layers:

            layer_upper = layer_name.upper()

            # ------------------------------------------------
            # Wall layer candidates
            # ------------------------------------------------

            wall_words = [
                "WALL",
                "WALLS",
                "PARTITION",
                "BRICK",
                "MASONRY",
            ]

            if any(
                word in layer_upper
                for word in wall_words
            ):

                wall_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": "Wall-related layer name",
                    }
                )

            # ------------------------------------------------
            # Door layer candidates
            # ------------------------------------------------

            door_words = [
                "DOOR",
                "DOORS",
                "DR",
            ]

            if any(
                word in layer_upper
                for word in door_words
            ):

                door_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": "Door-related layer name",
                    }
                )

            # ------------------------------------------------
            # Window layer candidates
            # ------------------------------------------------

            window_words = [
                "WINDOW",
                "WINDOWS",
                "WIN",
            ]

            if any(
                word in layer_upper
                for word in window_words
            ):

                window_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": "Window-related layer name",
                    }
                )

            # ------------------------------------------------
            # Stair layer candidates
            # ------------------------------------------------

            stair_words = [
                "STAIR",
                "STAIRS",
                "STAIRCASE",
            ]

            if any(
                word in layer_upper
                for word in stair_words
            ):

                stair_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": "Stair-related layer name",
                    }
                )

            # ------------------------------------------------
            # Core/Lift layer candidates
            # ------------------------------------------------

            core_words = [
                "LIFT",
                "ELEVATOR",
                "CORE",
                "SHAFT",
            ]

            if any(
                word in layer_upper
                for word in core_words
            ):

                core_candidates.append(
                    {
                        "layer": layer_name,
                        "reason": "Core/lift-related layer name",
                    }
                )

        # ====================================================
        # GEOMETRY-BASED WALL CANDIDATES
        # ====================================================

        for line in lines:

            length = line["length"]

            if length >= 1.0:

                wall_candidates.append(
                    {
                        "layer": line["layer"],
                        "reason": (
                            "Long line candidate "
                            f"({length:.2f} drawing units)"
                        ),
                    }
                )

        # ====================================================
        # ENTITY SUMMARY
        # ====================================================

        entity_counts = {}

        for entity in modelspace:

            entity_type = entity.dxftype()

            if entity_type not in entity_counts:
                entity_counts[entity_type] = 0

            entity_counts[entity_type] += 1

        # ====================================================
        # RESULT
        # ====================================================

        result = {
            "success": True,
            "file_name": uploaded_file.name,
            "layers": sorted(layers),
            "entity_counts": dict(
                sorted(entity_counts.items())
            ),
            "line_count": len(lines),
            "polyline_count": len(polylines),
            "closed_polyline_count": len(
                closed_polylines
            ),
            "circle_count": len(circles),
            "arc_count": len(arcs),
            "text_count": len(texts),
            "dimension_count": len(dimensions),
            "wall_candidates": wall_candidates,
            "door_candidates": door_candidates,
            "window_candidates": window_candidates,
            "stair_candidates": stair_candidates,
            "core_candidates": core_candidates,
            "text_entities": texts,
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
        "Architecture Detection",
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
            "Detection",
            "Done"
            if current_project.get(
                "architecture_detected"
            )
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
            key="architecture_upload",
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
                    "DXF uploaded successfully. "
                    "Use DXF Processing / Architecture Detection."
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

        st.info(
            "BUILD 5: Basic DXF structure analysis."
        )

        dxf_file = st.file_uploader(
            "Upload DXF for Processing",
            type=["dxf"],
            key="dxf_processing",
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
                    "Reading DXF..."
                ):

                    result = detect_architecture_elements(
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
                        result["error"]
                    )

        result = st.session_state.dxf_analysis

        if result and result.get("success"):

            st.divider()

            st.subheader(
                "DXF Summary"
            )

            col1, col2, col3, col4 = st.columns(4)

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

            st.divider()

            st.subheader(
                "Entity Types"
            )

            for entity_type, count in (
                result["entity_counts"].items()
            ):

                st.write(
                    f"**{entity_type}:** {count}"
                )


# ============================================================
# ARCHITECTURE DETECTION
# ============================================================

elif page == "Architecture Detection":

    st.subheader(
        "🏠 Architecture Element Detection"
    )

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
            "BUILD 6 detects candidate architectural "
            "elements from DXF layers, geometry and text."
        )

        dxf_detection_file = st.file_uploader(
            "Upload DXF for Architecture Detection",
            type=["dxf"],
            key="architecture_detection_dxf",
        )

        if dxf_detection_file:

            st.success(
                f"DXF selected: "
                f"{dxf_detection_file.name}"
            )

            if st.button(
                "🏠 Detect Architecture Elements",
                key="detect_architecture",
            ):

                with st.spinner(
                    "Analyzing architectural geometry..."
                ):

                    detection = (
                        detect_architecture_elements(
                            dxf_detection_file
                        )
                    )

                if detection["success"]:

                    st.session_state.architecture_detection = (
                        detection
                    )

                    current_project[
                        "architecture_detected"
                    ] = True

                    current_project[
                        "status"
                    ] = "Architecture Elements Detected"

                    st.success(
                        "✅ ARCHITECTURE DETECTION COMPLETE"
                    )

                else:

                    st.error(
                        detection["error"]
                    )

        detection = (
            st.session_state.architecture_detection
        )

        if detection and detection.get("success"):

            st.divider()

            st.subheader(
                "Detection Summary"
            )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Wall Candidates",
                len(
                    detection[
                        "wall_candidates"
                    ]
                ),
            )

            col2.metric(
                "Door Candidates",
                len(
                    detection[
                        "door_candidates"
                    ]
                ),
            )

            col3.metric(
                "Window Candidates",
                len(
                    detection[
                        "window_candidates"
                    ]
                ),
            )

            col4.metric(
                "Stair Candidates",
                len(
                    detection[
                        "stair_candidates"
                    ]
                ),
            )

            st.divider()

            # ------------------------------------------------
            # WALLS
            # ------------------------------------------------

            st.subheader(
                "🧱 Wall Candidates"
            )

            walls = detection[
                "wall_candidates"
            ]

            if walls:

                for index, wall in enumerate(
                    walls[:100],
                    start=1,
                ):

                    st.write(
                        f"{index}. "
                        f"Layer: `{wall['layer']}` — "
                        f"{wall['reason']}"
                    )

                if len(walls) > 100:

                    st.caption(
                        f"Showing first 100 of "
                        f"{len(walls)} candidates."
                    )

            else:

                st.info(
                    "No wall candidates detected."
                )

            # ------------------------------------------------
            # DOORS
            # ------------------------------------------------

            st.subheader(
                "🚪 Door Candidates"
            )

            doors = detection[
                "door_candidates"
            ]

            if doors:

                for index, door in enumerate(
                    doors,
                    start=1,
                ):

                    st.write(
                        f"{index}. "
                        f"{door}"
                    )

            else:

                st.info(
                    "No door candidates detected."
                )

            # ------------------------------------------------
            # WINDOWS
            # ------------------------------------------------

            st.subheader(
                "🪟 Window Candidates"
            )

            windows = detection[
                "window_candidates"
            ]

            if windows:

                for index, window in enumerate(
                    windows,
                    start=1,
                ):

                    st.write(
                        f"{index}. "
                        f"{window}"
                    )

            else:

                st.info(
                    "No window candidates detected."
                )

            # ------------------------------------------------
            # STAIRS
            # ------------------------------------------------

            st.subheader(
                "🪜 Stair Candidates"
            )

            stairs = detection[
                "stair_candidates"
            ]

            if stairs:

                for index, stair in enumerate(
                    stairs,
                    start=1,
                ):

                    st.write(
                        f"{index}. "
                        f"{stair}"
                    )

            else:

                st.info(
                    "No stair candidates detected."
                )

            # ------------------------------------------------
            # CORE / LIFT
            # ------------------------------------------------

            st.subheader(
                "🛗 Core / Lift Candidates"
            )

            cores = detection[
                "core_candidates"
            ]

            if cores:

                for index, core in enumerate(
                    cores,
                    start=1,
                ):

                    st.write(
                        f"{index}. "
                        f"{core}"
                    )

            else:

                st.info(
                    "No core/lift candidates detected."
                )

            # ------------------------------------------------
            # CLOSED POLYLINES
            # ------------------------------------------------

            st.divider()

            st.subheader(
                "🔲 Closed Spaces / Polylines"
            )

            st.write(
                "Closed polylines detected:"
            )

            st.metric(
                "Closed Polylines",
                detection[
                    "closed_polyline_count"
                ],
            )

            # ------------------------------------------------
            # DIMENSIONS
            # ------------------------------------------------

            st.subheader(
                "📏 Dimensions / Leaders"
            )

            st.metric(
                "Dimension Entities",
                detection[
                    "dimension_count"
                ],
            )

            # ------------------------------------------------
            # TEXT
            # ------------------------------------------------

            st.subheader(
                "📝 Detected Text"
            )

            texts = detection[
                "text_entities"
            ]

            if texts:

                for index, text_item in enumerate(
                    texts[:100],
                    start=1,
                ):

                    st.write(
                        f"{index}. "
                        f"`{text_item['text']}` "
                        f"— Layer: "
                        f"`{text_item['layer']}`"
                    )

            else:

                st.info(
                    "No text entities detected."
                )

            st.divider()

            st.warning(
                "IMPORTANT: These are preliminary "
                "architecture candidates. They are NOT "
                "final structural elements. Engineer "
                "verification is required before using "
                "them for structural design."
            )


# ============================================================
# STRUCTURAL DESIGN
# ============================================================

elif page == "Structural Design":

    st.subheader(
        "Structural Design"
    )

    st.info(
        "Structural Building Model will be created "
        "after architecture detection."
    )

    st.write(
        "Upcoming sequence:"
    )

    st.write(
        "BUILD 7 → Structural Building Model"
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
        "Load analysis, structural design and "
        "code checks will be added after the "
        "structural model is created."
    )


# ============================================================
# ENGINEER REVIEW
# ============================================================

elif page == "Engineer Review":

    st.subheader(
        "Engineer Review"
    )

    st.info(
        "All automated proposals will require "
        "qualified engineer review and approval."
    )

    st.write(
        "AI / Geometry Proposal"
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

    st.write(
        "↓"
    )

    st.write(
        "Final Structural Output"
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
        "and DXF output will be developed after "
        "the structural design pipeline."
    )


# ============================================================
# FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "RAZASTR BUILD 6"
)

st.sidebar.caption(
    "Architecture Element Detection Engine"
)
