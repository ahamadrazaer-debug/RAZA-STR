import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR - BUILD 13
# FOUNDATION ENGINE
# FINAL HARDENED VERSION
# =========================================================

APP_VERSION = "BUILD 13 - FOUNDATION ENGINE"

try:
    import ezdxf
except Exception:
    ezdxf = None


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# DEFAULT DATA
# =========================================================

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
# STATE INITIALIZATION
# =========================================================

def init_state():

    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": DEFAULT_MATERIAL_DATA.copy(),
        "soil_data": DEFAULT_SOIL_DATA.copy(),
        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),

        "architecture_files": [],

        "dxf_analysis_result": None,
        "architecture_detection_result": None,

        "structural_model": None,
        "grid_model": None,
        "column_model": None,
        "beam_model": None,

        "design_model": None,
        "load_model": None,
        "slab_model": None,
        "beam_design_model": None,
        "column_design_model": None,
        "stair_model": None,

        "foundation_model": None,

        "engineer_review": [],

        "app_initialized": True,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            if isinstance(value, dict):
                st.session_state[key] = value.copy()
            elif isinstance(value, list):
                st.session_state[key] = list(value)
            else:
                st.session_state[key] = value


# =========================================================
# STATE SANITIZATION
# =========================================================

def sanitize_state():

    # -----------------------------------------------------
    # Projects
    # -----------------------------------------------------

    projects = st.session_state.get("projects", [])

    if not isinstance(projects, list):
        projects = []

    clean_projects = []

    for project in projects:

        if not isinstance(project, dict):
            continue

        # Legacy project without ID
        if not project.get("id"):
            project["id"] = make_project_id(
                project.get("name", "Project")
            )

        project.setdefault("name", "Untitled Project")
        project.setdefault("client", "")
        project.setdefault("location", "")
        project.setdefault("building_type", "Residential")
        project.setdefault("floors", 1)
        project.setdefault("floor_height", 3.0)
        project.setdefault("status", "Project Created")

        project.setdefault("architecture_uploaded", False)
        project.setdefault("architecture_detected", False)
        project.setdefault("structural_model_created", False)
        project.setdefault("grid_created", False)
        project.setdefault("columns_created", False)
        project.setdefault("beams_created", False)
        project.setdefault("stair_created", False)
        project.setdefault("foundation_created", False)

        clean_projects.append(project)

    st.session_state.projects = clean_projects

    # -----------------------------------------------------
    # Current project
    # -----------------------------------------------------

    current_project = st.session_state.get("current_project")

    if current_project is not None:
        if not isinstance(current_project, str):
            st.session_state.current_project = None

    # -----------------------------------------------------
    # Architecture files
    # -----------------------------------------------------

    files = st.session_state.get("architecture_files", [])

    if not isinstance(files, list):
        files = []

    clean_files = []

    for item in files:

        # NEVER allow raw UploadedFile objects into state
        if not isinstance(item, dict):
            continue

        clean_item = {
            "name": str(item.get("name", "")),
            "path": str(item.get("path", "")),
            "size": safe_float(item.get("size", 0)),
            "type": str(item.get("type", "")),
            "uploaded_at": str(
                item.get(
                    "uploaded_at",
                    now_string()
                )
            ),
        }

        if clean_item["path"] or clean_item["name"]:
            clean_files.append(clean_item)

    st.session_state.architecture_files = clean_files

    # -----------------------------------------------------
    # Dictionary states
    # -----------------------------------------------------

    dict_states = [
        "material_data",
        "soil_data",
        "design_inputs",
        "foundation_inputs",
    ]

    for key in dict_states:

        if not isinstance(
            st.session_state.get(key),
            dict
        ):
            if key == "material_data":
                st.session_state[key] = (
                    DEFAULT_MATERIAL_DATA.copy()
                )

            elif key == "soil_data":
                st.session_state[key] = (
                    DEFAULT_SOIL_DATA.copy()
                )

            elif key == "design_inputs":
                st.session_state[key] = (
                    DEFAULT_DESIGN_INPUTS.copy()
                )

            elif key == "foundation_inputs":
                st.session_state[key] = (
                    DEFAULT_FOUNDATION_INPUTS.copy()
                )

    # -----------------------------------------------------
    # Review
    # -----------------------------------------------------

    if not isinstance(
        st.session_state.get("engineer_review"),
        list
    ):
        st.session_state.engineer_review = []


init_state()


# =========================================================
# GENERIC HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def make_project_id(name):
    safe_name = "".join(
        c for c in str(name)
        if c.isalnum()
    )

    safe_name = safe_name[:12] or "PROJECT"

    return (
        f"{safe_name.upper()}-"
        f"{datetime.now().strftime('%Y%m%d%H%M%S%f')[-10:]}"
    )


def safe_float(value, default=0.0):

    try:
        if value is None:
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def safe_int(value, default=0):

    try:
        return int(value)

    except (TypeError, ValueError):
        return default


def safe_dict(value):

    if isinstance(value, dict):
        return value

    return {}


def grid_label(index):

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


def get_current_project():

    project_id = (
        st.session_state.get(
            "current_project"
        )
    )

    if not project_id:
        return None

    for project in st.session_state.get(
        "projects",
        []
    ):

        if not isinstance(project, dict):
            continue

        if project.get("id") == project_id:
            return project

    return None


def get_project_by_id(project_id):

    if not project_id:
        return None

    for project in st.session_state.get(
        "projects",
        []
    ):

        if (
            isinstance(project, dict)
            and project.get("id") == project_id
        ):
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
        "id": make_project_id(name),
        "name": name.strip(),
        "client": client.strip(),
        "location": location.strip(),
        "building_type": building_type,
        "floors": safe_int(floors, 1),
        "floor_height": safe_float(
            floor_height,
            3.0
        ),
        "status": "Project Created",

        "created_at": now_string(),

        "architecture_uploaded": False,
        "architecture_detected": False,

        "structural_model_created": False,
        "grid_created": False,
        "columns_created": False,
        "beams_created": False,

        "stair_created": False,
        "foundation_created": False,
    }

    st.session_state.projects.append(
        project
    )

    st.session_state.current_project = (
        project["id"]
    )

    return project


def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    try:

        suffix = os.path.splitext(
            uploaded_file.name
        )[1]

        fd, path = tempfile.mkstemp(
            suffix=suffix
        )

        with os.fdopen(fd, "wb") as f:
            f.write(
                uploaded_file.getbuffer()
            )

        metadata = {
            "name": str(
                uploaded_file.name
            ),
            "path": path,
            "size": safe_float(
                getattr(
                    uploaded_file,
                    "size",
                    0
                )
            ),
            "type": str(
                getattr(
                    uploaded_file,
                    "type",
                    ""
                )
            ),
            "uploaded_at": now_string(),
        }

        # ONLY metadata goes into session state
        st.session_state.architecture_files.append(
            metadata
        )

        return metadata

    except Exception as exc:

        st.error(
            f"File save failed: {exc}"
        )

        return None


def latest_architecture_file():

    files = st.session_state.get(
        "architecture_files",
        []
    )

    if not files:
        return None

    for item in reversed(files):

        if not isinstance(item, dict):
            continue

        path = item.get("path")

        if path and os.path.exists(path):
            return item

    return None


def update_current_project(**updates):

    project = get_current_project()

    if project is None:
        return None

    project.update(updates)

    return project


def safe_index(options, value, default=0):

    try:
        return options.index(value)

    except ValueError:
        return default


# =========================================================
# DXF ENGINE
# =========================================================

def process_dxf(file_path):

    result = {
        "success": False,
        "file": file_path,
        "lines": [],
        "circles": [],
        "arcs": [],
        "polylines": [],
        "texts": [],
        "blocks": [],
        "layers": [],
        "entity_count": 0,
        "extents": None,
        "warning": "",
        "error": "",
    }

    if not file_path:
        result["error"] = "No DXF file selected."
        return result

    if not os.path.exists(file_path):
        result["error"] = "DXF file does not exist."
        return result

    if ezdxf is None:
        result["error"] = (
            "ezdxf is not installed. "
            "Add ezdxf to requirements.txt."
        )
        return result

    try:

        doc = ezdxf.readfile(
            file_path
        )

        modelspace = doc.modelspace()

        layers = set()

        min_x = None
        min_y = None
        max_x = None
        max_y = None

        for entity in modelspace:

            try:

                etype = entity.dxftype()

                layer_name = str(
                    getattr(
                        entity.dxf,
                        "layer",
                        "0"
                    )
                )

                layers.add(layer_name)

                result["entity_count"] += 1

                if etype == "LINE":

                    start = entity.dxf.start
                    end = entity.dxf.end

                    item = {
                        "start": (
                            safe_float(start.x),
                            safe_float(start.y),
                        ),
                        "end": (
                            safe_float(end.x),
                            safe_float(end.y),
                        ),
                        "layer": layer_name,
                    }

                    result["lines"].append(item)

                    points = [
                        item["start"],
                        item["end"],
                    ]

                elif etype == "CIRCLE":

                    center = entity.dxf.center

                    item = {
                        "center": (
                            safe_float(center.x),
                            safe_float(center.y),
                        ),
                        "radius": safe_float(
                            entity.dxf.radius
                        ),
                        "layer": layer_name,
                    }

                    result["circles"].append(item)

                    r = item["radius"]

                    cx = item["center"][0]
                    cy = item["center"][1]

                    points = [
                        (cx - r, cy - r),
                        (cx + r, cy + r),
                    ]

                elif etype == "ARC":

                    center = entity.dxf.center

                    item = {
                        "center": (
                            safe_float(center.x),
                            safe_float(center.y),
                        ),
                        "radius": safe_float(
                            entity.dxf.radius
                        ),
                        "start_angle": safe_float(
                            entity.dxf.start_angle
                        ),
                        "end_angle": safe_float(
                            entity.dxf.end_angle
                        ),
                        "layer": layer_name,
                    }

                    result["arcs"].append(item)

                    r = item["radius"]

                    cx = item["center"][0]
                    cy = item["center"][1]

                    points = [
                        (cx - r, cy - r),
                        (cx + r, cy + r),
                    ]

                elif etype in (
                    "LWPOLYLINE",
                    "POLYLINE",
                ):

                    points_data = []

                    try:

                        if etype == "LWPOLYLINE":

                            for point in entity.get_points():
                                points_data.append(
                                    (
                                        safe_float(point[0]),
                                        safe_float(point[1]),
                                    )
                                )

                        else:

                            for vertex in entity.vertices:
                                points_data.append(
                                    (
                                        safe_float(
                                            vertex.dxf.location.x
                                        ),
                                        safe_float(
                                            vertex.dxf.location.y
                                        ),
                                    )
                                )

                    except Exception:
                        points_data = []

                    result["polylines"].append(
                        {
                            "points": points_data,
                            "layer": layer_name,
                        }
                    )

                    points = points_data

                elif etype in (
                    "TEXT",
                    "MTEXT",
                ):

                    try:

                        if etype == "TEXT":
                            text_value = str(
                                entity.dxf.text
                            )
                        else:
                            text_value = str(
                                entity.text
                            )

                    except Exception:
                        text_value = ""

                    result["texts"].append(
                        {
                            "text": text_value,
                            "layer": layer_name,
                        }
                    )

                    points = []

                else:
                    points = []

                for x, y in points:

                    if min_x is None or x < min_x:
                        min_x = x

                    if max_x is None or x > max_x:
                        max_x = x

                    if min_y is None or y < min_y:
                        min_y = y

                    if max_y is None or y > max_y:
                        max_y = y

            except Exception:
                # Bad individual DXF entity should not crash app
                continue

        result["layers"] = sorted(
            layers
        )

        if min_x is not None:

            result["extents"] = {
                "min_x": min_x,
                "min_y": min_y,
                "max_x": max_x,
                "max_y": max_y,
                "width": max_x - min_x,
                "height": max_y - min_y,
            }

        result["success"] = True

        return result

    except Exception as exc:

        result["error"] = str(exc)

        # Duplicate DXF handles should not kill application
        if "non-unique entity handle" in str(exc).lower():

            result["warning"] = (
                "DXF contains duplicate entity handles. "
                "Geometry processing may require "
                "DXF validation in CAD software."
            )

        return result


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def detect_architecture_elements(
    dxf_result
):

    data = safe_dict(dxf_result)

    lines = data.get(
        "lines",
        []
    )

    circles = data.get(
        "circles",
        []
    )

    polylines = data.get(
        "polylines",
        []
    )

    texts = data.get(
        "texts",
        []
    )

    detection = {
        "success": bool(
            data.get("success")
        ),
        "wall_candidates": 0,
        "opening_candidates": 0,
        "column_candidates": 0,
        "stair_candidates": 0,
        "text_candidates": len(texts),
        "line_count": len(lines),
        "circle_count": len(circles),
        "polyline_count": len(polylines),
        "notes": [],
    }

    if not detection["success"]:
        detection["notes"].append(
            "DXF analysis is not successful."
        )
        return detection

    # -----------------------------------------------------
    # Basic heuristic detection
    # -----------------------------------------------------

    horizontal = 0
    vertical = 0

    for line in lines:

        try:

            x1, y1 = line["start"]
            x2, y2 = line["end"]

            dx = abs(x2 - x1)
            dy = abs(y2 - y1)

            if dx >= dy * 3:
                horizontal += 1

            elif dy >= dx * 3:
                vertical += 1

        except Exception:
            continue

    detection["wall_candidates"] = max(
        0,
        int(
            min(
                len(lines),
                (horizontal + vertical) * 0.50
            )
        )
    )

    detection["opening_candidates"] = min(
        len(lines),
        len(polylines)
    )

    detection["column_candidates"] = min(
        len(circles),
        50
    )

    detection["stair_candidates"] = min(
        len(polylines),
        20
    )

    detection["notes"].append(
        "Detection is heuristic and requires engineer review."
    )

    return detection


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def build_structural_model(
    project,
    dxf_result
):

    project = safe_dict(project)
    dxf_result = safe_dict(dxf_result)

    extents = safe_dict(
        dxf_result.get("extents")
    )

    width = safe_float(
        extents.get("width"),
        0
    )

    height = safe_float(
        extents.get("height"),
        0
    )

    if width <= 0:
        width = 20.0

    if height <= 0:
        height = 15.0

    floors = max(
        1,
        safe_int(
            project.get("floors"),
            1
        )
    )

    floor_height = safe_float(
        project.get(
            "floor_height"
        ),
        3.0
    )

    return {
        "success": True,
        "building_width": width,
        "building_length": height,
        "floors": floors,
        "floor_height": floor_height,
        "total_height": floors * floor_height,
        "building_type": project.get(
            "building_type",
            "Residential"
        ),
        "notes": [
            "Structural model is preliminary.",
            "Grid, columns, beams and foundation require engineer approval.",
        ],
    }


# =========================================================
# GRID ENGINE
# =========================================================

def build_grid_model(
    structural_model,
    max_spacing=5.0
):

    model = safe_dict(
        structural_model
    )

    width = safe_float(
        model.get(
            "building_width"
        ),
        20.0
    )

    length = safe_float(
        model.get(
            "building_length"
        ),
        15.0
    )

    max_spacing = max(
        2.0,
        safe_float(
            max_spacing,
            5.0
        )
    )

    x_count = max(
        1,
        math.ceil(width / max_spacing)
    )

    y_count = max(
        1,
        math.ceil(length / max_spacing)
    )

    x_spacing = width / x_count
    y_spacing = length / y_count

    x_grids = []

    for i in range(x_count + 1):

        x_grids.append(
            {
                "label": grid_label(i),
                "position": round(
                    i * x_spacing,
                    3
                ),
            }
        )

    y_grids = []

    for i in range(y_count + 1):

        y_grids.append(
            {
                "label": str(i + 1),
                "position": round(
                    i * y_spacing,
                    3
                ),
            }
        )

    intersections = []

    for x in x_grids:

        for y in y_grids:

            intersections.append(
                {
                    "grid_x": x["label"],
                    "grid_y": y["label"],
                    "x": x["position"],
                    "y": y["position"],
                }
            )

    return {
        "success": True,
        "x_grids": x_grids,
        "y_grids": y_grids,
        "intersections": intersections,
        "x_spacing": x_spacing,
        "y_spacing": y_spacing,
        "width": width,
        "length": length,
    }


# =========================================================
# COLUMN ENGINE
# =========================================================

def build_column_model(
    grid_model,
    design_inputs
):

    grid = safe_dict(grid_model)
    inputs = safe_dict(design_inputs)

    intersections = grid.get(
        "intersections",
        []
    )

    column_width = safe_float(
        inputs.get(
            "column_width"
        ),
        0.30
    )

    column_depth = safe_float(
        inputs.get(
            "column_depth"
        ),
        0.30
    )

    columns = []

    for idx, point in enumerate(
        intersections,
        start=1
    ):

        columns.append(
            {
                "id": f"C{idx}",
                "grid": (
                    f"{point.get('grid_x')}"
                    f"{point.get('grid_y')}"
                ),
                "x": point.get(
                    "x",
                    0
                ),
                "y": point.get(
                    "y",
                    0
                ),
                "width": column_width,
                "depth": column_depth,
                "status": "PRELIMINARY",
            }
        )

    return {
        "success": True,
        "columns": columns,
        "count": len(columns),
    }


# =========================================================
# BEAM ENGINE
# =========================================================

def build_beam_model(
    grid_model,
    design_inputs
):

    grid = safe_dict(grid_model)
    inputs = safe_dict(design_inputs)

    x_grids = grid.get(
        "x_grids",
        []
    )

    y_grids = grid.get(
        "y_grids",
        []
    )

    beams = []

    beam_no = 1

    # X direction beams
    for y in y_grids:

        for i in range(
            len(x_grids) - 1
        ):

            start = x_grids[i]
            end = x_grids[i + 1]

            beams.append(
                {
                    "id": f"B{beam_no}",
                    "direction": "X",
                    "grid": y.get(
                        "label",
                        ""
                    ),
                    "span": abs(
                        safe_float(
                            end.get("position")
                        )
                        -
                        safe_float(
                            start.get("position")
                        )
                    ),
                    "width": safe_float(
                        inputs.get(
                            "beam_width"
                        ),
                        0.23
                    ),
                    "depth": safe_float(
                        inputs.get(
                            "beam_depth"
                        ),
                        0.45
                    ),
                    "status": "PRELIMINARY",
                }
            )

            beam_no += 1

    # Y direction beams
    for x in x_grids:

        for i in range(
            len(y_grids) - 1
        ):

            start = y_grids[i]
            end = y_grids[i + 1]

            beams.append(
                {
                    "id": f"B{beam_no}",
                    "direction": "Y",
                    "grid": x.get(
                        "label",
                        ""
                    ),
                    "span": abs(
                        safe_float(
                            end.get("position")
                        )
                        -
                        safe_float(
                            start.get("position")
                        )
                    ),
                    "width": safe_float(
                        inputs.get(
                            "beam_width"
                        ),
                        0.23
                    ),
                    "depth": safe_float(
                        inputs.get(
                            "beam_depth"
                        ),
                        0.45
                    ),
                    "status": "PRELIMINARY",
                }
            )

            beam_no += 1

    return {
        "success": True,
        "beams": beams,
        "count": len(beams),
    }


# =========================================================
# LOAD ENGINE
# =========================================================

def build_load_model(
    design_inputs,
    material_data,
    structural_model
):

    inputs = safe_dict(
        design_inputs
    )

    material = safe_dict(
        material_data
    )

    structural = safe_dict(
        structural_model
    )

    thickness = safe_float(
        inputs.get(
            "cover_slab_thickness"
        ),
        0.125
    )

    rc_unit_weight = safe_float(
        material.get(
            "unit_weight_rc",
            inputs.get(
                "unit_weight_rc",
                25.0
            )
        ),
        25.0
    )

    slab_self_weight = (
        thickness
        * rc_unit_weight
    )

    floor_finish = safe_float(
        inputs.get(
            "floor_finish_load"
        ),
        1.0
    )

    ceiling = safe_float(
        inputs.get(
            "ceiling_services_load"
        ),
        0.25
    )

    live_load = safe_float(
        inputs.get(
            "live_load"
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
        + live_load
    )

    factored_load = (
        1.5
        * service_load
    )

    floors = max(
        1,
        safe_int(
            structural.get(
                "floors",
                inputs.get(
                    "number_of_floors",
                    1
                )
            ),
            1
        )
    )

    return {
        "success": True,
        "slab_self_weight": slab_self_weight,
        "floor_finish": floor_finish,
        "ceiling_services": ceiling,
        "dead_load": dead_load,
        "live_load": live_load,
        "service_load": service_load,
        "factored_load": factored_load,
        "number_of_floors": floors,
        "combinations": {
            "1.5(DL+LL)": factored_load,
            "1.2(DL+LL)": 1.2 * service_load,
            "1.5DL+1.5LL": (
                1.5 * dead_load
                + 1.5 * live_load
            ),
        },
    }


# =========================================================
# SLAB ENGINE
# =========================================================

def build_slab_model(
    grid_model,
    design_inputs
):

    grid = safe_dict(
        grid_model
    )

    inputs = safe_dict(
        design_inputs
    )

    lx = safe_float(
        grid.get(
            "x_spacing"
        ),
        4.0
    )

    ly = safe_float(
        grid.get(
            "y_spacing"
        ),
        4.0
    )

    short_span = min(
        lx,
        ly
    )

    long_span = max(
        lx,
        ly
    )

    if short_span <= 0:
        short_span = 1.0

    ratio = (
        long_span
        / short_span
    )

    if ratio >= 2.0:
        slab_type = "One-Way Slab"
    else:
        slab_type = "Two-Way Slab"

    preliminary_depth = max(
        0.100,
        min(
            0.200,
            short_span / 25.0
        )
    )

    return {
        "success": True,
        "short_span": short_span,
        "long_span": long_span,
        "aspect_ratio": ratio,
        "slab_type": slab_type,
        "preliminary_thickness": preliminary_depth,
        "notes": [
            "Slab type is based on preliminary aspect ratio.",
            "Deflection, punching, vibration and code detailing require detailed design.",
        ],
    }


# =========================================================
# BEAM DESIGN ENGINE
# =========================================================

def build_beam_design_model(
    beam_model,
    load_model,
    grid_model,
    design_inputs
):

    beams = safe_dict(
        beam_model
    ).get(
        "beams",
        []
    )

    loads = safe_dict(
        load_model
    )

    grid = safe_dict(
        grid_model
    )

    inputs = safe_dict(
        design_inputs
    )

    tributary_width = max(
        0.5,
        min(
            safe_float(
                grid.get(
                    "x_spacing",
                    4.0
                ),
                4.0
            ),
            safe_float(
                grid.get(
                    "y_spacing",
                    4.0
                ),
                4.0
            )
        )
        / 2.0
    )

    slab_load = safe_float(
        loads.get(
            "service_load"
        ),
        3.0
    )

    wall_load = safe_float(
        inputs.get(
            "wall_load"
        ),
        8.0
    )

    results = []

    for beam in beams:

        span = safe_float(
            beam.get(
                "span"
            ),
            0
        )

        width = safe_float(
            beam.get(
                "width"
            ),
            0.23
        )

        depth = safe_float(
            beam.get(
                "depth"
            ),
            0.45
        )

        beam_self_weight = (
            width
            * depth
            * 25.0
        )

        line_load = (
            slab_load
            * tributary_width
            + wall_load
            + beam_self_weight
        )

        moment = (
            line_load
            * span
            * span
            / 8.0
        )

        shear = (
            line_load
            * span
            / 2.0
        )

        results.append(
            {
                **beam,
                "tributary_width": tributary_width,
                "line_load": line_load,
                "moment_kNm": moment,
                "shear_kN": shear,
            }
        )

    return {
        "success": True,
        "beams": results,
        "count": len(results),
        "note": (
            "Simply-supported screening calculation only."
        ),
    }


# =========================================================
# COLUMN DESIGN ENGINE
# =========================================================

def build_column_design_model(
    column_model,
    load_model,
    grid_model,
    design_inputs
):

    columns = safe_dict(
        column_model
    ).get(
        "columns",
        []
    )

    loads = safe_dict(
        load_model
    )

    grid = safe_dict(
        grid_model
    )

    inputs = safe_dict(
        design_inputs
    )

    x_spacing = safe_float(
        grid.get(
            "x_spacing"
        ),
        4.0
    )

    y_spacing = safe_float(
        grid.get(
            "y_spacing"
        ),
        4.0
    )

    tributary_area = (
        x_spacing
        * y_spacing
    )

    floor_load = safe_float(
        loads.get(
            "factored_load"
        ),
        7.0
    )

    floors = max(
        1,
        safe_int(
            inputs.get(
                "number_of_floors"
            ),
            1
        )
    )

    axial_load = (
        floor_load
        * tributary_area
        * floors
    )

    results = []

    for column in columns:

        results.append(
            {
                **column,
                "tributary_area": tributary_area,
                "preliminary_axial_load_kN": axial_load,
                "design_status": "PRELIMINARY",
            }
        )

    return {
        "success": True,
        "columns": results,
        "count": len(results),
        "note": (
            "Axial screening only. "
            "Moment interaction, slenderness, "
            "earthquake effects and detailing "
            "require complete structural analysis."
        ),
    }


# =========================================================
# STAIR ENGINE
# =========================================================

def build_stair_model():

    rise = 0.165
    tread = 0.275
    floor_height = safe_float(
        st.session_state.design_inputs.get(
            "floor_height",
            3.0
        ),
        3.0
    )

    floors = safe_int(
        st.session_state.design_inputs.get(
            "number_of_floors",
            2
        ),
        2
    )

    steps = max(
        1,
        round(
            floor_height
            / rise
        )
    )

    actual_rise = (
        floor_height
        / steps
    )

    going = (
        steps
        * tread
    )

    stair_angle = math.degrees(
        math.atan(
            actual_rise
            / tread
        )
    )

    return {
        "success": True,
        "floor_height": floor_height,
        "floors": floors,
        "steps": steps,
        "rise": actual_rise,
        "tread": tread,
        "going": going,
        "angle": stair_angle,
        "status": "PRELIMINARY",
    }


# =========================================================
# FOUNDATION ENGINE
# =========================================================

def build_foundation_model(
    column_design_model,
    foundation_inputs,
    soil_data,
    material_data
):

    column_data = safe_dict(
        column_design_model
    )

    inputs = safe_dict(
        foundation_inputs
    )

    soil = safe_dict(
        soil_data
    )

    material = safe_dict(
        material_data
    )

    columns = column_data.get(
        "columns",
        []
    )

    sbc = safe_float(
        inputs.get(
            "sbc",
            soil.get(
                "sbc",
                150.0
            )
        ),
        150.0
    )

    sbc = max(
        1.0,
        sbc
    )

    min_size = safe_float(
        inputs.get(
            "min_footing_size"
        ),
        1.0
    )

    max_size = safe_float(
        inputs.get(
            "max_footing_size"
        ),
        3.5
    )

    thickness = safe_float(
        inputs.get(
            "initial_thickness"
        ),
        0.45
    )

    clear_cover = safe_float(
        inputs.get(
            "clear_cover"
        ),
        0.05
    )

    footing_rows = []

    for column in columns:

        axial_load = safe_float(
            column.get(
                "preliminary_axial_load_kN"
            ),
            0
        )

        # Preliminary 10% allowance
        design_load = (
            axial_load
            * 1.10
        )

        required_area = (
            design_load
            / sbc
        )

        side = math.sqrt(
            max(
                required_area,
                0.01
            )
        )

        side = math.ceil(
            side * 10
        ) / 10

        side = max(
            min_size,
            side
        )

        side = min(
            max_size,
            side
        )

        provided_area = (
            side
            * side
        )

        soil_pressure = (
            design_load
            / provided_area
        )

        sbc_ok = (
            soil_pressure
            <= sbc
        )

        # Preliminary thickness
        preliminary_thickness = max(
            thickness,
            0.30,
            min(
                0.75,
                side / 5.0
            )
        )

        column_width = safe_float(
            column.get(
                "width"
            ),
            0.30
        )

        column_depth = safe_float(
            column.get(
                "depth"
            ),
            0.30
        )

        projection_x = max(
            0,
            (
                side
                - column_width
            )
            / 2.0
        )

        projection_y = max(
            0,
            (
                side
                - column_depth
            )
            / 2.0
        )

        # Very preliminary punching shear screening
        effective_depth = max(
            0.15,
            preliminary_thickness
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

        critical_area = (
            critical_side_x
            * critical_side_y
        )

        punching_zone_area = (
            side
            * side
            - critical_area
        )

        punching_zone_area = max(
            punching_zone_area,
            0.01
        )

        punching_shear_force = (
            design_load
            * (
                1.0
                - critical_area
                / (
                    side
                    * side
                )
            )
        )

        punching_shear_stress = (
            punching_shear_force
            / (
                (
                    2.0
                    * (
                        critical_side_x
                        + critical_side_y
                    )
                )
                * effective_depth
            )
        )

        # Preliminary minimum steel screening
        steel_ratio = 0.0015

        footing_volume = (
            side
            * side
            * preliminary_thickness
        )

        estimated_steel_kg = (
            footing_volume
            * 7850
            * steel_ratio
        )

        footing_rows.append(
            {
                "footing_id": (
                    f"F{len(footing_rows) + 1}"
                ),
                "column_id": column.get(
                    "id",
                    ""
                ),
                "grid": column.get(
                    "grid",
                    ""
                ),
                "column_load_kN": axial_load,
                "design_load_kN": design_load,
                "required_area_m2": required_area,
                "provided_area_m2": provided_area,
                "size_m": side,
                "thickness_m": preliminary_thickness,
                "soil_pressure_kPa": soil_pressure,
                "sbc_kPa": sbc,
                "sbc_check": (
                    "PASS"
                    if sbc_ok
                    else "FAIL"
                ),
                "effective_depth_m": effective_depth,
                "punching_shear_stress": (
                    punching_shear_stress
                ),
                "estimated_steel_kg": (
                    estimated_steel_kg
                ),
                "projection_x_m": projection_x,
                "projection_y_m": projection_y,
            }
        )

    total_steel = sum(
        safe_float(
            row.get(
                "estimated_steel_kg"
            ),
            0
        )
        for row in footing_rows
    )

    return {
        "success": True,
        "footings": footing_rows,
        "count": len(footing_rows),
        "total_estimated_steel_kg": total_steel,
        "sbc": sbc,
        "foundation_depth": safe_float(
            inputs.get(
                "foundation_depth"
            ),
            1.5
        ),
        "footing_type": inputs.get(
            "footing_type",
            "Isolated Footing"
        ),
        "concrete_grade": material.get(
            "concrete_grade",
            inputs.get(
                "concrete_grade",
                "M25"
            )
        ),
        "steel_grade": material.get(
            "steel_grade",
            inputs.get(
                "steel_grade",
                "Fe500"
            )
        ),
        "notes": [
            "Foundation sizing is preliminary.",
            "Actual SBC must come from geotechnical investigation.",
            "Settlement, eccentricity, overturning and sliding require project-specific checks.",
            "Punching and flexural reinforcement require detailed IS 456 design.",
        ],
    }


# =========================================================
# ENGINEER REVIEW
# =========================================================

def build_engineer_review():

    review = []

    checks = [
        (
            "Architecture",
            st.session_state.get(
                "architecture_detection_result"
            )
            is not None,
        ),
        (
            "Structural Model",
            st.session_state.get(
                "structural_model"
            )
            is not None,
        ),
        (
            "Grid",
            st.session_state.get(
                "grid_model"
            )
            is not None,
        ),
        (
            "Columns",
            st.session_state.get(
                "column_model"
            )
            is not None,
        ),
        (
            "Beams",
            st.session_state.get(
                "beam_model"
            )
            is not None,
        ),
        (
            "Loads",
            st.session_state.get(
                "load_model"
            )
            is not None,
        ),
        (
            "Slab",
            st.session_state.get(
                "slab_model"
            )
            is not None,
        ),
        (
            "Stair",
            st.session_state.get(
                "stair_model"
            )
            is not None,
        ),
        (
            "Foundation",
            st.session_state.get(
                "foundation_model"
            )
            is not None,
        ),
    ]

    for name, status in checks:

        review.append(
            {
                "item": name,
                "status": (
                    "READY"
                    if status
                    else "PENDING"
                ),
                "engineer_action": (
                    "VERIFY"
                    if status
                    else "COMPLETE"
                ),
            }
        )

    st.session_state.engineer_review = review

    return review


# =========================================================
# PAGE: DASHBOARD
# =========================================================

def page_dashboard():

    st.title(
        "🏗️ RAZASTR"
    )

    st.caption(
        APP_VERSION
    )

    st.markdown(
        """
        ### Architecture → Structural Engineering Workflow

        **Architecture Plan → Detection → Grid → Columns → Beams →
        Slab → Stair → Loads → Foundation → Engineer Review**
        """
    )

    project = get_current_project()

    if project is None:

        st.info(
            "No project selected. Create a project first."
        )

    else:

        st.success(
            f"Current Project: {project.get('name', 'Untitled')}"
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "Floors",
                project.get(
                    "floors",
                    0
                )
            )

        with c2:
            st.metric(
                "Grid Points",
                len(
                    safe_dict(
                        st.session_state.get(
                            "grid_model"
                        )
                    ).get(
                        "intersections",
                        []
                    )
                )
            )

        with c3:
            st.metric(
                "Columns",
                len(
                    safe_dict(
                        st.session_state.get(
                            "column_model"
                        )
                    ).get(
                        "columns",
                        []
                    )
                )
            )

        with c4:
            st.metric(
                "Beams",
                len(
                    safe_dict(
                        st.session_state.get(
                            "beam_model"
                        )
                    ).get(
                        "beams",
                        []
                    )
                )
            )

    st.divider()

    st.warning(
        "⚠️ RAZASTR calculations are preliminary engineering "
        "screening tools. Final structural design, detailing, "
        "drawings and approval require qualified structural "
        "engineer verification."
    )


# =========================================================
# PAGE: PROJECTS
# =========================================================

def page_projects():

    st.title(
        "📁 Projects"
    )

    projects = st.session_state.get(
        "projects",
        []
    )

    if projects:

        st.subheader(
            "Existing Projects"
        )

        for project in projects:

            if not isinstance(project, dict):
                continue

            c1, c2, c3 = st.columns(
                [4, 2, 1]
            )

            with c1:

                st.write(
                    f"**{project.get('name', 'Untitled')}**"
                )

                st.caption(
                    f"{project.get('location', '')} | "
                    f"{project.get('building_type', '')} | "
                    f"{project.get('floors', 1)} floors"
                )

            with c2:

                st.write(
                    project.get(
                        "status",
                        "Project"
                    )
                )

            with c3:

                if st.button(
                    "Open",
                    key=(
                        "build13_open_"
                        + str(
                            project.get(
                                "id",
                                "unknown"
                            )
                        )
                    ),
                    width="stretch",
                ):

                    st.session_state.current_project = (
                        project.get("id")
                    )

                    st.rerun()

    st.divider()

    st.subheader(
        "Create New Project"
    )

    with st.form(
        "build13_create_project_form"
    ):

        name = st.text_input(
            "Project Name"
        )

        client = st.text_input(
            "Client"
        )

        location = st.text_input(
            "Location"
        )

        building_type = st.selectbox(
            "Building Type",
            [
                "Residential",
                "Commercial",
                "Institutional",
                "Industrial",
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
            "Floor Height (m)",
            min_value=2.0,
            max_value=10.0,
            value=3.0,
            step=0.1,
        )

        submitted = st.form_submit_button(
            "Create Project",
            width="stretch",
        )

    if submitted:

        if not name.strip():

            st.error(
                "Project name is required."
            )

        else:

            create_project(
                name,
                client,
                location,
                building_type,
                floors,
                floor_height,
            )

            st.success(
                "Project created successfully."
            )

            st.rerun()


# =========================================================
# PAGE: MATERIALS
# =========================================================

def page_materials():

    st.title(
        "🧱 Materials"
    )

    material = st.session_state.material_data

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
        "Fe550",
        "Fe600",
    ]

    concrete_index = safe_index(
        concrete_options,
        material.get(
            "concrete_grade",
            "M25"
        ),
        1,
    )

    steel_index = safe_index(
        steel_options,
        material.get(
            "steel_grade",
            "Fe500"
        ),
        1,
    )

    concrete_grade = st.selectbox(
        "Concrete Grade",
        concrete_options,
        index=concrete_index,
        key="build13_material_concrete",
    )

    steel_grade = st.selectbox(
        "Steel Grade",
        steel_options,
        index=steel_index,
        key="build13_material_steel",
    )

    rc_unit_weight = st.number_input(
        "RCC Unit Weight (kN/m³)",
        min_value=20.0,
        max_value=30.0,
        value=safe_float(
            material.get(
                "unit_weight_rc"
            ),
            25.0
        ),
        key="build13_material_rc_weight",
    )

    masonry_weight = st.number_input(
        "Masonry Unit Weight (kN/m³)",
        min_value=12.0,
        max_value=25.0,
        value=safe_float(
            material.get(
                "unit_weight_masonry"
            ),
            20.0
        ),
        key="build13_material_masonry_weight",
    )

    if st.button(
        "Save Material Data",
        key="build13_save_material",
        width="stretch",
    ):

        st.session_state.material_data = {
            "concrete_grade": concrete_grade,
            "steel_grade": steel_grade,
            "unit_weight_rc": rc_unit_weight,
            "unit_weight_masonry": masonry_weight,
        }

        st.success(
            "Material data saved."
        )


# =========================================================
# PAGE: SOIL
# =========================================================

def page_soil():

    st.title(
        "🌍 Soil Database"
    )

    soil = st.session_state.soil_data

    soil_options = [
        "Loose Soil",
        "Medium Dense Soil",
        "Dense Soil",
        "Rocky / Very Dense Soil",
        "User Defined",
    ]

    soil_index = safe_index(
        soil_options,
        soil.get(
            "soil_type",
            "Medium Dense Soil"
        ),
        1,
    )

    soil_type = st.selectbox(
        "Soil Type",
        soil_options,
        index=soil_index,
        key="build13_soil_type",
    )

    sbc = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            soil.get(
                "sbc"
            ),
            150.0
        ),
        key="build13_soil_sbc",
    )

    water_table = st.number_input(
        "Water Table Depth (m)",
        min_value=0.0,
        max_value=100.0,
        value=safe_float(
            soil.get(
                "water_table"
            ),
            2.0
        ),
        key="build13_soil_water",
    )

    density = st.number_input(
        "Soil Density (kN/m³)",
        min_value=10.0,
        max_value=25.0,
        value=safe_float(
            soil.get(
                "soil_density"
            ),
            18.0
        ),
        key="build13_soil_density",
    )

    if st.button(
        "Save Soil Data",
        key="build13_save_soil",
        width="stretch",
    ):

        st.session_state.soil_data = {
            "soil_type": soil_type,
            "sbc": sbc,
            "water_table": water_table,
            "soil_density": density,
        }

        st.success(
            "Soil data saved."
        )


# =========================================================
# PAGE: ARCHITECTURE
# =========================================================

def page_architecture():

    st.title(
        "🏠 Architecture Plan"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

        return

    uploaded = st.file_uploader(
        "Upload Architecture Plan",
        type=[
            "dxf",
            "dwg",
            "pdf",
            "png",
            "jpg",
            "jpeg",
        ],
        key="build13_architecture_upload",
    )

    if uploaded is not None:

        if st.button(
            "Save Architecture File",
            key="build13_save_architecture",
            width="stretch",
        ):

            metadata = save_uploaded_file(
                uploaded
            )

            if metadata:

                project["architecture_uploaded"] = True

                st.success(
                    f"Saved: {metadata['name']}"
                )

    st.divider()

    files = st.session_state.get(
        "architecture_files",
        []
    )

    if files:

        st.subheader(
            "Uploaded Files"
        )

        for file_item in files:

            if not isinstance(
                file_item,
                dict
            ):
                continue

            st.write(
                f"📄 {file_item.get('name', 'Unknown')}"
            )

            st.caption(
                file_item.get(
                    "uploaded_at",
                    ""
                )
            )


# =========================================================
# PAGE: DXF ANALYSIS
# =========================================================

def page_dxf_analysis():

    st.title(
        "📐 DXF Analysis"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

        return

    latest = latest_architecture_file()

    if latest is None:

        st.info(
            "Upload and save a DXF file first."
        )

        return

    path = latest.get(
        "path",
        ""
    )

    name = latest.get(
        "name",
        "DXF"
    )

    st.write(
        f"**Current DXF:** {name}"
    )

    if st.button(
        "Analyze DXF",
        key="build13_analyze_dxf",
        width="stretch",
    ):

        result = process_dxf(
            path
        )

        st.session_state.dxf_analysis_result = (
            result
        )

        if result.get("success"):

            st.success(
                "DXF analysis completed."
            )

        else:

            st.error(
                result.get(
                    "error",
                    "DXF analysis failed."
                )
            )

    data = safe_dict(
        st.session_state.get(
            "dxf_analysis_result"
        )
    )

    if data:

        if data.get("warning"):
            st.warning(
                data.get("warning")
            )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "Lines",
                len(
                    data.get(
                        "lines",
                        []
                    )
                )
            )

        with c2:
            st.metric(
                "Polylines",
                len(
                    data.get(
                        "polylines",
                        []
                    )
                )
            )

        with c3:
            st.metric(
                "Circles",
                len(
                    data.get(
                        "circles",
                        []
                    )
                )
            )

        with c4:
            st.metric(
                "Entities",
                safe_int(
                    data.get(
                        "entity_count"
                    ),
                    0
                )
            )

        extents = safe_dict(
            data.get(
                "extents"
            )
        )

        if extents:

            st.subheader(
                "Model Extents"
            )

            st.write(
                f"Width: "
                f"{safe_float(extents.get('width')):.3f} "
                f"| Height: "
                f"{safe_float(extents.get('height')):.3f}"
            )


# =========================================================
# PAGE: ARCHITECTURE DETECTION
# =========================================================

def page_architecture_detection():

    st.title(
        "🔍 Architecture Element Detection"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

        return

    dxf_result = safe_dict(
        st.session_state.get(
            "dxf_analysis_result"
        )
    )

    if not dxf_result:

        st.info(
            "Analyze the DXF first."
        )

        return

    if st.button(
        "Detect Architecture Elements",
        key="build13_detect_architecture",
        width="stretch",
    ):

        result = detect_architecture_elements(
            dxf_result
        )

        # IMPORTANT:
        # Never use architecture_detection as a widget key.
        st.session_state.architecture_detection_result = (
            result
        )

        if result.get("success"):

            project["architecture_detected"] = True

            st.success(
                "Architecture detection completed."
            )

        else:

            st.error(
                "Architecture detection failed."
            )

    detection = safe_dict(
        st.session_state.get(
            "architecture_detection_result"
        )
    )

    if detection:

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "Wall Candidates",
                safe_int(
                    detection.get(
                        "wall_candidates"
                    ),
                    0
                )
            )

        with c2:
            st.metric(
                "Opening Candidates",
                safe_int(
                    detection.get(
                        "opening_candidates"
                    ),
                    0
                )
            )

        with c3:
            st.metric(
                "Column Candidates",
                safe_int(
                    detection.get(
                        "column_candidates"
                    ),
                    0
                )
            )

        with c4:
            st.metric(
                "Stair Candidates",
                safe_int(
                    detection.get(
                        "stair_candidates"
                    ),
                    0
                )
            )

        for note in detection.get(
            "notes",
            []
        ):

            st.info(
                str(note)
            )


# =========================================================
# PAGE: STRUCTURAL MODEL
# =========================================================

def page_structural_model():

    st.title(
        "🏢 Structural Building Model"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Create/select a project first."
        )

        return

    dxf_result = safe_dict(
        st.session_state.get(
            "dxf_analysis_result"
        )
    )

    if not dxf_result:

        st.info(
            "DXF analysis required."
        )

        return

    if st.button(
        "Build Structural Model",
        key="build13_structural_model",
        width="stretch",
    ):

        model = build_structural_model(
            project,
            dxf_result
        )

        st.session_state.structural_model = (
            model
        )

        project["structural_model_created"] = True

        st.success(
            "Structural model created."
        )

    model = safe_dict(
        st.session_state.get(
            "structural_model"
        )
    )

    if model:

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Width",
                f"{safe_float(model.get('building_width')):.2f} m"
            )

        with c2:
            st.metric(
                "Length",
                f"{safe_float(model.get('building_length')):.2f} m"
            )

        with c3:
            st.metric(
                "Total Height",
                f"{safe_float(model.get('total_height')):.2f} m"
            )


# =========================================================
# PAGE: GRID
# =========================================================

def page_grid():

    st.title(
        "📏 Grid Engine"
    )

    model = safe_dict(
        st.session_state.get(
            "structural_model"
        )
    )

    project = get_current_project()

    if project is None or not model:

        st.warning(
            "Create project and structural model first."
        )

        return

    max_spacing = st.number_input(
        "Maximum Grid Spacing (m)",
        min_value=2.0,
        max_value=10.0,
        value=5.0,
        step=0.5,
        key="build13_grid_spacing",
    )

    if st.button(
        "Generate Grid",
        key="build13_generate_grid",
        width="stretch",
    ):

        grid = build_grid_model(
            model,
            max_spacing
        )

        st.session_state.grid_model = (
            grid
        )

        project["grid_created"] = True

        st.success(
            "Grid generated."
        )

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    if grid:

        st.write(
            f"X spacing: "
            f"{safe_float(grid.get('x_spacing')):.2f} m"
        )

        st.write(
            f"Y spacing: "
            f"{safe_float(grid.get('y_spacing')):.2f} m"
        )

        st.dataframe(
            grid.get(
                "intersections",
                []
            ),
            width="stretch",
        )


# =========================================================
# PAGE: COLUMNS
# =========================================================

def page_columns():

    st.title(
        "🏗️ Intelligent Column Engine"
    )

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    if not grid:

        st.warning(
            "Generate grid first."
        )

        return

    if st.button(
        "Generate Columns",
        key="build13_generate_columns",
        width="stretch",
    ):

        model = build_column_model(
            grid,
            st.session_state.design_inputs
        )

        st.session_state.column_model = (
            model
        )

        update_current_project(
            columns_created=True
        )

        st.success(
            "Column layout generated."
        )

    data = safe_dict(
        st.session_state.get(
            "column_model"
        )
    )

    if data:

        st.metric(
            "Columns",
            len(
                data.get(
                    "columns",
                    []
                )
            )
        )

        st.dataframe(
            data.get(
                "columns",
                []
            ),
            width="stretch",
        )


# =========================================================
# PAGE: BEAMS
# =========================================================

def page_beams():

    st.title(
        "📐 Intelligent Beam Engine"
    )

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    if not grid:

        st.warning(
            "Generate grid first."
        )

        return

    if st.button(
        "Generate Beams",
        key="build13_generate_beams",
        width="stretch",
    ):

        model = build_beam_model(
            grid,
            st.session_state.design_inputs
        )

        st.session_state.beam_model = (
            model
        )

        update_current_project(
            beams_created=True
        )

        st.success(
            "Beam layout generated."
        )

    data = safe_dict(
        st.session_state.get(
            "beam_model"
        )
    )

    if data:

        st.metric(
            "Beams",
            len(
                data.get(
                    "beams",
                    []
                )
            )
        )

        st.dataframe(
            data.get(
                "beams",
                []
            ),
            width="stretch",
        )


# =========================================================
# PAGE: DESIGN INPUTS
# =========================================================

def page_design_inputs():

    st.title(
        "⚙️ Design Inputs"
    )

    inputs = st.session_state.design_inputs

    c1, c2 = st.columns(2)

    with c1:

        floor_finish = st.number_input(
            "Floor Finish Load (kN/m²)",
            min_value=0.0,
            value=safe_float(
                inputs.get(
                    "floor_finish_load"
                ),
                1.0
            ),
            key="build13_floor_finish",
        )

        ceiling = st.number_input(
            "Ceiling / Services Load (kN/m²)",
            min_value=0.0,
            value=safe_float(
                inputs.get(
                    "ceiling_services_load"
                ),
                0.25
            ),
            key="build13_ceiling",
        )

        live = st.number_input(
            "Live Load (kN/m²)",
            min_value=0.0,
            value=safe_float(
                inputs.get(
                    "live_load"
                ),
                2.0
            ),
            key="build13_live_load",
        )

        wall = st.number_input(
            "Wall Load (kN/m)",
            min_value=0.0,
            value=safe_float(
                inputs.get(
                    "wall_load"
                ),
                8.0
            ),
            key="build13_wall_load",
        )

    with c2:

        slab_thickness = st.number_input(
            "Slab Thickness (m)",
            min_value=0.08,
            max_value=0.50,
            value=safe_float(
                inputs.get(
                    "cover_slab_thickness"
                ),
                0.125
            ),
            key="build13_slab_thickness",
        )

        beam_width = st.number_input(
            "Beam Width (m)",
            min_value=0.15,
            max_value=1.0,
            value=safe_float(
                inputs.get(
                    "beam_width"
                ),
                0.23
            ),
            key="build13_beam_width",
        )

        beam_depth = st.number_input(
            "Beam Depth (m)",
            min_value=0.20,
            max_value=2.0,
            value=safe_float(
                inputs.get(
                    "beam_depth"
                ),
                0.45
            ),
            key="build13_beam_depth",
        )

        column_size = st.number_input(
            "Column Size (m)",
            min_value=0.20,
            max_value=2.0,
            value=safe_float(
                inputs.get(
                    "column_width"
                ),
                0.30
            ),
            key="build13_column_size",
        )

        floors = st.number_input(
            "Number of Floors",
            min_value=1,
            max_value=100,
            value=safe_int(
                inputs.get(
                    "number_of_floors"
                ),
                2
            ),
            key="build13_design_floors",
        )

    if st.button(
        "Save Design Inputs",
        key="build13_save_design_inputs",
        width="stretch",
    ):

        st.session_state.design_inputs.update(
            {
                "floor_finish_load": floor_finish,
                "ceiling_services_load": ceiling,
                "live_load": live,
                "wall_load": wall,
                "cover_slab_thickness": slab_thickness,
                "beam_width": beam_width,
                "beam_depth": beam_depth,
                "column_width": column_size,
                "column_depth": column_size,
                "number_of_floors": floors,
                "unit_weight_rc": 25.0,
            }
        )

        st.success(
            "Design inputs saved."
        )


# =========================================================
# PAGE: LOAD ENGINE
# =========================================================

def page_load_engine():

    st.title(
        "📊 Load Engine"
    )

    if st.button(
        "Calculate Loads",
        key="build13_calculate_loads",
        width="stretch",
    ):

        model = build_load_model(
            st.session_state.design_inputs,
            st.session_state.material_data,
            st.session_state.structural_model,
        )

        st.session_state.load_model = (
            model
        )

        st.success(
            "Load calculation completed."
        )

    data = safe_dict(
        st.session_state.get(
            "load_model"
        )
    )

    if data:

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "Slab Self Weight",
                f"{safe_float(data.get('slab_self_weight')):.2f} kN/m²"
            )

        with c2:
            st.metric(
                "Dead Load",
                f"{safe_float(data.get('dead_load')):.2f} kN/m²"
            )

        with c3:
            st.metric(
                "Live Load",
                f"{safe_float(data.get('live_load')):.2f} kN/m²"
            )

        with c4:
            st.metric(
                "Factored Load",
                f"{safe_float(data.get('factored_load')):.2f} kN/m²"
            )


# =========================================================
# PAGE: SLAB
# =========================================================

def page_slab():

    st.title(
        "⬛ Slab Engine"
    )

    if not st.session_state.get(
        "grid_model"
    ):

        st.warning(
            "Generate grid first."
        )

        return

    if st.button(
        "Analyze Slab",
        key="build13_analyze_slab",
        width="stretch",
    ):

        model = build_slab_model(
            st.session_state.grid_model,
            st.session_state.design_inputs,
        )

        st.session_state.slab_model = (
            model
        )

        st.success(
            "Slab analysis completed."
        )

    data = safe_dict(
        st.session_state.get(
            "slab_model"
        )
    )

    if data:

        st.metric(
            "Slab Type",
            data.get(
                "slab_type",
                "Unknown"
            )
        )

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Short Span",
                f"{safe_float(data.get('short_span')):.2f} m"
            )

        with c2:
            st.metric(
                "Long Span",
                f"{safe_float(data.get('long_span')):.2f} m"
            )

        with c3:
            st.metric(
                "Aspect Ratio",
                f"{safe_float(data.get('aspect_ratio')):.2f}"
            )


# =========================================================
# PAGE: BEAM DESIGN
# =========================================================

def page_beam_design():

    st.title(
        "🔩 Beam Design"
    )

    if not st.session_state.get(
        "beam_model"
    ):

        st.warning(
            "Generate beams first."
        )

        return

    if not st.session_state.get(
        "load_model"
    ):

        st.warning(
            "Calculate loads first."
        )

        return

    if st.button(
        "Run Preliminary Beam Design",
        key="build13_beam_design",
        width="stretch",
    ):

        model = build_beam_design_model(
            st.session_state.beam_model,
            st.session_state.load_model,
            st.session_state.grid_model,
            st.session_state.design_inputs,
        )

        st.session_state.beam_design_model = (
            model
        )

        st.success(
            "Preliminary beam design completed."
        )

    data = safe_dict(
        st.session_state.get(
            "beam_design_model"
        )
    )

    if data:

        st.dataframe(
            data.get(
                "beams",
                []
            ),
            width="stretch",
        )

        st.warning(
            data.get(
                "note",
                ""
            )
        )


# =========================================================
# PAGE: COLUMN DESIGN
# =========================================================

def page_column_design():

    st.title(
        "🧮 Column Design"
    )

    if not st.session_state.get(
        "column_model"
    ):

        st.warning(
            "Generate columns first."
        )

        return

    if not st.session_state.get(
        "load_model"
    ):

        st.warning(
            "Calculate loads first."
        )

        return

    if st.button(
        "Run Preliminary Column Design",
        key="build13_column_design",
        width="stretch",
    ):

        model = build_column_design_model(
            st.session_state.column_model,
            st.session_state.load_model,
            st.session_state.grid_model,
            st.session_state.design_inputs,
        )

        st.session_state.column_design_model = (
            model
        )

        st.success(
            "Preliminary column design completed."
        )

    data = safe_dict(
        st.session_state.get(
            "column_design_model"
        )
    )

    if data:

        st.dataframe(
            data.get(
                "columns",
                []
            ),
            width="stretch",
        )

        st.warning(
            data.get(
                "note",
                ""
            )
        )


# =========================================================
# PAGE: STAIR
# =========================================================

def page_stair():

    st.title(
        "🪜 Stair Engine"
    )

    if st.button(
        "Generate Stair",
        key="build13_generate_stair",
        width="stretch",
    ):

        model = build_stair_model()

        st.session_state.stair_model = (
            model
        )

        update_current_project(
            stair_created=True
        )

        st.success(
            "Preliminary stair model generated."
        )

    data = safe_dict(
        st.session_state.get(
            "stair_model"
        )
    )

    if data:

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "Steps",
                safe_int(
                    data.get(
                        "steps"
                    ),
                    0
                )
            )

        with c2:
            st.metric(
                "Rise",
                f"{safe_float(data.get('rise')):.3f} m"
            )

        with c3:
            st.metric(
                "Tread",
                f"{safe_float(data.get('tread')):.3f} m"
            )

        with c4:
            st.metric(
                "Angle",
                f"{safe_float(data.get('angle')):.1f}°"
            )


# =========================================================
# PAGE: FOUNDATION INPUTS
# =========================================================

def page_foundation_inputs():

    st.title(
        "🧱 Foundation Inputs"
    )

    inputs = st.session_state.foundation_inputs

    sbc = st.number_input(
        "SBC (kN/m²)",
        min_value=25.0,
        max_value=1000.0,
        value=safe_float(
            inputs.get(
                "sbc"
            ),
            safe_float(
                st.session_state.soil_data.get(
                    "sbc"
                ),
                150.0
            )
        ),
        key="build13_found_sbc",
    )

    depth = st.number_input(
        "Foundation Depth (m)",
        min_value=0.60,
        max_value=10.0,
        value=safe_float(
            inputs.get(
                "foundation_depth"
            ),
            1.50
        ),
        key="build13_found_depth",
    )

    load_factor = st.number_input(
        "Foundation Load Factor",
        min_value=1.0,
        max_value=3.0,
        value=safe_float(
            inputs.get(
                "load_factor"
            ),
            1.50
        ),
        key="build13_found_factor",
    )

    footing_type_options = [
        "Isolated Footing",
        "Combined Footing",
        "Strip Footing",
        "Raft Foundation",
    ]

    footing_index = safe_index(
        footing_type_options,
        inputs.get(
            "footing_type",
            "Isolated Footing"
        ),
        0,
    )

    footing_type = st.selectbox(
        "Footing Type",
        footing_type_options,
        index=footing_index,
        key="build13_footing_type",
    )

    min_size = st.number_input(
        "Minimum Footing Size (m)",
        min_value=0.60,
        max_value=5.0,
        value=safe_float(
            inputs.get(
                "min_footing_size"
            ),
            1.0
        ),
        key="build13_min_footing",
    )

    max_size = st.number_input(
        "Maximum Footing Size (m)",
        min_value=1.0,
        max_value=10.0,
        value=safe_float(
            inputs.get(
                "max_footing_size"
            ),
            3.5
        ),
        key="build13_max_footing",
    )

    thickness = st.number_input(
        "Initial Footing Thickness (m)",
        min_value=0.20,
        max_value=1.50,
        value=safe_float(
            inputs.get(
                "initial_thickness"
            ),
            0.45
        ),
        key="build13_found_thickness",
    )

    cover = st.number_input(
        "Clear Cover (m)",
        min_value=0.025,
        max_value=0.100,
        value=safe_float(
            inputs.get(
                "clear_cover"
            ),
            0.050
        ),
        key="build13_found_cover",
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
        "Fe550",
        "Fe600",
    ]

    concrete_index = safe_index(
        concrete_options,
        inputs.get(
            "concrete_grade",
            "M25"
        ),
        1,
    )

    steel_index = safe_index(
        steel_options,
        inputs.get(
            "steel_grade",
            "Fe500"
        ),
        1,
    )

    concrete = st.selectbox(
        "Concrete Grade",
        concrete_options,
        index=concrete_index,
        key="build13_found_concrete",
    )

    steel = st.selectbox(
        "Steel Grade",
        steel_options,
        index=steel_index,
        key="build13_found_steel",
    )

    if st.button(
        "Save Foundation Inputs",
        key="build13_save_foundation_inputs",
        width="stretch",
    ):

        st.session_state.foundation_inputs = {
            "sbc": sbc,
            "foundation_depth": depth,
            "load_factor": load_factor,
            "footing_type": footing_type,
            "min_footing_size": min_size,
            "max_footing_size": max_size,
            "initial_thickness": thickness,
            "clear_cover": cover,
            "concrete_grade": concrete,
            "steel_grade": steel,
        }

        st.success(
            "Foundation inputs saved."
        )


# =========================================================
# PAGE: FOUNDATION ENGINE
# =========================================================

def page_foundation_engine():

    st.title(
        "🏗️ Foundation Engine"
    )

    column_design = safe_dict(
        st.session_state.get(
            "column_design_model"
        )
    )

    if not column_design:

        st.warning(
            "Run Column Design first."
        )

        return

    if st.button(
        "Generate Foundation Design",
        key="build13_generate_foundation",
        width="stretch",
    ):

        model = build_foundation_model(
            column_design,
            st.session_state.foundation_inputs,
            st.session_state.soil_data,
            st.session_state.material_data,
        )

        st.session_state.foundation_model = (
            model
        )

        update_current_project(
            foundation_created=True
        )

        st.success(
            "Preliminary foundation design generated."
        )

    data = safe_dict(
        st.session_state.get(
            "foundation_model"
        )
    )

    if data:

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Footings",
                safe_int(
                    data.get(
                        "count"
                    ),
                    0
                )
            )

        with c2:
            st.metric(
                "SBC",
                f"{safe_float(data.get('sbc')):.1f} kN/m²"
            )

        with c3:
            st.metric(
                "Estimated Steel",
                f"{safe_float(data.get('total_estimated_steel_kg')):.1f} kg"
            )

        st.dataframe(
            data.get(
                "footings",
                []
            ),
            width="stretch",
        )


# =========================================================
# PAGE: FOUNDATION SUMMARY
# =========================================================

def page_foundation_summary():

    st.title(
        "📋 Foundation Summary"
    )

    data = safe_dict(
        st.session_state.get(
            "foundation_model"
        )
    )

    if not data:

        st.info(
            "Foundation model not generated yet."
        )

        return

    footings = data.get(
        "footings",
        []
    )

    if not footings:

        st.warning(
            "No footing data available."
        )

        return

    passed = sum(
        1
        for footing in footings
        if footing.get(
            "sbc_check"
        ) == "PASS"
    )

    failed = (
        len(footings)
        - passed
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric(
            "Total Footings",
            len(footings)
        )

    with c2:
        st.metric(
            "SBC PASS",
            passed
        )

    with c3:
        st.metric(
            "SBC FAIL",
            failed
        )

    if failed:

        st.error(
            "Some preliminary footing pressures exceed SBC."
        )

    else:

        st.success(
            "All preliminary footing soil-pressure checks pass."
        )

    st.subheader(
        "Footing Schedule"
    )

    schedule = []

    for footing in footings:

        schedule.append(
            {
                "Footing": footing.get(
                    "footing_id",
                    ""
                ),
                "Column": footing.get(
                    "column_id",
                    ""
                ),
                "Grid": footing.get(
                    "grid",
                    ""
                ),
                "Size (m)": round(
                    safe_float(
                        footing.get(
                            "size_m"
                        )
                    ),
                    2
                ),
                "Thickness (m)": round(
                    safe_float(
                        footing.get(
                            "thickness_m"
                        )
                    ),
                    2
                ),
                "Pressure (kPa)": round(
                    safe_float(
                        footing.get(
                            "soil_pressure_kPa"
                        )
                    ),
                    2
                ),
                "SBC Check": footing.get(
                    "sbc_check",
                    ""
                ),
            }
        )

    st.dataframe(
        schedule,
        width="stretch",
    )


# =========================================================
# PAGE: ENGINEER REVIEW
# =========================================================

def page_engineer_review():

    st.title(
        "👷 Engineer Review"
    )

    st.subheader(
        "RAZASTR Approval Workflow"
    )

    review = build_engineer_review()

    st.dataframe(
        review,
        width="stretch",
    )

    st.divider()

    st.warning(
        """
        FINAL ENGINEER VERIFICATION REQUIRED

        This application provides preliminary engineering
        calculations and automated layout suggestions.

        Before construction or issue-for-construction drawings,
        a qualified structural engineer must verify:

        • Architectural coordination
        • Structural analysis
        • IS 456 requirements
        • IS 875 loading
        • IS 1893 seismic requirements where applicable
        • IS 13920 ductile detailing where applicable
        • IS 1904 / applicable foundation provisions
        • Geotechnical report and actual SBC
        • Settlement
        • Punching shear
        • Flexure
        • Shear
        • Drift and serviceability
        • Wind/seismic combinations
        • Constructability
        • Reinforcement detailing
        """
    )

    if st.button(
        "Mark as Engineer Reviewed",
        key="build13_engineer_review",
        width="stretch",
    ):

        project = get_current_project()

        if project:

            project["status"] = (
                "Engineer Review Completed"
            )

        st.success(
            "Review status recorded. "
            "This does not constitute statutory approval."
        )


# =========================================================
# PAGE: REPORT
# =========================================================

def page_report():

    st.title(
        "📄 Project Report"
    )

    project = get_current_project()

    if project is None:

        st.warning(
            "Select a project first."
        )

        return

    structural = safe_dict(
        st.session_state.get(
            "structural_model"
        )
    )

    grid = safe_dict(
        st.session_state.get(
            "grid_model"
        )
    )

    columns = safe_dict(
        st.session_state.get(
            "column_model"
        )
    )

    beams = safe_dict(
        st.session_state.get(
            "beam_model"
        )
    )

    foundation = safe_dict(
        st.session_state.get(
            "foundation_model"
        )
    )

    report = {
        "application": APP_VERSION,
        "generated_at": now_string(),
        "project": project,
        "structural_model": structural,
        "grid": grid,
        "columns": columns,
        "beams": beams,
        "loads": st.session_state.get(
            "load_model"
        ),
        "slab": st.session_state.get(
            "slab_model"
        ),
        "stair": st.session_state.get(
            "stair_model"
        ),
        "foundation": foundation,
        "engineer_review": st.session_state.get(
            "engineer_review",
            []
        ),
    }

    st.json(
        report
    )

    json_text = json.dumps(
        report,
        indent=2,
        default=str
    )

    st.download_button(
        "Download Preliminary Report JSON",
        data=json_text,
        file_name=(
            f"{project.get('name', 'RAZASTR')}"
            "_preliminary_report.json"
        ),
        mime="application/json",
        key="build13_download_report",
        width="stretch",
    )


# =========================================================
# RESET APPLICATION
# =========================================================

def reset_application():

    for key in list(
        st.session_state.keys()
    ):

        del st.session_state[key]

    init_state()

    st.rerun()


# =========================================================
# GLOBAL SANITIZATION
# =========================================================

sanitize_state()


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.title(
        "🏗️ RAZASTR"
    )

    st.caption(
        APP_VERSION
    )

    projects = st.session_state.get(
        "projects",
        []
    )

    valid_projects = [
        p for p in projects
        if isinstance(p, dict)
        and p.get("id")
    ]

    if valid_projects:

        project_labels = [
            (
                p.get(
                    "name",
                    "Untitled"
                )
                + " | "
                + str(
                    p.get(
                        "id",
                        ""
                    )
                )
            )
            for p in valid_projects
        ]

        current_id = (
            st.session_state.get(
                "current_project"
            )
        )

        current_index = 0

        for i, p in enumerate(
            valid_projects
        ):

            if p.get("id") == current_id:

                current_index = i
                break

        selected_label = st.selectbox(
            "Current Project",
            project_labels,
            index=current_index,
            key="build13_current_project_selector",
        )

        selected_project = valid_projects[
            project_labels.index(
                selected_label
            )
        ]

        st.session_state.current_project = (
            selected_project.get("id")
        )

    else:

        st.info(
            "No project created."
        )

    st.divider()

    pages = [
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
    ]

    page = st.radio(
        "Navigation",
        pages,
        key="build13_navigation",
    )

    st.divider()

    if st.button(
        "🔄 Reset Session",
        key="build13_reset_session",
        width="stretch",
    ):

        reset_application()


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
    page_dxf_analysis()

elif page == "Architecture Detection":
    page_architecture_detection()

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
    page_load_engine()

elif page == "Slab Engine":
    page_slab()

elif page == "Beam Design":
    page_beam_design()

elif page == "Column Design":
    page_column_design()

elif page == "Stair Engine":
    page_stair()

elif page == "Foundation Inputs":
    page_foundation_inputs()

elif page == "Foundation Engine":
    page_foundation_engine()

elif page == "Foundation Summary":
    page_foundation_summary()

elif page == "Engineer Review":
    page_engineer_review()

elif page == "Report":
    page_report()
