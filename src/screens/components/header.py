from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st


_HERO_ART_PATH = Path(__file__).resolve().parents[1] / "ui" / "home_hero.svg"
_HERO_ART = b64encode(_HERO_ART_PATH.read_bytes()).decode("ascii")


def wordmark():
    st.html(
        """
        <div class="snap-wordmark">
          <span class="snap-wordmark-mark" aria-hidden="true"></span>
          <span>SnapClass</span>
        </div>
        """,
        width="content",
    )


def header_home():
    with st.container(key="home_masthead"):
        wordmark()
    st.html(
        f"""
        <section class="snap-hero" aria-labelledby="snap-hero-title">
          <div class="snap-hero-copy">
            <p class="snap-hero-tag"><span aria-hidden="true"></span>AI-powered attendance</p>
            <h1 id="snap-hero-title">Attendance,<br>reimagined.</h1>
            <p class="snap-hero-description">Take classroom attendance with facial recognition and
              speaker identification. Review results before saving a class record.</p>
          </div>
          <img class="snap-hero-art" src="data:image/svg+xml;base64,{_HERO_ART}" alt="">
        </section>
        """
    )


def page_heading(role, title, description=None):
    detail = f'<p class="snap-heading-detail">{escape(description)}</p>' if description else ""
    st.html(
        f"""
        <div class="snap-page-heading">
          <p class="snap-eyebrow">{escape(role)}</p>
          <h1>{escape(title)}</h1>
          {detail}
        </div>
        """,
        width="content",
    )
