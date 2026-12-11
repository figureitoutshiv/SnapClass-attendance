from html import escape

import streamlit as st


def subject_card(name, section=None, code=None, stats=None, footer_callback=None, *, key=None, attendance=None):
    with st.container(border=True, key=key):
        st.subheader(name)
        if attendance is not None:
            attended, total = attendance
            if total:
                class_label = "class" if total == 1 else "classes"
                st.progress(attended / total, text=f"**{attended} of {total}** recorded {class_label} attended")
            else:
                st.caption("No attendance recorded yet.")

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
