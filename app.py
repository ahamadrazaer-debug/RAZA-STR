from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
import tempfile
from typing import Iterable, Literal

import ezdxf
import pandas as pd
from pydantic import BaseModel, Field
import streamlit as st


# =============================================================================
# 1. RUNTIME CONFIG & SCHEMAS
# =============================================================================

@dataclass(frozen=True)
class RuntimeConfig:
    app_name: str = "RAZASTR"
    page_icon: str = "🏗️"
    build_label: str = "BUILD 23 — COMBINED RUNTIME"
    disclaimer_warning: str = "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
    disclaimer_caption: str = (
        "RAZASTR is structural engineering assistance software. "
        "Final structural design and construction drawings require "
        "verification and approval by a qualified structural engineer."
    )


CONFIG = RuntimeConfig()
STATE_KEY_CLICKS = "razastr_runtime_test_clicks"
STATE_KEY_BBS_ITEMS = "razastr_bbs_items"


class VerificationStatus(str, Enum):
    PRELIMINARY = "PRELIMINARY — NOT FOR CONSTRUCTION"
    CHECKED = "CHECKED — PENDING STAMP"
    APPROVED = "APPROVED FOR CONSTRUCTION"


class RevisionEntry(BaseModel):
    rev: str = Field(..., min_length=1, max_length=4)
    rev_date: date
    description: str
    drawn_by: str
    checked_by: str


class TitleBlockSchema(BaseModel):
    consultancy_name: str = "Raza Consultancy Associates"
    brand_line: str = "AHAM ASSOCIATES — Structural & Construction"
    location: str = "Shivpur, Varanasi, UP"
    project_title: str
    project_code: str
    drawing_title: str
    drawing_number: str
    sheet_size: Literal["A1", "A2", "A3", "A4"] = "A3"
    scale_label: str = "NTS"
    units: Literal["MM / KG / KN"] = "MM / KG / KN"
    design_codes: list[str] = Field(default_factory=lambda: ["IS 456:2000", "IS 2502"])
    build_version: str = "BUILD 23"
    input_hash: str = Field(..., min_length=12)
    status: VerificationStatus = VerificationStatus.PRELIMINARY
    drawn_by: str = "Ahamad Raza"
    checked_by: str = ""
    approved_by: str = ""
    issue_date: date
    revisions: list[RevisionEntry] = Field(default_factory=list)


# =============================================================================
# 2. BBS, IS 456 ANCHORAGE & DXF EXPORT ENGINE
# =============================================================================

class BarShape(str, Enum):
    STRAIGHT = "STRAIGHT"
    CRANKED = "CRANKED"
    STIRRUP = "STIRRUP"


class StressCondition(str, Enum):
    FLEXURAL_TENSION = "FLEXURAL_TENSION"
    DIRECT_TENSION = "DIRECT_TENSION"
    COMPRESSION = "COMPRESSION"


DXF_LAYER_SPEC: dict[str, tuple[int, str]] = {
    "STR-CONC-OUTLINE": (7, "CONTINUOUS"),
    "STR-CONC-HIDDEN": (8, "HIDDEN"),
    "STR-GRID-AXIS": (1, "CENTER"),
    "STR-REBAR-MAIN": (3, "CONTINUOUS"),
    "STR-REBAR-LINK": (5, "CONTINUOUS"),
    "STR-REBAR-BARMARK": (2, "CONTINUOUS"),
    "STR-DIM-TEXT": (4, "CONTINUOUS"),
    "STR-HATCH-CONC": (9, "CONTINUOUS"),
    "TITLE-BORDER": (7, "CONTINUOUS"),
    "TITLE-TEXT": (7, "CONTINUOUS"),
    "STAMP-DRAFT": (1, "DASHED"),
}

_IS456_BASE_TAU_BD_MPA: dict[str, float] = {
    "M20": 1.2,
    "M25": 1.4,
    "M30": 1.5,
    "M35": 1.7,
    "M40": 1.9,
    "M45": 1.9,
    "M50": 1.9,
}


@dataclass(frozen=True)
class RebarItem:
    bar_mark: str
    member_id: str
    shape: BarShape
    dia_mm: int
    count_per_member: int
    num_members: int = 1
    a_mm: float = 0.0
    b_mm: float = 0.0
    crank_angle_deg: float = 45.0
    hook_count: int = 2
    hook_allowance_d: float = 9.0
    cover_mm: float = 40.0
    seismic_hooks: bool = True

    @property
    def total_bars(self) -> int:
        return self.count_per_member * self.num_members

    @property
    def unit_weight_kg_per_m(self) -> float:
        return (self.dia_mm ** 2) / 162.2

    def bend_deduction_mm(self) -> float:
        d = float(self.dia_mm)
        if self.shape == BarShape.STRAIGHT:
            return self.hook_count * self.hook_allowance_d * d
        if self.shape == BarShape.CRANKED:
            bend_factor = 1.0 if self.crank_angle_deg <= 45.0 else 2.0
            return (2.0 * bend_factor * d) + (self.hook_count * self.hook_allowance_d * d)
        if self.shape == BarShape.STIRRUP:
            hook_d = 3.0 if self.seismic_hooks else 2.0
            return (3.0 * 2.0 * d) + (2.0 * hook_d * d)
        raise ValueError(f"Unsupported bar shape: {self.shape}")

    def cutting_length_mm(self) -> float:
        d = float(self.dia_mm)
        if self.shape == BarShape.STRAIGHT:
            raw = self.a_mm
        elif self.shape == BarShape.CRANKED:
            factor = 0.42 if self.crank_angle_deg >= 45.0 else 0.58
            raw = self.a_mm + (factor * max(self.b_mm - 2.0 * self.cover_mm, 0.0))
        elif self.shape == BarShape.STIRRUP:
            inner_a = max(self.a_mm - 2.0 * self.cover_mm, 0.0)
            inner_b = max(self.b_mm - 2.0 * self.cover_mm, 0.0)
            raw = 2.0 * (inner_a + inner_b)
        else:
            raise ValueError(f"Unsupported bar shape: {self.shape}")

        cut_len = raw - self.bend_deduction_mm() + (self.hook_count * self.hook_allowance_d * d)
        return max(math.ceil(cut_len / 5.0) * 5.0, 0.0)

    def total_length_m(self) -> float:
        return (self.cutting_length_mm() * self.total_bars) / 1000.0

    def total_weight_kg(self) -> float:
        return self.total_length_m() * self.unit_weight_kg_per_m


def summarize_bbs(items: Iterable[RebarItem]) -> dict[int, float]:
    totals: dict[int, float] = {}
    for item in items:
        totals[item.dia_mm] = round(totals.get(item.dia_mm, 0.0) + item.total_weight_kg(), 2)
    return dict(sorted(totals.items()))


def is456_design_bond_stress_mpa(
    concrete_grade: str,
    *,
    deformed_bars: bool = True,
    compression: bool = False,
) -> float:
    grade = concrete_grade.strip().upper()
    if grade not in _IS456_BASE_TAU_BD_MPA:
        raise ValueError(f"Unsupported concrete grade for IS 456 bond stress: {concrete_grade}")
    tau_bd = _IS456_BASE_TAU_BD_MPA[grade]
    if deformed_bars:
        tau_bd *= 1.6
    if compression:
        tau_bd *= 1.25
    return tau_bd


def development_length_mm(
    dia_mm: float,
    fy_mpa: float,
    concrete_grade: str,
    *,
    deformed_bars: bool = True,
    compression: bool = False,
    stress_ratio: float = 0.87,
    bundled_bars: int = 1,
    round_up_to_mm: int = 5,
) -> float:
    if dia_mm <= 0 or fy_mpa <= 0:
        raise ValueError("dia_mm and fy_mpa must be positive.")
    if bundled_bars not in (1, 2, 3):
        raise ValueError("bundled_bars must be 1, 2, or 3.")

    tau_bd = is456_design_bond_stress_mpa(
        concrete_grade,
        deformed_bars=deformed_bars,
        compression=compression,
    )
    sigma_s = stress_ratio * fy_mpa
    ld = (dia_mm * sigma_s) / (4.0 * tau_bd)

    if bundled_bars == 2:
        ld *= 1.10
    elif bundled_bars == 3:
        ld *= 1.20

    if round_up_to_mm > 0:
        return float(math.ceil(ld / round_up_to_mm) * round_up_to_mm)
    return ld


def tension_lap_splice_length_mm(
    dia_mm: float,
    fy_mpa: float,
    concrete_grade: str,
    *,
    condition: StressCondition = StressCondition.FLEXURAL_TENSION,
    percent_lapped_at_section: float = 50.0,
    top_cast_low_cover: bool = False,
    deformed_bars: bool = True,
    round_up_to_mm: int = 5,
) -> float:
    if dia_mm > 36.0:
        raise ValueError("IS 456 Cl. 26.2.5.1 prohibits lap splices for bars > 36 mm.")
    if condition == StressCondition.COMPRESSION:
        raise ValueError("Use compression lap check for COMPRESSION members.")
    if not (0.0 < percent_lapped_at_section <= 100.0):
        raise ValueError("percent_lapped_at_section must be in (0, 100].")

    ld = development_length_mm(
        dia_mm=dia_mm,
        fy_mpa=fy_mpa,
        concrete_grade=concrete_grade,
        deformed_bars=deformed_bars,
        compression=False,
        round_up_to_mm=0,
    )
    base_ld = (2.0 * ld) if condition == StressCondition.DIRECT_TENSION else ld
    lap = max(base_ld, 30.0 * dia_mm)

    if percent_lapped_at_section > 75.0:
        lap *= 1.5
    elif percent_lapped_at_section > 50.0:
        lap *= 1.3

    if top_cast_low_cover:
        lap *= 1.4

    if round_up_to_mm > 0:
        return float(math.ceil(lap / round_up_to_mm) * round_up_to_mm)
    return lap


def export_bbs_to_dxf(
    items: list[RebarItem],
    title_block: dict[str, str],
    output_path: str,
) -> str:
    doc = ezdxf.new(setup=True)
    msp = doc.modelspace()

    for name, (color, linetype) in DXF_LAYER_SPEC.items():
        if name not in doc.layers:
            layer = doc.layers.add(name)
            layer.color = color
            if linetype in doc.linetypes:
                layer.linetype = linetype

    frame = [(0, 0), (420, 0), (420, 297), (0, 297), (0, 0)]
    msp.add_lwpolyline(frame, close=True, dxfattribs={"layer": "TITLE-BORDER"})

    tb = [(260, 0), (420, 0), (420, 75), (260, 75), (260, 0)]
    msp.add_lwpolyline(tb, close=True, dxfattribs={"layer": "TITLE-BORDER"})
    msp.add_text(
        f"{title_block.get('consultancy_name', 'RAZASTR')} | {title_block.get('drawing_number', 'DWG-01')}",
        dxfattribs={"layer": "TITLE-TEXT", "height": 3.5},
    ).set_placement((266, 62))
    msp.add_text(
        title_block.get("status", VerificationStatus.PRELIMINARY.value),
        dxfattribs={"layer": "STAMP-DRAFT", "height": 3.0},
    ).set_placement((266, 12))

    headers = ["MARK", "DIA", "NO.", "CUT(mm)", "LEN(m)", "WT(kg)"]
    col_x = [15, 45, 70, 95, 130, 160]
    y = 275
    for text, x in zip(headers, col_x):
        msp.add_text(text, dxfattribs={"layer": "TITLE-TEXT", "height": 3.2}).set_placement((x, y))

    for item in items:
        y -= 7
        row = [
            item.bar_mark,
            f"T{item.dia_mm}",
            str(item.total_bars),
            f"{item.cutting_length_mm():.0f}",
            f"{item.total_length_m():.2f}",
            f"{item.total_weight_kg():.2f}",
        ]
        for text, x in zip(row, col_x):
            msp.add_text(text, dxfattribs={"layer": "STR-DIM-TEXT", "height": 2.8}).set_placement((x, y))

    doc.saveas(output_path)
    return output_path


# =============================================================================
# 3. STREAMLIT WORKSPACE (RUNTIME + BBS & DXF DETAILING)
# =============================================================================

@st.cache_data(show_spinner=False)
def collect_runtime_info() -> dict[str, str]:
    return {
        "streamlit_version": st.__version__,
        "python_version": platform.python_version(),
        "os_platform": f"{platform.system()} {platform.release()}".strip(),
        "executable": sys.executable,
        "pid": str(os.getpid()),
        "utc_boot_time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }


def _default_rebar_items() -> list[RebarItem]:
    return [
        RebarItem("B1-T1", "B1", BarShape.STRAIGHT, 16, 3, 4, a_mm=4800.0, cover_mm=30.0),
        RebarItem("B1-C1", "B1", BarShape.CRANKED, 16, 2, 4, a_mm=4800.0, b_mm=450.0, cover_mm=30.0),
        RebarItem("B1-L1", "B1", BarShape.STIRRUP, 8, 24, 4, a_mm=230.0, b_mm=450.0, cover_mm=25.0),
    ]


def _compute_payload_hash(title_payload: dict, items: list[RebarItem]) -> str:
    serialized = json.dumps(
        {
            "title": title_payload,
            "items": [
                {
                    "bar_mark": item.bar_mark,
                    "member_id": item.member_id,
                    "shape": item.shape.value,
                    "dia_mm": item.dia_mm,
                    "count_per_member": item.count_per_member,
                    "num_members": item.num_members,
                    "a_mm": item.a_mm,
                    "b_mm": item.b_mm,
                    "crank_angle_deg": item.crank_angle_deg,
                    "hook_count": item.hook_count,
                    "hook_allowance_d": item.hook_allowance_d,
                    "cover_mm": item.cover_mm,
                    "seismic_hooks": item.seismic_hooks,
                }
                for item in items
            ],
        },
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]


def _items_to_dataframe(items: list[RebarItem]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Mark": item.bar_mark,
                "Member": item.member_id,
                "Shape": item.shape.value,
                "Dia (mm)": item.dia_mm,
                "Bars/Member": item.count_per_member,
                "Members": item.num_members,
                "Total Bars": item.total_bars,
                "Cut Len (mm)": round(item.cutting_length_mm(), 0),
                "Total Len (m)": round(item.total_length_m(), 2),
                "Unit Wt (kg/m)": round(item.unit_weight_kg_per_m, 3),
                "Total Wt (kg)": round(item.total_weight_kg(), 2),
            }
            for item in items
        ]
    )


def _init_state() -> None:
    st.session_state.setdefault(STATE_KEY_CLICKS, 0)
    st.session_state.setdefault(STATE_KEY_BBS_ITEMS, _default_rebar_items())


def render_runtime_tab(info: dict[str, str]) -> None:
    st.subheader("SYSTEM STATUS")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Streamlit", info["streamlit_version"], "OK")
    c2.metric("app.py Import", "OK")
    c3.metric("Page Rendering", "OK")
    c4.metric("Python", info["python_version"], "OK")

    st.divider()
    st.subheader("INTERACTION CHECK")
    if st.button("TEST BUTTON", key="runtime_test", type="primary"):
        st.session_state[STATE_KEY_CLICKS] += 1

    clicks = st.session_state[STATE_KEY_CLICKS]
    if clicks > 0:
        st.success(f"BUTTON WORKING — BUILD 23 PASS (clicks: {clicks})")


def render_detailing_tab() -> None:
    items: list[RebarItem] = st.session_state[STATE_KEY_BBS_ITEMS]

    with st.sidebar:
        st.header("Title Block & Code")
        consultancy_name = st.text_input("Consultancy", value="Raza Consultancy Associates")
        brand_line = st.text_input("Brand Line", value="AHAM ASSOCIATES — Structural & Construction")
        project_title = st.text_input("Project Title", value="Commercial RCC Frame — Shivpur")
        project_code = st.text_input("Project Code", value="RCA-VNS-2026-04")
        drawing_title = st.text_input("Drawing Title", value="Beam Reinforcement & BBS")
        drawing_number = st.text_input("Drawing No.", value="STR-B-01")
        sheet_size = st.selectbox("Sheet Size", options=["A3", "A2", "A1", "A4"], index=0)
        scale_label = st.text_input("Scale", value="1:25 / NTS")
        concrete_grade = st.selectbox("Concrete Grade", options=["M20", "M25", "M30", "M35", "M40"], index=1)
        fy_mpa = st.selectbox("Steel Grade fy (MPa)", options=[415, 500, 550], index=1)
        drawn_by = st.text_input("Drawn By", value="Ahamad Raza")
        checked_by = st.text_input("Checked By", value="")
        approved_by = st.text_input("Approved By", value="")
        issue_date = st.date_input("Issue Date", value=date.today())
        status = VerificationStatus(
            st.selectbox("Verification Status", options=[s.value for s in VerificationStatus], index=0)
        )

        st.divider()
        if st.button("Reset Sample BBS", use_container_width=True):
            st.session_state[STATE_KEY_BBS_ITEMS] = _default_rebar_items()
            st.rerun()
        if st.button("Reset Click Counter", key="reset_clicks", use_container_width=True):
            st.session_state[STATE_KEY_CLICKS] = 0
            st.rerun()

    raw_title_payload = {
        "consultancy_name": consultancy_name,
        "brand_line": brand_line,
        "project_title": project_title,
        "project_code": project_code,
        "drawing_title": drawing_title,
        "drawing_number": drawing_number,
        "sheet_size": sheet_size,
        "scale_label": scale_label,
        "concrete_grade": concrete_grade,
        "fy_mpa": fy_mpa,
        "drawn_by": drawn_by,
        "checked_by": checked_by,
        "approved_by": approved_by,
        "issue_date": issue_date.isoformat(),
        "status": status.value,
    }
    input_hash = _compute_payload_hash(raw_title_payload, items)

    revisions = (
        [
            RevisionEntry(
                rev="R0",
                rev_date=issue_date,
                description="Initial BBS & detailing issue",
                drawn_by=drawn_by.strip() or "Ahamad Raza",
                checked_by=checked_by.strip(),
            )
        ]
        if checked_by.strip()
        else []
    )

    title_block = TitleBlockSchema(
        consultancy_name=consultancy_name,
        brand_line=brand_line,
        project_title=project_title,
        project_code=project_code,
        drawing_title=drawing_title,
        drawing_number=drawing_number,
        sheet_size=sheet_size,
        scale_label=scale_label,
        input_hash=input_hash,
        status=status,
        drawn_by=drawn_by,
        checked_by=checked_by,
        approved_by=approved_by,
        issue_date=issue_date,
        revisions=revisions,
    )

    summary_by_dia = summarize_bbs(items)
    total_weight_kg = sum(summary_by_dia.values())
    m1, m2, m3 = st.columns(3)
    m1.metric("Line Items", len(items))
    m2.metric("Total Steel Weight", f"{total_weight_kg:,.2f} kg")
    m3.metric("Payload Hash", title_block.input_hash)

    if items:
        df = _items_to_dataframe(items)
        st.dataframe(df, use_container_width=True, hide_index=True)

        main_dia = max((i.dia_mm for i in items if i.shape != BarShape.STIRRUP), default=16)
        ld = development_length_mm(main_dia, float(fy_mpa), concrete_grade)
        lap = tension_lap_splice_length_mm(
            main_dia,
            float(fy_mpa),
            concrete_grade,
            condition=StressCondition.FLEXURAL_TENSION,
        )
        st.info(f"IS 456 Reference ({concrete_grade}, Fe{fy_mpa}, {main_dia}mm): Ld = {ld:.0f} mm | Lap = {lap:.0f} mm")

        st.download_button(
            label="Download BBS CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=f"{title_block.drawing_number}_BBS.csv",
            mime="text/csv",
        )

    ack_prelim = True
    if title_block.status == VerificationStatus.PRELIMINARY:
        st.warning(f"{title_block.status.value} — Hash: `{title_block.input_hash}`")
        ack_prelim = st.checkbox("Acknowledge PRELIMINARY status prior to DXF export.")

    dxf_filename = f"{title_block.drawing_number.strip() or 'RAZASTR_DWG'}.dxf"
    if st.button("Generate DXF", type="primary", disabled=not (ack_prelim and bool(items))):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = str(Path(tmpdir) / dxf_filename)
            export_bbs_to_dxf(
                items=items,
                title_block={
                    "consultancy_name": title_block.consultancy_name,
                    "drawing_number": title_block.drawing_number,
                    "status": title_block.status.value,
                },
                output_path=out_path,
            )
            st.session_state.razastr_last_dxf_bytes = Path(out_path).read_bytes()
            st.session_state.razastr_last_dxf_name = dxf_filename

    if "razastr_last_dxf_bytes" in st.session_state:
        st.download_button(
            label=f"Download {st.session_state.razastr_last_dxf_name}",
            data=st.session_state.razastr_last_dxf_bytes,
            file_name=st.session_state.razastr_last_dxf_name,
            mime="application/dxf",
        )


def main() -> None:
    st.set_page_config(
        page_title=CONFIG.app_name,
        page_icon=CONFIG.page_icon,
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    _init_state()
    runtime_info = collect_runtime_info()

    st.title(f"{CONFIG.page_icon} {CONFIG.app_name}")
    st.success(f"{CONFIG.app_name} RUNTIME TEST — APP IS RUNNING")
    st.caption(CONFIG.build_label)

    tab_detailing, tab_runtime = st.tabs(["📐 Detailing & DXF", "🩺 Runtime Diagnostics"])
    with tab_detailing:
        render_detailing_tab()
    with tab_runtime:
        render_runtime_tab(runtime_info)

    st.divider()
    st.warning(CONFIG.disclaimer_warning)
    st.caption(CONFIG.disclaimer_caption)


if __name__ == "__main__":
    main()
