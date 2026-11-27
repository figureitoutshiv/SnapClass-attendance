import streamlit as st


def subject_card(name, section=None, code=None, stats=None, footer_callback=None):
    with st.container(border=True):
        st.subheader(name)
        details = []
        if code is not None:
            details.append(f"Code: {code}")
        if section is not None:
            details.append(f"Section: {section}")
        if details:
            st.caption(" · ".join(details))

        if stats:
            stat_columns = st.columns(len(stats))
            for column, (icon, label, value) in zip(stat_columns, stats):
                column.metric(f"{icon} {label}", value)

        if footer_callback is not None:
            footer_callback()