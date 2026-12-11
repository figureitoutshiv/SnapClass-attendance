import datetime

import pandas as pd
import streamlit as st
import time
import numpy as np
from supabase_auth import datetime

from src.screens.components.dialog_attendance_results import attendance_result_dialog
from src.screens.pipeline.face_pipeline import predict_attendance
from src.screens.components.dialog_create_subject import create_subject_dialog
from src.screens.components.dialog_share_subject import share_subject_dialog
from src.screens.components.subject_card import subject_card
from src.screens.components.dialog_add_photo import add_photos_dialog
from src.screens.components.dialog_voice_attendance import voice_attendance_dialog
from src.screens.components.header import page_heading
from src.screens.database.db import (
    check_teacher_exists,
    create_teacher,
    teacher_login,
    get_teacher_subjects,
    get_subject_students,
    get_attendence_for_teacher,
)
from src.screens.components.navigation import dashboard_navigation
from src.screens.database.config import supabase

def teacher_dashboard():
    dashboard_navigation()

    st.session_state.setdefault("teacher_login_type", "login")

    if st.session_state.get("teacher_data"):
        teacher_logged_in_view()
        return

    with st.container(border=True, key="teacher_auth_panel"):
        if st.session_state["teacher_login_type"] == "login":
            teacher_screen_login()
        else:
            teacher_screen_register()



def teacher_logged_in_view():
    teacher_data = st.session_state["teacher_data"]

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        page_heading("Teacher workspace", f"Welcome, {teacher_data['name']}")
        if st.button(
            "Logout",
            icon=":material/logout:",
            key="teacher_logout",
            type="tertiary",
        ):
            st.session_state.pop("teacher_data", None)
            st.session_state.pop("current_teacher_tab", None)
            st.rerun()

    tab_labels = {
        "take_attendance": ":material/face_retouching_natural: Take Attendance",
        "manage_subjects": ":material/library_books: Manage Subjects",
        "attendance_records": ":material/assignment: Attendance Records",
    }
    selected_tab = st.session_state.get("current_teacher_tab", "take_attendance")
    if selected_tab in tab_labels:
        selected_tab = tab_labels[selected_tab]
    elif selected_tab not in tab_labels.values():
        selected_tab = tab_labels["take_attendance"]
    st.session_state["current_teacher_tab"] = selected_tab

    attendance_tab, subjects_tab, records_tab = st.tabs(
        list(tab_labels.values()),
        key="current_teacher_tab",
        on_change="rerun",
    )

    if attendance_tab.open:
        with attendance_tab:
            teacher_tab_take_attendance()

    if subjects_tab.open:
        with subjects_tab:
            teacher_tab_manage_subjects()

    if records_tab.open:
        with records_tab:
            teacher_tab_attendance_records()


def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data["teacher_id"]

    if 'attendance_image' not in st.session_state:
        st.session_state.attendance_image = []

    subjects = get_teacher_subjects(teacher_id)
    st.header("Take attendance")

    if not subjects:
        st.warning("No subjects found. Create a new subject to get started.", icon=":material/warning:")
        return

    subject_options = {f"{s['name']} ({s['subject_code']})": s['subject_id'] for s in subjects}

    selected_subject_label = st.selectbox(
        "Select Subject", options=list(subject_options), key="selected_subject"
    )
    selected_subject_id = subject_options[selected_subject_label]

    photos = st.session_state.attendance_image
    photo_count = len(photos)
    with st.container(border=True, key="attendance_preview"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            with st.container(width="content", gap=None):
                st.subheader("Classroom photos")
                if photos:
                    photo_label = "photo" if photo_count == 1 else "photos"
                    st.html(f'<p class="snap-preview-count" role="status">{photo_count} {photo_label} ready</p>')
            if st.button("Add Photos", icon=":material/add_a_photo:"):
                add_photos_dialog()

        if photos:
            photo_columns = st.columns(min(photo_count, 2), gap="small")
            for index, photo in enumerate(photos):
                with photo_columns[index % len(photo_columns)]:
                    st.image(
                        photo,
                        caption=f"Photo {index + 1}",
                        alt=f"Classroom photo {index + 1}",
                        width="stretch",
                    )
        else:
            st.html(
                '<div class="snap-attendance-empty">'
                '<p>No photos added</p><p>Capture or upload classroom photos to start face analysis.</p>'
                '</div>'
            )

    has_photos = bool(photos)
    face_col, voice_col, clear_col = st.columns([1.2, 1.05, 0.75], gap="small")

    with face_col:
        if st.button(
            "Run Face Analysis",
            width="stretch",
            type="primary",
            disabled=not has_photos,
            icon=":material/face_retouching_natural:",
        ):
            with st.spinner('Analyzing classroom photos…'):
                all_detected_ids = {}

                for index, photo in enumerate(st.session_state.attendance_image):
                    imp_np = np.array(photo.convert('RGB'))

                    detected, _, _ = predict_attendance(imp_np)


                    if detected:
                        for sid in detected.keys():
                            student_id = int(sid)

                            all_detected_ids.setdefault(student_id, []).append(f"Photo {index + 1}")

                enrolled_students = get_subject_students(
                    teacher_id, selected_subject_id
                )

                if not enrolled_students:
                    st.warning("No students enrolled in this subject.", icon=":material/warning:")
                else:
                    results, attendance_to_log = [], []
                    current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

                    for student in enrolled_students:
                        sources = all_detected_ids.get(int(student['student_id']))
                        is_present = bool(sources) > 0

                        results.append({
                            "Name": student['name'],
                            "ID": student['student_id'],
                            "Sources": ", ".join(sources) if is_present else "Not Detected",
                            "Status": "Present" if is_present else "Absent"
                        })

                        attendance_to_log.append({
                            "student_id": student['student_id'],
                            "subject_id": selected_subject_id,
                            "timestamp": current_timestamp,
                            "is_present": bool(is_present)
                        })

                    attendance_result_dialog(pd.DataFrame(results), attendance_to_log)
    with voice_col:
        if st.button('Use Voice Attendance', width="stretch", icon=":material/mic:"):
            voice_attendance_dialog(selected_subject_id)

    with clear_col:
        if st.button("Clear all Photos", width="stretch", disabled=not has_photos):
            st.session_state.attendance_image = []
            st.rerun()


def teacher_tab_manage_subjects():
    teacher_id = st.session_state.teacher_data["teacher_id"]

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.header("Your subjects")
        if st.button(
            "Create New Subject",
            type="primary",
            key="create_new_subject",
            icon=":material/add:",
        ):
            create_subject_dialog(teacher_id)

    subjects = get_teacher_subjects(teacher_id)
    if subjects:
        subject_columns = st.columns(2)
        for index, sub in enumerate(subjects):
            with subject_columns[index % 2]:
                stats = [
                    (":material/groups:", "Students", sub['total_students']),
                    (":material/schedule:", "Classes", sub['total_classes'])
                ]

                def share_btn(subject=sub):
                    if st.button(
                        f"Share Code: {subject['name']}",
                        key=f"share_{subject['subject_code']}",
                        icon=":material/share:",
                        width="stretch",
                    ):
                        share_subject_dialog(
                            subject['name'],
                            subject['subject_code'],
                        )

                subject_card(
                    name=sub['name'],
                    code=sub['subject_code'],
                    section=sub['section'],
                    stats=stats,
                    footer_callback=share_btn,
                    key=f"subject_card_{index}",
                )
    else:
        st.info("No subjects found. Create a new subject to get started.", icon=":material/info:")


def teacher_tab_attendance_records():
    st.header("Attendance records")

    teacher_id = st.session_state.teacher_data["teacher_id"]
    records = get_attendence_for_teacher(teacher_id)

    if not records:
        st.info("No attendance records found.", icon=":material/info:")
        return

    data = []
    for r in records:
        ts = r.get("timestamp")
        time_value = (
            datetime.strptime(
                ts,
                "%Y-%m-%dT%H:%M:%S.%f"
                if "." in ts
                else "%Y-%m-%dT%H:%M:%S",
            ).strftime("%Y-%m-%d %H:%M:%S")
            if ts
            else "N/A"
        )
        data.append({
            "ts_group": ts.split(".", 1)[0] if ts else "N/A",
            "Time": time_value,
            "Subject": r['subjects']['name'],
            "Subject Code": r['subjects']['subject_code'],
            "is_present": bool(r.get('is_present', False))
        })

    df = pd.DataFrame(data)

    summary = (
        df.groupby(['ts_group', 'Time', 'Subject', 'Subject Code'])
        .agg(
            Present=('is_present', 'sum'),
            Total=('is_present', 'count')
        ).reset_index()
    )

    summary['Attendance stats'] = (
        "✓ " + summary['Present'].astype(str) + "/"
        + summary['Total'].astype(str) + " students"
    )

    display_df = (
        summary.sort_values(by='ts_group', ascending=False)
        [['Time', 'Subject', 'Subject Code', 'Attendance stats']]
    )

    st.dataframe(display_df, hide_index=True, width="stretch", row_height=40, alt="Class attendance records")



def teacher_screen_login():
    page_heading("Teacher portal", "Welcome back", "Sign in to take attendance and manage your subjects.")
    with st.form("teacher_login_form", border=False):
        teacher_username = st.text_input(
            "Username", placeholder="Enter your username", key="login_username"
        )
        teacher_password = st.text_input(
            "Password",
            placeholder="Enter your password",
            type="password",
            key="login_password",
        )
        login_submitted = st.form_submit_button(
            "Login",
            icon=":material/passkey:",
            type="primary",
            key="teacher_login",
            width="stretch",
        )

    if login_submitted:
        if not teacher_username or not teacher_password:
            st.warning("Please enter your username and password.", icon=":material/warning:")
        else:
            teacher_data = teacher_login(teacher_username, teacher_password)
            if teacher_data:
                teacher_data.pop("password", None)
                st.session_state["teacher_data"] = teacher_data
                st.toast("Welcome back!", icon=":material/check_circle:")
                time.sleep(1)
                st.rerun()
            else:
                with st.container(key="teacher_login_error"):
                    st.error("Invalid username or password.", icon=":material/error:")

    if st.button(
        "Create a teacher account",
        key="teacher_register_switch",
        type="tertiary",
        width="stretch",
    ):
        st.session_state["teacher_login_type"] = "register"
        st.rerun()


def register_teacher(username, name, email, password, confirm):
    if not username or not name or not password:
        return False, "Username, full name, and password are required."

    if password != confirm:
        return False, "Passwords do not match."

    if check_teacher_exists(username):
        return False, "Username already taken. Try a different one."

    try:
        create_teacher(username, password, name)
        return True, "Successfully created! Login now."
    except Exception:
        return False, "Registration failed. Please try again."


def teacher_screen_register():
    page_heading("Teacher portal", "Create an account")
    with st.form("teacher_register_form", border=False):
        teacher_username = st.text_input(
            "Username",
            placeholder="Enter your username",
            key="register_username",
        )
        teacher_name = st.text_input(
            "Full Name",
            placeholder="Enter your full name",
            key="register_name",
        )
        teacher_email = st.text_input(
            "Email",
            placeholder="Enter your email address",
            key="register_email",
        )
        teacher_password = st.text_input(
            "Password",
            placeholder="Create a password",
            type="password",
            key="register_password",
        )
        teacher_confirm_password = st.text_input(
            "Confirm Password",
            placeholder="Re-enter your password",
            type="password",
            key="register_confirm_password",
        )
        register_submitted = st.form_submit_button(
            "Register",
            icon=":material/person_add:",
            type="primary",
            key="teacher_register_submit",
            width="stretch",
        )

    if register_submitted:
        success, message = register_teacher(
            teacher_username,
            teacher_name,
            teacher_email,
            teacher_password,
            teacher_confirm_password,
        )

        if success:
            st.toast(message, icon=":material/check_circle:")
            time.sleep(1)
            st.session_state["teacher_login_type"] = "login"
            st.rerun()
        else:
            st.error(message, icon=":material/error:")

    if st.button(
        "Login Instead",
        icon=":material/login:",
        key="register_login_button",
        width="stretch",
    ):
        st.session_state["teacher_login_type"] = "login"
        st.rerun()
