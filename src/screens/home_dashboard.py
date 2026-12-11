import streamlit as st

from src.screens.components.header import header_home


def home_dashboard():
    header_home()

    with st.container(key="portal_grid"):
        teacher_col, student_col = st.columns(2, gap="medium")

        with teacher_col, st.container(border=True, height="stretch", key="teacher_login_card"):
            st.markdown(":material/co_present:")
            st.subheader("Teacher Portal")
            st.caption("Capture classroom attendance, manage subjects, and review class records.")
            st.space("stretch")
            if st.button("Teacher Login", width="stretch", type="primary"):
                st.session_state["login_type"] = "teacher"
                st.rerun()

        with student_col, st.container(border=True, height="stretch", key="student_login_card"):
            st.markdown(":material/badge:")
            st.subheader("Student Portal")
            st.caption("Join your classes and see how many sessions you’ve attended.")
            st.space("stretch")
            if st.button("Student Login", width="stretch", type="secondary"):
                st.session_state["login_type"] = "student"
                st.rerun()
