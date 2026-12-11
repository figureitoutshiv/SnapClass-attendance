from html import escape

import streamlit as st


def subject_card(name, section=None, code=None, stats=None, footer_callback=None, *, key=None):
    with st.container(border=True, key=key):
        st.subheader(name)
        details = []
        if code is not None:
            details.append(f'<span class="snap-subject-code">{escape(str(code))}</span>')
        if section is not None:
            details.append(f"Section {escape(str(section))}")
        if details:
            detail_text = '<span aria-hidden="true"> · </span>'.join(details)
            st.html(f'<p class="snap-subject-details">{detail_text}</p>')

        if stats:
            stat_columns = st.columns(len(stats))
            for column, (icon, label, value) in zip(stat_columns, stats):
                column.metric(f"{icon} {label}", value)

        if footer_callback is not None:
            footer_callback()
