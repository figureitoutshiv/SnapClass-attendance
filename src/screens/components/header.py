import streamlit as st


def header_home():
    logo_url = "https://i.ibb.co/YTYGn5qV/logo.png"

    with st.container(horizontal_alignment="center"):
        st.image(logo_url, width=88, alt="SnapClass logo")
        st.title("SnapClass", text_alignment="center")


def header_dashboard():
    logo_url = "https://i.ibb.co/YTYGn5qV/logo.png"

    with st.container(horizontal=True, horizontal_alignment="center"):
        st.image(logo_url, width=72, alt="SnapClass logo")
        st.subheader("SnapClass")