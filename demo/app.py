"""Online demo: replays saved results from the final test, in plain words."""
import json
from html import escape
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
st.set_page_config(page_title="Bug Localiser", layout="centered")

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500&family=IBM+Plex+Sans:wght@400;600&display=swap');
.stApp, .stApp p, .stApp h1, .stApp h2 {font-family:'IBM Plex Sans',sans-serif}
.row {display:flex;gap:14px;align-items:baseline;padding:10px 12px;border-bottom:1px solid rgba(128,128,128,.25)}
.row.hit {background:rgba(34,160,90,.16);border-left:4px solid #22a05a}
.rank {width:1.6em;text-align:right;opacity:.6}
.what {flex:1;min-width:0;overflow-wrap:anywhere}
.fn {font-family:'IBM Plex Mono',monospace;font-size:1rem}
.path {font-size:.85rem;opacity:.65}
.fixed {color:#22a05a;font-weight:600;font-size:.85rem}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)


def place(results):
    """Where the first truly fixed function landed, or None."""
    return next((n for n, f in enumerate(results, 1) if f["correct"]), None)


def said(position):
    return f"number {position}" if position else "not in the top 10"


def rows(results, start):
    html = ""
    for n, f in enumerate(results, start):
        fixed = '<div class="fixed">This is what the real fix changed</div>' if f["correct"] else ""
        html += (
            f'<div class="row{" hit" if f["correct"] else ""}"><div class="rank">{n}</div>'
            f'<div class="what"><div class="fn">{escape(f["name"])}()</div>'
            f'<div class="path">{escape(f["path"])}, line {f["line"]}</div>{fixed}</div>'
            f'<a href="{escape(f["link"])}" target="_blank">View code</a></div>'
        )
    return f"<div>{html}</div>"


st.title("Where is the bug?")
st.write(
    "A big project has thousands of functions. Given a bug report, this tool guesses "
    "which ones a developer should check first."
)
st.write(
    "Below are real bugs that were later fixed, so we can check each guess against "
    "the actual fix. These are saved results; you can’t search a new report here."
)

examples = json.loads((HERE / "examples.json").read_text())


def heading(example):
    first = example["report"].strip().split("\n")[0].lstrip("# ")
    return first[:80] or example["id"]


example = st.selectbox("Choose a bug", examples, format_func=heading)
project = example["id"].split("__")[0]
st.subheader(f"The report (from {project})")
with st.container(height=220, border=True):
    st.text(example["report"])

words, model = place(example["words"]), place(example["model"])
st.subheader("Did it find the right place?")
left, right = st.columns(2)
left.metric("Simple word search put it at", said(words))
right.metric("My trained model put it at", said(model))

choice = st.radio(
    "Show the list from", ["Word search", "Trained model"], horizontal=True,
    help="Word search matches words. The model reorders those matches using extra clues.",
)
results = example["words" if choice == "Word search" else "model"]
st.write("Functions to check, most likely first:")
st.markdown(rows(results[:5], 1), unsafe_allow_html=True)
with st.expander("Show guesses 6 to 10"):
    st.markdown(rows(results[5:], 6), unsafe_allow_html=True)

final = json.loads((HERE.parent / "results/final_test.json").read_text())
simple, trained = final["word search"]["top5"], final["your model"]["top5"]
st.subheader("How good is it overall?")
st.write(
    f"On {final['bugs']} unseen bugs, a fixed function was in the first five guesses "
    f"**{simple:.0%}** of the time with word search and **{trained:.0%}** with my model. "
    "So the model did not beat the simple method. The examples above were picked to show "
    "both successes and failures, not how often each happens."
)
st.markdown("[Code and full results on GitHub](https://github.com/DhwaniJolapra/bug-localiser)")
