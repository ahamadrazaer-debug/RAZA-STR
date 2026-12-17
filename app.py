import streamlit as st
from datetime import datetime
import tempfile
import os


# =========================================================
# RAZASTR - BUILD 10 STABLE
# INTELLIGENT BEAM ENGINE
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)


# =========================================================
# SESSION STATE INITIALIZATION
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

if "beam_model" not in st.session_state:
    st.session_state.beam_model = None


# =========================================================
# STATE SANITIZATION
# =========================================================

def sanitize_session_state():
    """
    Protect the application from old session-state values
    created by previous BUILD versions.
    """

    # architecture_files must always be a list
    if not isinstance(
        st.session_state.architecture_files,
        list,
    ):
        st.session_state.architecture_files = []

    clean_files = []

    for item in st.session_state.architecture_files:

        if not isinstance(item, dict):
            continue

        if not item.get("name"):
            continue

        clean_files.append(item)

    st.session_state.architecture_files = clean_files

    # Detection must be dictionary or None
    if not isinstance(
        st.session_state.architecture_detection,
        dict,
    ):
        st.session_state.architecture_detection = None

    # DXF analysis must be dictionary or None
    if not isinstance(
        st.session_state.dxf_analysis,
        dict,
    ):
        st.session_state.dxf_analysis = None

    # Structural models must be dictionaries or None
    model_keys = [
        "structural_model",
        "grid_model",
        "column_model",
        "beam_model",
    ]

    for key in model_keys:

        value = st.session_state.get(key)

        if value is not None and not isinstance(
            value,
            dict,
        ):
            st.session_state[key] = None


sanitize_session_state()


# =========================================================
# PROJECT HELPERS
# =========================================================

def repair_projects():

    if not isinstance(
        st.session_state.projects,
        list,
    ):
        st.session_state.projects = []

    repaired = []
    used_ids = set()

    for index, project in enumerate(
        st.session_state.projects
    ):

        if not isinstance(project, dict):
            continue

        project_id = project.get("id")

        if not isinstance(project_id, int):
            project_id = None

        if project_id is None or project_id in used_ids:

            candidate = index + 1

            while candidate in used_ids:
                candidate += 1

            project_id = candidate

        used_ids.add(project_id)

        project["id"] = project_id

        project.setdefault(
            "name",
            "Unnamed Project",
        )

        project.setdefault(
            "client",
            "",
        )

        project.setdefault(
            "location",
            "",
        )

        project.setdefault(
            "building_type",
            "Residential",
        )

        project.setdefault(
            "floors",
            1,
        )

        project.setdefault(
            "floor_height",
            3.0,
        )

        project.setdefault(
            "created_at",
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        )

        project.setdefault(
            "status",
            "Project Created",
        )

        project.setdefault(
            "architecture_uploaded",
            False,
        )

        project.setdefault(
            "grid_created",
            False,
        )

        project.setdefault(
            "columns_created",
            False,
        )

        project.setdefault(
            "beams_created",
            False,
        )

        repaired.append(project)

    st.session_state.projects = repaired


def get_current_project():

    repair_projects()

    project_id = st.session_state.current_project

    if project_id is None:
        return None

    for project in st.session_state.projects:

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

    repair_projects()

    existing_ids = []

    for project in st.session_state.projects:

        project_id = project.get("id")

        if isinstance(project_id, int):
            existing_ids.append(project_id)

    next_id = (
        max(existing_ids, default=0)
        + 1
    )

    project = {
        "id": next_id,
        "name": name.strip(),
        "client": client.strip(),
        "location": location.strip(),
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
        "beams_created": False,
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
        return str(entity.dxf.layer)
    except Exception:
        return ""


def get_text_value(entity):

    try:
        return str(entity.dxf.text)
    except Exception:
        return ""


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(
    dxf_path,
):

    result = {
        "success": False,
        "walls": [],
        "doors": [],
        "windows": [],
        "stairs": [],
        "core_lift": [],
        "other": [],
        "entity_count": 0,
        "error": None,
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

            entity_type = entity.dxftype()

            if any(
                word in combined
                for word in [
                    "wall",
                    "walls",
                    "masonry",
                ]
            ):

                result["walls"].append(
                    entity_type
                )

            elif any(
                word in combined
                for word in [
                    "door",
                    "doors",
                ]
            ):

                result["doors"].append(
                    entity_type
                )

            elif any(
                word in combined
                for word in [
                    "window",
                    "windows",
                ]
            ):

                result["windows"].append(
                    entity_type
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
                    entity_type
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
                    entity_type
                )

            else:

                result["other"].append(
                    entity_type
                )

        result["success"] = True

        return result

    except Exception as error:

        result["error"] = str(error)

        return result


# =========================================================
# DXF EXTENTS
# =========================================================

def get_model_extents(
    dxf_path,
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

                    center_x = (
                        entity.dxf.center.x
                    )

                    center_y = (
                        entity.dxf.center.y
                    )

                    radius = (
                        entity.dxf.radius
                    )

                    xs.extend(
                        [
                            center_x - radius,
                            center_x + radius,
                        ]
                    )

                    ys.extend(
                        [
                            center_y - radius,
                            center_y + radius,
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

    files = (
        st.session_state.architecture_files
    )

    if files:

        latest_file = files[-1]

        if isinstance(
            latest_file,
            dict,
        ):

            saved_path = latest_file.get(
                "saved_path"
            )

            if saved_path and os.path.exists(
                saved_path
            ):

                geometry = get_model_extents(
                    saved_path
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

    if isinstance(
        architecture,
        dict,
    ):

        for key in architecture_counts:

            items = architecture.get(
                key,
                [],
            )

            if isinstance(
                items,
                list,
            ):

                architecture_counts[key] = len(
                    items
                )

    model = {

        "model_version": "BUILD 7",

        "project_id": project.get(
            "id"
        ),

        "project_name": project.get(
            "name",
            "Unnamed Project",
        ),

        "building": {

            "type": project.get(
                "building_type",
                "Residential",
            ),

            "floors": project.get(
                "floors",
                1,
            ),

            "floor_height": project.get(
                "floor_height",
                3.0,
            ),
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
    spacing,
):

    if spacing <= 0:
        spacing = 5.0

    values = []

    current = float(start)

    safety_counter = 0

    while current < end:

        values.append(
            round(
                current,
                3,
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
                3,
            )
        )

    return values


def build_grid_model(
    structural_model,
    x_spacing,
    y_spacing,
):

    geometry = structural_model.get(
        "geometry",
        {},
    )

    x_values = create_grid_axis(
        geometry.get(
            "min_x",
            0.0,
        ),
        geometry.get(
            "max_x",
            20.0,
        ),
        x_spacing,
    )

    y_values = create_grid_axis(
        geometry.get(
            "min_y",
            0.0,
        ),
        geometry.get(
            "max_y",
            15.0,
        ),
        y_spacing,
    )

    x_grids = []
    y_grids = []
    intersections = []

    for index, value in enumerate(
        x_values
    ):

        if index < 26:

            label = chr(
                65 + index
            )

        else:

            first = chr(
                65
                +
                ((index - 26) // 26)
                % 26
            )

            second = chr(
                65
                +
                ((index - 26) % 26)
            )

            label = (
                first
                +
                second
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

        y_grids.append(
            {
                "id": str(index + 1),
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
                        x_grid["coordinate"],

                    "y":
                        y_grid["coordinate"],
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

    if x_boundary and y_boundary:
        return "CORNER"

    if x_boundary or y_boundary:
        return "EDGE"

    return "INTERIOR"


def build_column_model(
    structural_model,
    grid_model,
    column_size,
    auto_skip_edge_columns=False,
):

    x_grids = grid_model.get(
        "x_grids",
        [],
    )

    y_grids = grid_model.get(
        "y_grids",
        [],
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
                            "Automatic edge-column filtering",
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
                    x_grid["coordinate"],

                "y":
                    y_grid["coordinate"],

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
                if column.get(
                    "location_type"
                ) == "CORNER"
            ),

        "edge_columns":
            sum(
                1
                for column in columns
                if column.get(
                    "location_type"
                ) == "EDGE"
            ),

        "interior_columns":
            sum(
                1
                for column in columns
                if column.get(
                    "location_type"
                ) == "INTERIOR"
            ),

        "skipped_columns":
            len(skipped_columns),
    }

    return {

        "model_version":
            "BUILD 9",

        "method":
            "Grid-intersection based preliminary column proposal",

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
# BEAM ENGINE
# =========================================================

def get_column_lookup(
    column_model,
):

    lookup = {}

    if not isinstance(
        column_model,
        dict,
    ):
        return lookup

    columns = column_model.get(
        "columns",
        [],
    )

    if not isinstance(
        columns,
        list,
    ):
        return lookup

    for column in columns:

        if not isinstance(
            column,
            dict,
        ):
            continue

        grid_id = column.get(
            "grid_id"
        )

        if grid_id:
            lookup[grid_id] = column

    return lookup


def build_beam_model(
    grid_model,
    column_model,
    beam_size,
    include_edge_beams=True,
):

    if not isinstance(
        grid_model,
        dict,
    ):
        return None

    if not isinstance(
        column_model,
        dict,
    ):
        return None

    x_grids = grid_model.get(
        "x_grids",
        [],
    )

    y_grids = grid_model.get(
        "y_grids",
        [],
    )

    column_lookup = get_column_lookup(
        column_model
    )

    beams = []

    beam_number = 1

    # -----------------------------------------------------
    # X-DIRECTION BEAMS
    # -----------------------------------------------------

    for y_grid in y_grids:

        for x_index in range(
            max(
                0,
                len(x_grids) - 1,
            )
        ):

            start_x = x_grids[
                x_index
            ]

            end_x = x_grids[
                x_index + 1
            ]

            start_grid_id = (
                f"{start_x['id']}"
                f"{y_grid['id']}"
            )

            end_grid_id = (
                f"{end_x['id']}"
                f"{y_grid['id']}"
            )

            start_column = column_lookup.get(
                start_grid_id
            )

            end_column = column_lookup.get(
                end_grid_id
            )

            if (
                start_column is None
                or
                end_column is None
            ):
                continue

            if not include_edge_beams:

                if (
                    start_column.get(
                        "location_type"
                    ) == "EDGE"
                    and
                    end_column.get(
                        "location_type"
                    ) == "EDGE"
                ):
                    continue

            span = abs(
                float(
                    end_x.get(
                        "coordinate",
                        0.0,
                    )
                )
                -
                float(
                    start_x.get(
                        "coordinate",
                        0.0,
                    )
                )
            )

            beam = {

                "beam_id":
                    f"B{beam_number}",

                "start_column":
                    start_column.get(
                        "column_id"
                    ),

                "end_column":
                    end_column.get(
                        "column_id"
                    ),

                "start_grid":
                    start_grid_id,

                "end_grid":
                    end_grid_id,

                "start_x":
                    start_column.get(
                        "x",
                        0.0,
                    ),

                "start_y":
                    start_column.get(
                        "y",
                        0.0,
                    ),

                "end_x":
                    end_column.get(
                        "x",
                        0.0,
                    ),

                "end_y":
                    end_column.get(
                        "y",
                        0.0,
                    ),

                "span":
                    round(
                        span,
                        3,
                    ),

                "direction":
                    "X-DIRECTION",

                "beam_type":
                    "PRIMARY",

                "suggested_size":
                    beam_size,

                "levels":
                    "All structural floors",

                "status":
                    "PROPOSED",
            }

            beams.append(
                beam
            )

            beam_number += 1

    # -----------------------------------------------------
    # Y-DIRECTION BEAMS
    # -----------------------------------------------------

    for x_grid in x_grids:

        for y_index in range(
            max(
                0,
                len(y_grids) - 1,
            )
        ):

            start_y = y_grids[
                y_index
            ]

            end_y = y_grids[
                y_index + 1
            ]

            start_grid_id = (
                f"{x_grid['id']}"
                f"{start_y['id']}"
            )

            end_grid_id = (
                f"{x_grid['id']}"
                f"{end_y['id']}"
            )

            start_column = column_lookup.get(
                start_grid_id
            )

            end_column = column_lookup.get(
                end_grid_id
            )

            if (
                start_column is None
                or
                end_column is None
            ):
                continue

            if not include_edge_beams:

                if (
                    start_column.get(
                        "location_type"
                    ) == "EDGE"
                    and
                    end_column.get(
                        "location_type"
                    ) == "EDGE"
                ):
                    continue

            span = abs(
                float(
                    end_y.get(
                        "coordinate",
                        0.0,
                    )
                )
                -
                float(
                    start_y.get(
                        "coordinate",
                        0.0,
                    )
                )
            )

            beam = {

                "beam_id":
                    f"B{beam_number}",

                "start_column":
                    start_column.get(
                        "column_id"
                    ),

                "end_column":
                    end_column.get(
                        "column_id"
                    ),

                "start_grid":
                    start_grid_id,

                "end_grid":
                    end_grid_id,

                "start_x":
                    start_column.get(
                        "x",
                        0.0,
                    ),

                "start_y":
                    start_column.get(
                        "y",
                        0.0,
                    ),

                "end_x":
                    end_column.get(
                        "x",
                        0.0,
                    ),

                "end_y":
                    end_column.get(
                        "y",
                        0.0,
                    ),

                "span":
                    round(
                        span,
                        3,
                    ),

                "direction":
                    "Y-DIRECTION",

                "beam_type":
                    "PRIMARY",

                "suggested_size":
                    beam_size,

                "levels":
                    "All structural floors",

                "status":
                    "PROPOSED",
            }

            beams.append(
                beam
            )

            beam_number += 1

    spans = [
        beam.get(
            "span",
            0.0,
        )
        for beam in beams
    ]

    x_beams = sum(
        1
        for beam in beams
        if beam.get(
            "direction"
        ) == "X-DIRECTION"
    )

    y_beams = sum(
        1
        for beam in beams
        if beam.get(
            "direction"
        ) == "Y-DIRECTION"
    )

    summary = {

        "total_beams":
            len(beams),

        "x_direction_beams":
            x_beams,

        "y_direction_beams":
            y_beams,

        "minimum_span":
            round(
                min(spans),
                3,
            )
            if spans
            else 0.0,

        "maximum_span":
            round(
                max(spans),
                3,
            )
            if spans
            else 0.0,

        "average_span":
            round(
                sum(spans)
                /
                len(spans),
                3,
            )
            if spans
            else 0.0,
    }

    return {

        "model_version":
            "BUILD 10",

        "method":
            "Grid + column connectivity based preliminary beam proposal",

        "beam_size":
            beam_size,

        "beams":
            beams,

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
        "Beam Engine",
        "Structural Design",
        "Calculations",
        "Engineer Review",
        "Reports & Drawings",
    ],
    key="main_navigation_build10",
)


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.title(
        "🏗️ RAZASTR Dashboard"
    )

    project = get_current_project()

    if project:

        st.success(
            f"Current Project: "
            f"{project.get('name', 'Unnamed Project')}"
        )

        col1, col2, col3, col4 = st.columns(4)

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
                    0,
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
                "Beams",
                "Proposed"
                if st.session_state.beam_model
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
        "new_project_form_build10"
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

    repair_projects()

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
                dict,
            ):
                continue

            project_id = project.get(
                "id",
                index + 1,
            )

            project_name = project.get(
                "name",
                "Unnamed Project",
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
                    key=(
                        f"select_project_build10_"
                        f"{project_id}"
                    ),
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
        key="concrete_grade_build10",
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
        key="rebar_grade_build10",
    )

    structural_steel_grade = st.selectbox(
        "Structural Steel Grade",
        [
            "E250",
            "E350",
            "E410",
            "Other",
        ],
        key="structural_steel_build10",
    )

    cement_type = st.selectbox(
        "Cement Type",
        [
            "OPC",
            "PPC",
            "PSC",
            "Other",
        ],
        key="cement_type_build10",
    )

    unit_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=25.0,
        step=0.5,
        key="concrete_unit_weight_build10",
    )

    if st.button(
        "Save Material Data",
        key="save_material_data_build10",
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
        key="soil_type_build10",
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=20.0,
        max_value=1000.0,
        value=150.0,
        step=5.0,
        key="sbc_build10",
    )

    groundwater_depth = st.number_input(
        "Groundwater Table Depth (m)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=0.5,
        key="groundwater_depth_build10",
    )

    friction_angle = st.number_input(
        "Friction Angle φ (degrees)",
        min_value=0.0,
        max_value=50.0,
        value=30.0,
        step=1.0,
        key="friction_angle_build10",
    )

    cohesion = st.number_input(
        "Cohesion c (kN/m²)",
        min_value=0.0,
        max_value=500.0,
        value=0.0,
        step=5.0,
        key="cohesion_build10",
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
        key="foundation_type_build10",
    )

    if st.button(
        "Save Soil Data",
        key="save_soil_data_build10",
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

    project = get_current_project()

    if project is None:

        st.warning(
            "Please create/select a project first."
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
            key="architecture_plan_uploader_build10",
        )

        if uploaded_file:

            file_name = uploaded_file.name

            existing = False

            for item in st.session_state.architecture_files:

                if (
                    isinstance(item, dict)
                    and
                    item.get("name")
                    == file_name
                ):

                    existing = True
                    break

            if not existing:

                file_info = {
                    "name":
                        file_name,

                    "size":
                        uploaded_file.size,

                    "type":
                        uploaded_file.type,

                    "uploaded_at":
                        datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                }

                if file_name.lower().endswith(
                    ".dxf"
                ):

                    file_info[
                        "saved_path"
                    ] = save_uploaded_dxf(
                        uploaded_file
                    )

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

            else:

                st.info(
                    "This file is already uploaded."
                )

            st.write(
                f"File: **{file_name}**"
            )

            if uploaded_file.type.startswith(
                "image/"
            ):

                st.image(
                    uploaded_file,
                    caption="Architecture Plan",
                    width="stretch",
                )

        if st.session_state.architecture_files:

            st.subheader(
                "Uploaded Architecture Files"
            )

            file_rows = []

            for item in (
                st.session_state.architecture_files
            ):

                if isinstance(
                    item,
                    dict,
                ):

                    file_rows.append(
                        {
                            "File":
                                item.get(
                                    "name",
                                    "",
                                ),
                            "Type":
                                item.get(
                                    "type",
                                    "",
                                ),
                            "Size":
                                item.get(
                                    "size",
                                    0,
                                ),
                            "Uploaded":
                                item.get(
                                    "uploaded_at",
                                    "",
                                ),
                        }
                    )

            if file_rows:

                st.dataframe(
                    file_rows,
                    width="stretch",
                )


# =========================================================
# DXF PROCESSING
# =========================================================

elif page == "DXF Processing":

    st.title(
        "📄 DXF Processing"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Please create/select a project first."
        )

    else:

        uploaded_file = st.file_uploader(
            "Upload DXF",
            type=["dxf"],
            key="dxf_processing_uploader_build10",
        )

        if uploaded_file:

            if st.button(
                "Process DXF",
                key="process_dxf_build10",
            ):

                path = save_uploaded_dxf(
                    uploaded_file
                )

                try:

                    import ezdxf

                    doc = ezdxf.readfile(
                        path
                    )

                    modelspace = doc.modelspace()

                    layer_counts = {}
                    entity_counts = {}

                    lines = []
                    polylines = []
                    circles = []
                    texts = []
                    dimensions = []

                    for entity in modelspace:

                        layer = get_entity_layer(
                            entity
                        )

                        entity_type = (
                            entity.dxftype()
                        )

                        layer_counts[layer] = (
                            layer_counts.get(
                                layer,
                                0,
                            )
                            + 1
                        )

                        entity_counts[
                            entity_type
                        ] = (
                            entity_counts.get(
                                entity_type,
                                0,
                            )
                            + 1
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
                        "success":
                            True,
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

                    st.session_state.dxf_analysis = {
                        "success":
                            False,
                        "error":
                            str(error),
                        "layer_counts":
                            {},
                        "entity_counts":
                            {},
                        "lines":
                            0,
                        "polylines":
                            0,
                        "circles":
                            0,
                        "texts":
                            0,
                        "dimensions":
                            0,
                    }

                    st.error(
                        f"DXF processing error: {error}"
                    )

        data = (
            st.session_state.dxf_analysis
        )

        if isinstance(
            data,
            dict,
        ):

            st.subheader(
                "DXF Summary"
            )

            c1, c2, c3, c4 = st.columns(4)

            with c1:

                st.metric(
                    "Lines",
                    data.get(
                        "lines",
                        0,
                    ),
                )

            with c2:

                st.metric(
                    "Polylines",
                    data.get(
                        "polylines",
                        0,
                    ),
                )

            with c3:

                st.metric(
                    "Circles",
                    data.get(
                        "circles",
                        0,
                    ),
                )

            with c4:

                st.metric(
                    "Text",
                    data.get(
                        "texts",
                        0,
                    ),
                )

            st.subheader(
                "Layers"
            )

            st.json(
                data.get(
                    "layer_counts",
                    {},
                )
            )

            st.subheader(
                "Entity Types"
            )

            st.json(
                data.get(
                    "entity_counts",
                    {},
                )
            )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

elif page == "Architecture Detection":

    st.title(
        "🔍 Architecture Element Detection"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Please create/select a project first."
        )

    elif not st.session_state.architecture_files:

        st.warning(
            "Upload an architecture plan first."
        )

    else:

        latest_file = (
            st.session_state.architecture_files[-1]
        )

        if not isinstance(
            latest_file,
            dict,
        ):

            st.error(
                "Invalid architecture file data."
            )

        else:

            st.write(
                f"Current file: "
                f"**{latest_file.get('name', 'Unknown')}**"
            )

            saved_path = latest_file.get(
                "saved_path"
            )

            if not saved_path:

                st.warning(
                    "Automatic architecture detection "
                    "currently requires a DXF file."
                )

            elif not os.path.exists(
                saved_path
            ):

                st.error(
                    "Saved DXF file is no longer available. "
                    "Please upload the DXF again."
                )

            else:

                if st.button(
                    "Detect Architecture Elements",
                    key="detect_architecture_elements_build10",
                ):

                    result = (
                        detect_architecture_elements(
                            saved_path
                        )
                    )

                    # IMPORTANT:
                    # Detection result is stored in a
                    # DIFFERENT state key from uploader.
                    st.session_state.architecture_detection_result = (
                        result
                    )

                    st.session_state.architecture_detection = (
                        result
                    )

                    if result.get(
                        "success",
                        False,
                    ):

                        project[
                            "architecture_detected"
                        ] = True

                        st.success(
                            "Architecture detection completed."
                        )

                    else:

                        st.error(
                            result.get(
                                "error",
                                "Detection failed.",
                            )
                        )

            result = (
                st.session_state.architecture_detection
            )

            if isinstance(
                result,
                dict,
            ):

                c1, c2, c3, c4, c5 = (
                    st.columns(5)
                )

                with c1:

                    st.metric(
                        "Walls",
                        len(
                            result.get(
                                "walls",
                                [],
                            )
                        ),
                    )

                with c2:

                    st.metric(
                        "Doors",
                        len(
                            result.get(
                                "doors",
                                [],
                            )
                        ),
                    )

                with c3:

                    st.metric(
                        "Windows",
                        len(
                            result.get(
                                "windows",
                                [],
                            )
                        ),
                    )

                with c4:

                    st.metric(
                        "Stairs",
                        len(
                            result.get(
                                "stairs",
                                [],
                            )
                        ),
                    )

                with c5:

                    st.metric(
                        "Core/Lift",
                        len(
                            result.get(
                                "core_lift",
                                [],
                            )
                        ),
                    )

                if result.get(
                    "error"
                ):

                    st.error(
                        result.get(
                            "error"
                        )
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
            "Please create/select a project first."
        )

    else:

        st.write(
            f"Project: "
            f"**{project.get('name', 'Unnamed Project')}**"
        )

        if st.button(
            "Generate Structural Building Model",
            key="generate_structural_model_build10",
        ):

            model = build_structural_model()

            if model:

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

        model = (
            st.session_state.structural_model
        )

        if isinstance(
            model,
            dict,
        ):

            geometry = model.get(
                "geometry",
                {},
            )

            st.subheader(
                "Building Geometry"
            )

            c1, c2, c3 = st.columns(3)

            with c1:

                st.metric(
                    "Width",
                    f"{geometry.get('width', 0.0):.2f} m",
                )

            with c2:

                st.metric(
                    "Depth",
                    f"{geometry.get('depth', 0.0):.2f} m",
                )

            with c3:

                st.metric(
                    "Area",
                    f"{geometry.get('area', 0.0):.2f} m²",
                )

            st.subheader(
                "Structural Component Status"
            )

            st.json(
                model.get(
                    "status",
                    {},
                )
            )


# =========================================================
# GRID ENGINE
# =========================================================

elif page == "Grid Engine":

    st.title(
        "📏 Grid Engine"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Please create/select a project first."
        )

    elif not isinstance(
        st.session_state.structural_model,
        dict,
    ):

        st.warning(
            "Generate Structural Building Model first."
        )

    else:

        model = (
            st.session_state.structural_model
        )

        geometry = model.get(
            "geometry",
            {},
        )

        st.subheader(
            "Building Geometry"
        )

        c1, c2, c3 = st.columns(3)

        with c1:

            st.metric(
                "Width",
                f"{geometry.get('width', 0.0):.2f} m",
            )

        with c2:

            st.metric(
                "Depth",
                f"{geometry.get('depth', 0.0):.2f} m",
            )

        with c3:

            st.metric(
                "Area",
                f"{geometry.get('area', 0.0):.2f} m²",
            )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            x_spacing = st.number_input(
                "X Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="grid_x_spacing_build10_stable",
            )

        with col2:

            y_spacing = st.number_input(
                "Y Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="grid_y_spacing_build10_stable",
            )

        if st.button(
            "📏 Generate Grid",
            key="generate_grid_build10_stable",
        ):

            grid = build_grid_model(
                model,
                x_spacing,
                y_spacing,
            )

            st.session_state.grid_model = grid

            model.setdefault(
                "structural",
                {},
            )

            model[
                "structural"
            ][
                "grid"
            ] = grid.get(
                "intersections",
                [],
            )

            model.setdefault(
                "status",
                {},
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
                "Structural grid generated."
            )

        grid = (
            st.session_state.grid_model
        )

        if isinstance(
            grid,
            dict,
        ):

            summary = grid.get(
                "summary",
                {},
            )

            st.subheader(
                "Grid Summary"
            )

            c1, c2, c3 = st.columns(3)

            with c1:

                st.metric(
                    "X Grids",
                    summary.get(
                        "x_grid_count",
                        0,
                    ),
                )

            with c2:

                st.metric(
                    "Y Grids",
                    summary.get(
                        "y_grid_count",
                        0,
                    ),
                )

            with c3:

                st.metric(
                    "Intersections",
                    summary.get(
                        "intersection_count",
                        0,
                    ),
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
            "Please create/select a project first."
        )

    elif not isinstance(
        st.session_state.structural_model,
        dict,
    ):

        st.warning(
            "Generate Structural Building Model first."
        )

    elif not isinstance(
        st.session_state.grid_model,
        dict,
    ):

        st.warning(
            "Generate Grid first."
        )

    else:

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
            key="column_size_build10_stable",
        )

        skip_edge = st.checkbox(
            "Skip edge columns automatically",
            value=False,
            key="skip_edge_columns_build10_stable",
        )

        if st.button(
            "🏗️ Generate Column Proposal",
            key="generate_column_build10_stable",
        ):

            column_model = build_column_model(
                st.session_state.structural_model,
                st.session_state.grid_model,
                column_size,
                skip_edge,
            )

            st.session_state.column_model = (
                column_model
            )

            st.session_state.structural_model.setdefault(
                "structural",
                {},
            )

            st.session_state.structural_model[
                "structural"
            ][
                "columns"
            ] = column_model.get(
                "columns",
                [],
            )

            st.session_state.structural_model.setdefault(
                "status",
                {},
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
                "Column proposal generated."
            )

        model = (
            st.session_state.column_model
        )

        if isinstance(
            model,
            dict,
        ):

            summary = model.get(
                "summary",
                {},
            )

            c1, c2, c3, c4 = st.columns(4)

            with c1:

                st.metric(
                    "Total",
                    summary.get(
                        "total_columns",
                        0,
                    ),
                )

            with c2:

                st.metric(
                    "Corner",
                    summary.get(
                        "corner_columns",
                        0,
                    ),
                )

            with c3:

                st.metric(
                    "Edge",
                    summary.get(
                        "edge_columns",
                        0,
                    ),
                )

            with c4:

                st.metric(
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
        "🏗️ Intelligent Beam Engine"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Please create/select a project first."
        )

    elif not isinstance(
        st.session_state.grid_model,
        dict,
    ):

        st.warning(
            "Please generate Grid first."
        )

    elif not isinstance(
        st.session_state.column_model,
        dict,
    ):

        st.warning(
            "Please generate Column Proposal first."
        )

    else:

        st.success(
            "Grid + Column Proposal available."
        )

        st.subheader(
            "Beam Proposal Settings"
        )

        beam_size = st.selectbox(
            "Preliminary Beam Size",
            [
                "230 x 300 mm",
                "230 x 450 mm",
                "230 x 500 mm",
                "300 x 450 mm",
                "300 x 500 mm",
                "300 x 600 mm",
                "300 x 750 mm",
                "Engineer Defined",
            ],
            index=1,
            key="beam_size_build10_stable",
        )

        include_edge_beams = st.checkbox(
            "Include edge beams",
            value=True,
            key="include_edge_beams_build10_stable",
        )

        st.divider()

        if st.button(
            "🏗️ Generate Beam Proposal",
            key="generate_beam_build10_stable",
        ):

            beam_model = build_beam_model(
                st.session_state.grid_model,
                st.session_state.column_model,
                beam_size,
                include_edge_beams,
            )

            if beam_model is None:

                st.error(
                    "Unable to generate beam model."
                )

            else:

                st.session_state.beam_model = (
                    beam_model
                )

                st.session_state.structural_model.setdefault(
                    "structural",
                    {},
                )

                st.session_state.structural_model[
                    "structural"
                ][
                    "beams"
                ] = beam_model.get(
                    "beams",
                    [],
                )

                st.session_state.structural_model.setdefault(
                    "status",
                    {},
                )

                st.session_state.structural_model[
                    "status"
                ][
                    "beams"
                ] = "PROPOSED"

                project[
                    "beams_created"
                ] = True

                project[
                    "status"
                ] = (
                    "Beam Proposal Created"
                )

                st.success(
                    "Beam proposal generated successfully."
                )

        beam_model = (
            st.session_state.beam_model
        )

        if isinstance(
            beam_model,
            dict,
        ):

            summary = beam_model.get(
                "summary",
                {},
            )

            st.subheader(
                "Beam Summary"
            )

            c1, c2, c3, c4, c5 = (
                st.columns(5)
            )

            with c1:

                st.metric(
                    "Total Beams",
                    summary.get(
                        "total_beams",
                        0,
                    ),
                )

            with c2:

                st.metric(
                    "X-Direction",
                    summary.get(
                        "x_direction_beams",
                        0,
                    ),
                )

            with c3:

                st.metric(
                    "Y-Direction",
                    summary.get(
                        "y_direction_beams",
                        0,
                    ),
                )

            with c4:

                st.metric(
                    "Min Span",
                    f"{summary.get('minimum_span', 0.0):.2f} m",
                )

            with c5:

                st.metric(
                    "Max Span",
                    f"{summary.get('maximum_span', 0.0):.2f} m",
                )

            st.subheader(
                "Beam Schedule"
            )

            st.dataframe(
                beam_model.get(
                    "beams",
                    [],
                ),
                width="stretch",
            )

            st.warning(
                "IMPORTANT: This beam network is a "
                "preliminary connectivity proposal. "
                "Final beam size, reinforcement, "
                "continuity, openings and design must "
                "be verified through structural analysis "
                "and engineer approval."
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
            "Beam Engine",

        "BUILD 11":
            "Slab Engine - Pending",

        "BUILD 12":
            "Stair Engine - Pending",

        "BUILD 13":
            "Foundation Engine - Pending",
    }

    for build, name in status_table.items():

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
        "after the component engines."
    )

    modules = [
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

    for item in modules:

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
        "Beam Proposal",
        "Engineer Review",
        "Engineer Approval",
        "Final Structural Output",
    ]

    for index, step in enumerate(
        workflow,
        start=1,
    ):

        st.write(
            f"{index}. {step}"
        )

    st.divider()

    if isinstance(
        st.session_state.grid_model,
        dict,
    ):

        st.success(
            "Grid Proposal Available"
        )

    else:

        st.warning(
            "Grid Proposal not available."
        )

    if isinstance(
        st.session_state.column_model,
        dict,
    ):

        st.success(
            "Column Proposal Available"
        )

    else:

        st.warning(
            "Column Proposal not available."
        )

    if isinstance(
        st.session_state.beam_model,
        dict,
    ):

        st.success(
            "Beam Proposal Available"
        )

    else:

        st.warning(
            "Beam Proposal not available."
        )

    st.info(
        "Final engineer approval will be connected "
        "with the design/check engine."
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
    "RAZASTR BUILD 10 STABLE | "
    "Intelligent Beam Engine | "
    "AI Proposal → Engineer Review → Engineer Approval"
)
