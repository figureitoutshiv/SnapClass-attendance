import streamlit as st
from PIL import Image
import numpy as np
import io
import time
from html import escape
from .components.dialog_enroll import enroll_dialog
from src.screens.components.header import page_heading, wordmark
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


def _flash(msg: str, icon: str = ":material/check_circle:"):
    st.session_state["_flash"] = (msg, icon)


def _render_flash():
    flash = st.session_state.pop("_flash", None)
    if flash:
        st.toast(flash[0], icon=flash[1])


def _show_camera_status(slot, message, state):
    slot.html(f'<p class="snap-camera-status" data-state="{escape(state)}" role="status">{escape(message)}</p>')


def student_screen():
    if "student_data" in st.session_state:
        _render_flash()
        student_dashboard()
        return

    auth_mode = st.session_state.get("student_auth_mode")
    if auth_mode is None:
        dashboard_navigation()
        with st.container(key="student_auth_panel"):
            page_heading("Student portal", "Access your classes", "Sign in or create an account using facial recognition.")
            login_col, register_col = st.columns(2, gap="medium")
            with login_col, st.container(border=True, height="stretch"):
                st.subheader("Log in")
                st.caption("View your subjects and attendance records.")
                st.space("stretch")
                if st.button("Student Login", type="primary", width="stretch"):
                    st.session_state["student_auth_mode"] = "login"
                    st.rerun()
            with register_col, st.container(border=True, height="stretch"):
                st.subheader("Register")
                st.caption("Set up your student account with a face capture.")
                st.space("stretch")
                if st.button("Register", type="secondary", width="stretch"):
                    st.session_state["student_auth_mode"] = "register"
                    st.rerun()
        return

    with st.container(
        key="dashboard_nav",
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        wordmark()
        back_clicked = st.button("Back", icon=":material/arrow_back:", type="tertiary")
    if back_clicked:
        st.session_state.pop("student_auth_mode", None)
        st.rerun()

    if auth_mode == "login":
        page_heading("Student portal", "Verify your identity", "Capture a photo to sign in.")
    else:
        page_heading("Student portal", "Create your student account", "Capture your face to begin registration.")

    col_left, col_right = st.columns(2, gap="medium")

    with col_left:
        with st.container(border=True, key="student_biometric_camera"):
            st.subheader("Face capture")
            st.caption("Face the camera in good light. Keep other people out of the frame.")
            camera_status = st.empty()
            photo_source = st.camera_input(
                "Position your face in the center",
                key=f"student_camera_{auth_mode}",
            )

    image_array = None

    if photo_source is None:
        camera_status.html(
            '<p class="snap-camera-status" role="status">'
            '<span class="snap-camera-waiting">Waiting for camera access</span>'
            '<span class="snap-camera-ready">Camera ready</span>'
            '</p>'
        )
    else:
        try:
            image_array = np.array(Image.open(photo_source).convert("RGB"))
        except Exception:
            _show_camera_status(camera_status, "Retake photo", "retry")
            st.error("Could not read the captured image. Please retake it.", icon=":material/error:")

    if image_array is None:
        with col_right, st.container(border=True, key="student_biometric_details"):
            if auth_mode == "login":
                st.subheader("Verification status")
                st.info("Waiting for a face capture.", icon=":material/face:")
            else:
                st.subheader("Student information")
                st.caption("After taking a photo, enter your name and optionally record your voice.")

    if image_array is not None and auth_mode == "login":
        _show_camera_status(camera_status, "Verifying identity", "checking")
        failed_status = "Retake photo"
        with col_right:
            with st.status("Verifying your identity...", expanded=True) as status:
                st.write("Scanning facial features...")
                time.sleep(0.5) # Small pause so the user sees the first step
                
                detected, _all_ids, num_faces = _recognise(photo_source.getvalue())

                if num_faces == 0:
                    status.update(label=":red[No face detected]", state="error")
                    st.error("No face detected. Please try again.", icon=":material/error:")
                elif num_faces > 1:
                    status.update(label=":red[Multiple faces detected]", state="error")
                    st.error("Multiple faces detected. Please ensure only your face is visible.", icon=":material/error:")
                elif detected:
                    st.write("Matching with database...")
                    time.sleep(0.5) # Small pause before showing success
                    
                    student_id = next(iter(detected))
                    student = next(
                        (s for s in get_all_students() if s["student_id"] == student_id),
                        None,
                    )
                    if student is None:
                        failed_status = "Verification failed"
                        status.update(label=":red[Verification failed]", state="error")
                        st.error("That face is recognised but has no student record.", icon=":material/error:")
                    else:
                        # 1. Show success
                        _show_camera_status(camera_status, "Identity verified", "complete")
                        status.update(label=":green[Login successful! Redirecting...]", state="complete")
                        st.success(f"Welcome back, {student.get('name', 'Student')}!", icon=":material/check_circle:")
                        
                        # 2. Save state
                        st.session_state.is_logged_in = True
                        st.session_state.user_id = "student"
                        st.session_state.student_data = student
                        _flash("Login successful!")
                        
                        # 3. Pause for 1 second so they can read it, THEN rerun
                        time.sleep(1.0) 
                        st.rerun()
                else:
                    status.update(label=":red[Face not recognized]", state="error")
                    st.error("Face not recognized. Please try again or choose Register.", icon=":material/error:")
        _show_camera_status(camera_status, failed_status, "retry")
        return # Stop here if in login mode

    # --- REGISTRATION LOGIC ---
    if image_array is None or auth_mode != "register":
        return

    _show_camera_status(camera_status, "Photo captured", "complete")

    # --- RIGHT COLUMN: Registration Form ---
    with col_right:
        with st.container(border=True, key="student_biometric_details"):
            st.subheader("Student information")

            # Using st.form prevents the camera from resetting when you type your name
            with st.form("registration_form", border=False):
                new_name = st.text_input("Enter your Name")

                st.subheader("Voice registration")
                st.caption("Record your voice if you want to be included in voice attendance.")

                audio_data = None
                try:
                    audio_data = st.audio_input("Record your voice (optional)")
                except Exception:
                    st.warning(
                        "Audio input is not supported in this environment. "
                        "Please skip voice registration.", icon=":material/warning:"
                    )

                submit_btn = st.form_submit_button("Create Account", type="primary", width="stretch")

                if submit_btn:
                    if not new_name or not new_name.strip():
                        st.error("Please enter a valid name and try again.", icon=":material/error:")
                        st.stop() # Use st.stop() inside a form

                    with st.spinner("Creating your account..."):
                        encodings = src.screens.pipeline.face_pipeline.get_face_encodings(image_array)
                        if not encodings:
                            _show_camera_status(camera_status, "Retake photo", "retry")
                            st.error(
                                "Couldn't extract a face encoding from that photo. "
                                "Please retake it and try again.", icon=":material/error:"
                            )
                            st.stop()

                        voice_embedding = None
                        if audio_data is not None:
                            try:
                                voice_embedding = get_voice_embedding(audio_data.getvalue())
                            except Exception:
                                st.warning(
                                    "Voice could not be processed — "
                                    "continuing with face-only registration.", icon=":material/warning:"
                                )

                        response_data = create_student(
                            new_name.strip(),
                            face_embedding=encodings[0].tolist(),
                            voice_embedding=voice_embedding,
                        )

                        if not response_data:
                            st.error("Registration failed. Please try again.", icon=":material/error:")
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

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        page_heading("Student workspace", f"Welcome, {student_name}")
        if st.button("Logout", icon=":material/logout:", type="tertiary", key="loginbackbtn"):
            st.session_state["is_logged_in"] = False
            st.session_state.pop("student_data", None)
            st.session_state.pop("user_id", None)
            st.session_state.pop("student_auth_mode", None)
            st.rerun()

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.header("Enrolled subjects")
        if st.button('Enroll in Subject', type='primary', icon=":material/add:"):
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
        st.info("You are not enrolled in any subjects yet.", icon=":material/info:")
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
                footer_callback=unenroll_btn,
                key=f"subject_card_{i}",
                attendance=(stats['attended'], stats['total']),
            )
