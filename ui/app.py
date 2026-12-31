"""Dashboard: find a bug, and compare the methods tried so far."""
import json
import re
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import streamlit as st

from buglocaliser.data.corpus import load_corpus
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.ranking.features import NAMES, bm25, clues, memory
from buglocaliser.retrieval.bm25 import tokenise

st.set_page_config(page_title="Bug Localiser", layout="wide")


@st.cache_resource(max_entries=2, show_spinner=False)
def load_project(repo: str, commit: str):
    """The project's functions as they were before the fix."""
    folder = Path("data/repos") / repo.replace("/", "__")
    get_snapshot(f"https://github.com/{repo}.git", commit, folder)
    memory.clear()
    return load_corpus(folder)


def show(column, title, items, report, keys, texts, correct):
    column.subheader(title)
    for rank, (i, note) in enumerate(items, 1):
        path, line = keys[i]
        code = texts[i].removeprefix(f"{path} ")
        found_name = re.search(r"^\s*(?:async\s+)?def\s+(\w+)", code, re.MULTILINE)
        name = found_name.group(1) if found_name else "?"
        mark = "✅ " if keys[i] in correct else ""
        with column.expander(f"{mark}{rank}. {name}  ·  {path}:{line}"):
            words = sorted(set(tokenise(report)) & set(tokenise(texts[i])), key=len, reverse=True)
            st.write("Words shared with the report: " + ", ".join(words[:8]))
            if note:
                st.write(note)
            st.code(code, language="python")


def find_page():
    rows = Path("data/processed/validation_labelled.jsonl").read_text().splitlines()
    bugs = {}
    for bug in map(json.loads, rows):
        first_line = bug["report"].strip().split("\n")[0][:80]
        bugs[f"{bug['repo']}: {first_line} [{bug['id']}]"] = bug
    bug = bugs[st.selectbox("Example bug (from projects the model did not train on)", list(bugs))]
    report = st.text_area("Bug report", bug["report"], height=220, key=bug["id"])

    if not st.button("Find the bug", type="primary"):
        return
    with st.spinner("Reading the project. The first time can take a few minutes."):
        keys, texts = load_project(bug["repo"], bug["base_commit"])
        found = bm25(report, texts)[:100]
    if not found:
        st.warning("No function shares any words with this report. Add more detail.")
        return

    model = lgb.Booster(model_file="results/ranker.txt")
    features = clues(report, found, keys, texts)
    scores = model.predict(features)
    reasons = model.predict(features, pred_contrib=True)[:, :-1]

    reranked = []
    for row in np.argsort(-scores, kind="stable")[:10]:
        helped = [NAMES[j] for j in np.argsort(-reasons[row]) if reasons[row][j] > 0][:3]
        note = "Clues that pushed it up: " + (", ".join(helped) or "none")
        reranked.append((found[row][1], note))

    correct = {(f["file"], f["start"]) for f in bug["functions"]}
    left, right = st.columns(2)
    show(left, "Word search", [(i, "") for _, i in found[:10]], report, keys, texts, correct)
    show(right, "Your model", reranked, report, keys, texts, correct)
    st.caption("✅ marks a function changed by the real fix. Order is a ranking, not a probability.")


def results_page():
    st.write("Share of validation bugs with a correct function near the top.")
    retrieval = json.loads(Path("results/retrieval.json").read_text())
    ranker = json.loads(Path("results/ranker.json").read_text())
    methods = {
        "Word search": retrieval["words"],
        "Meaning search": retrieval["meaning"],
        "Both combined": retrieval["both"],
        "Your model": ranker["your model"],
    }
    table = pd.DataFrame(methods).T[["top1", "top5", "top10", "mrr"]]
    st.bar_chart(table[["top1", "top5"]], stack=False)
    st.dataframe(table.round(3))
    st.info(
        "37 bugs from 3 projects. Your model and word search differ by only one bug "
        "in top 1 and top 5, so neither is shown to be better."
    )


find_tab, results_tab = st.tabs(["Find a bug", "Results"])
with find_tab:
    find_page()
with results_tab:
    results_page()
