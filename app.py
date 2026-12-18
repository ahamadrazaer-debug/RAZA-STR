from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import os
import platform
import sys
import streamlit as st


@dataclass(frozen=True)
class RuntimeConfig:
    app_name: str = "RAZASTR"
    page_icon: str = "🏗️"
    build_label: str = "BUILD 23 — MINIMAL RUNTIME TEST"
    disclaimer_warning: str = "PRELIMINARY — ENGINEER VERIFICATION REQUIRED"
    disclaimer_caption: str = (
        "RAZASTR is structural engineering assistance software. "
        "Final structural design and construction drawings require "
        "verification and approval by a qualified structural engineer."
    )


CONFIG = RuntimeConfig()
STATE_KEY_CLICKS = "razastr_runtime_test_clicks"


def configure_page(config: RuntimeConfig) -> None:
    st.set_page_config(
        page_title=config.app_name,
        page_icon=config.page_icon,
        layout="wide",
        initial_sidebar_state="collapsed",
    )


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


def init_session_state() -> None:
    st.session_state.setdefault(STATE_KEY_CLICKS, 0)


def render_header(config: RuntimeConfig) -> None:
    st.title(f"{config.page_icon} {config.app_name}")
    st.success(f"{config.app_name} RUNTIME TEST — APP IS RUNNING")
    st.caption(config.build_label)


def render_system_status(info: dict[str, str]) -> None:
    st.subheader("SYSTEM STATUS")

    col_streamlit, col_import, col_render, col_python = st.columns(4)
    col_streamlit.metric("Streamlit", info["streamlit_version"], "OK")
    col_import.metric("app.py Import", "OK")
    col_render.metric("Page Rendering", "OK")
    col_python.metric("Python", info["python_version"], "OK")


def render_interaction_test() -> None:
    st.subheader("INTERACTION CHECK")

    clicked = st.button(
        "TEST BUTTON",
        key="runtime_test",
        type="primary",
        help="Verify Streamlit rerun and session_state persistence.",
    )
    if clicked:
        st.session_state[STATE_KEY_CLICKS] += 1

    clicks = st.session_state[STATE_KEY_CLICKS]
    if clicks > 0:
        st.success(f"BUTTON WORKING — BUILD 23 PASS (clicks: {clicks})")


def render_sidebar(config: RuntimeConfig, info: dict[str, str]) -> None:
    with st.sidebar:
        st.header("Runtime Diagnostics")
        st.text(f"Build: {config.build_label}")
        st.text(f"OS: {info['os_platform']}")
        st.text(f"PID: {info['pid']}")
        st.text(f"Cached at: {info['utc_boot_time']}")
        st.code(info["executable"], language="text")

        if st.button("Reset Counter", key="reset_clicks"):
            st.session_state[STATE_KEY_CLICKS] = 0
            st.rerun()


def render_disclaimer(config: RuntimeConfig) -> None:
    st.warning(config.disclaimer_warning)
    st.caption(config.disclaimer_caption)


def main() -> None:
    configure_page(CONFIG)
    init_session_state()
    runtime_info = collect_runtime_info()

    render_header(CONFIG)
    st.divider()
    render_system_status(runtime_info)
    st.divider()
    render_interaction_test()
    render_sidebar(CONFIG, runtime_info)
    st.divider()
    render_disclaimer(CONFIG)


if __name__ == "__main__":
    main()
