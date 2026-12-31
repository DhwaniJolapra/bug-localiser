"""Search any public Python project for the likely source of a bug."""
import sys
from pathlib import Path
from urllib.parse import quote

import lightgbm as lgb
import streamlit as st

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from buglocaliser.live import download, parse_repo, read_project, search


@st.cache_resource(max_entries=2, ttl=3600, show_spinner=False)
def load(repo: str):
    return read_project(download(repo))


@st.cache_resource
def load_model():
    return lgb.Booster(model_file=str(ROOT / "results/ranker.txt"))


st.title("Where is the bug?")
st.write(
    "Point this at a public Python project on GitHub and describe what’s going wrong. "
    "It suggests which functions to check first. It doesn’t fix anything."
)

with st.form("search"):
    link = st.text_input("GitHub project", placeholder="https://github.com/psf/requests")
    report = st.text_area(
        "What’s going wrong?", height=180, max_chars=20000,
        placeholder="Paste the error message, or describe what you did and what happened.",
    )
    pressed = st.form_submit_button("Find likely places", type="primary")

if pressed:
    if len(report.strip()) < 15:
        st.warning("Add a little more detail: at least a sentence, or the error message.")
        st.stop()
    try:
        repo = parse_repo(link)
        with st.spinner("Downloading and reading the project…"):
            keys, texts = load(repo)
        with st.spinner("Searching…"):
            results = search(keys, texts, report, load_model())
    except ValueError as error:
        st.error(str(error))
        st.stop()

    if not results:
        st.warning("Nothing matched. Try including function names or the exact error text.")
        st.stop()
    st.subheader(f"Check these first ({len(keys):,} functions searched)")
    st.caption(
        "Suggestions, not answers. In testing on 274 bugs, a right function was in the "
        "first five about one time in three."
    )
    for n, f in enumerate(results, 1):
        with st.expander(f"{n}. {f['name']}()  in  {f['path']}, line {f['line']}"):
            st.code(f["code"], language="python")
            st.markdown(f"[Open on GitHub](https://github.com/{repo}/blob/HEAD/{quote(f['path'])}#L{f['line']})")

st.caption("Public projects only. The code is read, never run. Don’t paste passwords or private data.")
