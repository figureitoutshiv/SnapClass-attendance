
import streamlit as st


def load_fonts():
    """Fonts are configured natively in .streamlit/config.toml."""


def style_base_layout():
    """Apply small theme-aware refinements to shared Streamlit components."""
    st.markdown(
        """
        <style>
            .stApp {
                color: var(--text-color);
            }

            .stButton > button {
                transition: transform 120ms ease, box-shadow 120ms ease;
            }

            .stButton > button:hover {
                box-shadow: 0 4px 14px color-mix(in srgb, var(--primary-color) 18%, transparent);
                transform: translateY(-1px);
            }

            div[data-testid="stDialog"] > div {
                border: 1px solid var(--border-color);
                border-radius: 1rem;
                box-shadow: 0 20px 60px rgba(0, 0, 0, 0.16);
            }

            div[data-testid="stDataFrame"] {
                overflow: hidden;
                border: 1px solid var(--border-color);
                border-radius: 0.75rem;
            }

            div[data-testid="stCameraInput"],
            div[data-testid="stFileUploader"] {
                border-radius: 0.75rem;
            }

            .st-key-teacher_login_card,
            .st-key-student_login_card {
                min-height: 21rem;
            }

            .st-key-teacher_login_card h2,
            .st-key-student_login_card h2,
            .st-key-teacher_login_card h3,
            .st-key-student_login_card h3 {
                text-align: center;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_background_home():
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(
                    180deg,
                    var(--secondary-background-color) 0%,
                    var(--background-color) 34rem
                ) !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_background_dashboard():
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(
                    180deg,
                    var(--secondary-background-color) 0%,
                    var(--background-color) 26rem
                ) !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_background_layout():
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(
                    180deg,
                    var(--secondary-background-color) 0%,
                    var(--background-color) 34rem
                ) !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
