import streamlit as st

from src.screens.components.header import wordmark


def dashboard_navigation():
    with st.container(
        key="dashboard_nav",
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        wordmark()
        if st.button(
            "← Home",
            key="back_to_home",
            type="tertiary",
        ):
            st.session_state["login_type"] = None
            st.rerun()
