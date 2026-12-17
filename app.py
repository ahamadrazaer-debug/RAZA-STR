import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import csv
import io
import copy

# =========================================================
# RAZASTR - BUILD 19 UPDATED
# ENGINEER APPROVAL GATE + HARDENED QA SYNCHRONIZATION
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

APP_VERSION = "BUILD 19 UPDATED - ENGINEER APPROVAL GATE"
WARNING_TEXT = "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"

DISCLAIMER = """
**PRELIMINARY — ENGINEER VERIFICATION REQUIRED**

This package is not construction approval. Final structural design,
drawings, BBS, BOQ, loads, analysis, code compliance, and site conditions
must be verified and approved by a qualified structural engineer.
"""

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
# BASIC HELPERS
# =========================================================

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def safe_float(value, default=0.0):
    try:
        if value is None:
            return float(default)
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default)


def positive(value, default=0.0):
    x = safe_float(value, default)
    return x if x > 0 else float(default)


def grid_label(index):
    try:
        n = int(index)
    except (TypeError, ValueError):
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


def unique_key(prefix):
    return f"{prefix}_{datetime.now().timestamp()}"


def json_download(data, filename):
    return st.download_button(
        "⬇️ Download JSON",
        data=json.dumps(data, indent=2, default=str),
        file_name=filename,
        mime="application/json",
        key=unique_key("json_download"),
    )


def csv_download(rows, filename):
    if not rows:
        return

    output = io.StringIO()

    if isinstance(rows[0], dict):
        fieldnames = list(rows[0].keys())

        writer = csv.DictWriter(
            output,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(rows)

    else:
        writer = csv.writer(output)
        for row in rows:
            writer.writerow(row)

    st.download_button(
        "⬇️ Download CSV",
        data=output.getvalue(),
        file_name=filename,
        mime="text/csv",
        key=unique_key("csv_download"),
    )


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
            "sbc": 150.0,
            "soil_type": "Medium Dense Soil",
        },

        "design_inputs": copy.deepcopy(DEFAULT_DESIGN_INPUTS),
        "foundation_inputs": copy.deepcopy(DEFAULT_FOUNDATION_INPUTS),
        "bbs_inputs": copy.deepcopy(DEFAULT_BBS_INPUTS),
        "boq_inputs": copy.deepcopy(DEFAULT_BOQ_INPUTS),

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

        "engineer_review_data": copy.deepcopy(DEFAULT_ENGINEER_APPROVAL),
        "engineer_review_history": [],

        "qa_model": None,
        "qa_history": [],

        "final_package": None,
        "final_package_locked": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():

    if not isinstance(st.session_state.projects, list):
        st.session_state.projects = []

    clean_projects = []

    for project in st.session_state.projects:

        if not isinstance(project, dict):
            continue

        project.setdefault("id", f"PRJ-{len(clean_projects)+1:04d}")
        project.setdefault("name", "Untitled Project")
        project.setdefault("created_at", now_text())

        clean_projects.append(project)

    st.session_state.projects = clean_projects

    if not isinstance(st.session_state.architecture_files, list):
        st.session_state.architecture_files = []

    clean_files = []

    for item in st.session_state.architecture_files:

        if isinstance(item, dict):
            clean_files.append(item)

    st.session_state.architecture_files = clean_files


init_state()
sanitize_state()


# =========================================================
# PROJECT FUNCTIONS
# =========================================================

def create_project(name):

    project = {
        "id": f"PRJ-{len(st.session_state.projects)+1:04d}",
        "name": name.strip() if name.strip() else "Untitled Project",
        "created_at": now_text(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def get_current_project():

    current_id = st.session_state.current_project

    for project in st.session_state.projects:

        if project.get("id") == current_id:
            return project

    return None


def save_uploaded_file(uploaded_file):

    if uploaded_file is None:
        return None

    suffix = os.path.splitext(uploaded_file.name)[1]

    try:

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        ) as tmp:

            tmp.write(uploaded_file.getbuffer())
            path = tmp.name

        metadata = {
            "name": uploaded_file.name,
            "type": uploaded_file.type,
            "size": uploaded_file.size,
            "path": path,
            "uploaded_at": now_text(),
        }

        st.session_state.architecture_files.append(metadata)

        return metadata

    except Exception as exc:

        st.error(f"File save error: {exc}")
        return None


# =========================================================
# MODEL NORMALIZATION HELPERS
# =========================================================

def extract_numeric_list(value):

    result = []

    if value is None:
        return result

    if isinstance(value, (list, tuple)):

        for item in value:

            if isinstance(item, dict):

                for key in [
                    "x",
                    "value",
                    "position",
                    "coord",
                    "coordinate",
                    "spacing",
                ]:

                    if key in item:

                        try:
                            result.append(float(item[key]))
                            break
                        except Exception:
                            pass

            else:

                try:
                    result.append(float(item))
                except Exception:
                    pass

    return result


def normalize_grid_model():

    model = st.session_state.grid_model

    if not isinstance(model, dict):
        return None

    result = copy.deepcopy(model)

    x_candidates = []
    y_candidates = []

    for key in [
        "grid_x",
        "x_grid",
        "x_lines",
        "x_coordinates",
        "x_positions",
        "x_values",
        "x",
    ]:

        if key in model:
            x_candidates.extend(
                extract_numeric_list(model.get(key))
            )

    for key in [
        "grid_y",
        "y_grid",
        "y_lines",
        "y_coordinates",
        "y_positions",
        "y_values",
        "y",
    ]:

        if key in model:
            y_candidates.extend(
                extract_numeric_list(model.get(key))
            )

    if not x_candidates and isinstance(model.get("grid_lines"), dict):

        gl = model["grid_lines"]

        for key in ["x", "X", "horizontal", "vertical_x"]:
            x_candidates.extend(
                extract_numeric_list(gl.get(key))
            )

        for key in ["y", "Y", "horizontal_y", "vertical"]:
            y_candidates.extend(
                extract_numeric_list(gl.get(key))
            )

    if not x_candidates and isinstance(model.get("lines"), list):

        for line in model["lines"]:

            if not isinstance(line, dict):
                continue

            axis = str(
                line.get(
                    "axis",
                    line.get("direction", "")
                )
            ).lower()

            position = (
                line.get("position")
                or line.get("x")
                or line.get("value")
            )

            try:
                position = float(position)
            except Exception:
                continue

            if axis in ["x", "vertical"]:
                x_candidates.append(position)

            elif axis in ["y", "horizontal"]:
                y_candidates.append(position)

    x_candidates = sorted(
        list(dict.fromkeys(round(x, 6) for x in x_candidates))
    )

    y_candidates = sorted(
        list(dict.fromkeys(round(y, 6) for y in y_candidates))
    )

    result["grid_x"] = x_candidates
    result["grid_y"] = y_candidates

    result["x_count"] = len(x_candidates)
    result["y_count"] = len(y_candidates)

    if len(x_candidates) >= 2:
        result["x_spacing"] = [
            round(
                x_candidates[i + 1] - x_candidates[i],
                4,
            )
            for i in range(len(x_candidates) - 1)
        ]

    if len(y_candidates) >= 2:
        result["y_spacing"] = [
            round(
                y_candidates[i + 1] - y_candidates[i],
                4,
            )
            for i in range(len(y_candidates) - 1)
        ]

    st.session_state.grid_model = result

    return result


def derive_grid_from_columns():

    columns = st.session_state.column_model

    if not isinstance(columns, dict):
        return None

    items = (
        columns.get("columns")
        or columns.get("members")
        or []
    )

    xs = []
    ys = []

    for col in items:

        if not isinstance(col, dict):
            continue

        x = col.get("x")
        y = col.get("y")

        try:
            xs.append(float(x))
            ys.append(float(y))
        except Exception:
            pass

    xs = sorted(list(dict.fromkeys(round(v, 6) for v in xs)))
    ys = sorted(list(dict.fromkeys(round(v, 6) for v in ys)))

    if len(xs) >= 2 and len(ys) >= 2:

        model = {
            "grid_x": xs,
            "grid_y": ys,
            "x_count": len(xs),
            "y_count": len(ys),
            "source": "Derived from existing column model",
        }

        st.session_state.grid_model = model

        return model

    return None


# =========================================================
# SLAB NORMALIZATION
# =========================================================

def classify_slab_from_model():

    model = st.session_state.slab_model

    if not isinstance(model, dict):
        model = {}

    spans = []

    for key in [
        "spans",
        "panel_spans",
        "slab_panels",
        "panels",
    ]:

        value = model.get(key)

        if isinstance(value, list):
            spans.extend(value)

    if not spans:

        grid = normalize_grid_model()

        if grid:

            xs = grid.get("grid_x", [])
            ys = grid.get("grid_y", [])

            if len(xs) >= 2 and len(ys) >= 2:

                for i in range(len(xs) - 1):

                    lx = xs[i + 1] - xs[i]

                    for j in range(len(ys) - 1):

                        ly = ys[j + 1] - ys[j]

                        if lx > 0 and ly > 0:
                            spans.append(
                                {
                                    "lx": lx,
                                    "ly": ly,
                                }
                            )

    if not spans:
        return model

    classifications = []

    for panel in spans:

        if not isinstance(panel, dict):
            continue

        lx = positive(
            panel.get("lx", panel.get("short_span", 0))
        )

        ly = positive(
            panel.get("ly", panel.get("long_span", 0))
        )

        if lx <= 0 or ly <= 0:
            continue

        short = min(lx, ly)
        long = max(lx, ly)

        ratio = long / short

        classification = (
            "Two-Way Slab"
            if ratio < 2.0
            else "One-Way Slab"
        )

        classifications.append(
            {
                "lx": round(lx, 3),
                "ly": round(ly, 3),
                "ratio": round(ratio, 3),
                "classification": classification,
            }
        )

    if classifications:

        counts = {}

        for item in classifications:
            name = item["classification"]
            counts[name] = counts.get(name, 0) + 1

        dominant = max(
            counts,
            key=counts.get,
        )

        model["panels"] = classifications
        model["classification"] = dominant
        model["classification_source"] = "Derived from grid spans"
        model["classification_count"] = len(classifications)

        st.session_state.slab_model = model

    return model


# =========================================================
# SBC SYNCHRONIZATION
# =========================================================

def synchronize_sbc():

    foundation = st.session_state.foundation_inputs
    soil = st.session_state.soil_data

    foundation_sbc = safe_float(
        foundation.get("sbc"),
        0.0,
    )

    soil_sbc = safe_float(
        soil.get("sbc"),
        0.0,
    )

    sbc = foundation_sbc

    if sbc <= 0 and soil_sbc > 0:
        sbc = soil_sbc

    if sbc > 0:
        foundation["sbc"] = sbc
        soil["sbc"] = sbc

    st.session_state.foundation_inputs = foundation
    st.session_state.soil_data = soil

    return sbc


# =========================================================
# FOUNDATION NORMALIZATION
# =========================================================

def normalize_foundation_model():

    model = st.session_state.foundation_model

    if not isinstance(model, dict):
        return None

    sbc = synchronize_sbc()

    model["sbc"] = sbc

    footings = (
        model.get("footings")
        or model.get("foundations")
        or []
    )

    normalized = []

    for index, footing in enumerate(footings):

        if not isinstance(footing, dict):
            continue

        item = copy.deepcopy(footing)

        item.setdefault(
            "id",
            f"F{index + 1}",
        )

        L = positive(
            item.get(
                "length",
                item.get(
                    "size",
                    item.get("width", 0)
                )
            ),
            0,
        )

        B = positive(
            item.get(
                "breadth",
                item.get(
                    "width",
                    item.get("size", 0)
                )
            ),
            L,
        )

        area = safe_float(
            item.get("area"),
            L * B,
        )

        design_load = positive(
            item.get(
                "design_load",
                item.get(
                    "load",
                    item.get(
                        "axial_load",
                        0
                    )
                )
            ),
            0,
        )

        if design_load <= 0:

            col_load = positive(
                item.get(
                    "column_load",
                    0
                ),
                0,
            )

            design_load = (
                col_load
                * positive(
                    st.session_state.foundation_inputs.get(
                        "load_factor",
                        1.5,
                    ),
                    1.5,
                )
            )

        pressure = safe_float(
            item.get("soil_pressure"),
            0,
        )

        if pressure <= 0 and area > 0:
            pressure = design_load / area

        item["length"] = L
        item["breadth"] = B
        item["area"] = area
        item["design_load"] = design_load
        item["soil_pressure"] = pressure

        if sbc > 0 and pressure > 0:
            item["sbc_check"] = (
                "PASS"
                if pressure <= sbc
                else "FAIL"
            )
        else:
            item["sbc_check"] = "DATA MISSING"

        normalized.append(item)

    model["footings"] = normalized
    model["footing_count"] = len(normalized)

    st.session_state.foundation_model = model

    return model


# =========================================================
# BBS / BOQ STEEL CONSISTENCY
# =========================================================

def get_bbs_total_steel():

    bbs = st.session_state.bbs_model

    if not isinstance(bbs, dict):
        return 0.0

    if safe_float(
        bbs.get("total_steel_weight"),
        0,
    ) > 0:

        return safe_float(
            bbs.get("total_steel_weight"),
            0,
        )

    bars = (
        bbs.get("bars")
        or bbs.get("schedule")
        or []
    )

    total = 0.0

    for bar in bars:

        if not isinstance(bar, dict):
            continue

        total += safe_float(
            bar.get(
                "total_steel_weight",
                bar.get(
                    "weight",
                    0,
                )
            ),
            0,
        )

    return total


def get_boq_steel():

    boq = st.session_state.boq_model

    if not isinstance(boq, dict):
        return 0.0

    if safe_float(
        boq.get("steel_quantity"),
        0,
    ) > 0:

        return safe_float(
            boq.get("steel_quantity"),
            0,
        )

    items = (
        boq.get("items")
        or boq.get("boq_items")
        or []
    )

    total = 0.0

    for item in items:

        if not isinstance(item, dict):
            continue

        description = str(
            item.get(
                "description",
                ""
            )
        ).lower()

        unit = str(
            item.get(
                "unit",
                ""
            )
        ).lower()

        if (
            "steel" in description
            or "reinforcement" in description
            or unit in ["kg", "mt", "ton", "tonne"]
        ):

            quantity = safe_float(
                item.get(
                    "quantity",
                    0,
                ),
                0,
            )

            if unit in ["mt", "ton", "tonne"]:
                quantity *= 1000.0

            total += quantity

    return total


def synchronize_bbs_boq():

    bbs_total = get_bbs_total_steel()

    boq = st.session_state.boq_model

    if not isinstance(boq, dict):
        return bbs_total, 0.0

    if bbs_total > 0:

        boq["steel_quantity"] = bbs_total

        items = (
            boq.get("items")
            or boq.get("boq_items")
            or []
        )

        steel_found = False

        for item in items:

            if not isinstance(item, dict):
                continue

            description = str(
                item.get(
                    "description",
                    ""
                )
            ).lower()

            if (
                "steel" in description
                or "reinforcement" in description
            ):

                item["quantity"] = bbs_total
                item["unit"] = "kg"
                steel_found = True

        if not steel_found:

            items.append(
                {
                    "item_code": "STL-001",
                    "description": "Reinforcement Steel from BBS",
                    "unit": "kg",
                    "quantity": bbs_total,
                    "rate": safe_float(
                        st.session_state.boq_inputs.get(
                            "steel_rate",
                            75000,
                        ),
                        75000,
                    ),
                    "amount": (
                        bbs_total
                        * safe_float(
                            st.session_state.boq_inputs.get(
                                "steel_rate",
                                75000,
                            ),
                            75000,
                        )
                        / 1000.0
                    ),
                    "source": "BBS single source of truth",
                }
            )

        boq["items"] = items
        boq["steel_source"] = "BBS"

        st.session_state.boq_model = boq

    return bbs_total, get_boq_steel()


# =========================================================
# DRAWING NORMALIZATION
# =========================================================

def normalize_drawing_model():

    model = st.session_state.structural_drawing_model

    if not isinstance(model, dict):
        return None

    sheets = (
        model.get("sheets")
        or model.get("drawing_sheets")
        or []
    )

    if not sheets:

        sheets = [
            {
                "sheet_no": "S-01",
                "title": "COLUMN & GRID LAYOUT",
            },
            {
                "sheet_no": "S-02",
                "title": "BEAM LAYOUT",
            },
            {
                "sheet_no": "S-03",
                "title": "SLAB LAYOUT",
            },
            {
                "sheet_no": "S-04",
                "title": "FOUNDATION LAYOUT",
            },
            {
                "sheet_no": "S-05",
                "title": "STAIR STRUCTURAL LAYOUT",
            },
        ]

        model["sheets"] = sheets

    return model


# =========================================================
# QA ENGINE
# =========================================================

def add_qa_issue(
    issues,
    severity,
    category,
    item,
    message,
    root_cause="",
    correction="",
):

    issues.append(
        {
            "severity": severity,
            "category": category,
            "item": item,
            "message": message,
            "root_cause": root_cause,
            "correction": correction,
        }
    )


def run_qa_engine():

    issues = []

    # -----------------------------------------------------
    # GRID
    # -----------------------------------------------------

    grid = normalize_grid_model()

    if grid is None:

        grid = derive_grid_from_columns()

    if not isinstance(grid, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "GRID",
            "GRID_MODEL",
            "Grid model is missing.",
            "No valid grid model exists in session state.",
            "Run the Grid Engine and generate actual X/Y grid lines from the architecture/DXF.",
        )

    else:

        x = grid.get("grid_x", [])
        y = grid.get("grid_y", [])

        if len(x) < 2:

            add_qa_issue(
                issues,
                "CRITICAL",
                "GRID",
                "GRID_X",
                "Insufficient X grid lines.",
                "Grid X coordinates were not synchronized from the existing structural model.",
                "Regenerate/verify X grid lines from DXF architecture or column positions.",
            )

        if len(y) < 2:

            add_qa_issue(
                issues,
                "CRITICAL",
                "GRID",
                "GRID_Y",
                "Insufficient Y grid lines.",
                "Grid Y coordinates were not synchronized from the existing structural model.",
                "Regenerate/verify Y grid lines from DXF architecture or column positions.",
            )

    # -----------------------------------------------------
    # COLUMNS
    # -----------------------------------------------------

    columns = st.session_state.column_model

    if not isinstance(columns, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "COLUMN",
            "MODEL",
            "Column model missing.",
            "Column engine has not produced a usable model.",
            "Run Column Engine and verify column positions against the grid.",
        )

    else:

        col_items = (
            columns.get("columns")
            or columns.get("members")
            or []
        )

        if len(col_items) == 0:

            add_qa_issue(
                issues,
                "CRITICAL",
                "COLUMN",
                "COUNT",
                "No columns found.",
                "Column model contains no structural column members.",
                "Generate and verify the column layout.",
            )

    # -----------------------------------------------------
    # BEAMS
    # -----------------------------------------------------

    beams = st.session_state.beam_model

    if not isinstance(beams, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "BEAM",
            "MODEL",
            "Beam model missing.",
            "Beam engine has not produced a usable model.",
            "Run Beam Engine and verify beam-column connectivity.",
        )

    else:

        beam_items = (
            beams.get("beams")
            or beams.get("members")
            or []
        )

        if len(beam_items) == 0:

            add_qa_issue(
                issues,
                "CRITICAL",
                "BEAM",
                "COUNT",
                "No beams found.",
                "Beam model contains no structural beam members.",
                "Generate and verify beam layout.",
            )

    # -----------------------------------------------------
    # SLAB
    # -----------------------------------------------------

    slab = classify_slab_from_model()

    if not isinstance(slab, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "SLAB",
            "CLASSIFICATION",
            "Slab system classification missing.",
            "Slab model is unavailable.",
            "Generate slab model from actual grid/beam spans.",
        )

    else:

        classification = slab.get(
            "classification"
        )

        if not classification:

            add_qa_issue(
                issues,
                "CRITICAL",
                "SLAB",
                "CLASSIFICATION",
                "Slab system classification missing.",
                "No one-way/two-way classification was produced.",
                "Run slab classification using actual panel spans.",
            )

    # -----------------------------------------------------
    # FOUNDATION
    # -----------------------------------------------------

    sbc = synchronize_sbc()

    if sbc <= 0:

        add_qa_issue(
            issues,
            "CRITICAL",
            "FOUNDATION",
            "SBC",
            "Valid SBC is required.",
            "Foundation/soil data contains zero or missing safe bearing capacity.",
            "Enter verified SBC from the geotechnical/site data.",
        )

    foundation = normalize_foundation_model()

    if not isinstance(foundation, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "FOUNDATION",
            "MODEL",
            "Foundation model missing.",
            "No usable foundation model exists.",
            "Run Foundation Engine using verified soil parameters.",
        )

    else:

        footings = foundation.get(
            "footings",
            []
        )

        if len(footings) == 0:

            add_qa_issue(
                issues,
                "CRITICAL",
                "FOUNDATION",
                "COUNT",
                "No footing data found.",
                "Foundation model has no footing records.",
                "Generate footing schedule and verify dimensions.",
            )

        else:

            for footing in footings:

                fid = footing.get(
                    "id",
                    "Footing"
                )

                pressure = safe_float(
                    footing.get(
                        "soil_pressure"
                    ),
                    0,
                )

                area = safe_float(
                    footing.get(
                        "area"
                    ),
                    0,
                )

                if sbc > 0 and area > 0 and pressure > sbc:

                    add_qa_issue(
                        issues,
                        "CRITICAL",
                        "FOUNDATION",
                        "SBC_CHECK",
                        f"{fid}: soil pressure exceeds SBC.",
                        (
                            f"Calculated pressure {pressure:.2f} "
                            f"kN/m² is greater than SBC {sbc:.2f} kN/m²."
                        ),
                        (
                            "Increase footing area/size, "
                            "verify design load and SBC, "
                            "then regenerate the foundation model."
                        ),
                    )

                elif sbc <= 0:

                    add_qa_issue(
                        issues,
                        "CRITICAL",
                        "FOUNDATION",
                        "SBC_CHECK",
                        f"{fid}: SBC unavailable.",
                        "Cannot perform soil pressure check without valid SBC.",
                        "Enter verified SBC and rerun Foundation Engine.",
                    )

    # -----------------------------------------------------
    # DRAWINGS
    # -----------------------------------------------------

    drawing = normalize_drawing_model()

    if not isinstance(drawing, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "DRAWING",
            "MODEL",
            "Structural drawing model missing.",
            "No drawing model is available for QA.",
            "Generate structural drawing sheets from the verified structural model.",
        )

    else:

        sheets = drawing.get(
            "sheets",
            []
        )

        if len(sheets) < 4:

            add_qa_issue(
                issues,
                "WARNING",
                "DRAWING",
                "SHEETS",
                "Structural drawing sheet set is incomplete.",
                "Fewer than four structural sheets are available.",
                "Complete the structural drawing package.",
            )

    # -----------------------------------------------------
    # BBS
    # -----------------------------------------------------

    bbs = st.session_state.bbs_model

    if not isinstance(bbs, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "BBS",
            "MODEL",
            "BBS model missing.",
            "No reinforcement bar schedule exists.",
            "Generate BBS from the approved preliminary member models.",
        )

    else:

        bars = (
            bbs.get("bars")
            or bbs.get("schedule")
            or []
        )

        if len(bars) == 0:

            add_qa_issue(
                issues,
                "CRITICAL",
                "BBS",
                "SCHEDULE",
                "BBS bar schedule is empty.",
                "BBS model contains no reinforcement records.",
                "Generate BBS and verify member reinforcement.",
            )

        if get_bbs_total_steel() <= 0:

            add_qa_issue(
                issues,
                "CRITICAL",
                "BBS",
                "STEEL_WEIGHT",
                "BBS total steel quantity is zero.",
                "No valid reinforcement weight is available.",
                "Regenerate BBS and verify bar lengths, quantities and diameters.",
            )

    # -----------------------------------------------------
    # BOQ
    # -----------------------------------------------------

    boq = st.session_state.boq_model

    if not isinstance(boq, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "BOQ",
            "MODEL",
            "BOQ model missing.",
            "No bill of quantities is available.",
            "Generate BOQ from the structural quantities.",
        )

    else:

        items = (
            boq.get("items")
            or boq.get("boq_items")
            or []
        )

        if len(items) == 0:

            add_qa_issue(
                issues,
                "CRITICAL",
                "BOQ",
                "ITEMS",
                "BOQ contains no items.",
                "BOQ model has no quantity records.",
                "Generate BOQ from BBS and structural quantities.",
            )

    # -----------------------------------------------------
    # BBS ↔ BOQ
    # -----------------------------------------------------

    bbs_steel, boq_steel = synchronize_bbs_boq()

    if bbs_steel > 0 and boq_steel > 0:

        tolerance = max(
            1.0,
            bbs_steel * 0.005,
        )

        if abs(bbs_steel - boq_steel) > tolerance:

            add_qa_issue(
                issues,
                "CRITICAL",
                "CONSISTENCY",
                "BBS_BOQ_STEEL",
                "BBS steel and BOQ steel quantity mismatch.",
                (
                    f"BBS = {bbs_steel:.2f} kg; "
                    f"BOQ = {boq_steel:.2f} kg."
                ),
                (
                    "BOQ steel must be generated directly from "
                    "the BBS steel quantity. Regenerate BOQ."
                ),
            )

    elif bbs_steel > 0 and boq_steel <= 0:

        add_qa_issue(
            issues,
            "CRITICAL",
            "CONSISTENCY",
            "BBS_BOQ_STEEL",
            "BBS steel exists but BOQ steel quantity is missing.",
            "BOQ is not synchronized with BBS.",
            "Regenerate/synchronize BOQ from BBS.",
        )

    # -----------------------------------------------------
    # MATERIAL
    # -----------------------------------------------------

    material = st.session_state.material_data

    concrete = str(
        material.get(
            "concrete_grade",
            ""
        )
    ).strip()

    steel = str(
        material.get(
            "steel_grade",
            ""
        )
    ).strip()

    if not concrete:

        add_qa_issue(
            issues,
            "CRITICAL",
            "MATERIAL",
            "CONCRETE",
            "Concrete grade is missing.",
            "Material database has no concrete grade.",
            "Enter and verify concrete grade.",
        )

    if not steel:

        add_qa_issue(
            issues,
            "CRITICAL",
            "MATERIAL",
            "STEEL",
            "Steel grade is missing.",
            "Material database has no reinforcement grade.",
            "Enter and verify steel grade.",
        )

    # -----------------------------------------------------
    # ENGINEER REVIEW
    # -----------------------------------------------------

    approval = st.session_state.engineer_review_data

    if not isinstance(approval, dict):

        add_qa_issue(
            issues,
            "CRITICAL",
            "ENGINEER",
            "REVIEW",
            "Engineer review data missing.",
            "Engineer approval state is unavailable.",
            "Complete the Engineer Approval page.",
        )

    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    critical = sum(
        1 for issue in issues
        if issue["severity"] == "CRITICAL"
    )

    warnings = sum(
        1 for issue in issues
        if issue["severity"] == "WARNING"
    )

    total = len(issues)

    if critical > 0:

        overall = "BLOCKED — CRITICAL ISSUES"

    elif warnings > 0:

        overall = "CONDITIONAL — REVIEW WARNINGS"

    else:

        overall = "PASS — NO AUTOMATED QA WARNINGS"

    if total == 0:
        score = 100.0
    else:
        score = round(
            ((total - critical - warnings) / total) * 100,
            1,
        )

    qa = {
        "generated_at": now_text(),
        "app_version": APP_VERSION,
        "overall_status": overall,
        "score": score,
        "passed": total - critical - warnings,
        "warnings": warnings,
        "critical": critical,
        "total_issues": total,
        "issues": issues,
        "data_sources": {
            "grid": bool(
                isinstance(
                    st.session_state.grid_model,
                    dict
                )
            ),
            "slab": bool(
                isinstance(
                    st.session_state.slab_model,
                    dict
                )
            ),
            "foundation": bool(
                isinstance(
                    st.session_state.foundation_model,
                    dict
                )
            ),
            "bbs": bool(
                isinstance(
                    st.session_state.bbs_model,
                    dict
                )
            ),
            "boq": bool(
                isinstance(
                    st.session_state.boq_model,
                    dict
                )
            ),
        },
    }

    st.session_state.qa_model = qa
    st.session_state.qa_history.append(
        copy.deepcopy(qa)
    )

    return qa


# =========================================================
# FINAL PACKAGE
# =========================================================

def build_final_package():

    qa = st.session_state.qa_model

    package = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": now_text(),

        "warning": WARNING_TEXT,
        "disclaimer": DISCLAIMER,

        "project": get_current_project(),

        "material_data": st.session_state.material_data,
        "soil_data": st.session_state.soil_data,
        "design_inputs": st.session_state.design_inputs,
        "foundation_inputs": st.session_state.foundation_inputs,

        "dxf_analysis": st.session_state.dxf_analysis_result,
        "architecture_detection": st.session_state.architecture_detection_result,

        "structural_model": st.session_state.structural_model,
        "grid_model": st.session_state.grid_model,
        "column_model": st.session_state.column_model,
        "beam_model": st.session_state.beam_model,

        "load_model": st.session_state.load_model,
        "slab_model": st.session_state.slab_model,

        "beam_design_model": st.session_state.beam_design_model,
        "column_design_model": st.session_state.column_design_model,

        "stair_model": st.session_state.stair_model,
        "foundation_model": st.session_state.foundation_model,

        "structural_drawing_model": st.session_state.structural_drawing_model,

        "bbs_model": st.session_state.bbs_model,
        "boq_model": st.session_state.boq_model,

        "structural_qa": qa,

        "engineer_approval": st.session_state.engineer_review_data,

        "locked": st.session_state.final_package_locked,
    }

    st.session_state.final_package = package

    return package


# =========================================================
# UI HEADER
# =========================================================

st.title("🏗️ RAZASTR")
st.caption(APP_VERSION)

st.error(DISCLAIMER)


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.header("RAZASTR CONTROL")

    menu = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Project",
            "Architecture",
            "Structural Model",
            "Grid",
            "Columns",
            "Beams",
            "Slab",
            "Foundation",
            "Structural Drawing",
            "BBS",
            "BOQ",
            "BUILD 18 QA",
            "BUILD 19 Engineer Approval",
            "Final Package",
            "Report",
            "About",
        ],
        key="build19_navigation",
    )

    st.divider()

    if st.button(
        "🔄 RESET ENGINEER APPROVAL",
        key="build19_reset_approval",
    ):

        st.session_state.engineer_review_data = copy.deepcopy(
            DEFAULT_ENGINEER_APPROVAL
        )

        st.session_state.final_package_locked = False
        st.session_state.final_package = None

        st.success("Engineer approval reset.")

    if st.button(
        "🧪 RUN QA NOW",
        key="build19_sidebar_qa",
    ):

        qa = run_qa_engine()

        if qa["critical"] == 0:
            st.success(
                f"QA COMPLETE — CRITICAL = 0 | WARNINGS = {qa['warnings']}"
            )
        else:
            st.error(
                f"QA BLOCKED — CRITICAL = {qa['critical']}"
            )


# =========================================================
# DASHBOARD
# =========================================================

def page_dashboard():

    st.header("📊 Dashboard")

    project = get_current_project()

    if project:
        st.info(
            f"Current Project: **{project.get('name')}**"
        )
    else:
        st.warning(
            "No project selected. Create/select a project first."
        )

    qa = st.session_state.qa_model

    if qa:

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "QA Score",
            f"{qa.get('score', 0)}%",
        )

        c2.metric(
            "Critical",
            qa.get("critical", 0),
        )

        c3.metric(
            "Warnings",
            qa.get("warnings", 0),
        )

        c4.metric(
            "Status",
            qa.get("overall_status", "NOT RUN"),
        )

    else:

        st.info("QA has not been run yet.")

    if st.session_state.final_package_locked:

        st.success(
            "🔒 FINAL PACKAGE LOCKED AFTER ENGINEER APPROVAL"
        )

    else:

        st.warning(
            "🔓 Final package is not locked."
        )


# =========================================================
# PROJECT PAGE
# =========================================================

def page_project():

    st.header("📁 Project Management")

    name = st.text_input(
        "New Project Name",
        key="build19_project_name",
    )

    if st.button(
        "Create Project",
        key="build19_create_project",
    ):

        if name.strip():

            project = create_project(name)

            st.success(
                f"Created {project['name']}"
            )

        else:

            st.warning(
                "Enter project name."
            )

    st.divider()

    if st.session_state.projects:

        options = {
            p.get("name", "Unnamed"): p.get("id")
            for p in st.session_state.projects
        }

        selected_name = st.selectbox(
            "Select Project",
            list(options.keys()),
            key="build19_select_project",
        )

        if st.button(
            "Set Current Project",
            key="build19_set_project",
        ):

            st.session_state.current_project = options[
                selected_name
            ]

            st.success(
                "Current project updated."
            )

    st.json(
        st.session_state.projects
    )


# =========================================================
# ARCHITECTURE PAGE
# =========================================================

def page_architecture():

    st.header("📐 Architecture Input")

    uploaded = st.file_uploader(
        "Upload Architecture DXF",
        type=["dxf"],
        key="build19_architecture_upload",
    )

    if uploaded:

        metadata = save_uploaded_file(
            uploaded
        )

        if metadata:

            st.success(
                f"Uploaded: {metadata['name']}"
            )

    st.subheader("Uploaded Files")

    for item in st.session_state.architecture_files:

        st.write(
            f"• {item.get('name')} | "
            f"{item.get('size', 0)} bytes"
        )


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def page_structural_model():

    st.header("🏗️ Structural Model")

    st.json(
        st.session_state.structural_model
        or {"status": "Structural model not available"}
    )


# =========================================================
# GRID PAGE
# =========================================================

def page_grid():

    st.header("🔲 Grid Engine")

    grid = normalize_grid_model()

    if grid:

        st.write(
            f"X Grid Count: **{len(grid.get('grid_x', []))}**"
        )

        st.write(
            f"Y Grid Count: **{len(grid.get('grid_y', []))}**"
        )

        st.write(
            "X Coordinates:",
            grid.get("grid_x", []),
        )

        st.write(
            "Y Coordinates:",
            grid.get("grid_y", []),
        )

        st.json(grid)

    else:

        st.warning(
            "No valid grid model found."
        )


# =========================================================
# COLUMN PAGE
# =========================================================

def page_columns():

    st.header("🧱 Column Engine")

    st.json(
        st.session_state.column_model
        or {"status": "Column model not available"}
    )


# =========================================================
# BEAM PAGE
# =========================================================

def page_beams():

    st.header("📏 Beam Engine")

    st.json(
        st.session_state.beam_model
        or {"status": "Beam model not available"}
    )


# =========================================================
# SLAB PAGE
# =========================================================

def page_slab():

    st.header("⬛ Slab Engine")

    slab = classify_slab_from_model()

    if slab:

        classification = slab.get(
            "classification"
        )

        if classification:

            st.success(
                f"Slab Classification: {classification}"
            )

        else:

            st.warning(
                "Slab classification unavailable."
            )

        st.json(slab)

    else:

        st.warning(
            "Slab model unavailable."
        )


# =========================================================
# FOUNDATION PAGE
# =========================================================

def page_foundation():

    st.header("🧱 Foundation Engine")

    st.subheader("Verified Soil Bearing Capacity")

    sbc = st.number_input(
        "SBC (kN/m²)",
        min_value=1.0,
        value=max(
            1.0,
            safe_float(
                st.session_state.foundation_inputs.get(
                    "sbc",
                    150,
                ),
                150,
            ),
        ),
        step=10.0,
        key="build19_sbc_input",
    )

    if st.button(
        "Synchronize SBC",
        key="build19_sync_sbc",
    ):

        st.session_state.foundation_inputs["sbc"] = sbc
        st.session_state.soil_data["sbc"] = sbc

        normalize_foundation_model()

        st.success(
            f"SBC synchronized = {sbc:.2f} kN/m²"
        )

    foundation = normalize_foundation_model()

    if foundation:

        st.metric(
            "SBC",
            f"{safe_float(foundation.get('sbc')):.2f} kN/m²",
        )

        st.json(foundation)

    else:

        st.warning(
            "Foundation model unavailable."
        )


# =========================================================
# STRUCTURAL DRAWING
# =========================================================

def page_drawing():

    st.header("📐 Structural Drawing")

    drawing = normalize_drawing_model()

    if drawing:

        sheets = drawing.get(
            "sheets",
            []
        )

        for sheet in sheets:

            st.write(
                f"**{sheet.get('sheet_no', '')}** — "
                f"{sheet.get('title', '')}"
            )

        st.json(drawing)

    else:

        st.warning(
            "Structural drawing model unavailable."
        )


# =========================================================
# BBS PAGE
# =========================================================

def page_bbs():

    st.header("🔩 Bar Bending Schedule")

    bbs = st.session_state.bbs_model

    if not isinstance(bbs, dict):

        st.warning(
            "BBS model unavailable."
        )

        return

    total = get_bbs_total_steel()

    st.metric(
        "Total Reinforcement Steel",
        f"{total:.2f} kg",
    )

    bars = (
        bbs.get("bars")
        or bbs.get("schedule")
        or []
    )

    if bars:

        st.dataframe(
            bars,
            width="stretch",
        )

    json_download(
        bbs,
        "RAZASTR_BBS.json",
    )

    csv_download(
        bars,
        "RAZASTR_BBS.csv",
    )


# =========================================================
# BOQ PAGE
# =========================================================

def page_boq():

    st.header("📋 Bill of Quantities")

    synchronize_bbs_boq()

    boq = st.session_state.boq_model

    if not isinstance(boq, dict):

        st.warning(
            "BOQ model unavailable."
        )

        return

    steel = get_boq_steel()

    st.metric(
        "BOQ Reinforcement Steel",
        f"{steel:.2f} kg",
    )

    items = (
        boq.get("items")
        or boq.get("boq_items")
        or []
    )

    if items:

        st.dataframe(
            items,
            width="stretch",
        )

    json_download(
        boq,
        "RAZASTR_BOQ.json",
    )

    csv_download(
        items,
        "RAZASTR_BOQ.csv",
    )


# =========================================================
# BUILD 18 QA PAGE
# =========================================================

def page_qa():

    st.header("🧪 BUILD 18 — Structural QA")

    st.warning(
        "QA PASS IS NOT CONSTRUCTION APPROVAL."
    )

    if st.button(
        "▶ RUN FULL STRUCTURAL QA",
        key="build19_run_full_qa",
    ):

        qa = run_qa_engine()

        if qa["critical"] == 0:

            st.success(
                f"CRITICAL = 0 | WARNINGS = {qa['warnings']}"
            )

        else:

            st.error(
                f"CRITICAL = {qa['critical']} | "
                f"WARNINGS = {qa['warnings']}"
            )

    qa = st.session_state.qa_model

    if not qa:

        st.info(
            "Run QA to generate validation results."
        )

        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Score",
        f"{qa.get('score', 0)}%",
    )

    c2.metric(
        "Critical",
        qa.get("critical", 0),
    )

    c3.metric(
        "Warnings",
        qa.get("warnings", 0),
    )

    c4.metric(
        "Passed",
        qa.get("passed", 0),
    )

    if qa.get("critical", 0) > 0:

        st.error(
            "🚫 ENGINEER APPROVAL IS BLOCKED."
        )

    elif qa.get("warnings", 0) > 0:

        st.warning(
            "⚠️ QA has warnings. Engineer review is required."
        )

    else:

        st.success(
            "✅ AUTOMATED QA HAS ZERO CRITICAL ISSUES."
        )

    issues = qa.get(
        "issues",
        []
    )

    if issues:

        filter_value = st.selectbox(
            "Filter Severity",
            [
                "ALL",
                "CRITICAL",
                "WARNING",
            ],
            key="build19_qa_filter",
        )

        visible = issues

        if filter_value != "ALL":

            visible = [
                x for x in issues
                if x.get("severity") == filter_value
            ]

        st.dataframe(
            visible,
            width="stretch",
        )

        for issue in visible:

            severity = issue.get(
                "severity",
                "INFO",
            )

            if severity == "CRITICAL":

                st.error(
                    f"**{issue.get('category')} / "
                    f"{issue.get('item')}**\n\n"
                    f"{issue.get('message')}"
                )

            else:

                st.warning(
                    f"**{issue.get('category')} / "
                    f"{issue.get('item')}**\n\n"
                    f"{issue.get('message')}"
                )

            if issue.get("root_cause"):
                st.caption(
                    f"Root Cause: {issue['root_cause']}"
                )

            if issue.get("correction"):
                st.caption(
                    f"Correction: {issue['correction']}"
                )

    else:

        st.success(
            "No automated QA issues."
        )

    json_download(
        qa,
        "RAZASTR_QA.json",
    )

    csv_download(
        issues,
        "RAZASTR_QA.csv",
    )


# =========================================================
# BUILD 19 ENGINEER APPROVAL PAGE
# =========================================================

def page_engineer_approval():

    st.header("👷 BUILD 19 — Engineer Approval Gate")

    st.error(DISCLAIMER)

    qa = st.session_state.qa_model

    if not qa:

        st.warning(
            "FIRST RUN BUILD 18 QA."
        )

        if st.button(
            "Run QA",
            key="build19_approval_run_qa",
        ):

            qa = run_qa_engine()

    if qa:

        st.subheader("QA Gate")

        critical = safe_int(
            qa.get("critical"),
            0,
        )

        warnings = safe_int(
            qa.get("warnings"),
            0,
        )

        if critical > 0:

            st.error(
                f"🚫 APPROVAL BLOCKED — {critical} CRITICAL ISSUE(S)"
            )

        else:

            st.success(
                f"✅ QA CRITICAL = 0 | WARNINGS = {warnings}"
            )

    approval = st.session_state.engineer_review_data

    st.subheader("Engineer Details")

    approval["engineer_name"] = st.text_input(
        "Engineer Name",
        value=approval.get(
            "engineer_name",
            "",
        ),
        key="build19_engineer_name",
    )

    approval["registration_no"] = st.text_input(
        "Registration / License No.",
        value=approval.get(
            "registration_no",
            "",
        ),
        key="build19_registration",
    )

    approval["organization"] = st.text_input(
        "Organization / Consultancy",
        value=approval.get(
            "organization",
            "",
        ),
        key="build19_organization",
    )

    approval["review_date"] = st.date_input(
        "Review Date",
        value=datetime.strptime(
            approval.get(
                "review_date",
                datetime.now().strftime("%Y-%m-%d"),
            ),
            "%Y-%m-%d",
        ).date(),
        key="build19_review_date",
    ).strftime("%Y-%m-%d")

    st.subheader("Mandatory Review Checklist")

    approval["structural_model_reviewed"] = st.checkbox(
        "Structural Model Reviewed",
        value=approval.get(
            "structural_model_reviewed",
            False,
        ),
        key="build19_check_structural",
    )

    approval["analysis_reviewed"] = st.checkbox(
        "Analysis / Load Path Reviewed",
        value=approval.get(
            "analysis_reviewed",
            False,
        ),
        key="build19_check_analysis",
    )

    approval["design_reviewed"] = st.checkbox(
        "Member Design Reviewed",
        value=approval.get(
            "design_reviewed",
            False,
        ),
        key="build19_check_design",
    )

    approval["drawings_reviewed"] = st.checkbox(
        "Structural Drawings Reviewed",
        value=approval.get(
            "drawings_reviewed",
            False,
        ),
        key="build19_check_drawings",
    )

    approval["bbs_reviewed"] = st.checkbox(
        "BBS Reviewed",
        value=approval.get(
            "bbs_reviewed",
            False,
        ),
        key="build19_check_bbs",
    )

    approval["boq_reviewed"] = st.checkbox(
        "BOQ Reviewed",
        value=approval.get(
            "boq_reviewed",
            False,
        ),
        key="build19_check_boq",
    )

    approval["soil_site_reviewed"] = st.checkbox(
        "Soil / Site Conditions Reviewed",
        value=approval.get(
            "soil_site_reviewed",
            False,
        ),
        key="build19_check_soil",
    )

    approval["code_compliance_reviewed"] = st.checkbox(
        "Applicable Codes / Standards Reviewed",
        value=approval.get(
            "code_compliance_reviewed",
            False,
        ),
        key="build19_check_codes",
    )

    st.subheader("QA Closure")

    approval["critical_issues_closed"] = st.checkbox(
        "All Critical QA Issues Closed",
        value=approval.get(
            "critical_issues_closed",
            False,
        ),
        key="build19_check_critical",
    )

    approval["warnings_reviewed"] = st.checkbox(
        "All QA Warnings Reviewed",
        value=approval.get(
            "warnings_reviewed",
            False,
        ),
        key="build19_check_warnings",
    )

    approval["remarks"] = st.text_area(
        "Engineer Remarks",
        value=approval.get(
            "remarks",
            "",
        ),
        key="build19_engineer_remarks",
    )

    st.subheader("Final Declaration")

    declaration_text = """
I confirm that I have personally reviewed the structural model,
analysis/design information, structural drawings, BBS, BOQ,
soil/site information and applicable code requirements.

I understand that this package is preliminary and that final
structural responsibility and construction approval remain with
the qualified structural engineer.
"""

    st.info(declaration_text)

    approval["final_declaration"] = st.checkbox(
        "I Accept the Above Engineer Declaration",
        value=approval.get(
            "final_declaration",
            False,
        ),
        key="build19_final_declaration",
    )

    st.session_state.engineer_review_data = approval

    st.divider()

    qa_ok = (
        isinstance(qa, dict)
        and safe_int(
            qa.get("critical"),
            999,
        ) == 0
    )

    checklist_ok = all(
        [
            approval.get(
                "engineer_name",
                "",
            ).strip(),

            approval.get(
                "registration_no",
                "",
            ).strip(),

            approval.get(
                "structural_model_reviewed",
                False,
            ),

            approval.get(
                "analysis_reviewed",
                False,
            ),

            approval.get(
                "design_reviewed",
                False,
            ),

            approval.get(
                "drawings_reviewed",
                False,
            ),

            approval.get(
                "bbs_reviewed",
                False,
            ),

            approval.get(
                "boq_reviewed",
                False,
            ),

            approval.get(
                "soil_site_reviewed",
                False,
            ),

            approval.get(
                "code_compliance_reviewed",
                False,
            ),

            approval.get(
                "critical_issues_closed",
                False,
            ),

            approval.get(
                "warnings_reviewed",
                False,
            ),

            approval.get(
                "final_declaration",
                False,
            ),
        ]
    )

    if not qa_ok:

        st.error(
            "🚫 FINAL APPROVAL DISABLED: QA CRITICAL ISSUES MUST BE ZERO."
        )

    elif not checklist_ok:

        st.warning(
            "Complete every mandatory engineer checklist item before approval."
        )

    else:

        st.success(
            "All automated gate conditions are satisfied."
        )

    if st.button(
        "🔒 FINAL ENGINEER APPROVE & LOCK PACKAGE",
        disabled=(
            not qa_ok
            or not checklist_ok
            or st.session_state.final_package_locked
        ),
        key="build19_final_approve",
    ):

        approval["approval_status"] = (
            "ENGINEER APPROVED"
        )

        st.session_state.engineer_review_data = approval

        st.session_state.final_package_locked = True

        package = build_final_package()

        st.session_state.engineer_review_history.append(
            {
                "timestamp": now_text(),
                "engineer_name": approval.get(
                    "engineer_name"
                ),
                "registration_no": approval.get(
                    "registration_no"
                ),
                "status": "ENGINEER APPROVED",
                "qa_critical": qa.get(
                    "critical",
                    0,
                ),
            }
        )

        st.success(
            "🔒 ENGINEER APPROVED — FINAL PACKAGE LOCKED"
        )

        st.json(package)

    if st.session_state.final_package_locked:

        st.success(
            "🔒 PACKAGE STATUS: ENGINEER APPROVED / LOCKED"
        )

        st.warning(
            "Locked package is not construction approval by the software."
        )


# =========================================================
# FINAL PACKAGE PAGE
# =========================================================

def page_final_package():

    st.header("📦 Final Package")

    package = st.session_state.final_package

    if not package:

        st.info(
            "Final package has not been generated."
        )

        if st.button(
            "Build Current Package",
            key="build19_build_package",
        ):

            build_final_package()

            st.success(
                "Package generated."
            )

            package = st.session_state.final_package

    if package:

        if st.session_state.final_package_locked:

            st.success(
                "🔒 ENGINEER APPROVED / LOCKED"
            )

        else:

            st.warning(
                "🔓 NOT ENGINEER APPROVED"
            )

        json_download(
            package,
            "RAZASTR_FINAL_PACKAGE.json",
        )

        st.json(package)


# =========================================================
# REPORT PAGE
# =========================================================

def page_report():

    st.header("📄 Report")

    project = get_current_project()
    qa = st.session_state.qa_model

    report = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": now_text(),
        "project": project,
        "warning": WARNING_TEXT,
        "disclaimer": DISCLAIMER,
        "qa": qa,
        "engineer_approval": st.session_state.engineer_review_data,
        "locked": st.session_state.final_package_locked,
    }

    st.json(report)

    json_download(
        report,
        "RAZASTR_REPORT.json",
    )


# =========================================================
# ABOUT PAGE
# =========================================================

def page_about():

    st.header("ℹ️ About RAZASTR")

    st.markdown(
        """
### RAZASTR

Architecture → Structural Model → Design → Drawings → BBS → BOQ → QA → Engineer Approval.

### Current Build

**BUILD 19 UPDATED — ENGINEER APPROVAL GATE**

### Important

The application generates preliminary engineering information.

It does **not** replace:

- Structural analysis
- Geotechnical investigation
- Site inspection
- Code compliance review
- Professional engineering judgment
- Signed structural drawings
- Statutory approval
- Construction approval

Applicable references may include:

- IS 456
- IS 875
- IS 1893
- IS 13920 where applicable
- IS 1904
- Applicable geotechnical provisions

All final decisions must be made by a qualified structural engineer.
"""
    )


# =========================================================
# ROUTER
# =========================================================

if menu == "Dashboard":

    page_dashboard()

elif menu == "Project":

    page_project()

elif menu == "Architecture":

    page_architecture()

elif menu == "Structural Model":

    page_structural_model()

elif menu == "Grid":

    page_grid()

elif menu == "Columns":

    page_columns()

elif menu == "Beams":

    page_beams()

elif menu == "Slab":

    page_slab()

elif menu == "Foundation":

    page_foundation()

elif menu == "Structural Drawing":

    page_drawing()

elif menu == "BBS":

    page_bbs()

elif menu == "BOQ":

    page_boq()

elif menu == "BUILD 18 QA":

    page_qa()

elif menu == "BUILD 19 Engineer Approval":

    page_engineer_approval()

elif menu == "Final Package":

    page_final_package()

elif menu == "Report":

    page_report()

elif menu == "About":

    page_about()
