"""Online demo: shows saved results from the final test."""
import json
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent

st.set_page_config(page_title="Bug Localiser", layout="wide")
st.title("Bug Localiser")
st.write(
    "Ranks the Python functions most likely to need fixing for a bug report. "
    "This page shows **saved results** for a few real bugs; it does not search new reports."
)

final = json.loads((HERE.parent / "results/final_test.json").read_text())
st.subheader(f"Final test on {final['bugs']} unseen bugs")
st.table({
    name: {k: f"{v:.3f}" for k, v in final[key].items()}
    for name, key in [("Word search", "word search"), ("Ranking model", "your model")]
})
st.caption("The ranking model did not beat word search.")

examples = json.loads((HERE / "examples.json").read_text())
labels = {f"{e['group']}: {e['id']}": e for e in examples}
example = labels[st.selectbox("Example (chosen to show successes and failures)", list(labels))]
st.text_area("Bug report", example["report"], height=220, disabled=True, key=example["id"])

for column, title, key in zip(st.columns(2), ["Word search", "Ranking model"], ["words", "model"]):
    column.subheader(title)
    for rank, f in enumerate(example[key], 1):
        mark = "✅ " if f["correct"] else ""
        column.markdown(f"{mark}{rank}. [`{f['name']}`]({f['link']})  \n{f['path']}:{f['line']}")
st.caption("✅ marks a function changed by the real fix.")
