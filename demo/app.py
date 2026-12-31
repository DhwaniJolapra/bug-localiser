"""Entry point of the online app: two pages."""
import streamlit as st

st.set_page_config(page_title="Bug Localiser", layout="centered")
st.navigation(
    [
        st.Page("search.py", title="Search your project", default=True),
        st.Page("saved.py", title="Tested examples", url_path="examples"),
    ],
    position="top",
).run()
