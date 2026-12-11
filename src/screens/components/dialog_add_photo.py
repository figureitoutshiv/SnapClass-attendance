import streamlit as st
from PIL import Image


@st.dialog("Capture or Upload Photo", width="small")
def add_photos_dialog():
    st.caption("Add classroom photos to scan for attendance.")

    st.session_state.setdefault("photos_tab", "camera")
    st.segmented_control(
        "Photo source",
        options=["camera", "upload"],
        format_func=str.title,
        key="photos_tab",
        label_visibility="collapsed",
        width="stretch",
    )

    if st.session_state.photos_tab == 'camera':
        with st.container(border=True):
            cam_photo = st.camera_input("Take a photo")
            if cam_photo:
                st.session_state.attendance_image.append(Image.open(cam_photo))
                st.toast("Photo added successfully!", icon=":material/check_circle:")
                st.rerun()

    if st.session_state.photos_tab == 'upload':
        with st.container(border=True):
            uploaded_files = st.file_uploader(
                "Choose image files",
                type=["jpg", "jpeg", "png"],
                accept_multiple_files=True,
                key="dialog_upload",
            )
            if uploaded_files:
                for uploaded_file in uploaded_files:
                    st.session_state.attendance_image.append(Image.open(uploaded_file))

                st.toast(f"{len(uploaded_files)} photo(s) added successfully!", icon=":material/check_circle:")
                st.rerun()

            if st.button("Done", type="primary", width="stretch"):
                st.session_state.photos_tab = "camera"
                st.rerun()

