import os
import math
import tempfile
from datetime import datetime

import streamlit as st

try:
    import ezdxf
except Exception:
    ezdxf = None


# =========================================================
# RAZASTR - BUILD 10 FINAL HARDENED
# Structural Engineering Automation
# =========================================================

APP_VERSION = "BUILD 10 FINAL"

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)


# =========================================================
# DEFAULT DATA
# =========================================================

DEFAULT_MATERIAL_DATA = {
    "concrete_grade": "M25",
    "rebar_grade": "Fe500D",
    "structural_steel_grade": "E250",
    "cement_type": "OPC",
    "concrete_unit_weight": 25.0,
}

DEFAULT_SOIL_DATA = {
    "soil_type": "Sandy Soil",
    "sbc": 150.0,
    "groundwater_depth": 5.0,
    "friction_angle": 30.0,
    "cohesion": 0.0,
    "foundation_type": "Isolated Footing",
}

DEFAULT_DXF_STATS = {
    "success": False,
    "filename": "",
    "path": "",
    "layers": [],
    "lines": 0,
    "polylines": 0,
    "circles": 0,
    "text": 0,
    "dimensions": 0,
    "entities": 0,
    "warnings": [],
    "error": "",
}


# =========================================================
# SESSION INITIALIZATION
# =========================================================

def init_state():

    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": dict(DEFAULT_MATERIAL_DATA),
        "soil_data": dict(DEFAULT_SOIL_DATA),

        "architecture_files": [],

        "dxf_analysis_result": None,
        "architecture_detection_result": None,

        "structural_model": None,
        "grid_model": None,
        "column_model": None,
        "beam_model": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():

    # -----------------------------------------------------
    # Projects
    # -----------------------------------------------------

    projects = st.session_state.get("projects", [])

    if not isinstance(projects, list):
        projects = []

    cleaned_projects = []

    for project in projects:

        if not isinstance(project, dict):
            continue

        project = dict(project)

        if not project.get("id"):
            project["id"] = make_project_id()

        project.setdefault("name", "Untitled Project")
        project.setdefault("client", "")
        project.setdefault("location", "")
        project.setdefault("building_type", "Residential")
        project.setdefault("floors", 1)
        project.setdefault("floor_height", 3.0)
        project.setdefault("status", "Created")

        project.setdefault("architecture_uploaded", False)
        project.setdefault("architecture_detected", False)
        project.setdefault("structural_model_created", False)
        project.setdefault("grid_created", False)
        project.setdefault("columns_created", False)
        project.setdefault("beams_created", False)

        cleaned_projects.append(project)

    st.session_state.projects = cleaned_projects

    # -----------------------------------------------------
    # Architecture files
    # -----------------------------------------------------

    files = st.session_state.get("architecture_files", [])

    if not isinstance(files, list):
        files = []

    cleaned_files = []

    for item in files:

        if isinstance(item, dict):
            cleaned_files.append(dict(item))

    st.session_state.architecture_files = cleaned_files

    # -----------------------------------------------------
    # Result dictionaries
    # -----------------------------------------------------

    result_keys = [
        "dxf_analysis_result",
        "architecture_detection_result",
        "structural_model",
        "grid_model",
        "column_model",
        "beam_model",
    ]

    for key in result_keys:

        value = st.session_state.get(key)

        if value is not None and not isinstance(value, dict):
            st.session_state[key] = None

    # -----------------------------------------------------
    # Remove legacy collision state
    # -----------------------------------------------------

    if "architecture_detection" in st.session_state:

        try:
            del st.session_state["architecture_detection"]
        except Exception:
            pass


init_state()
sanitize_state()


# =========================================================
# GENERAL HELPERS
# =========================================================

def make_project_id():
    return "P-" + datetime.now().strftime("%Y%m%d%H%M%S%f")


def now_string():
    return datetime.now().strftime("%d-%m-%Y %H:%M")


def get_current_project():

    project_id = st.session_state.get("current_project")

    if not project_id:
        return None

    projects = st.session_state.get("projects", [])

    if not isinstance(projects, list):
        return None

    for project in projects:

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

    project = {
        "id": make_project_id(),
        "name": str(name).strip() or "Untitled Project",
        "client": str(client).strip(),
        "location": str(location).strip(),
        "building_type": building_type,
        "floors": int(floors),
        "floor_height": float(floor_height),
        "created_at": now_string(),
        "status": "Created",

        "architecture_uploaded": False,
        "architecture_detected": False,
        "structural_model_created": False,
        "grid_created": False,
        "columns_created": False,
        "beams_created": False,
        "engineer_approved": False,
    }

    st.session_state.projects.append(project)

    st.session_state.current_project = project["id"]

    return project


def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    try:
        original_name = str(uploaded_file.name)

        suffix = os.path.splitext(original_name)[1]

        if not suffix:
            suffix = ".tmp"

        fd, path = tempfile.mkstemp(
            suffix=suffix
        )

        os.close(fd)

        with open(path, "wb") as file:

            file.write(
                uploaded_file.getbuffer()
            )

        return path

    except Exception:
        return None


def latest_architecture_file():

    files = st.session_state.get(
        "architecture_files",
        [],
    )

    if not isinstance(files, list):
        return None

    if not files:
        return None

    for item in reversed(files):

        if isinstance(item, dict):

            path = item.get("saved_path")

            if path:
                return item

    return None


# =========================================================
# GRID HELPERS
# =========================================================

def grid_label(index):

    """
    0  -> A
    1  -> B
    ...
    25 -> Z
    26 -> AA
    27 -> AB
    """

    try:
        n = int(index)

    except (TypeError, ValueError):
        n = 0

    if n < 0:
        n = 0

    result = ""

    while True:

        n, remainder = divmod(
            n,
            26,
        )

        result = (
            chr(65 + remainder)
            + result
        )

        if n == 0:
            break

        n -= 1

    return result


def create_grid_axis(
    start,
    end,
    spacing,
):

    try:
        start = float(start)
        end = float(end)
        spacing = float(spacing)

    except (TypeError, ValueError):
        return [0.0]

    if spacing <= 0:
        spacing = 5.0

    if end < start:
        start, end = end, start

    values = []

    current = start

    count = 0

    max_iterations = 1000

    while (
        current < end - 1e-9
        and count < max_iterations
    ):

        values.append(
            round(current, 3)
        )

        current += spacing
        count += 1

    if not values:

        values.append(
            round(start, 3)
        )

    if abs(values[-1] - end) > 1e-9:

        values.append(
            round(end, 3)
        )

    return values


# =========================================================
# DXF ANALYSIS
# =========================================================

def process_dxf(uploaded_file):

    result = dict(DEFAULT_DXF_STATS)

    if uploaded_file is None:

        result["error"] = (
            "No DXF file selected."
        )

        return result

    if ezdxf is None:

        result["error"] = (
            "ezdxf package is not installed."
        )

        return result

    path = save_uploaded_file(
        uploaded_file
    )

    if not path:

        result["error"] = (
            "DXF file could not be saved."
        )

        return result

    result["filename"] = str(
        uploaded_file.name
    )

    result["path"] = path

    try:

        doc = ezdxf.readfile(path)

        modelspace = doc.modelspace()

        layers = set()

        for entity in modelspace:

            try:

                layer = entity.dxf.layer

                if layer:
                    layers.add(str(layer))

            except Exception:
                pass

            dxftype = entity.dxftype()

            result["entities"] += 1

            if dxftype == "LINE":

                result["lines"] += 1

            elif dxftype in (
                "LWPOLYLINE",
                "POLYLINE",
            ):

                result["polylines"] += 1

            elif dxftype == "CIRCLE":

                result["circles"] += 1

            elif dxftype in (
                "TEXT",
                "MTEXT",
            ):

                result["text"] += 1

            elif dxftype in (
                "DIMENSION",
                "LEADER",
                "MULTILEADER",
            ):

                result["dimensions"] += 1

        result["layers"] = sorted(
            layers
        )

        result["success"] = True

    except Exception as error:

        result["success"] = False

        result["error"] = str(error)

        result["warnings"].append(
            "DXF contains data that could not be fully read."
        )

    return result


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(
    dxf_path,
):

    result = {
        "success": False,
        "walls": 0,
        "doors": 0,
        "windows": 0,
        "stairs": 0,
        "core": 0,
        "lift": 0,
        "rooms": 0,
        "layers": [],
        "warnings": [],
        "error": "",
    }

    if not dxf_path:

        result["error"] = (
            "DXF path not available."
        )

        return result

    if ezdxf is None:

        result["error"] = (
            "ezdxf package not installed."
        )

        return result

    try:

        doc = ezdxf.readfile(
            dxf_path
        )

        modelspace = doc.modelspace()

        layer_names = []

        for entity in modelspace:

            try:

                layer = str(
                    entity.dxf.layer
                ).lower()

            except Exception:

                layer = ""

            if layer:
                layer_names.append(layer)

        unique_layers = sorted(
            set(layer_names)
        )

        result["layers"] = unique_layers

        for layer in unique_layers:

            if any(
                word in layer
                for word in [
                    "wall",
                    "masonry",
                    "partition",
                ]
            ):
                result["walls"] += 1

            if any(
                word in layer
                for word in [
                    "door",
                    "dr",
                ]
            ):
                result["doors"] += 1

            if any(
                word in layer
                for word in [
                    "window",
                    "win",
                ]
            ):
                result["windows"] += 1

            if any(
                word in layer
                for word in [
                    "stair",
                    "stairs",
                ]
            ):
                result["stairs"] += 1

            if any(
                word in layer
                for word in [
                    "core",
                ]
            ):
                result["core"] += 1

            if any(
                word in layer
                for word in [
                    "lift",
                    "elevator",
                ]
            ):
                result["lift"] += 1

        result["success"] = True

    except Exception as error:

        result["error"] = str(error)

    return result


# =========================================================
# MODEL EXTENTS
# =========================================================

def get_model_extents(
    dxf_path,
):

    default = (
        0.0,
        20.0,
        0.0,
        15.0,
    )

    if not dxf_path:
        return default

    if ezdxf is None:
        return default

    try:

        doc = ezdxf.readfile(
            dxf_path
        )

        modelspace = doc.modelspace()

        xs = []
        ys = []

        for entity in modelspace:

            try:

                if entity.dxftype() == "LINE":

                    xs.extend(
                        [
                            float(
                                entity.dxf.start.x
                            ),
                            float(
                                entity.dxf.end.x
                            ),
                        ]
                    )

                    ys.extend(
                        [
                            float(
                                entity.dxf.start.y
                            ),
                            float(
                                entity.dxf.end.y
                            ),
                        ]
                    )

                elif entity.dxftype() == "CIRCLE":

                    center = entity.dxf.center

                    radius = float(
                        entity.dxf.radius
                    )

                    xs.extend(
                        [
                            center.x - radius,
                            center.x + radius,
                        ]
                    )

                    ys.extend(
                        [
                            center.y - radius,
                            center.y + radius,
                        ]
                    )

            except Exception:
                continue

        if not xs or not ys:
            return default

        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)

        if max_x <= min_x:
            max_x = min_x + 20.0

        if max_y <= min_y:
            max_y = min_y + 15.0

        return (
            min_x,
            max_x,
            min_y,
            max_y,
        )

    except Exception:

        return default


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def build_structural_model():

    project = get_current_project()

    if not isinstance(project, dict):

        return {
            "success": False,
            "error": "No current project selected.",
        }

    architecture = latest_architecture_file()

    dxf_path = None

    if isinstance(
        architecture,
        dict,
    ):

        dxf_path = architecture.get(
            "saved_path"
        )

    (
        min_x,
        max_x,
        min_y,
        max_y,
    ) = get_model_extents(
        dxf_path
    )

    width = max_x - min_x
    depth = max_y - min_y

    if width <= 0:
        width = 20.0

    if depth <= 0:
        depth = 15.0

    area = width * depth

    detection = st.session_state.get(
        "architecture_detection_result"
    )

    if not isinstance(
        detection,
        dict,
    ):

        detection = {}

    model = {
        "success": True,

        "project": {
            "id": project.get("id"),
            "name": project.get(
                "name",
                "Untitled Project",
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

        "geometry": {
            "min_x": min_x,
            "max_x": max_x,
            "min_y": min_y,
            "max_y": max_y,
            "width": round(width, 3),
            "depth": round(depth, 3),
            "area": round(area, 3),
        },

        "architecture": {
            "walls": detection.get(
                "walls",
                0,
            ),
            "doors": detection.get(
                "doors",
                0,
            ),
            "windows": detection.get(
                "windows",
                0,
            ),
            "stairs": detection.get(
                "stairs",
                0,
            ),
            "core": detection.get(
                "core",
                0,
            ),
            "lift": detection.get(
                "lift",
                0,
            ),
        },

        "grid": [],
        "columns": [],
        "beams": [],
        "slabs": [],
        "stairs": [],
        "foundations": [],

        "status": "Preliminary",
    }

    return model


# =========================================================
# GRID ENGINE
# =========================================================

def build_grid_model(
    structural_model,
    x_spacing=5.0,
    y_spacing=5.0,
):

    if not isinstance(
        structural_model,
        dict,
    ):

        return {
            "success": False,
            "error": (
                "Structural model "
                "is not available."
            ),
            "x_axes": [],
            "y_axes": [],
            "intersections": [],
            "summary": {
                "x_count": 0,
                "y_count": 0,
                "grid_count": 0,
            },
        }

    geometry = structural_model.get(
        "geometry",
        {},
    )

    if not isinstance(
        geometry,
        dict,
    ):

        geometry = {}

    try:

        min_x = float(
            geometry.get(
                "min_x",
                0.0,
            )
        )

        max_x = float(
            geometry.get(
                "max_x",
                20.0,
            )
        )

        min_y = float(
            geometry.get(
                "min_y",
                0.0,
            )
        )

        max_y = float(
            geometry.get(
                "max_y",
                15.0,
            )
        )

    except (
        TypeError,
        ValueError,
    ):

        min_x = 0.0
        max_x = 20.0
        min_y = 0.0
        max_y = 15.0

    if max_x <= min_x:
        max_x = min_x + 20.0

    if max_y <= min_y:
        max_y = min_y + 15.0

    try:
        x_spacing = float(
            x_spacing
        )
    except (
        TypeError,
        ValueError,
    ):
        x_spacing = 5.0

    try:
        y_spacing = float(
            y_spacing
        )
    except (
        TypeError,
        ValueError,
    ):
        y_spacing = 5.0

    if x_spacing <= 0:
        x_spacing = 5.0

    if y_spacing <= 0:
        y_spacing = 5.0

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

    x_axes = []

    for i, x in enumerate(
        x_values
    ):

        x_axes.append(
            {
                "index": i,
                "label": grid_label(i),
                "coordinate": round(
                    float(x),
                    3,
                ),
                "direction": "X",
            }
        )

    y_axes = []

    for i, y in enumerate(
        y_values
    ):

        y_axes.append(
            {
                "index": i,
                "label": str(i + 1),
                "coordinate": round(
                    float(y),
                    3,
                ),
                "direction": "Y",
            }
        )

    intersections = []

    for x_axis in x_axes:

        for y_axis in y_axes:

            grid_id = (
                f"{x_axis['label']}"
                f"{y_axis['label']}"
            )

            intersections.append(
                {
                    "grid_id": grid_id,
                    "label": grid_id,
                    "x": x_axis[
                        "coordinate"
                    ],
                    "y": y_axis[
                        "coordinate"
                    ],
                    "x_axis": x_axis[
                        "label"
                    ],
                    "y_axis": y_axis[
                        "label"
                    ],
                }
            )

    summary = {
        "x_count": len(x_axes),
        "y_count": len(y_axes),
        "grid_count": len(
            intersections
        ),
        "x_spacing": x_spacing,
        "y_spacing": y_spacing,
        "width": round(
            max_x - min_x,
            3,
        ),
        "depth": round(
            max_y - min_y,
            3,
        ),
    }

    return {
        "success": True,
        "x_axes": x_axes,
        "y_axes": y_axes,
        "intersections": intersections,
        "summary": summary,
        "geometry": {
            "min_x": min_x,
            "max_x": max_x,
            "min_y": min_y,
            "max_y": max_y,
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

    if (
        x_index in (0, x_count - 1)
        and
        y_index in (0, y_count - 1)
    ):
        return "Corner"

    if (
        x_index in (0, x_count - 1)
        or
        y_index in (0, y_count - 1)
    ):
        return "Edge"

    return "Interior"


def build_column_model(
    grid_model,
    column_size="300x300",
    skip_edge=False,
):

    if not isinstance(
        grid_model,
        dict,
    ):

        return {
            "success": False,
            "error": "Grid model unavailable.",
            "columns": [],
        }

    intersections = grid_model.get(
        "intersections",
        [],
    )

    x_axes = grid_model.get(
        "x_axes",
        [],
    )

    y_axes = grid_model.get(
        "y_axes",
        [],
    )

    if not isinstance(
        intersections,
        list,
    ):
        intersections = []

    if not isinstance(
        x_axes,
        list,
    ):
        x_axes = []

    if not isinstance(
        y_axes,
        list,
    ):
        y_axes = []

    x_count = len(x_axes)
    y_count = len(y_axes)

    columns = []

    for item in intersections:

        if not isinstance(
            item,
            dict,
        ):
            continue

        x_index = 0
        y_index = 0

        try:
            x_index = next(
                i
                for i, axis
                in enumerate(x_axes)
                if axis.get("label")
                == item.get("x_axis")
            )
        except StopIteration:
            pass

        try:
            y_index = next(
                i
                for i, axis
                in enumerate(y_axes)
                if axis.get("label")
                == item.get("y_axis")
            )
        except StopIteration:
            pass

        column_type = calculate_column_type(
            x_index,
            y_index,
            x_count,
            y_count,
        )

        if (
            skip_edge
            and column_type == "Edge"
        ):
            continue

        grid_id = item.get(
            "grid_id",
            "",
        )

        columns.append(
            {
                "column_id": (
                    f"C{len(columns) + 1}"
                ),
                "grid_id": grid_id,
                "x": item.get(
                    "x",
                    0.0,
                ),
                "y": item.get(
                    "y",
                    0.0,
                ),
                "column_type": column_type,
                "suggested_size": column_size,
                "levels": "All Floors",
                "status": "Preliminary",
            }
        )

    return {
        "success": True,
        "columns": columns,
        "summary": {
            "total": len(columns),
            "size": column_size,
        },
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
    beam_size="230x450",
    include_edge_beams=True,
):

    if not isinstance(
        grid_model,
        dict,
    ):

        return {
            "success": False,
            "error": "Grid model unavailable.",
            "beams": [],
        }

    if not isinstance(
        column_model,
        dict,
    ):

        return {
            "success": False,
            "error": "Column model unavailable.",
            "beams": [],
        }

    lookup = get_column_lookup(
        column_model
    )

    x_axes = grid_model.get(
        "x_axes",
        [],
    )

    y_axes = grid_model.get(
        "y_axes",
        [],
    )

    beams = []

    def add_beam(
        start_col,
        end_col,
        direction,
    ):

        if not isinstance(
            start_col,
            dict,
        ):
            return

        if not isinstance(
            end_col,
            dict,
        ):
            return

        dx = float(
            end_col.get("x", 0.0)
        ) - float(
            start_col.get("x", 0.0)
        )

        dy = float(
            end_col.get("y", 0.0)
        ) - float(
            start_col.get("y", 0.0)
        )

        span = math.sqrt(
            dx * dx + dy * dy
        )

        if span <= 0:
            return

        if (
            not include_edge_beams
            and (
                start_col.get(
                    "column_type"
                ) == "Edge"
                or
                end_col.get(
                    "column_type"
                ) == "Edge"
            )
        ):
            return

        beams.append(
            {
                "beam_id": (
                    f"B{len(beams) + 1}"
                ),
                "start_column": start_col.get(
                    "column_id"
                ),
                "end_column": end_col.get(
                    "column_id"
                ),
                "start_grid": start_col.get(
                    "grid_id"
                ),
                "end_grid": end_col.get(
                    "grid_id"
                ),
                "start_x": start_col.get(
                    "x",
                    0.0,
                ),
                "start_y": start_col.get(
                    "y",
                    0.0,
                ),
                "end_x": end_col.get(
                    "x",
                    0.0,
                ),
                "end_y": end_col.get(
                    "y",
                    0.0,
                ),
                "span": round(
                    span,
                    3,
                ),
                "direction": direction,
                "beam_type": (
                    "Main Beam"
                    if span >= 4.0
                    else "Secondary Beam"
                ),
                "suggested_size": beam_size,
                "levels": "All Floors",
                "status": "Preliminary",
            }
        )

    # -----------------------------------------------------
    # X direction
    # -----------------------------------------------------

    for y_axis in y_axes:

        y_label = y_axis.get(
            "label"
        )

        for i in range(
            len(x_axes) - 1
        ):

            x1 = x_axes[i].get(
                "label"
            )

            x2 = x_axes[i + 1].get(
                "label"
            )

            c1 = lookup.get(
                f"{x1}{y_label}"
            )

            c2 = lookup.get(
                f"{x2}{y_label}"
            )

            if c1 and c2:

                add_beam(
                    c1,
                    c2,
                    "X",
                )

    # -----------------------------------------------------
    # Y direction
    # -----------------------------------------------------

    for x_axis in x_axes:

        x_label = x_axis.get(
            "label"
        )

        for i in range(
            len(y_axes) - 1
        ):

            y1 = y_axes[i].get(
                "label"
            )

            y2 = y_axes[i + 1].get(
                "label"
            )

            c1 = lookup.get(
                f"{x_label}{y1}"
            )

            c2 = lookup.get(
                f"{x_label}{y2}"
            )

            if c1 and c2:

                add_beam(
                    c1,
                    c2,
                    "Y",
                )

    spans = [
        beam.get(
            "span",
            0.0,
        )
        for beam in beams
    ]

    return {
        "success": True,
        "beams": beams,
        "summary": {
            "total": len(beams),
            "x_beams": sum(
                1
                for beam in beams
                if beam.get(
                    "direction"
                ) == "X"
            ),
            "y_beams": sum(
                1
                for beam in beams
                if beam.get(
                    "direction"
                ) == "Y"
            ),
            "min_span": (
                round(
                    min(spans),
                    3,
                )
                if spans
                else 0.0
            ),
            "max_span": (
                round(
                    max(spans),
                    3,
                )
                if spans
                else 0.0
            ),
            "average_span": (
                round(
                    sum(spans)
                    / len(spans),
                    3,
                )
                if spans
                else 0.0
            ),
            "size": beam_size,
        },
    }


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(
    APP_VERSION
)

st.sidebar.markdown(
    "---"
)

pages = [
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
]

page = st.sidebar.selectbox(
    "Navigation",
    pages,
    key="build10_navigation",
)

st.sidebar.markdown(
    "---"
)

current_project = get_current_project()

if isinstance(
    current_project,
    dict,
):

    st.sidebar.info(
        "Current Project\n\n"
        + str(
            current_project.get(
                "name",
                "Untitled",
            )
        )
    )

else:

    st.sidebar.warning(
        "No Project Selected"
    )

st.sidebar.markdown(
    "---"
)

if st.sidebar.button(
    "🔄 Reset RAZASTR Session",
    key="build10_reset_session",
):

    st.session_state.clear()

    st.rerun()


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.title(
        "🏗️ RAZASTR"
    )

    st.subheader(
        "Structural Engineering Automation Platform"
    )

    st.write(
        "Architecture → Structural Model → "
        "Grid → Column → Beam → Design → "
        "Engineer Review → Drawings"
    )

    projects = st.session_state.get(
        "projects",
        [],
    )

    project_count = len(
        projects
    )

    architecture = (
        1
        if st.session_state.get(
            "dxf_analysis_result"
        )
        else 0
    )

    grid = st.session_state.get(
        "grid_model"
    )

    columns = st.session_state.get(
        "column_model"
    )

    beams = st.session_state.get(
        "beam_model"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Projects",
        project_count,
    )

    c2.metric(
        "Architecture",
        "READY"
        if architecture
        else "PENDING",
    )

    c3.metric(
        "Grid",
        "READY"
        if isinstance(
            grid,
            dict,
        )
        and grid.get("success")
        else "PENDING",
    )

    c4.metric(
        "Structural",
        "READY"
        if isinstance(
            beams,
            dict,
        )
        and beams.get("success")
        else "PENDING",
    )

    st.markdown(
        "### Workflow"
    )

    st.write(
        "1. Create Project"
    )

    st.write(
        "2. Upload Architecture Plan / DXF"
    )

    st.write(
        "3. Analyse Architecture"
    )

    st.write(
        "4. Build Structural Model"
    )

    st.write(
        "5. Generate Grid"
    )

    st.write(
        "6. Generate Columns"
    )

    st.write(
        "7. Generate Beams"
    )

    st.write(
        "8. Structural Design & Checks"
    )

    st.write(
        "9. Engineer Review"
    )

    st.write(
        "10. Final Drawings / Reports"
    )


# =========================================================
# NEW PROJECT
# =========================================================

elif page == "New Project":

    st.title(
        "🆕 New Project"
    )

    with st.form(
        "build10_new_project_form"
    ):

        name = st.text_input(
            "Project Name",
            key="build10_project_name",
        )

        client = st.text_input(
            "Client Name",
            key="build10_client_name",
        )

        location = st.text_input(
            "Project Location",
            key="build10_project_location",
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
            key="build10_building_type",
        )

        floors = st.number_input(
            "Number of Floors",
            min_value=1,
            max_value=100,
            value=1,
            step=1,
            key="build10_floor_count",
        )

        floor_height = st.number_input(
            "Typical Floor Height (m)",
            min_value=2.0,
            max_value=10.0,
            value=3.0,
            step=0.1,
            key="build10_floor_height",
        )

        submitted = st.form_submit_button(
            "Create Project",
            type="primary",
        )

    if submitted:

        project = create_project(
            name,
            client,
            location,
            building_type,
            floors,
            floor_height,
        )

        st.success(
            "Project created successfully: "
            + project["name"]
        )


# =========================================================
# PROJECTS
# =========================================================

elif page == "Projects":

    st.title(
        "📁 Projects"
    )

    projects = st.session_state.get(
        "projects",
        [],
    )

    if not projects:

        st.info(
            "No projects created yet."
        )

    else:

        options = []

        for project in projects:

            if isinstance(
                project,
                dict,
            ):

                project_id = project.get(
                    "id"
                )

                if project_id:
                    options.append(
                        project_id
                    )

        if options:

            selected = st.selectbox(
                "Select Project",
                options,
                key="build10_project_selector",
                format_func=lambda pid: next(
                    (
                        p.get(
                            "name",
                            pid,
                        )
                        for p in projects
                        if isinstance(
                            p,
                            dict,
                        )
                        and p.get(
                            "id"
                        ) == pid
                    ),
                    pid,
                ),
            )

            st.session_state.current_project = selected

        current = get_current_project()

        if isinstance(
            current,
            dict,
        ):

            st.markdown(
                "### Project Details"
            )

            st.write(
                "Project ID:",
                current.get(
                    "id",
                    "",
                ),
            )

            st.write(
                "Project:",
                current.get(
                    "name",
                    "",
                ),
            )

            st.write(
                "Client:",
                current.get(
                    "client",
                    "",
                ),
            )

            st.write(
                "Location:",
                current.get(
                    "location",
                    "",
                ),
            )

            st.write(
                "Building Type:",
                current.get(
                    "building_type",
                    "",
                ),
            )

            st.write(
                "Floors:",
                current.get(
                    "floors",
                    1,
                ),
            )

            st.write(
                "Status:",
                current.get(
                    "status",
                    "",
                ),
            )


# =========================================================
# MATERIAL DATABASE
# =========================================================

elif page == "Material Database":

    st.title(
        "🧱 Material Database"
    )

    material = st.session_state.material_data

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
        ].index(
            material.get(
                "concrete_grade",
                "M25",
            )
        ),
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
        ].index(
            material.get(
                "rebar_grade",
                "Fe500D",
            )
        ),
        key="build10_rebar_grade",
    )

    steel = st.selectbox(
        "Structural Steel Grade",
        [
            "E250",
            "E350",
            "E410",
            "Other",
        ],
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
        key="build10_cement_type",
    )

    unit_weight = st.number_input(
        "Concrete Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=float(
            material.get(
                "concrete_unit_weight",
                25.0,
            )
        ),
        step=0.5,
        key="build10_concrete_unit_weight",
    )

    if st.button(
        "Save Material Data",
        key="build10_save_material",
        type="primary",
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

    st.title(
        "🌍 Soil & Foundation"
    )

    soil = st.session_state.soil_data

    soil_type = st.selectbox(
        "Soil Type",
        [
            "Sandy Soil",
            "Clayey Soil",
            "Silty Soil",
            "Gravel",
            "Rock",
            "Mixed Soil",
        ],
        key="build10_soil_type",
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=float(
            soil.get(
                "sbc",
                150.0,
            )
        ),
        step=5.0,
        key="build10_sbc",
    )

    gw = st.number_input(
        "Groundwater Depth (m)",
        min_value=0.0,
        max_value=100.0,
        value=float(
            soil.get(
                "groundwater_depth",
                5.0,
            )
        ),
        step=0.5,
        key="build10_groundwater",
    )

    phi = st.number_input(
        "Friction Angle φ (degree)",
        min_value=0.0,
        max_value=50.0,
        value=float(
            soil.get(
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
            soil.get(
                "cohesion",
                0.0,
            )
        ),
        step=5.0,
        key="build10_cohesion",
    )

    foundation = st.selectbox(
        "Foundation Type",
        [
            "Isolated Footing",
            "Combined Footing",
            "Strip Footing",
            "Raft Foundation",
            "Pile Foundation",
        ],
        key="build10_foundation_type",
    )

    if st.button(
        "Save Soil Data",
        key="build10_save_soil",
        type="primary",
    ):

        st.session_state.soil_data = {
            "soil_type": soil_type,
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

    st.title(
        "📐 Architecture Plan Upload"
    )

    current = get_current_project()

    if not current:

        st.warning(
            "First create/select a project."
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

            filename = str(
                uploaded.name
            )

            file_size = int(
                uploaded.size
            )

            already_exists = any(
                isinstance(item, dict)
                and item.get(
                    "name"
                ) == filename
                and item.get(
                    "size"
                ) == file_size
                for item
                in st.session_state.architecture_files
            )

            if not already_exists:

                saved_path = save_uploaded_file(
                    uploaded
                )

                metadata = {
                    "name": filename,
                    "size": file_size,
                    "type": uploaded.type,
                    "extension": os.path.splitext(
                        filename
                    )[1].lower(),
                    "uploaded_at": now_string(),
                    "saved_path": saved_path,
                }

                st.session_state.architecture_files.append(
                    metadata
                )

                current[
                    "architecture_uploaded"
                ] = True

                current["status"] = (
                    "Architecture Uploaded"
                )

                st.success(
                    "Architecture plan uploaded successfully."
                )

            else:

                st.info(
                    "This file is already uploaded."
                )

            if uploaded.type and uploaded.type.startswith(
                "image/"
            ):

                st.image(
                    uploaded,
                    caption=filename,
                    width="stretch",
                )

        st.markdown(
            "### Uploaded Files"
        )

        for item in st.session_state.architecture_files:

            if isinstance(
                item,
                dict,
            ):

                st.write(
                    f"📄 {item.get('name', 'Unknown')} "
                    f"— {item.get('extension', '')}"
                )


# =========================================================
# DXF PROCESSING
# =========================================================

elif page == "DXF Processing":

    st.title(
        "📊 DXF Processing"
    )

    uploaded = st.file_uploader(
        "Upload DXF for Analysis",
        type=["dxf"],
        key="build10_dxf_processor_uploader",
    )

    if uploaded is not None:

        if st.button(
            "Process DXF",
            key="build10_process_dxf",
            type="primary",
        ):

            result = process_dxf(
                uploaded
            )

            st.session_state.dxf_analysis_result = result

            if result.get(
                "success",
                False,
            ):

                st.success(
                    "DXF processed successfully."
                )

            else:

                st.error(
                    result.get(
                        "error",
                        "DXF processing failed.",
                    )
                )

    data = st.session_state.get(
        "dxf_analysis_result"
    )

    if isinstance(
        data,
        dict,
    ):

        st.markdown(
            "### DXF Analysis"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Lines",
            data.get(
                "lines",
                0,
            ),
        )

        c2.metric(
            "Polylines",
            data.get(
                "polylines",
                0,
            ),
        )

        c3.metric(
            "Circles",
            data.get(
                "circles",
                0,
            ),
        )

        c4.metric(
            "Text",
            data.get(
                "text",
                0,
            ),
        )

        st.write(
            "Entities:",
            data.get(
                "entities",
                0,
            ),
        )

        st.write(
            "Dimensions:",
            data.get(
                "dimensions",
                0,
            ),
        )

        st.write(
            "Layers:",
            data.get(
                "layers",
                [],
            ),
        )

        warnings = data.get(
            "warnings",
            [],
        )

        if warnings:

            for warning in warnings:

                st.warning(
                    warning
                )


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

elif page == "Architecture Detection":

    st.title(
        "🔎 Architecture Element Detection"
    )

    latest = latest_architecture_file()

    if not latest:

        st.warning(
            "Upload a DXF first."
        )

    else:

        st.write(
            "File:",
            latest.get(
                "name",
                "",
            ),
        )

        if st.button(
            "Detect Architecture",
            key="build10_detect_architecture",
            type="primary",
        ):

            result = detect_architecture_elements(
                latest.get(
                    "saved_path"
                )
            )

            st.session_state.architecture_detection_result = result

            project = get_current_project()

            if isinstance(
                project,
                dict,
            ):

                project[
                    "architecture_detected"
                ] = result.get(
                    "success",
                    False,
                )

            if result.get(
                "success",
                False,
            ):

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

    detection = st.session_state.get(
        "architecture_detection_result"
    )

    if isinstance(
        detection,
        dict,
    ):

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Walls",
            detection.get(
                "walls",
                0,
            ),
        )

        c2.metric(
            "Doors",
            detection.get(
                "doors",
                0,
            ),
        )

        c3.metric(
            "Windows",
            detection.get(
                "windows",
                0,
            ),
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Stairs",
            detection.get(
                "stairs",
                0,
            ),
        )

        c5.metric(
            "Core",
            detection.get(
                "core",
                0,
            ),
        )

        c6.metric(
            "Lift",
            detection.get(
                "lift",
                0,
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

    if not project:

        st.warning(
            "Create/select a project first."
        )

    else:

        if st.button(
            "Build Structural Model",
            key="build10_build_structural_model",
            type="primary",
        ):

            model = build_structural_model()

            if model.get(
                "success",
                False,
            ):

                st.session_state.structural_model = model

                project[
                    "structural_model_created"
                ] = True

                project["status"] = (
                    "Structural Model Created"
                )

                st.success(
                    "Structural model generated."
                )

            else:

                st.error(
                    model.get(
                        "error",
                        "Structural model failed.",
                    )
                )

        model = st.session_state.get(
            "structural_model"
        )

        if isinstance(
            model,
            dict,
        ):

            geometry = model.get(
                "geometry",
                {},
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Width",
                f"{geometry.get('width', 0)} m",
            )

            c2.metric(
                "Depth",
                f"{geometry.get('depth', 0)} m",
            )

            c3.metric(
                "Area",
                f"{geometry.get('area', 0)} m²",
            )

            st.markdown(
                "### Architecture Candidates"
            )

            st.json(
                model.get(
                    "architecture",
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

    structural_model = st.session_state.get(
        "structural_model"
    )

    if not isinstance(
        structural_model,
        dict,
    ):

        st.warning(
            "First generate Structural Building Model."
        )

    else:

        col1, col2 = st.columns(2)

        with col1:

            x_spacing = st.number_input(
                "X Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="build10_grid_x_spacing",
            )

        with col2:

            y_spacing = st.number_input(
                "Y Grid Spacing (m)",
                min_value=1.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="build10_grid_y_spacing",
            )

        if st.button(
            "Generate Grid",
            key="build10_generate_grid",
            type="primary",
        ):

            grid = build_grid_model(
                structural_model,
                x_spacing,
                y_spacing,
            )

            if grid.get(
                "success",
                False,
            ):

                st.session_state.grid_model = grid

                project = get_current_project()

                if isinstance(
                    project,
                    dict,
                ):

                    project[
                        "grid_created"
                    ] = True

                    project["status"] = (
                        "Grid Generated"
                    )

                st.success(
                    "Grid generated successfully."
                )

            else:

                st.error(
                    grid.get(
                        "error",
                        "Grid generation failed.",
                    )
                )

        grid = st.session_state.get(
            "grid_model"
        )

        if isinstance(
            grid,
            dict,
        ) and grid.get(
            "success",
            False,
        ):

            summary = grid.get(
                "summary",
                {},
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "X Axes",
                summary.get(
                    "x_count",
                    0,
                ),
            )

            c2.metric(
                "Y Axes",
                summary.get(
                    "y_count",
                    0,
                ),
            )

            c3.metric(
                "Intersections",
                summary.get(
                    "grid_count",
                    0,
                ),
            )

            st.markdown(
                "### X Grid Axes"
            )

            st.dataframe(
                grid.get(
                    "x_axes",
                    [],
                ),
                width="stretch",
            )

            st.markdown(
                "### Y Grid Axes"
            )

            st.dataframe(
                grid.get(
                    "y_axes",
                    [],
                ),
                width="stretch",
            )

            st.markdown(
                "### Grid Intersections"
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
        "🧱 Column Engine"
    )

    grid = st.session_state.get(
        "grid_model"
    )

    if not isinstance(
        grid,
        dict,
    ):

        st.warning(
            "First generate Grid."
        )

    else:

        column_size = st.selectbox(
            "Column Size",
            [
                "230x230",
                "300x300",
                "300x450",
                "300x600",
                "450x450",
                "450x600",
                "600x600",
                "Engineer Defined",
            ],
            index=1,
            key="build10_column_size",
        )

        skip_edge = st.checkbox(
            "Skip Edge Columns",
            value=False,
            key="build10_skip_edge_columns",
        )

        if st.button(
            "Generate Columns",
            key="build10_generate_columns",
            type="primary",
        ):

            columns = build_column_model(
                grid,
                column_size,
                skip_edge,
            )

            if columns.get(
                "success",
                False,
            ):

                st.session_state.column_model = columns

                project = get_current_project()

                if isinstance(
                    project,
                    dict,
                ):

                    project[
                        "columns_created"
                    ] = True

                    project["status"] = (
                        "Columns Generated"
                    )

                st.success(
                    "Column layout generated."
                )

            else:

                st.error(
                    columns.get(
                        "error",
                        "Column generation failed.",
                    )
                )

        columns = st.session_state.get(
            "column_model"
        )

        if isinstance(
            columns,
            dict,
        ):

            st.metric(
                "Total Columns",
                columns.get(
                    "summary",
                    {},
                ).get(
                    "total",
                    0,
                ),
            )

            st.dataframe(
                columns.get(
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

    grid = st.session_state.get(
        "grid_model"
    )

    columns = st.session_state.get(
        "column_model"
    )

    if not isinstance(
        grid,
        dict,
    ):

        st.warning(
            "First generate Grid."
        )

    elif not isinstance(
        columns,
        dict,
    ):

        st.warning(
            "First generate Columns."
        )

    else:

        beam_size = st.selectbox(
            "Beam Size",
            [
                "230x300",
                "230x450",
                "230x500",
                "300x450",
                "300x500",
                "300x600",
                "300x750",
                "Engineer Defined",
            ],
            index=1,
            key="build10_beam_size",
        )

        include_edge = st.checkbox(
            "Include Edge Beams",
            value=True,
            key="build10_include_edge_beams",
        )

        if st.button(
            "Generate Beams",
            key="build10_generate_beams",
            type="primary",
        ):

            beams = build_beam_model(
                grid,
                columns,
                beam_size,
                include_edge,
            )

            if beams.get(
                "success",
                False,
            ):

                st.session_state.beam_model = beams

                project = get_current_project()

                if isinstance(
                    project,
                    dict,
                ):

                    project[
                        "beams_created"
                    ] = True

                    project["status"] = (
                        "Beams Generated"
                    )

                st.success(
                    "Beam layout generated."
                )

            else:

                st.error(
                    beams.get(
                        "error",
                        "Beam generation failed.",
                    )
                )

        beams = st.session_state.get(
            "beam_model"
        )

        if isinstance(
            beams,
            dict,
        ):

            summary = beams.get(
                "summary",
                {},
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Total Beams",
                summary.get(
                    "total",
                    0,
                ),
            )

            c2.metric(
                "X Beams",
                summary.get(
                    "x_beams",
                    0,
                ),
            )

            c3.metric(
                "Y Beams",
                summary.get(
                    "y_beams",
                    0,
                ),
            )

            c4.metric(
                "Max Span",
                f"{summary.get('max_span', 0)} m",
            )

            st.dataframe(
                beams.get(
                    "beams",
                    [],
                ),
                width="stretch",
            )


# =========================================================
# STRUCTURAL DESIGN
# =========================================================

elif page == "Structural Design":

    st.title(
        "📐 Structural Design"
    )

    model = st.session_state.get(
        "structural_model"
    )

    grid = st.session_state.get(
        "grid_model"
    )

    columns = st.session_state.get(
        "column_model"
    )

    beams = st.session_state.get(
        "beam_model"
    )

    if not isinstance(
        model,
        dict,
    ):

        st.warning(
            "Structural model not generated."
        )

    else:

        st.success(
            "Structural design framework ready."
        )

        st.write(
            "Current BUILD 10 scope:"
        )

        st.write(
            "✓ Structural Building Model"
        )

        st.write(
            "✓ Grid Engine"
        )

        st.write(
            "✓ Column Engine"
        )

        st.write(
            "✓ Intelligent Beam Engine"
        )

        st.write(
            "→ RCC / Steel / Foundation "
            "detailed design will be built "
            "in subsequent modules."
        )

        if isinstance(
            grid,
            dict,
        ):
            st.write(
                "Grid:",
                grid.get(
                    "summary",
                    {},
                ),
            )

        if isinstance(
            columns,
            dict,
        ):
            st.write(
                "Columns:",
                columns.get(
                    "summary",
                    {},
                ),
            )

        if isinstance(
            beams,
            dict,
        ):
            st.write(
                "Beams:",
                beams.get(
                    "summary",
                    {},
                ),
            )


# =========================================================
# CALCULATIONS
# =========================================================

elif page == "Calculations":

    st.title(
        "🧮 Calculations"
    )

    st.info(
        "BUILD 10 calculation engine "
        "framework is active."
    )

    material = st.session_state.get(
        "material_data",
        {},
    )

    soil = st.session_state.get(
        "soil_data",
        {},
    )

    st.markdown(
        "### Material Inputs"
    )

    st.json(
        material
    )

    st.markdown(
        "### Soil Inputs"
    )

    st.json(
        soil
    )

    st.markdown(
        "### Current Structural Models"
    )

    st.write(
        "Grid:",
        "READY"
        if isinstance(
            st.session_state.get(
                "grid_model"
            ),
            dict,
        )
        else "PENDING",
    )

    st.write(
        "Columns:",
        "READY"
        if isinstance(
            st.session_state.get(
                "column_model"
            ),
            dict,
        )
        else "PENDING",
    )

    st.write(
        "Beams:",
        "READY"
        if isinstance(
            st.session_state.get(
                "beam_model"
            ),
            dict,
        )
        else "PENDING",
    )


# =========================================================
# ENGINEER REVIEW
# =========================================================

elif page == "Engineer Review":

    st.title(
        "👷 Engineer Review"
    )

    project = get_current_project()

    if not project:

        st.warning(
            "Select a project first."
        )

    else:

        st.markdown(
            "### Review Status"
        )

        dxf_data = st.session_state.get(
            "dxf_analysis_result"
        )

        if isinstance(
            dxf_data,
            dict,
        ):

            st.write(
                "DXF Lines:",
                dxf_data.get(
                    "lines",
                    0,
                ),
            )

            st.write(
                "DXF Polylines:",
                dxf_data.get(
                    "polylines",
                    0,
                ),
            )

            st.write(
                "DXF Entities:",
                dxf_data.get(
                    "entities",
                    0,
                ),
            )

        grid = st.session_state.get(
            "grid_model"
        )

        columns = st.session_state.get(
            "column_model"
        )

        beams = st.session_state.get(
            "beam_model"
        )

        checks = {
            "Architecture Uploaded":
                bool(
                    project.get(
                        "architecture_uploaded",
                        False,
                    )
                ),

            "Architecture Detected":
                bool(
                    project.get(
                        "architecture_detected",
                        False,
                    )
                ),

            "Structural Model":
                isinstance(
                    st.session_state.get(
                        "structural_model"
                    ),
                    dict,
                ),

            "Grid":
                isinstance(
                    grid,
                    dict,
                )
                and grid.get(
                    "success",
                    False,
                ),

            "Columns":
                isinstance(
                    columns,
                    dict,
                )
                and columns.get(
                    "success",
                    False,
                ),

            "Beams":
                isinstance(
                    beams,
                    dict,
                )
                and beams.get(
                    "success",
                    False,
                ),
        }

        for name, status in checks.items():

            if status:

                st.success(
                    "✓ " + name
                )

            else:

                st.warning(
                    "○ " + name
                )

        all_ready = all(
            checks.values()
        )

        if all_ready:

            st.success(
                "All BUILD 10 preliminary "
                "structural workflow stages are ready."
            )

            if st.button(
                "Approve Preliminary Model",
                key="build10_engineer_approve",
                type="primary",
            ):

                project[
                    "engineer_approved"
                ] = True

                project["status"] = (
                    "Engineer Approved"
                )

                st.success(
                    "Preliminary structural model approved."
                )

        else:

            st.info(
                "Complete all preliminary "
                "workflow stages before approval."
            )


# =========================================================
# REPORTS & DRAWINGS
# =========================================================

elif page == "Reports & Drawings":

    st.title(
        "📄 Reports & Drawings"
    )

    project = get_current_project()

    grid = st.session_state.get(
        "grid_model"
    )

    columns = st.session_state.get(
        "column_model"
    )

    beams = st.session_state.get(
        "beam_model"
    )

    if not project:

        st.warning(
            "Select a project first."
        )

    else:

        st.markdown(
            "### Project Summary"
        )

        st.write(
            "Project:",
            project.get(
                "name",
                "",
            ),
        )

        st.write(
            "Client:",
            project.get(
                "client",
                "",
            ),
        )

        st.write(
            "Location:",
            project.get(
                "location",
                "",
            ),
        )

        st.write(
            "Status:",
            project.get(
                "status",
                "",
            ),
        )

        st.markdown(
            "### Drawing Generation Status"
        )

        st.write(
            "Grid Drawing:",
            "READY"
            if isinstance(
                grid,
                dict,
            )
            else "PENDING",
        )

        st.write(
            "Column Layout:",
            "READY"
            if isinstance(
                columns,
                dict,
            )
            else "PENDING",
        )

        st.write(
            "Beam Layout:",
            "READY"
            if isinstance(
                beams,
                dict,
            )
            else "PENDING",
        )

        st.info(
            "Final DXF/PDF/BBS/BOQ drawing "
            "export engine will be connected "
            "after the structural design "
            "and checking modules."
        )


# =========================================================
# FOOTER
# =========================================================

st.sidebar.markdown(
    "---"
)

st.sidebar.caption(
    "RAZASTR | "
    + APP_VERSION
)
