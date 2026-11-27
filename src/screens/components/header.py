import streamlit as st
def header_home():
    with st.container(horizontal_alignment="center"):
        st.title("SnapAttendance", text_alignment="center")

def header_dashboard():
    with st.container(horizontal=True, horizontal_alignment="center"):
        st.subheader("SnapAttendance")