import streamlit as st
from src.screens.database.db import create_attendance


def show_attendance_result(df, logs):
    st.caption("Review the results below before confirming attendance.")
    display_df = df.copy()
    display_df["Status"] = display_df["Status"].map(
        {"Present": "✓ Present", "Absent": "× Absent"}
    )
    st.dataframe(
        display_df,
        column_config={
            "Status": st.column_config.TextColumn(
                "Status",
                help="Attendance result for each student.",
                width="medium",
            )
        },
        hide_index=True,
        width="stretch",
        row_height=40,
        alt="Attendance results by student",
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Discard", width="stretch", type="secondary"):
            st.session_state.voice_attendance_results = None
            st.session_state.attendance_image = []
            st.rerun()

    with col2:
        if st.button("Confirm", width="stretch", type="primary"):
            try:
                create_attendance(logs)
                st.toast("Attendance taken", icon=":material/check_circle:")
                st.session_state.attendance_image = []
                st.session_state.pop("voice_attendance_results", None)
                st.rerun()

            except Exception as e:
                st.error(f"Error logging attendance: {e}", icon=":material/error:")


@st.dialog("Attendance Results", width="large")
def attendance_result_dialog(df, logs):
    show_attendance_result(df, logs)
