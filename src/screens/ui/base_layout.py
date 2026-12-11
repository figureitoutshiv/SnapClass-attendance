from pathlib import Path

import streamlit as st


def style_base_layout():
    st.html(Path(__file__).with_name("theme.css"))
