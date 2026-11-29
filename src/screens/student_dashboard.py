import streamlit as st
from PIL import Image
import numpy as np
import io
import time
from .components.dialog_enroll import enroll_dialog
from src.screens.components.navigation import dashboard_navigation
from src.screens.components.subject_card import subject_card
import src.screens.pipeline.face_pipeline
from  src.screens.pipeline.voice_pipeline import get_voice_embedding
from  src.screens.database.db import get_all_students, create_student
from src.screens.database.db import (
    get_students_attendance,
    get_students_subjects,
    unenroll_student_to_subject,
)


@st.cache_data(show_spinner=False, max_entries=16)
def _recognise(image_bytes: bytes):
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    return src.screens.pipeline.face_pipeline.predict_attendance(np.array(image))


def _flash(msg: str, icon: str = "✅"):
    st.session_state["_flash"] = (msg, icon)


def _render_flash():
    flash = st.session_state.pop("_flash", None)
    if flash:
        st.toast(flash[0], icon=flash[1])

def student_screen():
    if "student_data" in st.session_state:
        _render_flash()
        student_dashboard()
        return

    auth_mode = st.session_state.get("student_auth_mode")
    if auth_mode is None:
        dashboard_navigation()
        st.title("Student Portal", text_alignment="center")
        st.caption("Note - Your Picture is stored nowhere, So don't worry!", text_alignment="center")
        _, login_col, register_col, _ = st.columns([1, 2, 2, 1], gap="large")
        with login_col:
            with st.container(border=True, height="stretch"):
                st.subheader("Log in", text_alignment="center")
                st.caption("Use your face to securely access your classes.")
                st.space("stretch")
                if st.button(
                    "Student Login",
                    type="primary",
                    width="stretch",
                ):
                    st.session_state["student_auth_mode"] = "login"
                    st.rerun()
        with register_col:
            with st.container(border=True, height="stretch"):
                st.subheader("Register", text_alignment="center")
                st.caption("Register your face to get started.")
                st.space("stretch")
                if st.button(
                    "Register",
                    type="primary",
                    width="stretch",
                ):
                    st.session_state["student_auth_mode"] = "register"
                    st.rerun()
        return

    with st.container(horizontal_alignment="right"):
        back_clicked = st.button("Back", icon=":material/arrow_back:")
    if back_clicked:
        st.session_state.pop("student_auth_mode", None)
        st.rerun()

    if auth_mode == "login":
        st.title("Student Login", text_alignment="center")
        st.text("Note - Your Picture is stored nowhere, So don't worry!")
    else:
        st.title("Student Registration", text_alignment="center")
        st.text("Note - Your Picture is stored nowhere, So don't worry!")

    # Create two equal columns side-by-side
    col_left, col_right = st.columns(2, gap="large")

    # --- LEFT COLUMN: Camera ---
    with col_left:
        with st.container(border=True):
            photo_source = st.camera_input(
                "Position your face in the center",
                key=f"student_camera_{auth_mode}",
            )

    image_array = None

    if photo_source is not None:
        try:
            image_array = np.array(Image.open(photo_source).convert("RGB"))
        except Exception:
            st.error("Could not read the captured image. Please retake it.")

    # --- LOGIN LOGIC ---
        # --- LOGIN LOGIC ---
    if image_array is not None and auth_mode == "login":
        with col_right: 
            with st.status("Verifying your identity...", expanded=True) as status:
                st.write("Scanning facial features...")
                time.sleep(0.5) # Small pause so the user sees the first step
                
                detected, _all_ids, num_faces = _recognise(photo_source.getvalue())

                if num_faces == 0:
                    status.update(label="No face detected", state="error")
                    st.error("No face detected. Please try again.")
                elif num_faces > 1:
                    status.update(label="Multiple faces detected", state="error")
                    st.error("Multiple faces detected. Please ensure only your face is visible.")
                elif detected:
                    st.write("Matching with database...")
                    time.sleep(0.5) # Small pause before showing success
                    
                    student_id = next(iter(detected))
                    student = next(
                        (s for s in get_all_students() if s["student_id"] == student_id),
                        None,
                    )
                    if student is None:
                        status.update(label="Verification failed", state="error")
                        st.error("That face is recognised but has no student record.")
                    else:
                        # 1. Show success
                        status.update(label="Login successful! Redirecting...", state="complete")
                        st.success(f"Welcome back, {student.get('name', 'Student')}!")
                        
                        # 2. Save state
                        st.session_state.is_logged_in = True
                        st.session_state.user_id = "student"
                        st.session_state.student_data = student
                        _flash("Login successful!")
                        
                        # 3. Pause for 1 second so they can read it, THEN rerun
                        time.sleep(1.0) 
                        st.rerun()
                else:
                    status.update(label="Face not recognized", state="error")
                    st.error("Face not recognized. Please try again or choose Register.")
        return # Stop here if in login mode

    # --- REGISTRATION LOGIC ---
    if image_array is None or auth_mode != "register":
        return

    # --- RIGHT COLUMN: Registration Form ---
    with col_right:
        with st.container(border=True):
            st.subheader("Complete your registration")

            # Using st.form prevents the camera from resetting when you type your name
            with st.form("registration_form"):
                new_name = st.text_input("Enter your Name")

                st.subheader("Optional: voice registration")
                st.info(
                    "Voice registration is optional. You can skip this step if you "
                    "prefer not to register your voice."
                )

                audio_data = None
                try:
                    audio_data = st.audio_input("Record your voice (optional)")
                except Exception:
                    st.warning(
                        "Audio input is not supported in this environment. "
                        "Please skip voice registration."
                    )

                submit_btn = st.form_submit_button("Create Account", type="primary", use_container_width=True)

                if submit_btn:
                    if not new_name or not new_name.strip():
                        st.error("Please enter a valid name and try again.")
                        st.stop() # Use st.stop() inside a form

                    with st.spinner("Creating your account..."):
                        encodings = src.screens.pipeline.face_pipeline.get_face_encodings(image_array)
                        if not encodings:
                            st.error(
                                "Couldn't extract a face encoding from that photo. "
                                "Please retake it and try again."
                            )
                            st.stop()

                        voice_embedding = None
                        if audio_data is not None:
                            try:
                                voice_embedding = get_voice_embedding(audio_data.getvalue())
                            except Exception:
                                st.warning(
                                    "Voice could not be processed — "
                                    "continuing with face-only registration."
                                )

                        response_data = create_student(
                            new_name.strip(),
                            face_embedding=encodings[0].tolist(),
                            voice_embedding=voice_embedding,
                        )

                        if not response_data:
                            st.error("Registration failed. Please try again.")
                            st.stop()

                        src.screens.pipeline.face_pipeline.train_classifier()

                        st.session_state.is_logged_in = True
                        st.session_state.user_id = "student"
                        st.session_state.student_data = response_data
                        st.session_state.pop("student_auth_mode", None)
                        _flash(f"Welcome, {new_name.strip()}!")
                        st.rerun()


def student_dashboard():
    dashboard_navigation()
    student_data = st.session_state.get("student_data", {})
    student_id = student_data['student_id']
    student_name = student_data.get("name", "Student")

    st.title("Student Dashboard", text_alignment="center")

    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    with c1:
        st.subheader(f"Welcome, {student_name}")
    with c2:
        if st.button("Logout", type="secondary", key="loginbackbtn"):
            st.session_state["is_logged_in"] = False
            st.session_state.pop("student_data", None)
            st.session_state.pop("user_id", None)
            st.session_state.pop("student_auth_mode", None)
            st.rerun()

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Your Enrolled Subjects")
    with c2:
        if st.button('Enroll in Subject', type='primary', width='stretch'):
            enroll_dialog()

    with st.spinner('Loading your enrolled subjects...'):
        subjects = get_students_subjects(student_id)
        logs = get_students_attendance(student_id)

    stats_map = {}

    for log in logs:
        sid = log['subject_id']

        if sid not in stats_map:
            stats_map[sid] = {"total":0, "attended": 0}

        stats_map[sid]['total'] += 1

        if log.get('is_present'):
            stats_map[sid]['attended'] += 1

    if not subjects:
        st.info("You are not enrolled in any subjects yet.")
        return

    cols = st.columns(2)
    for i, sub_node in enumerate(subjects):
        sub = sub_node['subjects']
        sid = sub['subject_id']

        stats = stats_map.get(sid, {"total":0, "attended": 0})

        def unenroll_btn(subject_id=sid):
            if st.button(
                "Unenroll from this course",
                type='secondary',
                width='stretch',
                key=f"unenroll_{subject_id}",
            ):
                unenroll_student_to_subject(student_id, subject_id)
                st.rerun()

        with cols[i % 2]:
            subject_card(
                name=sub['name'],
                code=sub['subject_code'],
                section=sub['section'],
                stats=[
                    ('📅', 'Total', stats['total']),
                    ('✅', 'Attended', stats['attended']),
                ],
                footer_callback=unenroll_btn,
            )