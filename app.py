import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json
import csv
import io


# =========================================================
# RAZASTR - BUILD 18
# STRUCTURAL QA + CONSISTENCY VALIDATION ENGINE
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

APP_VERSION = "BUILD 18 - STRUCTURAL QA ENGINE"
WARNING_TEXT = "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"


# =========================================================
# DEFAULT INPUTS
# =========================================================

DEFAULT_MATERIAL_DATA = {
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
    "unit_weight_rc": 25.0,
}

DEFAULT_SOIL_DATA = {
    "sbc": 150.0,
    "soil_type": "Medium Dense Soil",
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


# =========================================================
# SESSION STATE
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
        "load_model": None,
        "slab_model": None,
        "beam_design_model": None,
        "column_design_model": None,
        "stair_model": None,
        "foundation_model": None,

        "structural_drawing_model": None,

        "bbs_inputs": DEFAULT_BBS_INPUTS.copy(),
        "bbs_model": None,

        "boq_inputs": DEFAULT_BOQ_INPUTS.copy(),
        "boq_model": None,

        "engineer_review_data": {
            "engineer_name": "",
            "engineer_registration": "",
            "review_date": "",
            "status": "Pending Engineer Review",
            "remarks": "",
            "approve_structural_model": False,
            "approve_bbs": False,
            "approve_boq": False,
            "approve_drawings": False,
        },

        "engineer_review": [],
        "final_package": None,

        # BUILD 18
        "qa_model": None,
        "qa_history": [],
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():
    if not isinstance(st.session_state.projects, list):
        st.session_state.projects = []

    clean_projects = []
    for p in st.session_state.projects:
        if isinstance(p, dict):
            clean_projects.append(p)
    st.session_state.projects = clean_projects

    clean_files = []
    for item in st.session_state.architecture_files:
        if isinstance(item, dict):
            clean_files.append(item)
    st.session_state.architecture_files = clean_files

    if not isinstance(st.session_state.engineer_review, list):
        st.session_state.engineer_review = []

    if not isinstance(st.session_state.qa_history, list):
        st.session_state.qa_history = []


init_state()
sanitize_state()


# =========================================================
# HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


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


def safe_len(value):
    if isinstance(value, (list, tuple, dict, str)):
        return len(value)
    return 0


def numeric(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def model_len(model, key):
    if not isinstance(model, dict):
        return 0

    value = model.get(key, [])

    if isinstance(value, list):
        return len(value)

    return 0


def create_project(name):
    project = {
        "id": f"P-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": name,
        "created_at": now_string(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project["id"]

    return project


def current_project():
    pid = st.session_state.current_project

    for project in st.session_state.projects:
        if project.get("id") == pid:
            return project

    return None


def project_name():
    project = current_project()

    if project:
        return project.get("name", "Untitled Project")

    return "No Project"


def add_check(checks, severity, category, item, message, recommendation=""):
    checks.append({
        "severity": severity,
        "category": category,
        "item": item,
        "message": message,
        "recommendation": recommendation,
    })


# =========================================================
# PRELIMINARY MODEL BUILDERS
# =========================================================

def ensure_structural_model():
    if isinstance(st.session_state.structural_model, dict):
        return st.session_state.structural_model

    model = {
        "floors": st.session_state.design_inputs.get("number_of_floors", 2),
        "description": "Preliminary structural building model",
        "status": "PRELIMINARY",
    }

    st.session_state.structural_model = model
    return model


def ensure_grid_model():
    if isinstance(st.session_state.grid_model, dict):
        return st.session_state.grid_model

    model = {
        "x_grids": [
            {"label": "A", "position": 0.0},
            {"label": "B", "position": 4.0},
            {"label": "C", "position": 8.0},
        ],
        "y_grids": [
            {"label": "1", "position": 0.0},
            {"label": "2", "position": 4.0},
            {"label": "3", "position": 8.0},
        ],
        "spacing_x": 4.0,
        "spacing_y": 4.0,
        "status": "PRELIMINARY",
    }

    st.session_state.grid_model = model
    return model


def ensure_column_model():
    if isinstance(st.session_state.column_model, dict):
        return st.session_state.column_model

    grid = ensure_grid_model()

    columns = []

    x_grids = grid.get("x_grids", [])
    y_grids = grid.get("y_grids", [])

    for i, x in enumerate(x_grids):
        for j, y in enumerate(y_grids):
            columns.append({
                "id": f"C{len(columns) + 1}",
                "grid": f"{x.get('label', grid_label(i))}-{y.get('label', j + 1)}",
                "x": numeric(x.get("position")),
                "y": numeric(y.get("position")),
                "size": "300x300 mm",
                "status": "PRELIMINARY",
            })

    model = {
        "columns": columns,
        "status": "PRELIMINARY",
    }

    st.session_state.column_model = model
    return model


def ensure_beam_model():
    if isinstance(st.session_state.beam_model, dict):
        return st.session_state.beam_model

    grid = ensure_grid_model()

    beams = []

    x_grids = grid.get("x_grids", [])
    y_grids = grid.get("y_grids", [])

    for y in y_grids:
        y_label = y.get("label", "1")

        for i in range(max(len(x_grids) - 1, 0)):
            x1 = x_grids[i]
            x2 = x_grids[i + 1]

            beams.append({
                "id": f"B{len(beams) + 1}",
                "start_grid": f"{x1.get('label', grid_label(i))}-{y_label}",
                "end_grid": f"{x2.get('label', grid_label(i + 1))}-{y_label}",
                "span": abs(
                    numeric(x2.get("position")) -
                    numeric(x1.get("position"))
                ),
                "size": "230x450 mm",
                "status": "PRELIMINARY",
            })

    for x in x_grids:
        x_label = x.get("label", "A")

        for j in range(max(len(y_grids) - 1, 0)):
            y1 = y_grids[j]
            y2 = y_grids[j + 1]

            beams.append({
                "id": f"B{len(beams) + 1}",
                "start_grid": f"{x_label}-{y1.get('label', j + 1)}",
                "end_grid": f"{x_label}-{y2.get('label', j + 2)}",
                "span": abs(
                    numeric(y2.get("position")) -
                    numeric(y1.get("position"))
                ),
                "size": "230x450 mm",
                "status": "PRELIMINARY",
            })

    model = {
        "beams": beams,
        "status": "PRELIMINARY",
    }

    st.session_state.beam_model = model
    return model


def ensure_slab_model():
    if isinstance(st.session_state.slab_model, dict):
        return st.session_state.slab_model

    grid = ensure_grid_model()

    sx = numeric(grid.get("spacing_x"), 4.0)
    sy = numeric(grid.get("spacing_y"), 4.0)

    short_span = min(sx, sy)
    long_span = max(sx, sy)

    ratio = long_span / short_span if short_span else 0

    slab_type = "Two-Way Slab" if ratio < 2.0 else "One-Way Slab"

    thickness = max(0.125, min(0.200, short_span / 30.0))

    model = {
        "slabs": [{
            "id": "S1",
            "short_span": short_span,
            "long_span": long_span,
            "ratio": ratio,
            "type": slab_type,
            "thickness": thickness,
            "status": "PRELIMINARY",
        }],
        "status": "PRELIMINARY",
    }

    st.session_state.slab_model = model

    return model


def ensure_foundation_model():
    if isinstance(st.session_state.foundation_model, dict):
        return st.session_state.foundation_model

    columns = ensure_column_model().get("columns", [])

    sbc = numeric(
        st.session_state.foundation_inputs.get("sbc"),
        150.0
    )

    footing_rows = []

    for column in columns:
        footing_rows.append({
            "column": column.get("id", "C"),
            "size": "1.50 x 1.50 m",
            "thickness": 0.45,
            "sbc": sbc,
            "status": "PRELIMINARY",
        })

    model = {
        "footings": footing_rows,
        "sbc": sbc,
        "status": "PRELIMINARY",
    }

    st.session_state.foundation_model = model

    return model


def ensure_bbs_model():
    if isinstance(st.session_state.bbs_model, dict):
        return st.session_state.bbs_model

    rows = []

    columns = ensure_column_model().get("columns", [])
    beams = ensure_beam_model().get("beams", [])
    slabs = ensure_slab_model().get("slabs", [])
    foundations = ensure_foundation_model().get("footings", [])

    for beam in beams:
        rows.append({
            "mark": f"BM-{beam.get('id')}",
            "member_type": "Beam",
            "member_id": beam.get("id"),
            "diameter": 16,
            "spacing": "4 nos",
            "cut_length": max(numeric(beam.get("span"), 4.0), 1.0),
            "number_of_bars": 4,
            "total_length": max(numeric(beam.get("span"), 4.0), 1.0) * 4,
            "unit_weight": 16 ** 2 / 162,
            "total_steel_weight": max(numeric(beam.get("span"), 4.0), 1.0)
            * 4 * (16 ** 2 / 162),
            "remarks": WARNING_TEXT,
        })

    for column in columns:
        rows.append({
            "mark": f"CM-{column.get('id')}",
            "member_type": "Column",
            "member_id": column.get("id"),
            "diameter": 16,
            "spacing": "8 nos",
            "cut_length": 3.0,
            "number_of_bars": 8,
            "total_length": 24.0,
            "unit_weight": 16 ** 2 / 162,
            "total_steel_weight": 24.0 * (16 ** 2 / 162),
            "remarks": WARNING_TEXT,
        })

    for slab in slabs:
        rows.append({
            "mark": f"SM-{slab.get('id')}",
            "member_type": "Slab",
            "member_id": slab.get("id"),
            "diameter": 10,
            "spacing": "150 mm c/c",
            "cut_length": numeric(slab.get("short_span"), 4.0),
            "number_of_bars": 10,
            "total_length": numeric(slab.get("short_span"), 4.0) * 10,
            "unit_weight": 10 ** 2 / 162,
            "total_steel_weight": numeric(slab.get("short_span"), 4.0)
            * 10 * (10 ** 2 / 162),
            "remarks": WARNING_TEXT,
        })

    for footing in foundations:
        rows.append({
            "mark": f"FM-{footing.get('column', 'C')}",
            "member_type": "Foundation",
            "member_id": footing.get("column"),
            "diameter": 12,
            "spacing": "150 mm c/c",
            "cut_length": 1.5,
            "number_of_bars": 10,
            "total_length": 15.0,
            "unit_weight": 12 ** 2 / 162,
            "total_steel_weight": 15.0 * (12 ** 2 / 162),
            "remarks": WARNING_TEXT,
        })

    model = {
        "bars": rows,
        "total_steel_weight": sum(
            numeric(x.get("total_steel_weight"))
            for x in rows
        ),
        "status": "PRELIMINARY",
    }

    st.session_state.bbs_model = model

    return model


def ensure_boq_model():
    if isinstance(st.session_state.boq_model, dict):
        return st.session_state.boq_model

    beams = ensure_beam_model().get("beams", [])
    columns = ensure_column_model().get("columns", [])
    slabs = ensure_slab_model().get("slabs", [])
    foundations = ensure_foundation_model().get("footings", [])
    bbs = ensure_bbs_model()

    rows = []

    concrete = 0.0

    for beam in beams:
        span = max(numeric(beam.get("span")), 0.0)
        qty = 0.23 * 0.45 * span
        concrete += qty

    for column in columns:
        qty = 0.30 * 0.30 * 3.0
        concrete += qty

    for slab in slabs:
        area = numeric(slab.get("short_span")) * numeric(slab.get("long_span"))
        qty = area * numeric(slab.get("thickness"), 0.125)
        concrete += qty

    for footing in foundations:
        qty = 1.5 * 1.5 * numeric(footing.get("thickness"), 0.45)
        concrete += qty

    steel = numeric(bbs.get("total_steel_weight"))

    rate_concrete = numeric(
        st.session_state.boq_inputs.get("concrete_rate"),
        7500
    )

    rate_steel = numeric(
        st.session_state.boq_inputs.get("steel_rate"),
        75000
    )

    rows.append({
        "item_code": "CONC-01",
        "description": "Structural Concrete",
        "unit": "m3",
        "quantity": concrete,
        "rate": rate_concrete,
        "amount": concrete * rate_concrete,
    })

    rows.append({
        "item_code": "STL-01",
        "description": "Reinforcement Steel",
        "unit": "kg",
        "quantity": steel,
        "rate": rate_steel,
        "amount": steel * rate_steel,
    })

    model = {
        "items": rows,
        "total_cost": sum(numeric(x.get("amount")) for x in rows),
        "status": "PRELIMINARY",
    }

    st.session_state.boq_model = model

    return model


def ensure_structural_drawing_model():
    if isinstance(st.session_state.structural_drawing_model, dict):
        return st.session_state.structural_drawing_model

    model = {
        "sheets": [
            {
                "sheet": "S-01",
                "title": "COLUMN & GRID LAYOUT",
                "status": "PRELIMINARY",
            },
            {
                "sheet": "S-02",
                "title": "BEAM LAYOUT",
                "status": "PRELIMINARY",
            },
            {
                "sheet": "S-03",
                "title": "SLAB LAYOUT",
                "status": "PRELIMINARY",
            },
            {
                "sheet": "S-04",
                "title": "FOUNDATION LAYOUT",
                "status": "PRELIMINARY",
            },
            {
                "sheet": "S-05",
                "title": "STAIR STRUCTURAL LAYOUT",
                "status": "PRELIMINARY",
            },
        ],
        "status": "PRELIMINARY",
    }

    st.session_state.structural_drawing_model = model

    return model


# =========================================================
# BUILD 18 QA ENGINE
# =========================================================

def run_qa_engine():
    checks = []

    # -----------------------------------------------------
    # MODEL PRESENCE
    # -----------------------------------------------------

    required_models = [
        ("Structural Model", st.session_state.structural_model),
        ("Grid Model", st.session_state.grid_model),
        ("Column Model", st.session_state.column_model),
        ("Beam Model", st.session_state.beam_model),
        ("Slab Model", st.session_state.slab_model),
        ("Foundation Model", st.session_state.foundation_model),
        ("Structural Drawing", st.session_state.structural_drawing_model),
        ("BBS Model", st.session_state.bbs_model),
        ("BOQ Model", st.session_state.boq_model),
    ]

    for name, model in required_models:
        if isinstance(model, dict):
            add_check(
                checks,
                "PASS",
                "Completeness",
                name,
                "Model/data available.",
            )
        else:
            add_check(
                checks,
                "CRITICAL",
                "Completeness",
                name,
                "Required model is missing.",
                "Complete the corresponding design module before final documentation.",
            )

    # -----------------------------------------------------
    # GRID QA
    # -----------------------------------------------------

    grid = st.session_state.grid_model

    if isinstance(grid, dict):
        x_grids = grid.get("x_grids", [])
        y_grids = grid.get("y_grids", [])

        if len(x_grids) >= 2 and len(y_grids) >= 2:
            add_check(
                checks,
                "PASS",
                "Grid",
                "Grid definition",
                "At least two X and two Y grid lines detected.",
            )
        else:
            add_check(
                checks,
                "CRITICAL",
                "Grid",
                "Grid definition",
                "Insufficient grid lines.",
                "Verify architectural geometry and grid generation.",
            )

        sx = numeric(grid.get("spacing_x"))
        sy = numeric(grid.get("spacing_y"))

        if sx > 0 and sy > 0:
            add_check(
                checks,
                "PASS",
                "Grid",
                "Grid spacing",
                f"Grid spacing available: X={sx:.2f} m, Y={sy:.2f} m.",
            )
        else:
            add_check(
                checks,
                "WARNING",
                "Grid",
                "Grid spacing",
                "One or more grid spacing values are zero or missing.",
            )

    # -----------------------------------------------------
    # COLUMN QA
    # -----------------------------------------------------

    column_model = st.session_state.column_model

    if isinstance(column_model, dict):
        columns = column_model.get("columns", [])

        if len(columns) > 0:
            add_check(
                checks,
                "PASS",
                "Columns",
                "Column count",
                f"{len(columns)} column records available.",
            )
        else:
            add_check(
                checks,
                "CRITICAL",
                "Columns",
                "Column count",
                "No columns detected/generated.",
            )

        ids = [
            c.get("id")
            for c in columns
            if isinstance(c, dict)
        ]

        duplicate_ids = len(ids) != len(set(ids))

        if duplicate_ids:
            add_check(
                checks,
                "CRITICAL",
                "Columns",
                "Column IDs",
                "Duplicate column IDs detected.",
                "Regenerate or manually correct column identifiers.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "Columns",
                "Column IDs",
                "Column identifiers are unique.",
            )

    # -----------------------------------------------------
    # BEAM QA
    # -----------------------------------------------------

    beam_model = st.session_state.beam_model

    if isinstance(beam_model, dict):
        beams = beam_model.get("beams", [])

        if len(beams) > 0:
            add_check(
                checks,
                "PASS",
                "Beams",
                "Beam count",
                f"{len(beams)} beam records available.",
            )
        else:
            add_check(
                checks,
                "CRITICAL",
                "Beams",
                "Beam count",
                "No beam records available.",
            )

        invalid_spans = []

        for beam in beams:
            if numeric(beam.get("span")) <= 0:
                invalid_spans.append(beam.get("id", "Unknown"))

        if invalid_spans:
            add_check(
                checks,
                "CRITICAL",
                "Beams",
                "Beam spans",
                f"Invalid span found in: {', '.join(map(str, invalid_spans))}.",
                "Verify grid geometry and beam connectivity.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "Beams",
                "Beam spans",
                "All beam spans are positive.",
            )

    # -----------------------------------------------------
    # BEAM/COLUMN CONNECTION QA
    # -----------------------------------------------------

    if isinstance(column_model, dict) and isinstance(beam_model, dict):

        column_grids = {
            str(c.get("grid"))
            for c in column_model.get("columns", [])
            if isinstance(c, dict)
        }

        missing_connections = []

        for beam in beam_model.get("beams", []):
            start = str(beam.get("start_grid", ""))
            end = str(beam.get("end_grid", ""))

            if start and start not in column_grids:
                missing_connections.append(
                    f"{beam.get('id')}: {start}"
                )

            if end and end not in column_grids:
                missing_connections.append(
                    f"{beam.get('id')}: {end}"
                )

        if missing_connections:
            add_check(
                checks,
                "WARNING",
                "Connectivity",
                "Beam-column connectivity",
                "Some beam end grids do not match column grid records.",
                "Review beam-column junctions and architectural coordination.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "Connectivity",
                "Beam-column connectivity",
                "Beam end grids are consistent with column grid records.",
            )

    # -----------------------------------------------------
    # SLAB QA
    # -----------------------------------------------------

    slab_model = st.session_state.slab_model

    if isinstance(slab_model, dict):
        slabs = slab_model.get("slabs", [])

        for slab in slabs:
            short_span = numeric(slab.get("short_span"))
            long_span = numeric(slab.get("long_span"))
            ratio = numeric(slab.get("ratio"))

            if short_span <= 0 or long_span <= 0:
                add_check(
                    checks,
                    "CRITICAL",
                    "Slab",
                    slab.get("id", "Slab"),
                    "Invalid slab span detected.",
                )
                continue

            expected = "Two-Way Slab" if long_span / short_span < 2 else "One-Way Slab"

            if slab.get("type") == expected:
                add_check(
                    checks,
                    "PASS",
                    "Slab",
                    slab.get("id", "Slab"),
                    f"Slab classification consistent: {expected}.",
                )
            else:
                add_check(
                    checks,
                    "WARNING",
                    "Slab",
                    slab.get("id", "Slab"),
                    "Slab classification differs from span-ratio screening.",
                    "Engineer to verify slab action and support conditions.",
                )

    # -----------------------------------------------------
    # FOUNDATION QA
    # -----------------------------------------------------

    foundation_model = st.session_state.foundation_model

    if isinstance(foundation_model, dict):

        sbc = numeric(
            foundation_model.get("sbc"),
            numeric(st.session_state.foundation_inputs.get("sbc"), 0)
        )

        if sbc <= 0:
            add_check(
                checks,
                "CRITICAL",
                "Foundation",
                "SBC",
                "Safe bearing capacity is missing or zero.",
                "Enter verified geotechnical SBC before foundation design.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "Foundation",
                "SBC",
                f"Foundation SBC input available: {sbc:.1f} kN/m².",
            )

        footings = foundation_model.get("footings", [])

        if len(footings) == len(
            column_model.get("columns", [])
        ) if isinstance(column_model, dict) else False:

            add_check(
                checks,
                "PASS",
                "Foundation",
                "Footing-column coverage",
                "Foundation record count matches column count.",
            )
        else:
            add_check(
                checks,
                "WARNING",
                "Foundation",
                "Footing-column coverage",
                "Foundation and column record counts differ.",
                "Review foundation layout and column-to-footing mapping.",
            )

    # -----------------------------------------------------
    # DRAWING QA
    # -----------------------------------------------------

    drawing = st.session_state.structural_drawing_model

    if isinstance(drawing, dict):

        sheets = drawing.get("sheets", [])

        expected_sheets = {
            "S-01",
            "S-02",
            "S-03",
            "S-04",
            "S-05",
        }

        actual_sheets = {
            str(s.get("sheet"))
            for s in sheets
            if isinstance(s, dict)
        }

        missing = expected_sheets - actual_sheets

        if missing:
            add_check(
                checks,
                "WARNING",
                "Drawings",
                "Drawing sheets",
                f"Missing sheets: {', '.join(sorted(missing))}.",
                "Regenerate the structural drawing package.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "Drawings",
                "Drawing sheets",
                "Core structural drawing sheets are available.",
            )

    # -----------------------------------------------------
    # BBS QA
    # -----------------------------------------------------

    bbs = st.session_state.bbs_model

    if isinstance(bbs, dict):

        bars = bbs.get("bars", [])

        if len(bars) == 0:
            add_check(
                checks,
                "CRITICAL",
                "BBS",
                "Bar schedule",
                "No reinforcement records found.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "BBS",
                "Bar schedule",
                f"{len(bars)} reinforcement records available.",
            )

        invalid_weights = []

        for bar in bars:
            if numeric(bar.get("total_steel_weight")) < 0:
                invalid_weights.append(bar.get("mark"))

        if invalid_weights:
            add_check(
                checks,
                "CRITICAL",
                "BBS",
                "Steel weights",
                "Negative steel quantity detected.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "BBS",
                "Steel weights",
                "Steel quantities are non-negative.",
            )

    # -----------------------------------------------------
    # BOQ QA
    # -----------------------------------------------------

    boq = st.session_state.boq_model

    if isinstance(boq, dict):

        items = boq.get("items", [])

        if len(items) == 0:
            add_check(
                checks,
                "CRITICAL",
                "BOQ",
                "BOQ items",
                "No BOQ items found.",
            )
        else:
            add_check(
                checks,
                "PASS",
                "BOQ",
                "BOQ items",
                f"{len(items)} BOQ items available.",
            )

        for item in items:
            qty = numeric(item.get("quantity"))
            amount = numeric(item.get("amount"))

            if qty < 0 or amount < 0:
                add_check(
                    checks,
                    "CRITICAL",
                    "BOQ",
                    item.get("item_code", "Item"),
                    "Negative quantity or amount detected.",
                )

    # -----------------------------------------------------
    # BBS ↔ BOQ STEEL CONSISTENCY
    # -----------------------------------------------------

    if isinstance(bbs, dict) and isinstance(boq, dict):

        bbs_steel = numeric(bbs.get("total_steel_weight"))

        boq_steel = 0.0

        for item in boq.get("items", []):
            if str(item.get("item_code", "")).startswith("STL"):
                boq_steel += numeric(item.get("quantity"))

        if bbs_steel > 0:

            difference = abs(bbs_steel - boq_steel)

            if difference <= max(1.0, bbs_steel * 0.01):
                add_check(
                    checks,
                    "PASS",
                    "Consistency",
                    "BBS vs BOQ steel",
                    "BBS steel and BOQ steel quantities are consistent.",
                )
            else:
                add_check(
                    checks,
                    "WARNING",
                    "Consistency",
                    "BBS vs BOQ steel",
                    f"Steel quantity mismatch: BBS={bbs_steel:.2f} kg, BOQ={boq_steel:.2f} kg.",
                    "Regenerate BOQ from the final approved BBS.",
                )

    # -----------------------------------------------------
    # MATERIAL QA
    # -----------------------------------------------------

    material = st.session_state.material_data

    if isinstance(material, dict):

        concrete_grade = str(
            material.get("concrete_grade", "")
        ).strip()

        steel_grade = str(
            material.get("steel_grade", "")
        ).strip()

        if concrete_grade:
            add_check(
                checks,
                "PASS",
                "Materials",
                "Concrete grade",
                f"Concrete grade specified: {concrete_grade}.",
            )
        else:
            add_check(
                checks,
                "CRITICAL",
                "Materials",
                "Concrete grade",
                "Concrete grade is missing.",
            )

        if steel_grade:
            add_check(
                checks,
                "PASS",
                "Materials",
                "Steel grade",
                f"Steel grade specified: {steel_grade}.",
            )
        else:
            add_check(
                checks,
                "CRITICAL",
                "Materials",
                "Steel grade",
                "Steel grade is missing.",
            )

    # -----------------------------------------------------
    # ENGINEER APPROVAL QA
    # -----------------------------------------------------

    review = st.session_state.engineer_review_data

    if not isinstance(review, dict):
        review = {}

    review_status = review.get(
        "status",
        "Pending Engineer Review"
    )

    approvals = [
        bool(review.get("approve_structural_model")),
        bool(review.get("approve_bbs")),
        bool(review.get("approve_boq")),
        bool(review.get("approve_drawings")),
    ]

    if review_status == "Reviewed - Approved for Further Documentation":
        add_check(
            checks,
            "PASS",
            "Engineer Review",
            "Review status",
            "Engineer review status indicates approval for further documentation.",
        )
    else:
        add_check(
            checks,
            "WARNING",
            "Engineer Review",
            "Review status",
            f"Current engineer review status: {review_status}.",
            "Do not treat the package as construction-approved until qualified engineer review is complete.",
        )

    if all(approvals):
        add_check(
            checks,
            "PASS",
            "Engineer Review",
            "Approval checklist",
            "All four review checklist items are marked complete.",
        )
    else:
        add_check(
            checks,
            "WARNING",
            "Engineer Review",
            "Approval checklist",
            "One or more engineer approval checklist items remain incomplete.",
        )

    # -----------------------------------------------------
    # FINAL SCORING
    # -----------------------------------------------------

    critical = sum(
        1 for x in checks
        if x.get("severity") == "CRITICAL"
    )

    warnings = sum(
        1 for x in checks
        if x.get("severity") == "WARNING"
    )

    passed = sum(
        1 for x in checks
        if x.get("severity") == "PASS"
    )

    total = len(checks)

    if total:
        score = round((passed / total) * 100, 1)
    else:
        score = 0.0

    if critical > 0:
        overall = "BLOCKED — CRITICAL ISSUES"
    elif warnings > 0:
        overall = "CONDITIONAL — REVIEW WARNINGS"
    else:
        overall = "PASS — NO AUTOMATED QA WARNINGS"

    qa_model = {
        "generated_at": now_string(),
        "application_version": APP_VERSION,
        "project": project_name(),
        "overall_status": overall,
        "qa_score": score,
        "critical_count": critical,
        "warning_count": warnings,
        "passed_count": passed,
        "total_checks": total,
        "checks": checks,
        "status": "PRELIMINARY",
        "warning": WARNING_TEXT,
    }

    st.session_state.qa_model = qa_model

    st.session_state.qa_history.append({
        "generated_at": qa_model["generated_at"],
        "project": qa_model["project"],
        "overall_status": overall,
        "qa_score": score,
    })

    return qa_model


# =========================================================
# UI HELPERS
# =========================================================

def page_header(title, subtitle=""):
    st.title(title)

    if subtitle:
        st.caption(subtitle)

    st.warning(WARNING_TEXT)


def show_metrics(qa):
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("QA SCORE", f"{qa.get('qa_score', 0):.1f}%")
    c2.metric("PASS", qa.get("passed_count", 0))
    c3.metric("WARNING", qa.get("warning_count", 0))
    c4.metric("CRITICAL", qa.get("critical_count", 0))


def download_json(data, filename, key):
    payload = json.dumps(
        data,
        indent=2,
        default=str
    )

    st.download_button(
        "DOWNLOAD JSON",
        payload,
        file_name=filename,
        mime="application/json",
        key=key,
        width="stretch",
    )


def download_csv(rows, filename, key):
    if not rows:
        st.info("No data available.")
        return

    output = io.StringIO()

    fieldnames = list(rows[0].keys())

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(rows)

    st.download_button(
        "DOWNLOAD CSV",
        output.getvalue(),
        file_name=filename,
        mime="text/csv",
        key=key,
        width="stretch",
    )


# =========================================================
# DASHBOARD
# =========================================================

def page_dashboard():

    page_header(
        "RAZASTR",
        f"{APP_VERSION} | Structural Engineering Automation"
    )

    st.subheader("PROJECT")

    if not st.session_state.projects:

        st.info("No project created yet.")

        name = st.text_input(
            "Project Name",
            value="RAZASTR PROJECT",
            key="build18_new_project_name",
        )

        if st.button(
            "CREATE PROJECT",
            key="build18_create_project",
            width="stretch",
        ):
            create_project(name.strip() or "RAZASTR PROJECT")
            st.rerun()

        return

    names = {
        p.get("id"): p.get("name", "Untitled")
        for p in st.session_state.projects
    }

    ids = list(names.keys())

    selected = st.selectbox(
        "Current Project",
        ids,
        format_func=lambda x: names.get(x, x),
        index=ids.index(st.session_state.current_project)
        if st.session_state.current_project in ids
        else 0,
        key="build18_project_selector",
    )

    st.session_state.current_project = selected

    st.divider()

    st.subheader("SYSTEM STATUS")

    cols = st.columns(4)

    cols[0].metric(
        "Grid",
        "READY" if st.session_state.grid_model else "PENDING"
    )

    cols[1].metric(
        "Structural Model",
        "READY" if st.session_state.structural_model else "PENDING"
    )

    cols[2].metric(
        "BBS",
        "READY" if st.session_state.bbs_model else "PENDING"
    )

    cols[3].metric(
        "BOQ",
        "READY" if st.session_state.boq_model else "PENDING"
    )

    if st.session_state.qa_model:
        st.divider()

        st.subheader("LATEST QA")

        show_metrics(st.session_state.qa_model)

        st.info(
            st.session_state.qa_model.get(
                "overall_status",
                "Not available"
            )
        )


# =========================================================
# PROJECT PAGE
# =========================================================

def page_project():

    page_header(
        "PROJECT MANAGEMENT",
        "Create and select structural projects."
    )

    st.subheader("Create New Project")

    name = st.text_input(
        "Project Name",
        key="build18_project_name",
    )

    if st.button(
        "CREATE PROJECT",
        key="build18_project_create",
        width="stretch",
    ):
        create_project(
            name.strip() or f"Project {len(st.session_state.projects) + 1}"
        )
        st.success("Project created.")
        st.rerun()

    st.divider()

    if st.session_state.projects:
        st.subheader("Projects")

        for project in st.session_state.projects:
            st.write(
                f"**{project.get('name', 'Untitled')}** — "
                f"{project.get('id', '')}"
            )


# =========================================================
# MATERIAL / SOIL
# =========================================================

def page_material():

    page_header(
        "MATERIAL DATABASE",
        "Preliminary project material inputs."
    )

    data = st.session_state.material_data

    data["concrete_grade"] = st.selectbox(
        "Concrete Grade",
        ["M20", "M25", "M30", "M35", "M40"],
        index=max(
            0,
            ["M20", "M25", "M30", "M35", "M40"].index(
                data.get("concrete_grade", "M25")
            )
        )
        if data.get("concrete_grade", "M25")
        in ["M20", "M25", "M30", "M35", "M40"]
        else 1,
        key="build18_concrete_grade",
    )

    data["steel_grade"] = st.selectbox(
        "Steel Grade",
        ["Fe415", "Fe500", "Fe500D", "Fe550"],
        index=1,
        key="build18_steel_grade",
    )

    data["unit_weight_rc"] = st.number_input(
        "RCC Unit Weight (kN/m³)",
        min_value=1.0,
        value=float(data.get("unit_weight_rc", 25.0)),
        key="build18_rc_weight",
    )

    st.success("Material inputs updated.")


def page_soil():

    page_header(
        "SOIL DATABASE",
        "Geotechnical input for preliminary foundation checks."
    )

    data = st.session_state.soil_data

    data["soil_type"] = st.text_input(
        "Soil Type",
        value=str(data.get("soil_type", "")),
        key="build18_soil_type",
    )

    data["sbc"] = st.number_input(
        "Safe Bearing Capacity (kN/m²)",
        min_value=1.0,
        value=float(data.get("sbc", 150.0)),
        key="build18_sbc",
    )

    st.info(
        "Use verified geotechnical report values for actual design."
    )


# =========================================================
# DESIGN INPUTS
# =========================================================

def page_design_inputs():

    page_header(
        "DESIGN INPUTS",
        "Preliminary load and member sizing inputs."
    )

    data = st.session_state.design_inputs

    c1, c2 = st.columns(2)

    with c1:
        data["floor_finish_load"] = st.number_input(
            "Floor Finish Load (kN/m²)",
            min_value=0.0,
            value=float(data.get("floor_finish_load", 1.0)),
            key="build18_floor_finish",
        )

        data["ceiling_services_load"] = st.number_input(
            "Ceiling + Services (kN/m²)",
            min_value=0.0,
            value=float(data.get("ceiling_services_load", 0.25)),
            key="build18_ceiling",
        )

        data["live_load"] = st.number_input(
            "Live Load (kN/m²)",
            min_value=0.0,
            value=float(data.get("live_load", 2.0)),
            key="build18_live",
        )

        data["wall_load"] = st.number_input(
            "Wall Load (kN/m)",
            min_value=0.0,
            value=float(data.get("wall_load", 8.0)),
            key="build18_wall",
        )

    with c2:
        data["number_of_floors"] = st.number_input(
            "Number of Floors",
            min_value=1,
            max_value=100,
            value=int(data.get("number_of_floors", 2)),
            key="build18_floors",
        )

        data["beam_width"] = st.number_input(
            "Beam Width (m)",
            min_value=0.10,
            value=float(data.get("beam_width", 0.23)),
            key="build18_beam_width",
        )

        data["beam_depth"] = st.number_input(
            "Beam Depth (m)",
            min_value=0.15,
            value=float(data.get("beam_depth", 0.45)),
            key="build18_beam_depth",
        )

        data["cover_slab_thickness"] = st.number_input(
            "Slab Thickness (m)",
            min_value=0.08,
            value=float(data.get("cover_slab_thickness", 0.125)),
            key="build18_slab_thickness",
        )


# =========================================================
# ARCHITECTURE / DXF
# =========================================================

def page_architecture():

    page_header(
        "ARCHITECTURE PLAN",
        "Upload architectural drawing for preliminary analysis."
    )

    uploaded = st.file_uploader(
        "Upload Architecture Plan",
        type=["dxf", "pdf", "png", "jpg", "jpeg"],
        key="build18_arch_upload",
    )

    if uploaded is not None:

        try:
            suffix = os.path.splitext(
                uploaded.name
            )[1]

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix,
            ) as tmp:

                tmp.write(uploaded.getbuffer())
                path = tmp.name

            metadata = {
                "name": uploaded.name,
                "size": uploaded.size,
                "type": uploaded.type,
                "temp_path": path,
                "uploaded_at": now_string(),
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
                f"- {item.get('name', 'Unknown')} "
                f"({item.get('size', 0)} bytes)"
            )


def page_dxf():

    page_header(
        "DXF ANALYSIS",
        "Preliminary CAD geometry analysis."
    )

    if not st.session_state.architecture_files:
        st.info("Upload a DXF first.")
        return

    if st.button(
        "ANALYZE DXF",
        key="build18_analyze_dxf",
        width="stretch",
    ):

        latest = st.session_state.architecture_files[-1]

        path = latest.get("temp_path")

        if not path or not os.path.exists(path):
            st.error("DXF temporary file is unavailable.")
            return

        try:
            import ezdxf

            doc = ezdxf.readfile(path)

            msp = doc.modelspace()

            counts = {}

            for entity in msp:
                name = entity.dxftype()
                counts[name] = counts.get(name, 0) + 1

            st.session_state.dxf_analysis_result = {
                "file": latest.get("name"),
                "entity_counts": counts,
                "total_entities": sum(counts.values()),
                "status": "PRELIMINARY",
                "generated_at": now_string(),
            }

            st.success("DXF analysis completed.")

        except Exception as exc:
            st.error(f"DXF analysis failed: {exc}")

    if st.session_state.dxf_analysis_result:
        st.json(st.session_state.dxf_analysis_result)


# =========================================================
# ARCHITECTURE DETECTION
# =========================================================

def page_detection():

    page_header(
        "ARCHITECTURE DETECTION",
        "Preliminary architectural geometry interpretation."
    )

    if st.button(
        "RUN ARCHITECTURE DETECTION",
        key="build18_detect_architecture",
        width="stretch",
    ):

        dxf = st.session_state.dxf_analysis_result

        if not isinstance(dxf, dict):
            st.warning(
                "Run DXF analysis first."
            )
            return

        result = {
            "walls": 0,
            "doors": 0,
            "windows": 0,
            "stairs": 0,
            "rooms": 0,
            "status": "PRELIMINARY",
            "generated_at": now_string(),
        }

        counts = dxf.get("entity_counts", {})

        result["walls"] = (
            counts.get("LINE", 0)
            + counts.get("LWPOLYLINE", 0)
            + counts.get("POLYLINE", 0)
        )

        result["rooms"] = max(
            0,
            result["walls"] // 4
        )

        st.session_state.architecture_detection_result = result

        st.success("Detection completed.")

    if st.session_state.architecture_detection_result:
        st.json(
            st.session_state.architecture_detection_result
        )


# =========================================================
# STRUCTURAL MODEL
# =========================================================

def page_structural_model():

    page_header(
        "STRUCTURAL MODEL",
        "Preliminary structural system."
    )

    model = ensure_structural_model()

    st.json(model)

    if st.button(
        "GENERATE PRELIMINARY STRUCTURAL SYSTEM",
        key="build18_generate_structural",
        width="stretch",
    ):

        ensure_grid_model()
        ensure_column_model()
        ensure_beam_model()
        ensure_slab_model()
        ensure_foundation_model()

        st.success(
            "Preliminary structural system generated."
        )

        st.rerun()


# =========================================================
# GRID
# =========================================================

def page_grid():

    page_header(
        "GRID ENGINE",
        "Structural grid proposal."
    )

    model = ensure_grid_model()

    st.subheader("X Grids")

    for row in model.get("x_grids", []):
        st.write(
            f"{row.get('label')} = "
            f"{numeric(row.get('position')):.2f} m"
        )

    st.subheader("Y Grids")

    for row in model.get("y_grids", []):
        st.write(
            f"{row.get('label')} = "
            f"{numeric(row.get('position')):.2f} m"
        )

    st.metric(
        "X Spacing",
        f"{numeric(model.get('spacing_x')):.2f} m"
    )

    st.metric(
        "Y Spacing",
        f"{numeric(model.get('spacing_y')):.2f} m"
    )


# =========================================================
# COLUMN
# =========================================================

def page_column():

    page_header(
        "COLUMN ENGINE",
        "Preliminary column layout."
    )

    model = ensure_column_model()

    st.dataframe(
        model.get("columns", []),
        width="stretch",
    )

    download_json(
        model,
        "column_model.json",
        "build18_column_json",
    )


# =========================================================
# BEAM
# =========================================================

def page_beam():

    page_header(
        "BEAM ENGINE",
        "Preliminary beam layout."
    )

    model = ensure_beam_model()

    st.dataframe(
        model.get("beams", []),
        width="stretch",
    )

    download_json(
        model,
        "beam_model.json",
        "build18_beam_json",
    )


# =========================================================
# LOAD / SLAB / DESIGN
# =========================================================

def page_load():

    page_header(
        "LOAD ENGINE",
        "Preliminary gravity load calculation."
    )

    d = st.session_state.design_inputs

    slab_t = numeric(
        d.get("cover_slab_thickness"),
        0.125
    )

    rc = numeric(
        d.get("unit_weight_rc"),
        25
    )

    slab_self = slab_t * rc

    dl = (
        slab_self
        + numeric(d.get("floor_finish_load"))
        + numeric(d.get("ceiling_services_load"))
    )

    ll = numeric(d.get("live_load"))

    service = dl + ll
    factored = 1.5 * (dl + ll)

    model = {
        "slab_self_weight": slab_self,
        "dead_load": dl,
        "live_load": ll,
        "service_load": service,
        "factored_gravity_load": factored,
        "status": "PRELIMINARY",
    }

    st.session_state.load_model = model

    c1, c2, c3 = st.columns(3)

    c1.metric("DL", f"{dl:.2f} kN/m²")
    c2.metric("LL", f"{ll:.2f} kN/m²")
    c3.metric("1.5(DL+LL)", f"{factored:.2f} kN/m²")

    st.json(model)


def page_slab():

    page_header(
        "SLAB ENGINE",
        "Preliminary slab action classification."
    )

    model = ensure_slab_model()

    st.dataframe(
        model.get("slabs", []),
        width="stretch",
    )


def page_beam_design():

    page_header(
        "BEAM DESIGN",
        "Preliminary gravity screening."
    )

    beams = ensure_beam_model().get("beams", [])

    load_model = st.session_state.load_model

    if not isinstance(load_model, dict):
        page_load()
        load_model = st.session_state.load_model

    w_slab = numeric(
        load_model.get("factored_gravity_load"),
        0
    )

    rows = []

    for beam in beams:

        L = max(
            numeric(beam.get("span")),
            0
        )

        tributary_width = 2.0

        w = w_slab * tributary_width

        wall = numeric(
            st.session_state.design_inputs.get("wall_load")
        )

        w += wall

        beam_self = (
            numeric(
                st.session_state.design_inputs.get("beam_width")
            )
            * numeric(
                st.session_state.design_inputs.get("beam_depth")
            )
            * 25.0
        )

        w += beam_self

        moment = w * L * L / 8.0
        shear = w * L / 2.0

        rows.append({
            "beam": beam.get("id"),
            "span_m": L,
            "factored_line_load_kN_m": w,
            "Mu_kNm": moment,
            "Vu_kN": shear,
            "status": "PRELIMINARY",
        })

    model = {
        "beams": rows,
        "status": "PRELIMINARY",
    }

    st.session_state.beam_design_model = model

    st.dataframe(
        rows,
        width="stretch",
    )


def page_column_design():

    page_header(
        "COLUMN DESIGN",
        "Preliminary axial load screening."
    )

    columns = ensure_column_model().get("columns", [])

    load_model = st.session_state.load_model

    if not isinstance(load_model, dict):
        page_load()
        load_model = st.session_state.load_model

    floor_load = numeric(
        load_model.get("factored_gravity_load"),
        0
    )

    floors = numeric(
        st.session_state.design_inputs.get(
            "number_of_floors"
        ),
        2
    )

    rows = []

    for column in columns:

        tributary_area = 4.0 * 4.0

        axial = (
            floor_load
            * tributary_area
            * floors
        )

        rows.append({
            "column": column.get("id"),
            "tributary_area_m2": tributary_area,
            "floors": floors,
            "preliminary_axial_kN": axial,
            "status": "PRELIMINARY",
        })

    model = {
        "columns": rows,
        "status": "PRELIMINARY",
    }

    st.session_state.column_design_model = model

    st.dataframe(
        rows,
        width="stretch",
    )


# =========================================================
# STAIR
# =========================================================

def page_stair():

    page_header(
        "STAIR ENGINE",
        "Preliminary stair structural model."
    )

    if not isinstance(st.session_state.stair_model, dict):

        st.session_state.stair_model = {
            "type": "Dog-Legged Stair",
            "rise_mm": 160,
            "tread_mm": 270,
            "flight_width_m": 1.20,
            "waist_thickness_mm": 150,
            "status": "PRELIMINARY",
        }

    st.json(
        st.session_state.stair_model
    )


# =========================================================
# FOUNDATION
# =========================================================

def page_foundation():

    page_header(
        "FOUNDATION ENGINE",
        "Preliminary isolated footing screening."
    )

    model = ensure_foundation_model()

    st.metric(
        "SBC",
        f"{numeric(model.get('sbc')):.1f} kN/m²"
    )

    st.dataframe(
        model.get("footings", []),
        width="stretch",
    )

    download_json(
        model,
        "foundation_model.json",
        "build18_foundation_json",
    )


# =========================================================
# DRAWING
# =========================================================

def page_drawing():

    page_header(
        "STRUCTURAL DRAWING ENGINE",
        "Structural drawing package status."
    )

    model = ensure_structural_drawing_model()

    st.dataframe(
        model.get("sheets", []),
        width="stretch",
    )

    if st.button(
        "REFRESH DRAWING MODEL",
        key="build18_refresh_drawing",
        width="stretch",
    ):
        st.session_state.structural_drawing_model = None
        ensure_structural_drawing_model()
        st.success("Drawing model refreshed.")


# =========================================================
# BBS
# =========================================================

def page_bbs():

    page_header(
        "BBS ENGINE",
        "Preliminary reinforcement bar bending schedule."
    )

    model = ensure_bbs_model()

    st.metric(
        "TOTAL STEEL",
        f"{numeric(model.get('total_steel_weight')):.2f} kg"
    )

    rows = model.get("bars", [])

    st.dataframe(
        rows,
        width="stretch",
    )

    download_csv(
        rows,
        "raza_bbs.csv",
        "build18_bbs_csv",
    )

    download_json(
        model,
        "raza_bbs.json",
        "build18_bbs_json",
    )


# =========================================================
# BOQ
# =========================================================

def page_boq():

    page_header(
        "BOQ ENGINE",
        "Preliminary quantity and cost estimate."
    )

    model = ensure_boq_model()

    st.metric(
        "TOTAL ESTIMATE",
        f"₹ {numeric(model.get('total_cost')):,.2f}"
    )

    rows = model.get("items", [])

    st.dataframe(
        rows,
        width="stretch",
    )

    download_csv(
        rows,
        "raza_boq.csv",
        "build18_boq_csv",
    )

    download_json(
        model,
        "raza_boq.json",
        "build18_boq_json",
    )


# =========================================================
# ENGINEER REVIEW
# =========================================================

def page_review():

    page_header(
        "ENGINEER REVIEW & APPROVAL",
        "Qualified structural engineer review control."
    )

    data = st.session_state.engineer_review_data

    data["engineer_name"] = st.text_input(
        "Engineer Name",
        value=str(data.get("engineer_name", "")),
        key="build18_engineer_name",
    )

    data["engineer_registration"] = st.text_input(
        "Engineer Registration / License No.",
        value=str(data.get("engineer_registration", "")),
        key="build18_engineer_reg",
    )

    data["review_date"] = st.date_input(
        "Review Date",
        key="build18_review_date",
    ).isoformat()

    data["status"] = st.selectbox(
        "Review Status",
        [
            "Pending Engineer Review",
            "Reviewed - Revisions Required",
            "Reviewed - Approved for Further Documentation",
        ],
        key="build18_review_status",
    )

    st.subheader("Checklist")

    data["approve_structural_model"] = st.checkbox(
        "Structural Model Reviewed",
        value=bool(data.get("approve_structural_model")),
        key="build18_review_model",
    )

    data["approve_bbs"] = st.checkbox(
        "BBS Reviewed",
        value=bool(data.get("approve_bbs")),
        key="build18_review_bbs",
    )

    data["approve_boq"] = st.checkbox(
        "BOQ Reviewed",
        value=bool(data.get("approve_boq")),
        key="build18_review_boq",
    )

    data["approve_drawings"] = st.checkbox(
        "Structural Drawings Reviewed",
        value=bool(data.get("approve_drawings")),
        key="build18_review_drawings",
    )

    data["remarks"] = st.text_area(
        "Engineer Remarks",
        value=str(data.get("remarks", "")),
        key="build18_review_remarks",
    )

    if st.button(
        "SAVE ENGINEER REVIEW",
        key="build18_save_review",
        width="stretch",
    ):

        record = {
            **data,
            "saved_at": now_string(),
            "project": project_name(),
        }

        st.session_state.engineer_review.append(
            record
        )

        st.success(
            "Engineer review record saved."
        )


# =========================================================
# BUILD 18 QA PAGE
# =========================================================

def page_qa():

    page_header(
        "BUILD 18 — STRUCTURAL QA ENGINE",
        "Automated consistency and completeness validation."
    )

    st.info(
        "QA engine checks internal model consistency. "
        "It does NOT replace structural analysis, design calculations, "
        "site investigation, code compliance review, or engineer approval."
    )

    if st.button(
        "RUN COMPLETE STRUCTURAL QA",
        key="build18_run_qa",
        width="stretch",
    ):

        # Make sure primary models exist before QA.
        ensure_structural_model()
        ensure_grid_model()
        ensure_column_model()
        ensure_beam_model()
        ensure_slab_model()
        ensure_foundation_model()
        ensure_structural_drawing_model()
        ensure_bbs_model()
        ensure_boq_model()

        qa = run_qa_engine()

        st.success(
            f"QA completed: {qa.get('overall_status')}"
        )

    qa = st.session_state.qa_model

    if not isinstance(qa, dict):
        st.info(
            "Run COMPLETE STRUCTURAL QA to generate the validation report."
        )
        return

    st.divider()

    show_metrics(qa)

    st.subheader(
        f"OVERALL STATUS: {qa.get('overall_status')}"
    )

    checks = qa.get("checks", [])

    if checks:

        severity_filter = st.multiselect(
            "Filter Severity",
            ["CRITICAL", "WARNING", "PASS"],
            default=["CRITICAL", "WARNING", "PASS"],
            key="build18_qa_filter",
        )

        filtered = [
            x for x in checks
            if x.get("severity") in severity_filter
        ]

        for item in filtered:

            severity = item.get("severity")

            if severity == "CRITICAL":
                st.error(
                    f"CRITICAL | "
                    f"{item.get('category')} | "
                    f"{item.get('item')}\n\n"
                    f"{item.get('message')}"
                )

            elif severity == "WARNING":
                st.warning(
                    f"WARNING | "
                    f"{item.get('category')} | "
                    f"{item.get('item')}\n\n"
                    f"{item.get('message')}"
                )

            else:
                st.success(
                    f"PASS | "
                    f"{item.get('category')} | "
                    f"{item.get('item')}\n\n"
                    f"{item.get('message')}"
                )

            if item.get("recommendation"):
                st.caption(
                    f"Recommendation: "
                    f"{item.get('recommendation')}"
                )

    st.divider()

    st.subheader("QA EXPORT")

    download_json(
        qa,
        "raza_structural_qa_report.json",
        "build18_qa_json",
    )

    download_csv(
        checks,
        "raza_structural_qa_report.csv",
        "build18_qa_csv",
    )


# =========================================================
# FINAL PACKAGE
# =========================================================

def build_final_package():

    qa = st.session_state.qa_model

    package = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated_at": now_string(),
        "project": project_name(),
        "warning": WARNING_TEXT,

        "project_data": current_project(),

        "material_data": st.session_state.material_data,
        "soil_data": st.session_state.soil_data,
        "design_inputs": st.session_state.design_inputs,
        "foundation_inputs": st.session_state.foundation_inputs,

        "dxf_analysis": st.session_state.dxf_analysis_result,
        "architecture_detection":
            st.session_state.architecture_detection_result,

        "structural_model":
            st.session_state.structural_model,

        "grid_model":
            st.session_state.grid_model,

        "column_model":
            st.session_state.column_model,

        "beam_model":
            st.session_state.beam_model,

        "load_model":
            st.session_state.load_model,

        "slab_model":
            st.session_state.slab_model,

        "beam_design_model":
            st.session_state.beam_design_model,

        "column_design_model":
            st.session_state.column_design_model,

        "stair_model":
            st.session_state.stair_model,

        "foundation_model":
            st.session_state.foundation_model,

        "structural_drawing":
            st.session_state.structural_drawing_model,

        "bbs":
            st.session_state.bbs_model,

        "boq":
            st.session_state.boq_model,

        "engineer_review":
            st.session_state.engineer_review_data,

        "engineer_review_history":
            st.session_state.engineer_review,

        "structural_qa":
            qa,

        "construction_approval": False,
        "note":
            "This package is preliminary and requires qualified "
            "structural engineer verification before construction.",
    }

    st.session_state.final_package = package

    return package


def page_report():

    page_header(
        "FINAL DOCUMENTATION",
        "Consolidated preliminary structural package."
    )

    if st.button(
        "BUILD FINAL PACKAGE",
        key="build18_final_package",
        width="stretch",
    ):

        package = build_final_package()

        st.success(
            "Final documentation package generated."
        )

        if package.get("structural_qa"):
            qa = package["structural_qa"]

            st.metric(
                "QA SCORE",
                f"{numeric(qa.get('qa_score')):.1f}%"
            )

    package = st.session_state.final_package

    if isinstance(package, dict):

        st.subheader("Package Summary")

        st.write(
            f"**Project:** {package.get('project')}"
        )

        st.write(
            f"**Generated:** {package.get('generated_at')}"
        )

        st.write(
            f"**Construction Approval:** "
            f"{package.get('construction_approval')}"
        )

        if package.get("structural_qa"):
            qa = package["structural_qa"]

            st.write(
                f"**QA Status:** "
                f"{qa.get('overall_status')}"
            )

        download_json(
            package,
            "raza_final_structural_package.json",
            "build18_final_json",
        )

        st.divider()

        st.error(
            "THIS PACKAGE IS NOT CONSTRUCTION APPROVAL. "
            "FINAL STRUCTURAL DESIGN, DRAWINGS, BBS, BOQ, "
            "LOADS, ANALYSIS, CODE COMPLIANCE AND SITE CONDITIONS "
            "MUST BE VERIFIED AND APPROVED BY A QUALIFIED "
            "STRUCTURAL ENGINEER."
        )


# =========================================================
# ABOUT
# =========================================================

def page_about():

    page_header(
        "ABOUT RAZASTR",
        APP_VERSION
    )

    st.markdown(
        """
### RAZASTR

Architecture-to-structure automation platform.

### Workflow

Architecture Plan  
↓  
DXF / Geometry Analysis  
↓  
Architecture Detection  
↓  
Grid  
↓  
Columns  
↓  
Beams  
↓  
Slabs  
↓  
Stairs  
↓  
Foundation  
↓  
Structural Design  
↓  
Structural Drawings  
↓  
BBS  
↓  
BOQ  
↓  
Engineer Review  
↓  
**BUILD 18 QA / Consistency Validation**  
↓  
Final Documentation

### BUILD 18

The QA engine checks:

- model completeness
- grid consistency
- column IDs
- beam spans
- beam-column connectivity
- slab classification
- foundation/SBC availability
- drawing sheet completeness
- BBS quantity integrity
- BOQ integrity
- BBS ↔ BOQ steel consistency
- material inputs
- engineer review status

### Important

RAZASTR automated outputs are preliminary engineering assistance.

They must not be treated as construction approval without
qualified structural engineer verification.
"""
    )


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.title("🏗️ RAZASTR")

    st.caption(APP_VERSION)

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Project",
            "Material",
            "Soil",
            "Design Inputs",
            "Architecture",
            "DXF Analysis",
            "Architecture Detection",
            "Structural Model",
            "Grid Engine",
            "Column Engine",
            "Beam Engine",
            "Load Engine",
            "Slab Engine",
            "Beam Design",
            "Column Design",
            "Stair Engine",
            "Foundation Engine",
            "Structural Drawing",
            "BBS Engine",
            "BOQ Engine",
            "Engineer Review",
            "BUILD 18 QA",
            "Final Documentation",
            "About",
        ],
        key="build18_navigation",
    )

    st.divider()

    if st.button(
        "RESET CURRENT MODELS",
        key="build18_reset_models",
        width="stretch",
    ):

        st.session_state.dxf_analysis_result = None
        st.session_state.architecture_detection_result = None
        st.session_state.structural_model = None
        st.session_state.grid_model = None
        st.session_state.column_model = None
        st.session_state.beam_model = None
        st.session_state.load_model = None
        st.session_state.slab_model = None
        st.session_state.beam_design_model = None
        st.session_state.column_design_model = None
        st.session_state.stair_model = None
        st.session_state.foundation_model = None
        st.session_state.structural_drawing_model = None
        st.session_state.bbs_model = None
        st.session_state.boq_model = None
        st.session_state.qa_model = None
        st.session_state.final_package = None

        st.success("Models reset.")
        st.rerun()


# =========================================================
# ROUTER
# =========================================================

if page == "Dashboard":
    page_dashboard()

elif page == "Project":
    page_project()

elif page == "Material":
    page_material()

elif page == "Soil":
    page_soil()

elif page == "Design Inputs":
    page_design_inputs()

elif page == "Architecture":
    page_architecture()

elif page == "DXF Analysis":
    page_dxf()

elif page == "Architecture Detection":
    page_detection()

elif page == "Structural Model":
    page_structural_model()

elif page == "Grid Engine":
    page_grid()

elif page == "Column Engine":
    page_column()

elif page == "Beam Engine":
    page_beam()

elif page == "Load Engine":
    page_load()

elif page == "Slab Engine":
    page_slab()

elif page == "Beam Design":
    page_beam_design()

elif page == "Column Design":
    page_column_design()

elif page == "Stair Engine":
    page_stair()

elif page == "Foundation Engine":
    page_foundation()

elif page == "Structural Drawing":
    page_drawing()

elif page == "BBS Engine":
    page_bbs()

elif page == "BOQ Engine":
    page_boq()

elif page == "Engineer Review":
    page_review()

elif page == "BUILD 18 QA":
    page_qa()

elif page == "Final Documentation":
    page_report()

elif page == "About":
    page_about()
