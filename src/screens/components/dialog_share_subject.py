import streamlit as st
from src.screens.database.db import create_subject, get_teacher_subjects
import segno
import io

@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    app_domain = "https://snapface-attendance.streamlit.app/"
    join_url = f"{app_domain}?join-code={subject_code}"

    st.caption("Invite students to join your class.")
    st.subheader(subject_name)

    qr = segno.make(join_url)

    out = io.BytesIO()
    qr.save(out, kind='png', scale=10, border=1)

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.subheader("Share link")
            st.code(join_url, language="text")
            st.code(subject_code, language="text")
            st.caption("Share this link or subject code with your students.")

    with col2:
        with st.container(border=True):
            st.subheader("Scan to join")
            st.image(
                out.getvalue(),
                caption="QR code for joining the class",
                alt=f"QR code for {subject_name}",
                width="stretch",
            )
