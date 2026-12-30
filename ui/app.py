import json
from pathlib import Path

import streamlit as st

from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.parsing.functions import extract_functions
from buglocaliser.retrieval.bm25 import bm25_rank


@st.cache_data
def load_functions(folder: str, commit: str) -> list[dict]:
    functions = []
    for path in Path(folder).rglob("*.py"):
        name = path.relative_to(folder)
        if {"test", "tests"} & set(name.parts) or name.name.startswith("test_"):
            continue
        try:
            source = path.read_text(errors="replace")
            found = extract_functions(source)
        except (OSError, SyntaxError, ValueError):
            continue
        lines = source.splitlines()
        for f in found:
            code = "\n".join(lines[f["start"] - 1 : f["end"]])
            functions.append({**f, "path": str(name), "code": code})
    return functions


st.title("Bug Localiser")
rows = Path("data/processed/train.jsonl").read_text().splitlines()
bugs = {bug["id"]: bug for bug in map(json.loads, rows)}
bug = bugs[st.selectbox("Example bug", list(bugs))]
report = st.text_area("Bug report", bug["report"], height=250, key=bug["id"])

if st.button("Find the bug"):
    folder = Path("data/repos") / bug["repo"].replace("/", "__")
    with st.spinner("Reading the code. The first time can take a few minutes."):
        get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)
        functions = load_functions(str(folder), bug["base_commit"])
        texts = [f"{f['path']} {f['code']}" for f in functions]
        results = bm25_rank(report, texts)

    for rank, (score, number, words) in enumerate(results[:10], 1):
        f = functions[number]
        st.subheader(f"{rank}. {f['name']}")
        st.caption(f"{f['path']} | line {f['start']} | score {score:.1f}")
        st.write("Matched words: " + ", ".join(words))
        with st.expander("Show code"):
            st.code(f["code"])

    st.info("Files changed by the real fix: " + ", ".join(bug["files"]))