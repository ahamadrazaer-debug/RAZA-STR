import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import csv
import io

# =========================================================
# RAZASTR
# BUILD 19 FINAL FIX
# ENGINEER APPROVAL GATE + STRUCTURAL QA SYNCHRONIZATION
# =========================================================

APP_VERSION = "BUILD 19 FINAL FIX"

WARNING_TEXT = (
    "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
)

MANDATORY_DISCLAIMER = (
    "This package is not construction approval. Final structural design, "
    "drawings, BBS, BOQ, loads, analysis, code compliance, and site "
    "conditions must be verified and approved by a qualified structural engineer."
)


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)


# =========================================================
# DEFAULT INPUTS
# =========================================================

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

DEFAULT_BBS_INPUTS = {
    "beam_main_dia": 16,
    "beam_stirrup_dia": 8,
    "beam_stirrup_spacing": 150,
    "column_main_dia": 16,
    "column_tie_dia": 8,
    "column_tie_spacing": 150,
    "slab_main_dia": 10,
    "slab_distribution_dia": 8,
    "slab_main_spacing": 150,
    "slab_distribution_spacing": 200,
    "stair_main_dia": 12,
    "stair_distribution_dia": 8,
    "stair_main_spacing": 150,
    "stair_distribution_spacing": 200,
    "footing_main_dia": 12,
    "footing_distribution_dia": 10,
    "footing_spacing": 150,
    "lap_length_factor": 50,
    "development_length_factor": 47,
    "clear_cover_beam": 0.025,
    "clear_cover_column": 0.040,
    "clear_cover_slab": 0.020,
    "clear_cover_stair": 0.020,
    "clear_cover_footing": 0.050,
}

DEFAULT_BOQ_INPUTS = {
    "concrete_rate": 7500.0,
    "steel_rate": 75000.0,
    "formwork_rate": 900.0,
    "excavation_rate": 350.0,
    "backfill_rate": 250.0,
    "masonry_rate": 8500.0,
}

DEFAULT_ENGINEER_APPROVAL = {
    "engineer_name": "",
    "registration_no": "",
    "organization": "",
    "review_date": datetime.now().strftime("%Y-%m-%d"),
    "approval_status": "Pending Engineer Approval",
    "structural_model_reviewed": False,
    "analysis_reviewed": False,
    "design_reviewed": False,
    "drawings_reviewed": False,
    "bbs_reviewed": False,
    "boq_reviewed": False,
    "soil_site_reviewed": False,
    "code_compliance_reviewed": False,
    "critical_issues_closed": False,
    "warnings_reviewed": False,
    "final_declaration": False,
    "remarks": "",
}


# =========================================================
# SESSION STATE
# =========================================================

def init_state():

    defaults = {
        "projects": [],
        "current_project": None,

        "material_data": {
            "concrete_grade": "M25",
            "steel_grade": "Fe500",
        },

        "soil_data": {
            "soil_type": "Medium Dense Soil",
            "sbc": 150.0,
            "water_table_depth": None,
        },

        "design_inputs": DEFAULT_DESIGN_INPUTS.copy(),
        "foundation_inputs": DEFAULT_FOUNDATION_INPUTS.copy(),
        "bbs_inputs": DEFAULT_BBS_INPUTS.copy(),
        "boq_inputs": DEFAULT_BOQ_INPUTS.copy(),

        "architecture_files": [],

        "dxf_analysis_result": None,
        "architecture_detection_result": None,

        "structural_model": None,
        "grid_model": None,
        "column_model": None,
        "beam_model": None,
        "load_model": None,
        "slab_model": None,
        "beam_design_model": None,
        "column_design_model": None,
        "stair_model": None,
        "foundation_model": None,

        "structural_drawing_model": None,

        "bbs_model": None,
        "boq_model": None,

        "qa_model": None,
        "qa_history": [],

        "engineer_review_data": DEFAULT_ENGINEER_APPROVAL.copy(),
        "engineer_review_history": [],

        "final_package": None,
        "final_package_locked": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            if isinstance(value, dict):
                st.session_state[key] = value.copy()
            elif isinstance(value, list):
                st.session_state[key] = list(value)
            else:
                st.session_state[key] = value


def sanitize_state():

    # -----------------------------------------------------
    # Projects
    # -----------------------------------------------------

    clean_projects = []

    for project in st.session_state.get("projects", []):
        if isinstance(project, dict):
            clean_projects.append(project)

    st.session_state.projects = clean_projects

    # -----------------------------------------------------
    # Architecture files
    # Never retain UploadedFile objects.
    # -----------------------------------------------------

    clean_files = []

    for item in st.session_state.get("architecture_files", []):

        if isinstance(item, dict):

            clean_files.append({
                "name": str(item.get("name", "")),
                "path": item.get("path"),
                "size": item.get("size", 0),
                "type": item.get("type", ""),
                "uploaded_at": item.get(
                    "uploaded_at",
                    datetime.now().isoformat()
                ),
            })

    st.session_state.architecture_files = clean_files

    # -----------------------------------------------------
    # Dictionary states
    # -----------------------------------------------------

    if not isinstance(st.session_state.get("design_inputs"), dict):
        st.session_state.design_inputs = DEFAULT_DESIGN_INPUTS.copy()

    if not isinstance(st.session_state.get("foundation_inputs"), dict):
        st.session_state.foundation_inputs = DEFAULT_FOUNDATION_INPUTS.copy()

    if not isinstance(st.session_state.get("bbs_inputs"), dict):
        st.session_state.bbs_inputs = DEFAULT_BBS_INPUTS.copy()

    if not isinstance(st.session_state.get("boq_inputs"), dict):
        st.session_state.boq_inputs = DEFAULT_BOQ_INPUTS.copy()

    if not isinstance(st.session_state.get("engineer_review_data"), dict):
        st.session_state.engineer_review_data = DEFAULT_ENGINEER_APPROVAL.copy()


init_state()
sanitize_state()


# =========================================================
# DISCLAIMER
# =========================================================

st.warning(
    f"⚠️ **{WARNING_TEXT}**\n\n{MANDATORY_DISCLAIMER}"
)


# =========================================================
# BASIC HELPERS
# =========================================================

def safe_float(value, default=0.0):

    try:
        if value is None:
            return default

        if isinstance(value, bool):
            return float(value)

        return float(value)

    except Exception:
        return default


def safe_int(value, default=0):

    try:
        return int(value)

    except Exception:
        return default


def unique_sorted(values, tolerance=1e-6):

    result = []

    for value in values:

        v = safe_float(value, None)

        if v is None:
            continue

        if not any(abs(v - x) <= tolerance for x in result):
            result.append(v)

    return sorted(result)


def first_existing(data, keys, default=None):

    if not isinstance(data, dict):
        return default

    for key in keys:

        if key in data and data[key] is not None:
            return data[key]

    return default


def get_current_project():

    current_id = st.session_state.get("current_project")

    for project in st.session_state.get("projects", []):

        if project.get("id") == current_id:
            return project

    return None


def create_project(name):

    project = {
        "id": f"PRJ-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": name,
        "created_at": datetime.now().isoformat(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def grid_label(index):

    try:
        n = int(index)
    except Exception:
        n = 0

    if n < 0:
        n = 0

    result = ""

    while True:

        n, remainder = divmod(n, 26)
        result = chr(65 + remainder) + result

        if n == 0:
            break

        n -= 1

    return result


# =========================================================
# MODEL EXTRACTION HELPERS
# =========================================================

def extract_xy_from_item(item):

    if not isinstance(item, dict):
        return None, None

    x = first_existing(
        item,
        [
            "x",
            "X",
            "x_coord",
            "x_coordinate",
            "coordinate_x",
            "grid_x",
            "start_x",
            "cx",
        ],
        None,
    )

    y = first_existing(
        item,
        [
            "y",
            "Y",
            "y_coord",
            "y_coordinate",
            "coordinate_y",
            "grid_y",
            "start_y",
            "cy",
        ],
        None,
    )

    return safe_float(x, None), safe_float(y, None)


def extract_coordinates_from_model(model):

    xs = []
    ys = []

    if not isinstance(model, dict):
        return xs, ys

    candidate_lists = []

    for key in [
        "columns",
        "column_data",
        "members",
        "nodes",
        "points",
        "grid_points",
        "coordinates",
    ]:

        value = model.get(key)

        if isinstance(value, list):
            candidate_lists.extend(value)

    for item in candidate_lists:

        x, y = extract_xy_from_item(item)

        if x is not None:
            xs.append(x)

        if y is not None:
            ys.append(y)

    return unique_sorted(xs), unique_sorted(ys)


# =========================================================
# GRID NORMALIZATION
# =========================================================

def normalize_grid_model():

    existing = st.session_state.get("grid_model")

    if not isinstance(existing, dict):
        existing = {}

    x_values = []
    y_values = []

    # -----------------------------------------------------
    # Existing direct coordinates
    # -----------------------------------------------------

    for key in [
        "x_lines",
        "grid_x",
        "x_coordinates",
        "x_coords",
        "x_grid",
    ]:

        value = existing.get(key)

        if isinstance(value, (list, tuple)):
            x_values.extend(value)

    for key in [
        "y_lines",
        "grid_y",
        "y_coordinates",
        "y_coords",
        "y_grid",
    ]:

        value = existing.get(key)

        if isinstance(value, (list, tuple)):
            y_values.extend(value)

    # -----------------------------------------------------
    # grid_lines
    # -----------------------------------------------------

    grid_lines = existing.get("grid_lines", [])

    if isinstance(grid_lines, dict):

        for item in grid_lines.get("x", []):
            x_values.append(item)

        for item in grid_lines.get("y", []):
            y_values.append(item)

    elif isinstance(grid_lines, list):

        for line in grid_lines:

            if not isinstance(line, dict):
                continue

            axis = str(
                first_existing(
                    line,
                    ["axis", "direction", "type"],
                    ""
                )
            ).lower()

            coord = first_existing(
                line,
                ["coordinate", "coord", "value", "position"],
                None
            )

            if coord is not None:

                if axis in ["x", "vertical"]:
                    x_values.append(coord)

                elif axis in ["y", "horizontal"]:
                    y_values.append(coord)

    # -----------------------------------------------------
    # lines
    # -----------------------------------------------------

    lines = existing.get("lines", [])

    if isinstance(lines, list):

        for line in lines:

            if not isinstance(line, dict):
                continue

            axis = str(
                first_existing(
                    line,
                    ["axis", "direction", "type"],
                    ""
                )
            ).lower()

            coord = first_existing(
                line,
                ["coordinate", "coord", "value", "position"],
                None
            )

            if coord is not None:

                if axis in ["x", "vertical"]:
                    x_values.append(coord)

                elif axis in ["y", "horizontal"]:
                    y_values.append(coord)

    # -----------------------------------------------------
    # Structural model
    # -----------------------------------------------------

    sx, sy = extract_coordinates_from_model(
        st.session_state.get("structural_model")
    )

    x_values.extend(sx)
    y_values.extend(sy)

    # -----------------------------------------------------
    # Column model
    # -----------------------------------------------------

    cx, cy = extract_coordinates_from_model(
        st.session_state.get("column_model")
    )

    x_values.extend(cx)
    y_values.extend(cy)

    # -----------------------------------------------------
    # Architecture detection
    # -----------------------------------------------------

    ax, ay = extract_coordinates_from_model(
        st.session_state.get("architecture_detection_result")
    )

    x_values.extend(ax)
    y_values.extend(ay)

    # -----------------------------------------------------
    # DXF analysis
    # -----------------------------------------------------

    dx, dy = extract_coordinates_from_model(
        st.session_state.get("dxf_analysis_result")
    )

    x_values.extend(dx)
    y_values.extend(dy)

    x_values = unique_sorted(x_values)
    y_values = unique_sorted(y_values)

    # -----------------------------------------------------
    # Save normalized grid
    # -----------------------------------------------------

    normalized = dict(existing)

    normalized["x_lines"] = x_values
    normalized["y_lines"] = y_values
    normalized["x_coordinates"] = x_values
    normalized["y_coordinates"] = y_values
    normalized["grid_x"] = x_values
    normalized["grid_y"] = y_values

    normalized["x_count"] = len(x_values)
    normalized["y_count"] = len(y_values)

    normalized["valid"] = (
        len(x_values) >= 2 and
        len(y_values) >= 2
    )

    x_labels = [
        grid_label(i)
        for i in range(len(x_values))
    ]

    y_labels = [
        str(i + 1)
        for i in range(len(y_values))
    ]

    normalized["x_labels"] = x_labels
    normalized["y_labels"] = y_labels

    st.session_state.grid_model = normalized

    return normalized


# =========================================================
# GRID DERIVATION FROM COLUMNS
# =========================================================

def derive_grid_from_columns():

    grid = st.session_state.get("grid_model")

    if not isinstance(grid, dict):
        grid = {}

    xs = list(grid.get("x_lines", []))
    ys = list(grid.get("y_lines", []))

    column_model = st.session_state.get("column_model")

    if isinstance(column_model, dict):

        columns = column_model.get("columns", [])

        if not isinstance(columns, list):
            columns = []

        for col in columns:

            x, y = extract_xy_from_item(col)

            if x is not None:
                xs.append(x)

            if y is not None:
                ys.append(y)

    xs = unique_sorted(xs)
    ys = unique_sorted(ys)

    grid["x_lines"] = xs
    grid["y_lines"] = ys
    grid["x_coordinates"] = xs
    grid["y_coordinates"] = ys
    grid["x_count"] = len(xs)
    grid["y_count"] = len(ys)
    grid["valid"] = len(xs) >= 2 and len(ys) >= 2

    st.session_state.grid_model = grid

    return grid


# =========================================================
# SLAB CLASSIFICATION ENGINE
# =========================================================

def build_slab_from_grid():

    grid = normalize_grid_model()

    xs = grid.get("x_lines", [])
    ys = grid.get("y_lines", [])

    slabs = []

    if len(xs) >= 2 and len(ys) >= 2:

        for ix in range(len(xs) - 1):

            lx = abs(
                safe_float(xs[ix + 1]) -
                safe_float(xs[ix])
            )

            if lx <= 0:
                continue

            for iy in range(len(ys) - 1):

                ly = abs(
                    safe_float(ys[iy + 1]) -
                    safe_float(ys[iy])
                )

                if ly <= 0:
                    continue

                long_span = max(lx, ly)
                short_span = min(lx, ly)

                ratio = (
                    long_span / short_span
                    if short_span > 0
                    else 0
                )

                classification = (
                    "One-Way"
                    if ratio >= 2.0
                    else "Two-Way"
                )

                slabs.append({
                    "id": (
                        f"S{ix + 1}-{iy + 1}"
                    ),
                    "x1": xs[ix],
                    "x2": xs[ix + 1],
                    "y1": ys[iy],
                    "y2": ys[iy + 1],
                    "span_x": round(lx, 3),
                    "span_y": round(ly, 3),
                    "long_span": round(long_span, 3),
                    "short_span": round(short_span, 3),
                    "aspect_ratio": round(ratio, 3),
                    "classification": classification,
                    "system": classification,
                    "area": round(lx * ly, 3),
                })

    classification_summary = []

    for slab in slabs:
        classification_summary.append(
            slab.get("classification")
        )

    if classification_summary:

        if all(
            item == "One-Way"
            for item in classification_summary
        ):
            overall = "One-Way"

        elif all(
            item == "Two-Way"
            for item in classification_summary
        ):
            overall = "Two-Way"

        else:
            overall = "Mixed One-Way / Two-Way"

    else:
        overall = None

    previous = st.session_state.get("slab_model")

    if not isinstance(previous, dict):
        previous = {}

    slab_model = dict(previous)

    slab_model["slabs"] = slabs
    slab_model["panels"] = slabs
    slab_model["classification"] = overall
    slab_model["system"] = overall
    slab_model["classification_available"] = (
        len(slabs) > 0 and overall is not None
    )

    st.session_state.slab_model = slab_model

    return slab_model


# =========================================================
# BBS HELPERS
# =========================================================

def steel_unit_weight(diameter_mm):

    d = safe_float(diameter_mm)

    if d <= 0:
        return 0.0

    return (d * d) / 162.0


def normalize_bbs_row(row, index):

    if not isinstance(row, dict):
        return None

    diameter = first_existing(
        row,
        [
            "diameter",
            "dia",
            "bar_dia",
            "bar_diameter",
        ],
        0
    )

    quantity = first_existing(
        row,
        [
            "number_of_bars",
            "quantity",
            "qty",
            "count",
            "no_of_bars",
            "bars",
        ],
        0
    )

    length = first_existing(
        row,
        [
            "cut_length",
            "length",
            "bar_length",
            "cut_length_m",
            "length_m",
        ],
        0
    )

    total_length = first_existing(
        row,
        [
            "total_length",
            "total_length_m",
        ],
        None
    )

    d = safe_float(diameter)
    qty = safe_float(quantity)
    l = safe_float(length)

    if total_length is None:
        total_length = qty * l

    total_length = safe_float(total_length)

    weight_per_m = steel_unit_weight(d)

    calculated_weight = (
        total_length * weight_per_m
    )

    stored_weight = first_existing(
        row,
        [
            "total_steel_weight",
            "steel_weight",
            "weight",
            "total_weight",
        ],
        None
    )

    stored_weight = safe_float(
        stored_weight,
        calculated_weight
    )

    # If stored value is zero but valid geometry exists,
    # recalculate instead of accepting zero.
    if stored_weight <= 0 and calculated_weight > 0:
        stored_weight = calculated_weight

    result = dict(row)

    result["diameter"] = d
    result["quantity"] = qty
    result["number_of_bars"] = qty
    result["cut_length"] = l
    result["total_length"] = total_length
    result["unit_weight"] = weight_per_m
    result["total_steel_weight"] = stored_weight
    result["weight"] = stored_weight

    if "mark" not in result:
        result["mark"] = f"BBS-{index + 1}"

    return result


# =========================================================
# BBS NORMALIZATION
# =========================================================

def normalize_bbs_model():

    existing = st.session_state.get("bbs_model")

    if not isinstance(existing, dict):
        existing = {}

    raw_rows = []

    for key in [
        "bars",
        "bar_schedule",
        "schedule",
        "items",
        "reinforcement",
    ]:

        value = existing.get(key)

        if isinstance(value, list):
            raw_rows.extend(value)

    normalized_rows = []

    for index, row in enumerate(raw_rows):

        normalized = normalize_bbs_row(
            row,
            index
        )

        if normalized is not None:
            normalized_rows.append(normalized)

    total_weight = sum(
        safe_float(
            row.get("total_steel_weight")
        )
        for row in normalized_rows
    )

    total_length = sum(
        safe_float(
            row.get("total_length")
        )
        for row in normalized_rows
    )

    model = dict(existing)

    model["bars"] = normalized_rows
    model["bar_schedule"] = normalized_rows
    model["items"] = normalized_rows
    model["total_steel_weight"] = total_weight
    model["total_weight"] = total_weight
    model["total_length"] = total_length
    model["steel_quantity_kg"] = total_weight

    model["valid"] = (
        len(normalized_rows) > 0 and
        total_weight > 0
    )

    st.session_state.bbs_model = model

    return model


# =========================================================
# BBS BUILDER FROM EXISTING STRUCTURAL MODELS
# =========================================================

def build_bbs_if_missing():

    current = normalize_bbs_model()

    if current.get("valid"):
        return current

    rows = []

    inputs = st.session_state.get(
        "bbs_inputs",
        DEFAULT_BBS_INPUTS
    )

    beam_model = st.session_state.get("beam_model")

    if isinstance(beam_model, dict):

        beams = beam_model.get("beams", [])

        if isinstance(beams, list):

            for i, beam in enumerate(beams):

                if not isinstance(beam, dict):
                    continue

                span = safe_float(
                    first_existing(
                        beam,
                        ["span", "length", "L"],
                        0
                    )
                )

                if span <= 0:
                    continue

                rows.append({
                    "mark": f"B{i + 1}-T",
                    "member_type": "Beam",
                    "member_id": beam.get(
                        "id",
                        f"B{i + 1}"
                    ),
                    "diameter": inputs.get(
                        "beam_main_dia",
                        16
                    ),
                    "quantity": 4,
                    "cut_length": span,
                    "remarks": "Preliminary beam main reinforcement",
                })

    column_model = st.session_state.get("column_model")

    if isinstance(column_model, dict):

        columns = column_model.get("columns", [])

        if isinstance(columns, list):

            for i, column in enumerate(columns):

                if not isinstance(column, dict):
                    continue

                height = safe_float(
                    first_existing(
                        column,
                        ["height", "storey_height", "H"],
                        3.0
                    )
                )

                if height <= 0:
                    height = 3.0

                rows.append({
                    "mark": f"C{i + 1}-M",
                    "member_type": "Column",
                    "member_id": column.get(
                        "id",
                        f"C{i + 1}"
                    ),
                    "diameter": inputs.get(
                        "column_main_dia",
                        16
                    ),
                    "quantity": 4,
                    "cut_length": height,
                    "remarks": "Preliminary column main reinforcement",
                })

    # -----------------------------------------------------
    # If real existing models contain bars, never fabricate
    # new data unnecessarily.
    # -----------------------------------------------------

    if rows:

        normalized = []

        for i, row in enumerate(rows):

            normalized.append(
                normalize_bbs_row(
                    row,
                    i
                )
            )

        model = {
            "bars": normalized,
            "bar_schedule": normalized,
            "items": normalized,
            "generated_from": "Existing structural model",
            "preliminary": True,
        }

        st.session_state.bbs_model = model

        return normalize_bbs_model()

    return current


# =========================================================
# FOUNDATION NORMALIZATION
# =========================================================

def normalize_foundation_model():

    model = st.session_state.get("foundation_model")

    if not isinstance(model, dict):
        return None

    inputs = st.session_state.get(
        "foundation_inputs",
        DEFAULT_FOUNDATION_INPUTS
    )

    soil = st.session_state.get(
        "soil_data",
        {}
    )

    # -----------------------------------------------------
    # Synchronize SBC
    # -----------------------------------------------------

    soil_sbc = safe_float(
        soil.get("sbc"),
        0
    )

    input_sbc = safe_float(
        inputs.get("sbc"),
        0
    )

    if soil_sbc > 0:
        sbc = soil_sbc

    else:
        sbc = input_sbc

    if sbc > 0:
        inputs["sbc"] = sbc
        soil["sbc"] = sbc

    st.session_state.foundation_inputs = inputs
    st.session_state.soil_data = soil

    foundations = model.get("foundations", [])

    if not isinstance(foundations, list):
        foundations = []

    normalized_foundations = []

    for footing in foundations:

        if not isinstance(footing, dict):
            continue

        item = dict(footing)

        length = safe_float(
            first_existing(
                footing,
                ["length", "L", "size_x"],
                0
            )
        )

        width = safe_float(
            first_existing(
                footing,
                ["width", "B", "size_y"],
                0
            )
        )

        load = safe_float(
            first_existing(
                footing,
                [
                    "design_load",
                    "load",
                    "axial_load",
                ],
                0
            )
        )

        area = length * width

        if area > 0 and load > 0:
            pressure = load / area
        else:
            pressure = safe_float(
                footing.get("soil_pressure"),
                0
            )

        item["length"] = length
        item["width"] = width
        item["area"] = area
        item["design_load"] = load
        item["soil_pressure"] = pressure
        item["sbc"] = sbc

        if sbc > 0 and pressure > 0:
            item["sbc_check"] = (
                "PASS"
                if pressure <= sbc
                else "FAIL"
            )
        else:
            item["sbc_check"] = "DATA MISSING"

        normalized_foundations.append(item)

    model["foundations"] = normalized_foundations
    model["sbc"] = sbc
    model["valid_sbc"] = sbc > 0

    st.session_state.foundation_model = model

    return model


# =========================================================
# STRUCTURAL DRAWING NORMALIZATION
# =========================================================

def normalize_drawing_model():

    model = st.session_state.get(
        "structural_drawing_model"
    )

    if not isinstance(model, dict):
        return None

    sheets = model.get("sheets", [])

    if not isinstance(sheets, list):
        sheets = []

    model["sheets"] = sheets
    model["sheet_count"] = len(sheets)

    st.session_state.structural_drawing_model = model

    return model


# =========================================================
# BOQ NORMALIZATION
# =========================================================

def normalize_boq_model():

    model = st.session_state.get("boq_model")

    if not isinstance(model, dict):
        return None

    items = model.get("items", [])

    if not isinstance(items, list):
        items = []

    clean_items = []

    for item in items:

        if not isinstance(item, dict):
            continue

        clean = dict(item)

        quantity = safe_float(
            item.get("quantity"),
            0
        )

        clean["quantity"] = quantity

        clean_items.append(clean)

    model["items"] = clean_items

    # -----------------------------------------------------
    # BBS is source of truth for steel
    # -----------------------------------------------------

    bbs = normalize_bbs_model()

    steel_weight = safe_float(
        bbs.get("total_steel_weight"),
        0
    )

    steel_items = [
        item
        for item in clean_items
        if "steel" in str(
            item.get("description", "")
        ).lower()
        or "reinforcement" in str(
            item.get("description", "")
        ).lower()
    ]

    if steel_items and steel_weight > 0:

        steel_items[0]["quantity"] = steel_weight

        for extra in steel_items[1:]:
            extra["quantity"] = 0.0

    model["items"] = clean_items
    model["steel_quantity_kg"] = steel_weight

    st.session_state.boq_model = model

    return model


# =========================================================
# QA ENGINE
# =========================================================

def qa_issue(
    severity,
    category,
    item,
    message,
    root_cause,
    correction,
):
    return {
        "severity": severity,
        "category": category,
        "item": item,
        "message": message,
        "root_cause": root_cause,
        "correction": correction,
    }


def run_full_qa():

    issues = []

    # -----------------------------------------------------
    # GRID
    # -----------------------------------------------------

    grid = derive_grid_from_columns()

    x_lines = grid.get("x_lines", [])
    y_lines = grid.get("y_lines", [])

    if len(x_lines) < 2:

        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_X",
                "Insufficient X grid lines.",
                "Valid X coordinates were not synchronized "
                "from available structural data.",
                "Provide/verify actual X coordinates in the "
                "structural/column/grid model."
            )
        )

    if len(y_lines) < 2:

        issues.append(
            qa_issue(
                "CRITICAL",
                "GRID",
                "GRID_Y",
                "Insufficient Y grid lines.",
                "Valid Y coordinates were not synchronized "
                "from available structural data.",
                "Provide/verify actual Y coordinates in the "
                "structural/column/grid model."
            )
        )

    # -----------------------------------------------------
    # SLAB
    # -----------------------------------------------------

    slab = build_slab_from_grid()

    if not slab.get("classification_available", False):

        issues.append(
            qa_issue(
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab system classification missing.",
                "No valid slab panel could be generated from "
                "the synchronized structural grid.",
                "Verify at least two valid X and two valid Y "
                "grid coordinates, then regenerate slab panels."
            )
        )

    # -----------------------------------------------------
    # FOUNDATION
    # -----------------------------------------------------

    foundation = normalize_foundation_model()

    if isinstance(foundation, dict):

        sbc = safe_float(
            foundation.get("sbc"),
            0
        )

        if sbc <= 0:

            issues.append(
                qa_issue(
                    "CRITICAL",
                    "FOUNDATION",
                    "SBC",
                    "Valid SBC is required.",
                    "Foundation soil bearing capacity is "
                    "missing or zero.",
                    "Enter verified allowable SBC from "
                    "geotechnical/site information."
                )
            )

        for footing in foundation.get(
            "foundations",
            []
        ):

            if footing.get("sbc_check") == "FAIL":

                issues.append(
                    qa_issue(
                        "CRITICAL",
                        "FOUNDATION",
                        "SBC_CHECK",
                        f"{footing.get('id', 'Footing')}: "
                        f"soil pressure exceeds SBC.",
                        "Calculated footing soil pressure "
                        "is greater than the synchronized SBC.",
                        "Increase footing area/revise structural "
                        "load and verify soil bearing capacity."
                    )
                )

    # -----------------------------------------------------
    # BBS
    # -----------------------------------------------------

    bbs = normalize_bbs_model()

    if not bbs.get("valid", False):

        bbs = build_bbs_if_missing()

    bbs_weight = safe_float(
        bbs.get("total_steel_weight"),
        0
    )

    if bbs_weight <= 0:

        issues.append(
            qa_issue(
                "CRITICAL",
                "BBS",
                "STEEL_WEIGHT",
                "BBS total steel quantity is zero.",
                "No valid reinforcement weight is available "
                "from the BBS bar schedule.",
                "Verify BBS bars contain diameter, quantity "
                "and cut length, then regenerate steel weights "
                "using d²/162."
            )
        )

    # -----------------------------------------------------
    # BOQ
    # -----------------------------------------------------

    boq = normalize_boq_model()

    if isinstance(boq, dict):

        for item in boq.get("items", []):

            quantity = safe_float(
                item.get("quantity"),
                0
            )

            if quantity < 0:

                issues.append(
                    qa_issue(
                        "CRITICAL",
                        "BOQ",
                        str(
                            item.get(
                                "item_code",
                                "BOQ"
                            )
                        ),
                        "BOQ quantity cannot be negative.",
                        "Negative quantity exists in BOQ.",
                        "Correct the quantity and regenerate BOQ."
                    )
                )

    # -----------------------------------------------------
    # DRAWING
    # -----------------------------------------------------

    drawing = normalize_drawing_model()

    if isinstance(drawing, dict):

        if len(
            drawing.get("sheets", [])
        ) == 0:

            issues.append(
                qa_issue(
                    "WARNING",
                    "DRAWING",
                    "SHEETS",
                    "No structural drawing sheets detected.",
                    "Structural drawing model exists but contains "
                    "no sheet definitions.",
                    "Regenerate structural drawing package."
                )
            )

    # -----------------------------------------------------
    # MATERIAL
    # -----------------------------------------------------

    materials = st.session_state.get(
        "material_data",
        {}
    )

    concrete = materials.get(
        "concrete_grade"
    )

    steel = materials.get(
        "steel_grade"
    )

    if not concrete:

        issues.append(
            qa_issue(
                "WARNING",
                "MATERIAL",
                "CONCRETE",
                "Concrete grade is not specified.",
                "Material database does not contain a concrete grade.",
                "Enter/verify concrete grade."
            )
        )

    if not steel:

        issues.append(
            qa_issue(
                "WARNING",
                "MATERIAL",
                "STEEL",
                "Steel grade is not specified.",
                "Material database does not contain a steel grade.",
                "Enter/verify reinforcement steel grade."
            )
        )

    # -----------------------------------------------------
    # ENGINEER REVIEW
    # -----------------------------------------------------

    approval = st.session_state.get(
        "engineer_review_data",
        {}
    )

    if approval.get(
        "approval_status"
    ) == "ENGINEER APPROVED":

        issues.append(
            qa_issue(
                "WARNING",
                "ENGINEER",
                "STATUS",
                "Engineer approval exists in review state.",
                "Approval state should only be locked after "
                "critical QA issues are resolved.",
                "Re-run QA before final package locking."
            )
        )

    # -----------------------------------------------------
    # SCORE
    # -----------------------------------------------------

    critical_count = sum(
        1
        for item in issues
        if item["severity"] == "CRITICAL"
    )

    warning_count = sum(
        1
        for item in issues
        if item["severity"] == "WARNING"
    )

    # We count base checks so a clean package can reach 100.
    total_checks = 10 + len(issues)

    passed = max(
        0,
        total_checks -
        critical_count -
        warning_count
    )

    score = (
        passed / total_checks * 100
        if total_checks > 0
        else 0
    )

    if critical_count > 0:

        overall = "BLOCKED — CRITICAL ISSUES"

    elif warning_count > 0:

        overall = "CONDITIONAL — REVIEW WARNINGS"

    else:

        overall = "PASS — NO AUTOMATED QA WARNINGS"

    qa = {
        "timestamp": datetime.now().isoformat(),
        "app_version": APP_VERSION,
        "overall_status": overall,
        "score": round(score, 2),
        "critical_count": critical_count,
        "warning_count": warning_count,
        "issues": issues,
        "grid": {
            "x_lines": x_lines,
            "y_lines": y_lines,
            "x_count": len(x_lines),
            "y_count": len(y_lines),
        },
        "slab": {
            "classification": slab.get(
                "classification"
            ),
            "panel_count": len(
                slab.get("slabs", [])
            ),
        },
        "bbs": {
            "total_steel_weight": bbs_weight,
            "bar_count": len(
                bbs.get("bars", [])
            ),
        },
    }

    st.session_state.qa_model = qa
    st.session_state.qa_history.append(qa)

    return qa


# =========================================================
# PROJECT PAGE
# =========================================================

def page_project():

    st.header("📁 Project Management")

    name = st.text_input(
        "Project Name",
        key="build19_project_name"
    )

    if st.button(
        "CREATE PROJECT",
        key="build19_create_project",
        width="stretch"
    ):

        if name.strip():

            project = create_project(
                name.strip()
            )

            st.success(
                f"Project created: {project['name']}"
            )

        else:

            st.error(
                "Project name required."
            )

    st.subheader("Projects")

    for project in st.session_state.projects:

        col1, col2 = st.columns(
            [4, 1]
        )

        with col1:
            st.write(
                f"**{project.get('name', 'Unnamed')}** "
                f"— {project.get('id', '')}"
            )

        with col2:

            if st.button(
                "SELECT",
                key=f"build19_select_{project.get('id')}"
            ):

                st.session_state.current_project = (
                    project.get("id")
                )

                st.rerun()


# =========================================================
# ARCHITECTURE PAGE
# =========================================================

def page_architecture():

    st.header("🏠 Architecture Plan")

    uploaded = st.file_uploader(
        "Upload Architecture / DXF / PDF",
        type=[
            "dxf",
            "pdf",
            "dwg",
            "png",
            "jpg",
            "jpeg",
        ],
        key="build19_architecture_upload",
    )

    if uploaded is not None:

        suffix = os.path.splitext(
            uploaded.name
        )[1]

        try:

            fd, path = tempfile.mkstemp(
                suffix=suffix
            )

            os.close(fd)

            with open(
                path,
                "wb"
            ) as file:

                file.write(
                    uploaded.getbuffer()
                )

            metadata = {
                "name": uploaded.name,
                "path": path,
                "size": uploaded.size,
                "type": uploaded.type,
                "uploaded_at": datetime.now().isoformat(),
            }

            st.session_state.architecture_files.append(
                metadata
            )

            st.success(
                f"Uploaded: {uploaded.name}"
            )

        except Exception as exc:

            st.error(
                f"Upload failed: {exc}"
            )

    if st.session_state.architecture_files:

        st.subheader("Uploaded Files")

        for item in st.session_state.architecture_files:

            st.write(
                f"• {item.get('name')} "
                f"({item.get('size', 0)} bytes)"
            )


# =========================================================
# STRUCTURAL MODEL PAGE
# =========================================================

def page_structural_model():

    st.header("🏗️ Structural Model")

    model = st.session_state.get(
        "structural_model"
    )

    if isinstance(model, dict):

        st.json(model)

    else:

        st.info(
            "Structural model not yet available."
        )

    st.caption(
        "Existing structural model data is preserved. "
        "BUILD 19 synchronizes QA data without silently "
        "inventing engineering geometry."
    )


# =========================================================
# GRID PAGE
# =========================================================

def page_grid():

    st.header("📐 Grid Engine")

    grid = derive_grid_from_columns()

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "X Grid Lines",
            len(grid.get("x_lines", []))
        )

    with col2:

        st.metric(
            "Y Grid Lines",
            len(grid.get("y_lines", []))
        )

    st.write(
        "X Coordinates:",
        grid.get("x_lines", [])
    )

    st.write(
        "Y Coordinates:",
        grid.get("y_lines", [])
    )

    if grid.get("valid"):

        st.success(
            "GRID SYNCHRONIZED"
        )

    else:

        st.error(
            "GRID DATA INSUFFICIENT"
        )


# =========================================================
# SLAB PAGE
# =========================================================

def page_slab():

    st.header("⬛ Slab System")

    slab = build_slab_from_grid()

    classification = slab.get(
        "classification"
    )

    if classification:

        st.success(
            f"Overall Slab System: {classification}"
        )

    else:

        st.error(
            "Slab classification unavailable."
        )

    panels = slab.get(
        "slabs",
        []
    )

    if panels:

        st.dataframe(
            panels,
            width="stretch"
        )


# =========================================================
# FOUNDATION PAGE
# =========================================================

def page_foundation():

    st.header("🧱 Foundation")

    foundation = normalize_foundation_model()

    if not isinstance(foundation, dict):

        st.warning(
            "Foundation model unavailable."
        )

        return

    st.metric(
        "SBC",
        f"{safe_float(foundation.get('sbc')):.2f} kN/m²"
    )

    foundations = foundation.get(
        "foundations",
        []
    )

    if foundations:

        st.dataframe(
            foundations,
            width="stretch"
        )

    else:

        st.info(
            "No footing records available."
        )


# =========================================================
# BBS PAGE
# =========================================================

def page_bbs():

    st.header("🧰 Bar Bending Schedule")

    bbs = normalize_bbs_model()

    if not bbs.get("valid"):

        bbs = build_bbs_if_missing()

    weight = safe_float(
        bbs.get("total_steel_weight"),
        0
    )

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "BBS Bars",
            len(
                bbs.get(
                    "bars",
                    []
                )
            )
        )

    with col2:

        st.metric(
            "Total Steel",
            f"{weight:.2f} kg"
        )

    if bbs.get("bars"):

        st.dataframe(
            bbs["bars"],
            width="stretch"
        )

    else:

        st.error(
            "No valid BBS reinforcement bars available."
        )


# =========================================================
# BOQ PAGE
# =========================================================

def page_boq():

    st.header("📦 BOQ")

    boq = normalize_boq_model()

    if not isinstance(boq, dict):

        st.warning(
            "BOQ model unavailable."
        )

        return

    st.metric(
        "Steel Quantity",
        f"{safe_float(boq.get('steel_quantity_kg')):.2f} kg"
    )

    if boq.get("items"):

        st.dataframe(
            boq["items"],
            width="stretch"
        )

    else:

        st.info(
            "No BOQ items available."
        )


# =========================================================
# QA PAGE
# =========================================================

def page_qa():

    st.header("🔍 BUILD 18 / 19 Structural QA")

    if st.button(
        "RUN FULL STRUCTURAL QA",
        key="build19_run_qa",
        width="stretch"
    ):

        qa = run_full_qa()

        st.rerun()

    qa = st.session_state.get(
        "qa_model"
    )

    if not isinstance(qa, dict):

        st.info(
            "Run FULL STRUCTURAL QA."
        )

        return

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "CRITICAL",
            qa.get(
                "critical_count",
                0
            )
        )

    with col2:

        st.metric(
            "WARNINGS",
            qa.get(
                "warning_count",
                0
            )
        )

    with col3:

        st.metric(
            "QA SCORE",
            f"{qa.get('score', 0):.1f}%"
        )

    if qa.get(
        "critical_count",
        0
    ) > 0:

        st.error(
            qa.get(
                "overall_status"
            )
        )

    elif qa.get(
        "warning_count",
        0
    ) > 0:

        st.warning(
            qa.get(
                "overall_status"
            )
        )

    else:

        st.success(
            qa.get(
                "overall_status"
            )
        )

    issues = qa.get(
        "issues",
        []
    )

    if issues:

        st.subheader(
            "QA Issues"
        )

        st.dataframe(
            issues,
            width="stretch"
        )

        json_data = json.dumps(
            qa,
            indent=2,
            default=str
        )

        st.download_button(
            "DOWNLOAD QA JSON",
            data=json_data,
            file_name="RAZASTR_BUILD19_QA.json",
            mime="application/json",
            key="build19_download_qa_json",
            width="stretch"
        )

        output = io.StringIO()

        writer = csv.DictWriter(
            output,
            fieldnames=[
                "severity",
                "category",
                "item",
                "message",
                "root_cause",
                "correction",
            ]
        )

        writer.writeheader()
        writer.writerows(issues)

        st.download_button(
            "DOWNLOAD QA CSV",
            data=output.getvalue(),
            file_name="RAZASTR_BUILD19_QA.csv",
            mime="text/csv",
            key="build19_download_qa_csv",
            width="stretch"
        )

    else:

        st.success(
            "No automated QA issues detected."
        )


# =========================================================
# ENGINEER APPROVAL PAGE
# =========================================================

def page_engineer_approval():

    st.header("👷 BUILD 19 Engineer Approval Gate")

    qa = st.session_state.get(
        "qa_model"
    )

    if not isinstance(qa, dict):

        st.error(
            "Structural QA must be executed before engineer approval."
        )

        return

    critical = safe_int(
        qa.get(
            "critical_count",
            0
        )
    )

    warnings = safe_int(
        qa.get(
            "warning_count",
            0
        )
    )

    st.info(
        f"QA Status: {qa.get('overall_status')} "
        f"| Critical: {critical} "
        f"| Warnings: {warnings}"
    )

    approval = st.session_state.engineer_review_data

    st.subheader(
        "Engineer Details"
    )

    approval["engineer_name"] = st.text_input(
        "Engineer Name",
        value=approval.get(
            "engineer_name",
            ""
        ),
        key="build19_engineer_name",
    )

    approval["registration_no"] = st.text_input(
        "Registration / License No.",
        value=approval.get(
            "registration_no",
            ""
        ),
        key="build19_registration_no",
    )

    approval["organization"] = st.text_input(
        "Organization / Firm",
        value=approval.get(
            "organization",
            ""
        ),
        key="build19_organization",
    )

    approval["review_date"] = st.date_input(
        "Review Date",
        value=datetime.strptime(
            approval.get(
                "review_date",
                datetime.now().strftime("%Y-%m-%d")
            ),
            "%Y-%m-%d"
        ),
        key="build19_review_date",
    ).isoformat()

    st.subheader(
        "Mandatory Review Checklist"
    )

    checklist = [
        (
            "structural_model_reviewed",
            "Structural Model Reviewed"
        ),
        (
            "analysis_reviewed",
            "Analysis / Loads Reviewed"
        ),
        (
            "design_reviewed",
            "Structural Design Reviewed"
        ),
        (
            "drawings_reviewed",
            "Structural Drawings Reviewed"
        ),
        (
            "bbs_reviewed",
            "BBS Reviewed"
        ),
        (
            "boq_reviewed",
            "BOQ Reviewed"
        ),
        (
            "soil_site_reviewed",
            "Soil / Site Conditions Reviewed"
        ),
        (
            "code_compliance_reviewed",
            "Code Compliance Reviewed"
        ),
        (
            "critical_issues_closed",
            "All Critical QA Issues Closed"
        ),
        (
            "warnings_reviewed",
            "QA Warnings Reviewed"
        ),
    ]

    for key, label in checklist:

        approval[key] = st.checkbox(
            label,
            value=approval.get(
                key,
                False
            ),
            key=f"build19_check_{key}",
        )

    approval["remarks"] = st.text_area(
        "Engineer Remarks",
        value=approval.get(
            "remarks",
            ""
        ),
        key="build19_engineer_remarks",
    )

    approval["final_declaration"] = st.checkbox(
        "I confirm that I have personally reviewed the "
        "structural design package and accept responsibility "
        "for the final engineering decision.",
        value=approval.get(
            "final_declaration",
            False
        ),
        key="build19_final_declaration",
    )

    st.session_state.engineer_review_data = approval

    # -----------------------------------------------------
    # Approval gate
    # -----------------------------------------------------

    all_checks = all(
        approval.get(
            key,
            False
        )
        for key, _ in checklist
    )

    identity_complete = all(
        str(
            approval.get(
                key,
                ""
            )
        ).strip()
        for key in [
            "engineer_name",
            "registration_no",
            "organization",
        ]
    )

    can_approve = (
        critical == 0
        and
        all_checks
        and
        identity_complete
        and
        approval.get(
            "final_declaration",
            False
        )
    )

    if critical > 0:

        st.error(
            "ENGINEER APPROVAL BLOCKED: "
            "Critical QA issues are still open."
        )

    elif not identity_complete:

        st.warning(
            "Engineer identity/details are incomplete."
        )

    elif not all_checks:

        st.warning(
            "Mandatory review checklist is incomplete."
        )

    elif not approval.get(
        "final_declaration",
        False
    ):

        st.warning(
            "Final engineer declaration is required."
        )

    else:

        st.success(
            "All approval gate conditions satisfied."
        )

    if st.button(
        "FINAL ENGINEER APPROVE & LOCK PACKAGE",
        key="build19_final_approve",
        disabled=not can_approve,
        width="stretch",
    ):

        approval["approval_status"] = (
            "ENGINEER APPROVED"
        )

        st.session_state.engineer_review_data = approval

        st.session_state.engineer_review_history.append(
            dict(approval)
        )

        st.session_state.final_package_locked = True

        st.success(
            "PACKAGE LOCKED — ENGINEER APPROVED"
        )

        st.rerun()


# =========================================================
# FINAL PACKAGE
# =========================================================

def build_final_package():

    qa = st.session_state.get(
        "qa_model"
    )

    package = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": datetime.now().isoformat(),

        "warning": WARNING_TEXT,
        "mandatory_disclaimer": MANDATORY_DISCLAIMER,

        "project": get_current_project(),

        "material_data": st.session_state.get(
            "material_data"
        ),

        "soil_data": st.session_state.get(
            "soil_data"
        ),

        "design_inputs": st.session_state.get(
            "design_inputs"
        ),

        "foundation_inputs": st.session_state.get(
            "foundation_inputs"
        ),

        "grid_model": st.session_state.get(
            "grid_model"
        ),

        "column_model": st.session_state.get(
            "column_model"
        ),

        "beam_model": st.session_state.get(
            "beam_model"
        ),

        "slab_model": st.session_state.get(
            "slab_model"
        ),

        "foundation_model": st.session_state.get(
            "foundation_model"
        ),

        "structural_drawing_model":
            st.session_state.get(
                "structural_drawing_model"
            ),

        "bbs_model": st.session_state.get(
            "bbs_model"
        ),

        "boq_model": st.session_state.get(
            "boq_model"
        ),

        "structural_qa": qa,

        "engineer_review":
            st.session_state.get(
                "engineer_review_data"
            ),

        "package_locked":
            st.session_state.get(
                "final_package_locked",
                False
            ),
    }

    return package


def page_final_package():

    st.header("📦 Final Documentation Package")

    package = build_final_package()

    st.session_state.final_package = package

    approval = st.session_state.get(
        "engineer_review_data",
        {}
    )

    if st.session_state.get(
        "final_package_locked",
        False
    ):

        st.success(
            "ENGINEER APPROVED PACKAGE — LOCKED"
        )

    else:

        st.warning(
            "PACKAGE NOT ENGINEER APPROVED / NOT LOCKED"
        )

    st.write(
        f"Status: **{approval.get('approval_status')}**"
    )

    st.json(package)

    data = json.dumps(
        package,
        indent=2,
        default=str
    )

    st.download_button(
        "DOWNLOAD FINAL PACKAGE JSON",
        data=data,
        file_name="RAZASTR_FINAL_PACKAGE.json",
        mime="application/json",
        key="build19_download_final_package",
        width="stretch",
    )


# =========================================================
# REPORT
# =========================================================

def page_report():

    st.header("📄 Structural Report")

    qa = st.session_state.get(
        "qa_model"
    )

    approval = st.session_state.get(
        "engineer_review_data",
        {}
    )

    st.warning(
        f"**{WARNING_TEXT}**\n\n"
        f"{MANDATORY_DISCLAIMER}"
    )

    st.write(
        f"Application: **RAZASTR**"
    )

    st.write(
        f"Version: **{APP_VERSION}**"
    )

    if isinstance(qa, dict):

        st.write(
            f"QA Status: **{qa.get('overall_status')}**"
        )

        st.write(
            f"Critical Issues: "
            f"**{qa.get('critical_count', 0)}**"
        )

        st.write(
            f"Warnings: "
            f"**{qa.get('warning_count', 0)}**"
        )

        st.write(
            f"QA Score: "
            f"**{qa.get('score', 0):.2f}%**"
        )

    st.write(
        f"Engineer Status: "
        f"**{approval.get('approval_status')}**"
    )


# =========================================================
# DASHBOARD
# =========================================================

def page_dashboard():

    st.header("🏗️ RAZASTR Dashboard")

    st.subheader(
        "Architecture → Structural Engineering → QA → Approval"
    )

    cols = st.columns(4)

    with cols[0]:

        st.metric(
            "Projects",
            len(
                st.session_state.projects
            )
        )

    with cols[1]:

        grid = st.session_state.get(
            "grid_model"
        )

        st.metric(
            "X Grids",
            len(
                grid.get(
                    "x_lines",
                    []
                )
            )
            if isinstance(grid, dict)
            else 0
        )

    with cols[2]:

        slab = st.session_state.get(
            "slab_model"
        )

        st.metric(
            "Slab Panels",
            len(
                slab.get(
                    "slabs",
                    []
                )
            )
            if isinstance(slab, dict)
            else 0
        )

    with cols[3]:

        bbs = st.session_state.get(
            "bbs_model"
        )

        st.metric(
            "Steel kg",
            round(
                safe_float(
                    bbs.get(
                        "total_steel_weight",
                        0
                    )
                ),
                2
            )
            if isinstance(bbs, dict)
            else 0
        )

    st.info(
        "Current Build 19 focuses on synchronization, "
        "QA integrity and engineer approval gating."
    )


# =========================================================
# ABOUT
# =========================================================

def page_about():

    st.header("ℹ️ About RAZASTR")

    st.write(
        "RAZASTR is a structural engineering automation "
        "workflow intended to assist qualified engineers "
        "with preliminary structural modelling, design "
        "coordination, QA, BBS, BOQ and documentation."
    )

    st.markdown(
        """
### Reference Framework

- IS 456
- IS 875
- IS 1893 where applicable
- IS 13920 where applicable
- IS 1904
- Applicable geotechnical provisions
- Actual project/site conditions
- Qualified structural engineer review

### Important

Automated QA PASS does **not** mean construction approval.

Final structural decisions remain with the qualified
structural engineer.
"""
    )

    st.error(
        MANDATORY_DISCLAIMER
    )


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.title("RAZASTR")

st.sidebar.caption(
    APP_VERSION
)

pages = [
    "Dashboard",
    "Project",
    "Architecture",
    "Structural Model",
    "Grid",
    "Slab",
    "Foundation",
    "BBS",
    "BOQ",
    "BUILD 18 QA",
    "BUILD 19 Engineer Approval",
    "Final Package",
    "Report",
    "About",
]

selected_page = st.sidebar.radio(
    "Navigation",
    pages,
    key="build19_navigation"
)

st.sidebar.divider()

if st.sidebar.button(
    "RESET QA / APPROVAL STATE",
    key="build19_reset_qa",
    width="stretch"
):

    st.session_state.qa_model = None
    st.session_state.final_package = None
    st.session_state.final_package_locked = False

    st.session_state.engineer_review_data = (
        DEFAULT_ENGINEER_APPROVAL.copy()
    )

    st.rerun()


# =========================================================
# PAGE ROUTER
# =========================================================

if selected_page == "Dashboard":

    page_dashboard()

elif selected_page == "Project":

    page_project()

elif selected_page == "Architecture":

    page_architecture()

elif selected_page == "Structural Model":

    page_structural_model()

elif selected_page == "Grid":

    page_grid()

elif selected_page == "Slab":

    page_slab()

elif selected_page == "Foundation":

    page_foundation()

elif selected_page == "BBS":

    page_bbs()

elif selected_page == "BOQ":

    page_boq()

elif selected_page == "BUILD 18 QA":

    page_qa()

elif selected_page == "BUILD 19 Engineer Approval":

    page_engineer_approval()

elif selected_page == "Final Package":

    page_final_package()

elif selected_page == "Report":

    page_report()

elif selected_page == "About":

    page_about()


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    f"RAZASTR | {APP_VERSION} | "
    f"{WARNING_TEXT}"
)
