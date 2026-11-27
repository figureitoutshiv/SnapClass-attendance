import streamlit as st


def dashboard_navigation():
    with st.container(horizontal_alignment="right"):
        if st.button(
            "← Home",
            key="back_to_home",
            type="primary",
        ):
            st.session_state["login_type"] = None
            st.rerun()