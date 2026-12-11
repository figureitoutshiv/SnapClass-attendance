import streamlit as st
from src.screens.database.db import create_attendance


def show_attendance_result(df, logs):
    st.caption("Review the results below before confirming attendance.")
    present_count = df["Status"].eq("Present").sum()
    absent_rows = df["Status"].eq("Absent")
    st.html(
        f"""
        <dl class="snap-results-summary">
          <div><dt>Students</dt><dd>{len(df):,}</dd></div>
          <div><dt>Present</dt><dd>{present_count:,}</dd></div>
          <div><dt>Absent</dt><dd>{absent_rows.sum():,}</dd></div>
        </dl>
        """
    )
    display_df = df.copy()
    display_df["Status"] = display_df["Status"].map(
        {"Present": "✓ Present", "Absent": "× Absent"}
    )
    if "Sources" in display_df:
        display_df["Sources"] = display_df["Sources"].astype("string")
    styled_results = display_df.style.set_properties(
        subset=(absent_rows, slice(None)),
        **{"background-color": "#2B191C"},
    )
    row_height = 40
    st.dataframe(
        styled_results,
        column_config={
            "Status": st.column_config.TextColumn(
                "Status",
                help="Attendance result for each student.",
                width="medium",
            )
        },
        hide_index=True,
        width="stretch",
        height=min(282, 38 + row_height * max(1, len(display_df))),
        row_height=row_height,
        alt="Attendance results by student",
    )

    with st.container(key="attendance_review_actions"):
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
