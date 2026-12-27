"""Unified local dashboard. Existing pages retain their own authentication."""
import streamlit as st

st.set_page_config(page_title="Mạng Mồi", page_icon="◈", layout="wide")
page = st.navigation([
    st.Page("demo_ui.py", title="Giám sát & AI Agent", default=True),
    st.Page("routing_demo_ui.py", title="Điều phối IP", url_path="routing"),
])
page.run()
