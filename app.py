import streamlit as st
from datetime import datetime
import tempfile
import os
import math
import json

# =========================================================
# RAZASTR - BUILD 15
# ACTUAL DXF STRUCTURAL DRAWING GENERATOR
# =========================================================

st.set_page_config(
    page_title="RAZASTR - Structural Engineering",
    page_icon="🏗️",
    layout="wide",
)

APP_VERSION = "BUILD 15 - DXF STRUCTURAL DRAWING GENERATOR"


# =========================================================
# DEFAULT DATA
# =========================================================

DEFAULT_MATERIAL_DATA = {
    "concrete_grade": "M25",
    "steel_grade": "Fe500",
    "unit_weight_rc": 25.0,
}

DEFAULT_SOIL_DATA = {
    "soil_type": "Medium Dense Soil",
    "sbc": 150.0,
    "foundation_depth": 1.50,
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
        "dxf_drawing_result": None,

        "engineer_review": [],
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def sanitize_state():
    if not isinstance(st.session_state.projects, list):
        st.session_state.projects = []

    st.session_state.projects = [
        p for p in st.session_state.projects
        if isinstance(p, dict)
    ]

    if not isinstance(st.session_state.architecture_files, list):
        st.session_state.architecture_files = []

    st.session_state.architecture_files = [
        f for f in st.session_state.architecture_files
        if isinstance(f, dict)
    ]

    if st.session_state.current_project is not None:
        if not isinstance(st.session_state.current_project, dict):
            st.session_state.current_project = None

    if not isinstance(st.session_state.engineer_review, list):
        st.session_state.engineer_review = []

    if not isinstance(st.session_state.material_data, dict):
        st.session_state.material_data = DEFAULT_MATERIAL_DATA.copy()

    if not isinstance(st.session_state.soil_data, dict):
        st.session_state.soil_data = DEFAULT_SOIL_DATA.copy()

    if not isinstance(st.session_state.design_inputs, dict):
        st.session_state.design_inputs = DEFAULT_DESIGN_INPUTS.copy()

    if not isinstance(st.session_state.foundation_inputs, dict):
        st.session_state.foundation_inputs = DEFAULT_FOUNDATION_INPUTS.copy()


init_state()
sanitize_state()


# =========================================================
# GENERAL HELPERS
# =========================================================

def now_string():
    return datetime.now().strftime("%d-%m-%Y %H:%M:%S")


def make_project_id():
    return datetime.now().strftime("RAZA-%Y%m%d-%H%M%S")


def safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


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


def round_up(value, step=0.1):
    if step <= 0:
        return value
    return math.ceil(value / step) * step


def get_current_project():
    project = st.session_state.current_project

    if isinstance(project, dict):
        return project

    if st.session_state.projects:
        for p in st.session_state.projects:
            if isinstance(p, dict):
                st.session_state.current_project = p
                return p

    return None


def create_project(name="RAZASTR PROJECT"):
    project = {
        "id": make_project_id(),
        "name": name,
        "created": now_string(),
        "updated": now_string(),
    }

    st.session_state.projects.append(project)
    st.session_state.current_project = project

    return project


def save_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return None

    try:
        suffix = os.path.splitext(uploaded_file.name)[1]

        temp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        )

        temp.write(uploaded_file.getbuffer())
        temp.close()

        metadata = {
            "name": uploaded_file.name,
            "type": uploaded_file.type,
            "size": uploaded_file.size,
            "path": temp.name,
            "uploaded_at": now_string(),
        }

        st.session_state.architecture_files.append(metadata)

        return metadata

    except Exception as exc:
        st.error(f"File save error: {exc}")
        return None


def latest_architecture_file():
    files = st.session_state.architecture_files

    if not isinstance(files, list) or not files:
        return None

    valid = [
        f for f in files
        if isinstance(f, dict)
    ]

    if not valid:
        return None

    return valid[-1]


def get_grid_spacing():
    grid = st.session_state.grid_model

    if not isinstance(grid, dict):
        return 5.0, 5.0

    spacing_x = safe_float(
        grid.get("spacing_x", 5.0),
        5.0,
    )

    spacing_y = safe_float(
        grid.get("spacing_y", 5.0),
        5.0,
    )

    return max(spacing_x, 0.5), max(spacing_y, 0.5)


# =========================================================
# BUILD 15 - DRAWING MODEL
# =========================================================

def build_structural_drawing_model():
    grid = st.session_state.grid_model or {}
    columns = st.session_state.column_model or {}
    beams = st.session_state.beam_model or {}
    slabs = st.session_state.slab_model or {}
    stairs = st.session_state.stair_model or {}
    foundation = st.session_state.foundation_model or {}

    spacing_x, spacing_y = get_grid_spacing()

    grid_x = safe_int(grid.get("grid_count_x", 4), 4)
    grid_y = safe_int(grid.get("grid_count_y", 4), 4)

    grid_x = max(grid_x, 2)
    grid_y = max(grid_y, 2)

    drawing = {
        "version": APP_VERSION,
        "created": now_string(),

        "units": "METRIC",
        "unit_system": "mm",

        "grid": {
            "count_x": grid_x,
            "count_y": grid_y,
            "spacing_x_m": spacing_x,
            "spacing_y_m": spacing_y,
        },

        "columns": columns,
        "beams": beams,
        "slabs": slabs,
        "stairs": stairs,
        "foundation": foundation,

        "sheets": [
            {
                "number": "S-01",
                "name": "COLUMN & GRID LAYOUT",
            },
            {
                "number": "S-02",
                "name": "BEAM LAYOUT",
            },
            {
                "number": "S-03",
                "name": "SLAB LAYOUT",
            },
            {
                "number": "S-04",
                "name": "FOUNDATION LAYOUT",
            },
            {
                "number": "S-05",
                "name": "STAIR STRUCTURAL LAYOUT",
            },
        ],

        "notes": [
            "ALL DIMENSIONS ARE IN mm UNLESS NOTED OTHERWISE.",
            "THIS DRAWING IS A PRELIMINARY AUTOMATED STRUCTURAL OUTPUT.",
            "FINAL STRUCTURAL DESIGN SHALL BE VERIFIED BY A QUALIFIED STRUCTURAL ENGINEER.",
            "VERIFY ARCHITECTURAL DIMENSIONS BEFORE CONSTRUCTION.",
            "VERIFY SOIL BEARING CAPACITY FROM ACTUAL GEOTECHNICAL REPORT.",
            "CHECK LOADS, SERVICEABILITY, SEISMIC EFFECTS AND DUCTILE DETAILING.",
            "REFER TO APPLICABLE IS CODES AND PROJECT SPECIFICATIONS.",
        ],

        "references": [
            "IS 456",
            "IS 875",
            "IS 1893 WHERE APPLICABLE",
            "IS 13920 WHERE APPLICABLE",
            "IS 1904",
            "APPLICABLE GEOTECHNICAL PROVISIONS",
        ],
    }

    st.session_state.structural_drawing_model = drawing

    return drawing


def drawing_statistics(model):
    if not isinstance(model, dict):
        return {
            "grids": 0,
            "columns": 0,
            "beams": 0,
            "slabs": 0,
            "footings": 0,
            "stairs": 0,
        }

    grid = model.get("grid", {})
    columns = model.get("columns", {})
    beams = model.get("beams", {})
    slabs = model.get("slabs", {})
    foundation = model.get("foundation", {})
    stairs = model.get("stairs", {})

    return {
        "grids": (
            safe_int(grid.get("count_x", 0))
            + safe_int(grid.get("count_y", 0))
        ),
        "columns": len(columns.get("columns", []))
        if isinstance(columns, dict)
        else 0,
        "beams": len(beams.get("beams", []))
        if isinstance(beams, dict)
        else 0,
        "slabs": len(slabs.get("slabs", []))
        if isinstance(slabs, dict)
        else 0,
        "footings": len(foundation.get("footings", []))
        if isinstance(foundation, dict)
        else 0,
        "stairs": len(stairs.get("stairs", []))
        if isinstance(stairs, dict)
        else 0,
    }


# =========================================================
# DXF ENGINE
# =========================================================

def load_ezdxf():
    try:
        import ezdxf
        return ezdxf
    except ImportError:
        return None


def dxf_add_text(msp, text, x, y, height=150, layer="TEXT"):
    msp.add_text(
        str(text),
        dxfattribs={
            "height": height,
            "layer": layer,
        },
    ).set_placement((x, y))


def dxf_add_line(msp, x1, y1, x2, y2, layer="STRUCTURAL"):
    msp.add_line(
        (x1, y1),
        (x2, y2),
        dxfattribs={
            "layer": layer,
        },
    )


def dxf_add_rect(msp, x1, y1, x2, y2, layer="STRUCTURAL"):
    dxf_add_line(msp, x1, y1, x2, y1, layer)
    dxf_add_line(msp, x2, y1, x2, y2, layer)
    dxf_add_line(msp, x2, y2, x1, y2, layer)
    dxf_add_line(msp, x1, y2, x1, y1, layer)


def dxf_add_circle(msp, x, y, radius=100, layer="COLUMN"):
    msp.add_circle(
        (x, y),
        radius,
        dxfattribs={
            "layer": layer,
        },
    )


def create_dxf_layers(doc):
    layer_data = {
        "GRID": 2,
        "COLUMN": 1,
        "BEAM": 3,
        "SLAB": 4,
        "FOUNDATION": 5,
        "STAIR": 6,
        "TEXT": 7,
        "DIMENSION": 8,
        "TITLE": 9,
        "WALL": 10,
        "CENTER": 11,
    }

    for name, color in layer_data.items():
        if name not in doc.layers:
            doc.layers.add(
                name=name,
                color=color,
            )


def draw_title_block(msp, x, y, width, height, title):
    dxf_add_rect(
        msp,
        x,
        y,
        x + width,
        y + height,
        "TITLE",
    )

    dxf_add_text(
        msp,
        "RAZASTR",
        x + 150,
        y + height - 250,
        180,
        "TITLE",
    )

    dxf_add_text(
        msp,
        title,
        x + 150,
        y + height - 500,
        140,
        "TITLE",
    )

    dxf_add_text(
        msp,
        f"Generated: {now_string()}",
        x + 150,
        y + 150,
        90,
        "TITLE",
    )


def draw_grid_sheet(
    msp,
    model,
    origin_x=0,
    origin_y=0,
    scale=1000,
):
    grid = model.get("grid", {})

    count_x = max(
        safe_int(grid.get("count_x", 4), 4),
        2,
    )

    count_y = max(
        safe_int(grid.get("count_y", 4), 4),
        2,
    )

    sx = safe_float(
        grid.get("spacing_x_m", 5.0),
        5.0,
    ) * scale

    sy = safe_float(
        grid.get("spacing_y_m", 5.0),
        5.0,
    ) * scale

    for i in range(count_x):
        x = origin_x + i * sx

        dxf_add_line(
            msp,
            x,
            origin_y,
            x,
            origin_y + (count_y - 1) * sy,
            "GRID",
        )

        dxf_add_circle(
            msp,
            x,
            origin_y - 350,
            180,
            "GRID",
        )

        dxf_add_text(
            msp,
            grid_label(i),
            x - 50,
            origin_y - 400,
            120,
            "GRID",
        )

    for j in range(count_y):
        y = origin_y + j * sy

        dxf_add_line(
            msp,
            origin_x,
            y,
            origin_x + (count_x - 1) * sx,
            y,
            "GRID",
        )

        dxf_add_circle(
            msp,
            origin_x - 350,
            y,
            180,
            "GRID",
        )

        dxf_add_text(
            msp,
            str(j + 1),
            origin_x - 390,
            y - 50,
            120,
            "GRID",
        )

    return {
        "width": (count_x - 1) * sx,
        "height": (count_y - 1) * sy,
    }


def draw_columns(msp, model, origin_x, origin_y, scale=1000):
    grid = model.get("grid", {})

    count_x = max(
        safe_int(grid.get("count_x", 4), 4),
        2,
    )

    count_y = max(
        safe_int(grid.get("count_y", 4), 4),
        2,
    )

    sx = safe_float(
        grid.get("spacing_x_m", 5.0),
        5.0,
    ) * scale

    sy = safe_float(
        grid.get("spacing_y_m", 5.0),
        5.0,
    ) * scale

    column_model = model.get("columns", {})

    width = safe_float(
        column_model.get("width", 0.30),
        0.30,
    ) * scale

    depth = safe_float(
        column_model.get("depth", 0.30),
        0.30,
    ) * scale

    columns = column_model.get("columns", [])

    for i in range(count_x):
        for j in range(count_y):
            x = origin_x + i * sx
            y = origin_y + j * sy

            dxf_add_rect(
                msp,
                x - width / 2,
                y - depth / 2,
                x + width / 2,
                y + depth / 2,
                "COLUMN",
            )

            label = f"C{len(columns) + 1}"

            if isinstance(columns, list):
                index = j * count_x + i

                if index < len(columns):
                    item = columns[index]

                    if isinstance(item, dict):
                        label = str(
                            item.get(
                                "id",
                                f"C{index + 1}",
                            )
                        )

            dxf_add_text(
                msp,
                label,
                x + width / 2 + 80,
                y + depth / 2 + 80,
                90,
                "TEXT",
            )


def draw_beams(msp, model, origin_x, origin_y, scale=1000):
    grid = model.get("grid", {})

    count_x = max(
        safe_int(grid.get("count_x", 4), 4),
        2,
    )

    count_y = max(
        safe_int(grid.get("count_y", 4), 4),
        2,
    )

    sx = safe_float(
        grid.get("spacing_x_m", 5.0),
        5.0,
    ) * scale

    sy = safe_float(
        grid.get("spacing_y_m", 5.0),
        5.0,
    ) * scale

    beam_model = model.get("beams", {})

    beams = beam_model.get("beams", [])

    for i in range(count_x):
        for j in range(count_y):

            x = origin_x + i * sx
            y = origin_y + j * sy

            if i < count_x - 1:
                x2 = x + sx

                dxf_add_line(
                    msp,
                    x,
                    y,
                    x2,
                    y,
                    "BEAM",
                )

                label = f"B-X{i + 1}-{j + 1}"

                dxf_add_text(
                    msp,
                    label,
                    (x + x2) / 2,
                    y + 120,
                    80,
                    "TEXT",
                )

            if j < count_y - 1:
                y2 = y + sy

                dxf_add_line(
                    msp,
                    x,
                    y,
                    x,
                    y2,
                    "BEAM",
                )

                label = f"B-Y{i + 1}-{j + 1}"

                dxf_add_text(
                    msp,
                    label,
                    x + 120,
                    (y + y2) / 2,
                    80,
                    "TEXT",
                )

    return len(beams) if isinstance(beams, list) else 0


def draw_slabs(msp, model, origin_x, origin_y, scale=1000):
    grid = model.get("grid", {})

    count_x = max(
        safe_int(grid.get("count_x", 4), 4),
        2,
    )

    count_y = max(
        safe_int(grid.get("count_y", 4), 4),
        2,
    )

    sx = safe_float(
        grid.get("spacing_x_m", 5.0),
        5.0,
    ) * scale

    sy = safe_float(
        grid.get("spacing_y_m", 5.0),
        5.0,
    ) * scale

    slab_model = model.get("slabs", {})

    slab_type = slab_model.get(
        "overall_type",
        "Two-Way",
    )

    slab_thickness = safe_float(
        slab_model.get(
            "thickness",
            0.125,
        ),
        0.125,
    )

    for i in range(count_x - 1):
        for j in range(count_y - 1):

            x1 = origin_x + i * sx
            y1 = origin_y + j * sy

            x2 = x1 + sx
            y2 = y1 + sy

            dxf_add_rect(
                msp,
                x1,
                y1,
                x2,
                y2,
                "SLAB",
            )

            label = (
                f"S{i + 1}-{j + 1} "
                f"{slab_type} "
                f"{slab_thickness * 1000:.0f}mm"
            )

            dxf_add_text(
                msp,
                label,
                (x1 + x2) / 2 - 300,
                (y1 + y2) / 2,
                75,
                "TEXT",
            )


def draw_foundations(msp, model, origin_x, origin_y, scale=1000):
    grid = model.get("grid", {})

    count_x = max(
        safe_int(grid.get("count_x", 4), 4),
        2,
    )

    count_y = max(
        safe_int(grid.get("count_y", 4), 4),
        2,
    )

    sx = safe_float(
        grid.get("spacing_x_m", 5.0),
        5.0,
    ) * scale

    sy = safe_float(
        grid.get("spacing_y_m", 5.0),
        5.0,
    ) * scale

    foundation = model.get(
        "foundation",
        {},
    )

    footings = foundation.get(
        "footings",
        [],
    )

    for i in range(count_x):
        for j in range(count_y):

            x = origin_x + i * sx
            y = origin_y + j * sy

            index = j * count_x + i

            footing_size = 1.5

            if index < len(footings):
                footing = footings[index]

                if isinstance(footing, dict):
                    footing_size = safe_float(
                        footing.get(
                            "size",
                            footing.get(
                                "width",
                                1.5,
                            ),
                        ),
                        1.5,
                    )

            size = footing_size * scale

            dxf_add_rect(
                msp,
                x - size / 2,
                y - size / 2,
                x + size / 2,
                y + size / 2,
                "FOUNDATION",
            )

            dxf_add_text(
                msp,
                f"F{index + 1}",
                x - 100,
                y - 50,
                90,
                "TEXT",
            )


def draw_stairs(msp, model, origin_x, origin_y, scale=1000):
    stairs = model.get(
        "stairs",
        [],
    )

    if not isinstance(stairs, list):
        stairs = []

    if not stairs:
        return

    x = origin_x + 1000
    y = origin_y + 1000

    width = 1500
    length = 3500
    risers = 12

    dxf_add_rect(
        msp,
        x,
        y,
        x + width,
        y + length,
        "STAIR",
    )

    step_spacing = length / risers

    for i in range(1, risers):
        yy = y + i * step_spacing

        dxf_add_line(
            msp,
            x,
            yy,
            x + width,
            yy,
            "STAIR",
        )

    dxf_add_text(
        msp,
        "STAIR",
        x + 300,
        y + length / 2,
        120,
        "TEXT",
    )


def generate_structural_dxf(model):
    ezdxf = load_ezdxf()

    if ezdxf is None:
        return None, (
            "ezdxf library is not installed. "
            "Add 'ezdxf' to requirements.txt."
        )

    try:
        doc = ezdxf.new(
            "R2018",
            setup=True,
        )

        doc.units = ezdxf.units.MM

        create_dxf_layers(doc)

        msp = doc.modelspace()

        # -------------------------------------------------
        # MAIN DRAWING
        # -------------------------------------------------

        origin_x = 1000
        origin_y = 1000

        draw_grid_sheet(
            msp,
            model,
            origin_x,
            origin_y,
        )

        draw_columns(
            msp,
            model,
            origin_x,
            origin_y,
        )

        draw_beams(
            msp,
            model,
            origin_x,
            origin_y,
        )

        draw_slabs(
            msp,
            model,
            origin_x,
            origin_y,
        )

        # -------------------------------------------------
        # FOUNDATION DRAWING
        # -------------------------------------------------

        foundation_origin_x = 25000
        foundation_origin_y = 1000

        draw_grid_sheet(
            msp,
            model,
            foundation_origin_x,
            foundation_origin_y,
        )

        draw_foundations(
            msp,
            model,
            foundation_origin_x,
            foundation_origin_y,
        )

        # -------------------------------------------------
        # STAIR DRAWING
        # -------------------------------------------------

        stair_origin_x = 1000
        stair_origin_y = 15000

        draw_stairs(
            msp,
            model,
            stair_origin_x,
            stair_origin_y,
        )

        # -------------------------------------------------
        # TITLE BLOCKS
        # -------------------------------------------------

        draw_title_block(
            msp,
            1000,
            8000,
            8000,
            1200,
            "S-01 COLUMN & GRID LAYOUT",
        )

        draw_title_block(
            msp,
            11000,
            8000,
            8000,
            1200,
            "S-02 BEAM LAYOUT",
        )

        draw_title_block(
            msp,
            21000,
            8000,
            8000,
            1200,
            "S-03 SLAB LAYOUT",
        )

        draw_title_block(
            msp,
            31000,
            8000,
            8000,
            1200,
            "S-04 FOUNDATION LAYOUT",
        )

        draw_title_block(
            msp,
            41000,
            8000,
            8000,
            1200,
            "S-05 STAIR STRUCTURAL LAYOUT",
        )

        # -------------------------------------------------
        # GENERAL NOTES
        # -------------------------------------------------

        notes_x = 1000
        notes_y = 11000

        dxf_add_text(
            msp,
            "RAZASTR - GENERAL STRUCTURAL NOTES",
            notes_x,
            notes_y,
            180,
            "TITLE",
        )

        notes = model.get(
            "notes",
            [],
        )

        for index, note in enumerate(notes):
            dxf_add_text(
                msp,
                f"{index + 1}. {note}",
                notes_x,
                notes_y - 350 - index * 220,
                90,
                "TEXT",
            )

        # -------------------------------------------------
        # CODE REFERENCES
        # -------------------------------------------------

        ref_y = notes_y - 350 - len(notes) * 220 - 500

        dxf_add_text(
            msp,
            "CODE REFERENCES",
            notes_x,
            ref_y,
            150,
            "TITLE",
        )

        references = model.get(
            "references",
            [],
        )

        for index, ref in enumerate(references):
            dxf_add_text(
                msp,
                f"- {ref}",
                notes_x,
                ref_y - 300 - index * 220,
                90,
                "TEXT",
            )

        # -------------------------------------------------
        # SAVE
        # -------------------------------------------------

        output_path = os.path.join(
            tempfile.gettempdir(),
            f"RAZASTR_BUILD15_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf",
        )

        doc.saveas(output_path)

        result = {
            "success": True,
            "path": output_path,
            "filename": os.path.basename(output_path),
            "generated_at": now_string(),
            "format": "DXF",
        }

        st.session_state.dxf_drawing_result = result

        return result, None

    except Exception as exc:
        return None, str(exc)


# =========================================================
# PAGE - DASHBOARD
# =========================================================

def page_dashboard():
    st.title("🏗️ RAZASTR")
    st.caption(APP_VERSION)

    st.info(
        "Architecture → Structural Model → Design → "
        "Foundation → Actual DXF Drawing"
    )

    project = get_current_project()

    if project:
        st.success(
            f"Current Project: {project.get('name', 'Unnamed Project')}"
        )
    else:
        st.warning(
            "No active project. Create a project from Projects."
        )

    st.divider()

    model = st.session_state.structural_drawing_model

    if model:
        stats = drawing_statistics(model)

        c1, c2, c3 = st.columns(3)

        c1.metric("Columns", stats["columns"])
        c2.metric("Beams", stats["beams"])
        c3.metric("Slabs", stats["slabs"])

        c4, c5, c6 = st.columns(3)

        c4.metric("Footings", stats["footings"])
        c5.metric("Stairs", stats["stairs"])
        c6.metric("Grid Lines", stats["grids"])

    st.divider()

    st.subheader("BUILD 15 STATUS")

    st.write(
        "Actual DXF structural drawing generation is now available."
    )

    st.warning(
        "DXF output is preliminary and must be checked and approved "
        "by a qualified structural engineer before construction use."
    )


# =========================================================
# PAGE - PROJECTS
# =========================================================

def page_projects():
    st.title("📁 Projects")

    name = st.text_input(
        "Project Name",
        value="RAZASTR PROJECT",
        key="build15_project_name",
    )

    if st.button(
        "Create New Project",
        key="build15_create_project",
        width="stretch",
    ):
        project = create_project(name.strip() or "RAZASTR PROJECT")
        st.success(
            f"Project created: {project.get('name')}"
        )

    st.divider()

    for project in st.session_state.projects:

        if not isinstance(project, dict):
            continue

        pid = project.get(
            "id",
            make_project_id(),
        )

        pname = project.get(
            "name",
            "Unnamed",
        )

        if st.button(
            f"Open: {pname}",
            key=f"build15_open_project_{pid}",
            width="stretch",
        ):
            st.session_state.current_project = project
            st.success("Project selected.")


# =========================================================
# PAGE - MATERIALS
# =========================================================

def page_materials():
    st.title("🧱 Materials")

    data = st.session_state.material_data

    concrete = st.selectbox(
        "Concrete Grade",
        ["M20", "M25", "M30", "M35", "M40"],
        index=(
            ["M20", "M25", "M30", "M35", "M40"]
            .index(data.get("concrete_grade", "M25"))
        ),
        key="build15_concrete",
    )

    steel = st.selectbox(
        "Steel Grade",
        ["Fe415", "Fe500", "Fe550"],
        index=(
            ["Fe415", "Fe500", "Fe550"]
            .index(data.get("steel_grade", "Fe500"))
        ),
        key="build15_steel",
    )

    if st.button(
        "Save Materials",
        key="build15_save_materials",
        width="stretch",
    ):
        data["concrete_grade"] = concrete
        data["steel_grade"] = steel

        st.success("Material data saved.")


# =========================================================
# PAGE - SOIL
# =========================================================

def page_soil():
    st.title("🌍 Soil Data")

    data = st.session_state.soil_data

    soil_type = st.text_input(
        "Soil Type",
        value=data.get(
            "soil_type",
            "Medium Dense Soil",
        ),
        key="build15_soil_type",
    )

    sbc = st.number_input(
        "Allowable SBC (kN/m²)",
        min_value=50.0,
        max_value=1000.0,
        value=safe_float(
            data.get("sbc", 150.0),
            150.0,
        ),
        key="build15_sbc",
    )

    depth = st.number_input(
        "Foundation Depth (m)",
        min_value=0.5,
        max_value=10.0,
        value=safe_float(
            data.get(
                "foundation_depth",
                1.5,
            ),
            1.5,
        ),
        key="build15_foundation_depth",
    )

    if st.button(
        "Save Soil Data",
        key="build15_save_soil",
        width="stretch",
    ):
        data["soil_type"] = soil_type
        data["sbc"] = sbc
        data["foundation_depth"] = depth

        st.success("Soil data saved.")


# =========================================================
# PAGE - ARCHITECTURE
# =========================================================

def page_architecture():
    st.title("🏠 Architecture Plan")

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
        key="build15_architecture_upload",
    )

    if st.button(
        "Save Architecture File",
        key="build15_save_architecture",
        width="stretch",
    ):
        if uploaded:
            result = save_uploaded_file(uploaded)

            if result:
                st.success(
                    f"Saved: {result.get('name')}"
                )
        else:
            st.warning("Upload a file first.")

    st.divider()

    for item in st.session_state.architecture_files:
        st.write(
            f"📄 {item.get('name', 'Unknown')} "
            f"| {item.get('size', 0)} bytes"
        )


# =========================================================
# PAGE - DXF ANALYSIS
# =========================================================

def page_dxf_analysis():
    st.title("📐 DXF Analysis")

    file_info = latest_architecture_file()

    if not file_info:
        st.warning(
            "Upload a DXF architecture file first."
        )
        return

    path = file_info.get("path")

    if not path or not os.path.exists(path):
        st.error("DXF file path is unavailable.")
        return

    ezdxf = load_ezdxf()

    if ezdxf is None:
        st.error(
            "ezdxf is not installed. "
            "Add ezdxf to requirements.txt."
        )
        return

    if st.button(
        "Analyze DXF",
        key="build15_analyze_dxf",
        width="stretch",
    ):
        try:
            doc = ezdxf.readfile(path)
            msp = doc.modelspace()

            lines = 0
            circles = 0
            arcs = 0
            polylines = 0
            texts = 0

            for entity in msp:

                dxftype = entity.dxftype()

                if dxftype == "LINE":
                    lines += 1

                elif dxftype == "CIRCLE":
                    circles += 1

                elif dxftype == "ARC":
                    arcs += 1

                elif dxftype in (
                    "LWPOLYLINE",
                    "POLYLINE",
                ):
                    polylines += 1

                elif dxftype in (
                    "TEXT",
                    "MTEXT",
                ):
                    texts += 1

            result = {
                "success": True,
                "filename": file_info.get(
                    "name",
                    "DXF",
                ),
                "lines": lines,
                "circles": circles,
                "arcs": arcs,
                "polylines": polylines,
                "texts": texts,
                "entities": lines + circles + arcs + polylines + texts,
            }

            st.session_state.dxf_analysis_result = result

        except Exception as exc:
            st.session_state.dxf_analysis_result = {
                "success": False,
                "error": str(exc),
            }

    result = st.session_state.dxf_analysis_result

    if isinstance(result, dict):

        if result.get("success"):
            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Lines",
                result.get("lines", 0),
            )

            c2.metric(
                "Polylines",
                result.get("polylines", 0),
            )

            c3.metric(
                "Entities",
                result.get("entities", 0),
            )

            st.json(result)

        else:
            st.error(
                result.get(
                    "error",
                    "DXF analysis failed.",
                )
            )


# =========================================================
# PAGE - ARCHITECTURE DETECTION
# =========================================================

def page_architecture_detection():
    st.title("🔍 Architecture Detection")

    if st.button(
        "Run Architecture Detection",
        key="build15_arch_detection",
        width="stretch",
    ):

        dxf = st.session_state.dxf_analysis_result

        if not isinstance(dxf, dict):
            st.warning(
                "Run DXF Analysis first."
            )
            return

        result = {
            "success": True,
            "walls_detected": safe_int(
                dxf.get("lines", 0),
            ),
            "openings_detected": safe_int(
                dxf.get("arcs", 0),
            ),
            "text_entities": safe_int(
                dxf.get("texts", 0),
            ),
            "status": "Preliminary detection",
        }

        st.session_state.architecture_detection_result = result

    result = st.session_state.architecture_detection_result

    if isinstance(result, dict):
        st.json(result)


# =========================================================
# PAGE - STRUCTURAL MODEL
# =========================================================

def page_structural_model():
    st.title("🏗️ Structural Model")

    if st.button(
        "Build Structural Model",
        key="build15_structural_model",
        width="stretch",
    ):

        result = {
            "success": True,
            "floors": safe_int(
                st.session_state.design_inputs.get(
                    "number_of_floors",
                    2,
                ),
                2,
            ),
            "structural_system": "RCC Framed Structure",
            "status": "Preliminary",
        }

        st.session_state.structural_model = result

    if st.session_state.structural_model:
        st.json(
            st.session_state.structural_model
        )


# =========================================================
# PAGE - GRID ENGINE
# =========================================================

def page_grid_engine():
    st.title("📏 Grid Engine")

    spacing_x = st.number_input(
        "Grid Spacing X (m)",
        min_value=2.0,
        max_value=20.0,
        value=5.0,
        key="build15_grid_x",
    )

    spacing_y = st.number_input(
        "Grid Spacing Y (m)",
        min_value=2.0,
        max_value=20.0,
        value=5.0,
        key="build15_grid_y",
    )

    count_x = st.number_input(
        "Number of X Grid Lines",
        min_value=2,
        max_value=30,
        value=4,
        key="build15_grid_count_x",
    )

    count_y = st.number_input(
        "Number of Y Grid Lines",
        min_value=2,
        max_value=30,
        value=4,
        key="build15_grid_count_y",
    )

    if st.button(
        "Generate Grid",
        key="build15_generate_grid",
        width="stretch",
    ):

        st.session_state.grid_model = {
            "success": True,
            "spacing_x": spacing_x,
            "spacing_y": spacing_y,
            "spacing_x_m": spacing_x,
            "spacing_y_m": spacing_y,
            "grid_count_x": int(count_x),
            "grid_count_y": int(count_y),
        }

        st.success("Grid model generated.")


# =========================================================
# PAGE - COLUMN ENGINE
# =========================================================

def page_column_engine():
    st.title("🧱 Column Engine")

    grid = st.session_state.grid_model

    if not grid:
        st.warning("Generate Grid first.")
        return

    width = st.number_input(
        "Column Width (m)",
        min_value=0.20,
        max_value=1.00,
        value=0.30,
        key="build15_column_width",
    )

    depth = st.number_input(
        "Column Depth (m)",
        min_value=0.20,
        max_value=1.00,
        value=0.30,
        key="build15_column_depth",
    )

    if st.button(
        "Generate Columns",
        key="build15_generate_columns",
        width="stretch",
    ):

        columns = []

        count_x = safe_int(
            grid.get("grid_count_x", 4),
            4,
        )

        count_y = safe_int(
            grid.get("grid_count_y", 4),
            4,
        )

        for j in range(count_y):
            for i in range(count_x):
                columns.append(
                    {
                        "id": f"C{len(columns) + 1}",
                        "grid": (
                            grid_label(i),
                            j + 1,
                        ),
                        "width": width,
                        "depth": depth,
                    }
                )

        st.session_state.column_model = {
            "success": True,
            "width": width,
            "depth": depth,
            "columns": columns,
        }

        st.success(
            f"{len(columns)} columns generated."
        )


# =========================================================
# PAGE - BEAM ENGINE
# =========================================================

def page_beam_engine():
    st.title("🔩 Beam Engine")

    grid = st.session_state.grid_model

    if not grid:
        st.warning("Generate Grid first.")
        return

    width = st.number_input(
        "Beam Width (m)",
        min_value=0.15,
        max_value=0.60,
        value=0.23,
        key="build15_beam_width",
    )

    depth = st.number_input(
        "Beam Depth (m)",
        min_value=0.25,
        max_value=1.00,
        value=0.45,
        key="build15_beam_depth",
    )

    if st.button(
        "Generate Beams",
        key="build15_generate_beams",
        width="stretch",
    ):

        count_x = safe_int(
            grid.get("grid_count_x", 4),
            4,
        )

        count_y = safe_int(
            grid.get("grid_count_y", 4),
            4,
        )

        beams = []

        for i in range(count_x):
            for j in range(count_y):

                if i < count_x - 1:
                    beams.append(
                        {
                            "id": f"BX{len(beams) + 1}",
                            "type": "X",
                            "span": safe_float(
                                grid.get(
                                    "spacing_x_m",
                                    5.0,
                                ),
                                5.0,
                            ),
                            "width": width,
                            "depth": depth,
                        }
                    )

                if j < count_y - 1:
                    beams.append(
                        {
                            "id": f"BY{len(beams) + 1}",
                            "type": "Y",
                            "span": safe_float(
                                grid.get(
                                    "spacing_y_m",
                                    5.0,
                                ),
                                5.0,
                            ),
                            "width": width,
                            "depth": depth,
                        }
                    )

        st.session_state.beam_model = {
            "success": True,
            "width": width,
            "depth": depth,
            "beams": beams,
        }

        st.success(
            f"{len(beams)} beams generated."
        )


# =========================================================
# PAGE - DESIGN INPUTS
# =========================================================

def page_design_inputs():
    st.title("⚙️ Design Inputs")

    data = st.session_state.design_inputs

    data["floor_finish_load"] = st.number_input(
        "Floor Finish Load (kN/m²)",
        value=safe_float(
            data.get("floor_finish_load", 1.0),
            1.0,
        ),
        key="build15_finish_load",
    )

    data["ceiling_services_load"] = st.number_input(
        "Ceiling / Services Load (kN/m²)",
        value=safe_float(
            data.get(
                "ceiling_services_load",
                0.25,
            ),
            0.25,
        ),
        key="build15_services_load",
    )

    data["live_load"] = st.number_input(
        "Live Load (kN/m²)",
        value=safe_float(
            data.get("live_load", 2.0),
            2.0,
        ),
        key="build15_live_load",
    )

    data["wall_load"] = st.number_input(
        "Wall Load (kN/m)",
        value=safe_float(
            data.get("wall_load", 8.0),
            8.0,
        ),
        key="build15_wall_load",
    )

    data["number_of_floors"] = st.number_input(
        "Number of Floors",
        min_value=1,
        max_value=30,
        value=safe_int(
            data.get(
                "number_of_floors",
                2,
            ),
            2,
        ),
        key="build15_floors",
    )

    st.success("Design inputs updated.")


# =========================================================
# PAGE - LOAD ENGINE
# =========================================================

def page_load_engine():
    st.title("📊 Load Engine")

    data = st.session_state.design_inputs

    thickness = safe_float(
        data.get(
            "cover_slab_thickness",
            0.125,
        ),
        0.125,
    )

    unit_weight = safe_float(
        data.get(
            "unit_weight_rc",
            25.0,
        ),
        25.0,
    )

    slab_self_weight = (
        thickness * unit_weight
    )

    dl = (
        slab_self_weight
        + safe_float(
            data.get(
                "floor_finish_load",
                1.0,
            ),
            1.0,
        )
        + safe_float(
            data.get(
                "ceiling_services_load",
                0.25,
            ),
            0.25,
        )
    )

    ll = safe_float(
        data.get(
            "live_load",
            2.0,
        ),
        2.0,
    )

    service = dl + ll

    factored = 1.5 * service

    result = {
        "slab_self_weight": slab_self_weight,
        "dead_load": dl,
        "live_load": ll,
        "service_load": service,
        "factored_gravity_load": factored,
        "combination_1": "1.5(DL + LL)",
        "combination_2": "1.2(DL + LL)",
        "combination_3": "1.5DL + 1.5LL",
    }

    st.session_state.load_model = result

    st.json(result)


# =========================================================
# PAGE - SLAB ENGINE
# =========================================================

def page_slab_engine():
    st.title("⬛ Slab Engine")

    sx, sy = get_grid_spacing()

    short = min(sx, sy)
    long = max(sx, sy)

    ratio = long / short if short > 0 else 1.0

    slab_type = (
        "One-Way"
        if ratio >= 2.0
        else "Two-Way"
    )

    thickness = (
        max(
            0.100,
            round_up(
                short / 30.0,
                0.005,
            ),
        )
    )

    model = {
        "success": True,
        "short_span": short,
        "long_span": long,
        "aspect_ratio": ratio,
        "overall_type": slab_type,
        "thickness": thickness,
        "status": "Preliminary",
    }

    st.session_state.slab_model = model

    st.metric(
        "Slab System",
        slab_type,
    )

    st.metric(
        "Preliminary Thickness",
        f"{thickness * 1000:.0f} mm",
    )

    st.json(model)


# =========================================================
# PAGE - BEAM DESIGN
# =========================================================

def page_beam_design():
    st.title("🔧 Beam Design")

    beam_model = st.session_state.beam_model
    load_model = st.session_state.load_model

    if not beam_model:
        st.warning("Generate beams first.")
        return

    if not load_model:
        st.warning("Run Load Engine first.")
        return

    sx, sy = get_grid_spacing()

    tributary_width = sy

    line_load = (
        safe_float(
            load_model.get(
                "service_load",
                0.0,
            ),
            0.0,
        )
        * tributary_width
        + safe_float(
            st.session_state.design_inputs.get(
                "wall_load",
                8.0,
            ),
            8.0,
        )
    )

    beam_depth = safe_float(
        beam_model.get(
            "depth",
            0.45,
        ),
        0.45,
    )

    beam_width = safe_float(
        beam_model.get(
            "width",
            0.23,
        ),
        0.23,
    )

    self_weight = (
        beam_width
        * beam_depth
        * 25.0
    )

    line_load += self_weight

    span = sx

    moment = line_load * span ** 2 / 8.0

    shear = line_load * span / 2.0

    result = {
        "status": "Preliminary",
        "line_load_kn_m": line_load,
        "span_m": span,
        "moment_kn_m": moment,
        "shear_kn": shear,
    }

    st.session_state.beam_design_model = result

    st.json(result)


# =========================================================
# PAGE - COLUMN DESIGN
# =========================================================

def page_column_design():
    st.title("🏢 Column Design")

    column_model = st.session_state.column_model
    load_model = st.session_state.load_model

    if not column_model:
        st.warning("Generate columns first.")
        return

    if not load_model:
        st.warning("Run Load Engine first.")
        return

    sx, sy = get_grid_spacing()

    tributary_area = sx * sy

    floors = safe_int(
        st.session_state.design_inputs.get(
            "number_of_floors",
            2,
        ),
        2,
    )

    service_load = safe_float(
        load_model.get(
            "service_load",
            0.0,
        ),
        0.0,
    )

    axial = (
        service_load
        * tributary_area
        * floors
    )

    result = {
        "status": "Preliminary",
        "tributary_area_m2": tributary_area,
        "floors": floors,
        "preliminary_axial_load_kn": axial,
    }

    st.session_state.column_design_model = result

    st.json(result)


# =========================================================
# PAGE - STAIR ENGINE
# =========================================================

def page_stair_engine():
    st.title("🪜 Stair Engine")

    floor_height = st.number_input(
        "Floor Height (m)",
        min_value=2.5,
        max_value=5.0,
        value=3.0,
        key="build15_floor_height",
    )

    riser = st.number_input(
        "Riser (mm)",
        min_value=120,
        max_value=200,
        value=150,
        key="build15_riser",
    )

    tread = st.number_input(
        "Tread (mm)",
        min_value=220,
        max_value=350,
        value=300,
        key="build15_tread",
    )

    risers = math.ceil(
        floor_height * 1000 / riser
    )

    actual_riser = (
        floor_height * 1000 / risers
    )

    going = max(
        1,
        risers - 1,
    )

    total_run = (
        going * tread / 1000
    )

    model = {
        "success": True,
        "floor_height_m": floor_height,
        "riser_count": risers,
        "actual_riser_mm": actual_riser,
        "tread_mm": tread,
        "total_run_m": total_run,
        "stairs": [
            {
                "id": "ST-01",
                "type": "RCC Stair",
            }
        ],
        "status": "Preliminary",
    }

    st.session_state.stair_model = model

    st.json(model)


# =========================================================
# PAGE - FOUNDATION INPUTS
# =========================================================

def page_foundation_inputs():
    st.title("🧱 Foundation Inputs")

    data = st.session_state.foundation_inputs

    data["sbc"] = st.number_input(
        "Allowable SBC (kN/m²)",
        min_value=50.0,
        max_value=1000.0,
        value=safe_float(
            data.get("sbc", 150.0),
            150.0,
        ),
        key="build15_found_sbc",
    )

    data["initial_thickness"] = st.number_input(
        "Initial Footing Thickness (m)",
        min_value=0.25,
        max_value=1.00,
        value=safe_float(
            data.get(
                "initial_thickness",
                0.45,
            ),
            0.45,
        ),
        key="build15_found_thickness",
    )

    data["min_footing_size"] = st.number_input(
        "Minimum Footing Size (m)",
        min_value=0.60,
        max_value=3.0,
        value=safe_float(
            data.get(
                "min_footing_size",
                1.0,
            ),
            1.0,
        ),
        key="build15_found_min",
    )

    data["max_footing_size"] = st.number_input(
        "Maximum Footing Size (m)",
        min_value=1.5,
        max_value=5.0,
        value=safe_float(
            data.get(
                "max_footing_size",
                3.5,
            ),
            3.5,
        ),
        key="build15_found_max",
    )


# =========================================================
# PAGE - FOUNDATION ENGINE
# =========================================================

def page_foundation_engine():
    st.title("🏗️ Foundation Engine")

    column_design = (
        st.session_state.column_design_model
    )

    if not column_design:
        st.warning(
            "Run Column Design first."
        )
        return

    axial = safe_float(
        column_design.get(
            "preliminary_axial_load_kn",
            0.0,
        ),
        0.0,
    )

    data = st.session_state.foundation_inputs

    sbc = safe_float(
        data.get("sbc", 150.0),
        150.0,
    )

    design_load = axial * 1.10

    area = (
        design_load / sbc
        if sbc > 0
        else 0.0
    )

    side = math.sqrt(
        max(area, 0.01)
    )

    side = round_up(
        side,
        0.1,
    )

    side = max(
        side,
        safe_float(
            data.get(
                "min_footing_size",
                1.0,
            ),
            1.0,
        ),
    )

    side = min(
        side,
        safe_float(
            data.get(
                "max_footing_size",
                3.5,
            ),
            3.5,
        ),
    )

    footing_area = side * side

    soil_pressure = (
        design_load / footing_area
        if footing_area > 0
        else 0.0
    )

    footings = []

    count = 0

    if st.session_state.grid_model:

        gx = safe_int(
            st.session_state.grid_model.get(
                "grid_count_x",
                4,
            ),
            4,
        )

        gy = safe_int(
            st.session_state.grid_model.get(
                "grid_count_y",
                4,
            ),
            4,
        )

        count = gx * gy

    for i in range(count):

        footings.append(
            {
                "id": f"F{i + 1}",
                "size": side,
                "width": side,
                "depth": side,
                "area": footing_area,
                "design_load": design_load,
                "soil_pressure": soil_pressure,
                "sbc": sbc,
                "sbc_check": soil_pressure <= sbc,
                "thickness": safe_float(
                    data.get(
                        "initial_thickness",
                        0.45,
                    ),
                    0.45,
                ),
            }
        )

    result = {
        "success": True,
        "status": "Preliminary",
        "design_load_kn": design_load,
        "footing_size_m": side,
        "footing_area_m2": footing_area,
        "soil_pressure_kn_m2": soil_pressure,
        "sbc_kn_m2": sbc,
        "sbc_check": soil_pressure <= sbc,
        "footings": footings,
    }

    st.session_state.foundation_model = result

    st.metric(
        "Preliminary Footing Size",
        f"{side:.2f} m × {side:.2f} m",
    )

    st.metric(
        "Soil Pressure",
        f"{soil_pressure:.1f} kN/m²",
    )

    st.json(result)


# =========================================================
# PAGE - FOUNDATION SUMMARY
# =========================================================

def page_foundation_summary():
    st.title("📋 Foundation Summary")

    model = st.session_state.foundation_model

    if not model:
        st.warning(
            "Run Foundation Engine first."
        )
        return

    st.metric(
        "Footings",
        len(model.get("footings", [])),
    )

    st.metric(
        "Footing Size",
        f"{safe_float(model.get('footing_size_m', 0)):.2f} m",
    )

    if model.get("sbc_check"):
        st.success("SBC screening PASS.")
    else:
        st.error("SBC screening FAIL.")

    st.warning(
        "Punching shear, bending, one-way shear, "
        "settlement, seismic effects and reinforcement "
        "must be independently verified."
    )


# =========================================================
# PAGE - STRUCTURAL DRAWING ENGINE
# =========================================================

def page_structural_drawing_engine():
    st.title("📐 Structural Drawing Engine")

    st.info(
        "BUILD 15 converts the structural model into "
        "an actual DXF drawing."
    )

    if st.button(
        "Build Structural Drawing Model",
        key="build15_make_drawing_model",
        width="stretch",
    ):
        model = build_structural_drawing_model()

        st.success(
            "Structural drawing model generated."
        )

    model = st.session_state.structural_drawing_model

    if not model:
        st.warning(
            "Generate the structural drawing model first."
        )
        return

    stats = drawing_statistics(model)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Grid Lines",
        stats["grids"],
    )

    c2.metric(
        "Columns",
        stats["columns"],
    )

    c3.metric(
        "Beams",
        stats["beams"],
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Slabs",
        stats["slabs"],
    )

    c5.metric(
        "Footings",
        stats["footings"],
    )

    c6.metric(
        "Stairs",
        stats["stairs"],
    )

    st.divider()

    st.subheader("Drawing Sheets")

    for sheet in model.get("sheets", []):
        st.write(
            f"**{sheet.get('number')}** — "
            f"{sheet.get('name')}"
        )

    st.divider()

    if st.button(
        "GENERATE ACTUAL DXF",
        key="build15_generate_dxf",
        width="stretch",
    ):

        result, error = generate_structural_dxf(
            model
        )

        if error:
            st.error(
                f"DXF generation failed: {error}"
            )
        else:
            st.session_state.dxf_drawing_result = result

            st.success(
                "Actual DXF drawing generated successfully."
            )

    result = st.session_state.dxf_drawing_result

    if isinstance(result, dict) and result.get("success"):

        st.success(
            f"DXF Ready: {result.get('filename')}"
        )

        path = result.get("path")

        if path and os.path.exists(path):

            with open(
                path,
                "rb",
            ) as file:

                st.download_button(
                    "⬇️ DOWNLOAD STRUCTURAL DXF",
                    data=file.read(),
                    file_name=result.get(
                        "filename",
                        "RAZASTR_STRUCTURAL.dxf",
                    ),
                    mime="application/dxf",
                    key="build15_download_dxf",
                    width="stretch",
                )

    st.divider()

    st.subheader("General Notes")

    for note in model.get("notes", []):
        st.write(f"• {note}")


# =========================================================
# PAGE - ENGINEER REVIEW
# =========================================================

def page_review():
    st.title("👷 Engineer Review")

    checks = []

    if not st.session_state.grid_model:
        checks.append(
            "Grid model not generated."
        )

    if not st.session_state.column_model:
        checks.append(
            "Column model not generated."
        )

    if not st.session_state.beam_model:
        checks.append(
            "Beam model not generated."
        )

    if not st.session_state.slab_model:
        checks.append(
            "Slab model not generated."
        )

    if not st.session_state.foundation_model:
        checks.append(
            "Foundation model not generated."
        )

    if not st.session_state.structural_drawing_model:
        checks.append(
            "Structural drawing model not generated."
        )

    if checks:
        st.warning("Items requiring attention:")

        for item in checks:
            st.write(f"• {item}")

    else:
        st.success(
            "Automated pre-review checks completed."
        )

    st.divider()

    remarks = st.text_area(
        "Engineer / Reviewer Remarks",
        key="build15_review_remarks",
    )

    if st.button(
        "Save Review",
        key="build15_save_review",
        width="stretch",
    ):

        st.session_state.engineer_review.append(
            {
                "date": now_string(),
                "remarks": remarks,
                "status": "Engineer Review",
            }
        )

        st.success(
            "Review remarks saved."
        )

    st.warning(
        "RAZASTR does not automatically provide "
        "final structural approval."
    )


# =========================================================
# PAGE - REPORT
# =========================================================

def page_report():
    st.title("📄 Structural Report")

    project = get_current_project()

    model = (
        st.session_state.structural_drawing_model
    )

    report = {
        "application": "RAZASTR",
        "version": APP_VERSION,
        "generated": now_string(),

        "project": project,

        "materials": st.session_state.material_data,

        "soil": st.session_state.soil_data,

        "design_inputs": st.session_state.design_inputs,

        "foundation_inputs": st.session_state.foundation_inputs,

        "drawing_statistics": drawing_statistics(
            model
        )
        if model
        else {},

        "structural_drawing_model": model,

        "engineer_review": st.session_state.engineer_review,

        "disclaimer": (
            "Preliminary automated engineering output. "
            "Final structural design and construction "
            "documents require qualified structural "
            "engineer verification and approval."
        ),
    }

    st.json(report)

    st.download_button(
        "⬇️ DOWNLOAD STRUCTURAL REPORT JSON",
        data=json.dumps(
            report,
            indent=2,
            default=str,
        ),
        file_name="RAZASTR_STRUCTURAL_REPORT.json",
        mime="application/json",
        key="build15_download_report",
        width="stretch",
    )


# =========================================================
# PAGE - ABOUT
# =========================================================

def page_about():
    st.title("ℹ️ About RAZASTR")

    st.write(
        "RAZASTR is an automated structural engineering "
        "workflow platform."
    )

    st.write(
        "Architecture → Grid → Columns → Beams → Slabs "
        "→ Loads → Design → Stairs → Foundation "
        "→ Structural Drawing → DXF"
    )

    st.divider()

    st.write(
        f"Current Version: **{APP_VERSION}**"
    )

    st.warning(
        "Automated outputs are preliminary engineering "
        "assistance and are not a substitute for "
        "qualified structural engineering review."
    )


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🏗️ RAZASTR")

st.sidebar.caption(APP_VERSION)

menu = st.sidebar.radio(
    "NAVIGATION",
    [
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
        "Structural Drawing Engine",
        "Engineer Review",
        "Report",
        "About",
    ],
    key="build15_navigation",
)


# =========================================================
# ROUTER
# =========================================================

if menu == "Dashboard":
    page_dashboard()

elif menu == "Projects":
    page_projects()

elif menu == "Materials":
    page_materials()

elif menu == "Soil":
    page_soil()

elif menu == "Architecture":
    page_architecture()

elif menu == "DXF Analysis":
    page_dxf_analysis()

elif menu == "Architecture Detection":
    page_architecture_detection()

elif menu == "Structural Model":
    page_structural_model()

elif menu == "Grid Engine":
    page_grid_engine()

elif menu == "Column Engine":
    page_column_engine()

elif menu == "Beam Engine":
    page_beam_engine()

elif menu == "Design Inputs":
    page_design_inputs()

elif menu == "Load Engine":
    page_load_engine()

elif menu == "Slab Engine":
    page_slab_engine()

elif menu == "Beam Design":
    page_beam_design()

elif menu == "Column Design":
    page_column_design()

elif menu == "Stair Engine":
    page_stair_engine()

elif menu == "Foundation Inputs":
    page_foundation_inputs()

elif menu == "Foundation Engine":
    page_foundation_engine()

elif menu == "Foundation Summary":
    page_foundation_summary()

elif menu == "Structural Drawing Engine":
    page_structural_drawing_engine()

elif menu == "Engineer Review":
    page_review()

elif menu == "Report":
    page_report()

elif menu == "About":
    page_about()
