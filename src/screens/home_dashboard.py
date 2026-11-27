
# src/screens/home_dashboard.py
import streamlit as st

from src.screens.components.header import header_home
from src.screens.ui.base_layout import (
    load_fonts,
    style_base_layout,
    style_background_home,
)


def home_dashboard():
    load_fonts()
    style_base_layout()
    style_background_home()

    header_home()

    _, teacher_col, student_col, _ = st.columns(
        [0.7, 2, 2, 0.7],
        gap="large",
    )

    with teacher_col:
        with st.container(border=True, height="stretch", key="teacher_login_card"):
            st.subheader("I am a Teacher", text_alignment="center")
            with st.container(horizontal_alignment="center"):
                st.image(
                    "https://i.ibb.co/CsmQQV6X/mascot-prof.png",
                    width=128,
                    alt="Teacher mascot",
                )
            st.caption(
                "Take attendance and manage your classes.",
                text_alignment="center",
            )
            st.space("stretch")
            if st.button("Teacher Login", width="stretch", type="primary"):
                st.session_state["login_type"] = "teacher"
                st.rerun()

    with student_col:
        with st.container(border=True, height="stretch", key="student_login_card"):
            st.subheader("I am a Student", text_alignment="center")
            with st.container(horizontal_alignment="center"):
                st.image(
                    "https://i.ibb.co/844D9Lrt/mascot-student.png",
                    width=128,
                    alt="Student mascot",
                )
            st.caption(
                "Check your attendance and enrolled classes.",
                text_alignment="center",
            )
            st.space("stretch")
            if st.button("Student Login", width="stretch", type="primary"):
                st.session_state["login_type"] = "student"
                st.rerun()
