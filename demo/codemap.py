"""Upload a project and see which function calls which."""
import sys
from pathlib import Path, PurePath

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from buglocaliser.analysis.codemap import affected, build_map, read_zip


@st.cache_data(max_entries=3, ttl=1800, show_spinner=False)
def analyse(data: bytes):
    return build_map(read_zip(data))


st.title("Code map")
st.write("Upload a Python project as a ZIP to see what calls what, and what a change could affect.")
upload = st.file_uploader("Project ZIP", type="zip")
st.caption("The ZIP is sent to this app’s server. Don’t upload private code or passwords.")
if not upload:
    st.stop()
try:
    with st.spinner("Reading the code…"):
        codemap = analyse(upload.getvalue())
except ValueError as error:
    st.error(str(error))
    st.stop()

functions, edges = codemap["functions"], codemap["edges"]
if not functions:
    st.warning("No functions found.")
    st.stop()
a, b, c = st.columns(3)
a.metric("Python files", codemap["files"])
b.metric("Functions", len(functions))
c.metric("Call links", len(edges))
if codemap["skipped"]:
    st.warning("Could not read: " + ", ".join(codemap["skipped"][:5]))

busiest = sorted(functions, key=lambda n: -sum(b == n for _, b in edges))
name = st.selectbox(
    "Function (most used first)", busiest,
    format_func=lambda n: f"{functions[n]['short']}  ·  {functions[n]['path']}:{functions[n]['line']}",
)
callers = [(x, e) for (x, y), e in edges.items() if y == name]
calls = [(y, e) for (x, y), e in edges.items() if x == name]


def quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def label(n):
    return quote(f"{functions[n]['short']}\n{PurePath(functions[n]['path']).name}")


lines = ["digraph { rankdir=LR; node [shape=box, fontsize=11];"]
shown = {name} | {n for n, _ in callers[:12]} | {n for n, _ in calls[:12]}
for n in shown:
    extra = ", style=filled, fillcolor=\"#ffd27f\"" if n == name else ""
    lines.append(f"{quote(n)} [label={label(n)}{extra}];")
for (x, y), e in edges.items():
    if x in shown and y in shown and name in (x, y):
        lines.append(f"{quote(x)} -> {quote(y)}" + ("" if e["sure"] else " [style=dashed]") + ";")
st.graphviz_chart("\n".join(lines) + "}")
st.caption("Arrows mean “calls”. Solid: traced through the code. Dashed: a guess based on the name.")


def listing(title, items, empty):
    st.subheader(title)
    for n, e in items:
        note = "" if e["sure"] else " (possible)"
        st.write(f"`{functions[n]['short']}` in {functions[n]['path']}, call on line {e['line']}{note}")
    if not items:
        st.write(empty)


listing("Called by", callers, "Nothing found. It may be an entry point, or be called in a way code reading can’t see.")
listing("Calls", calls, "No calls to other functions in this project were found.")

reach = affected(codemap, name)
st.subheader(f"A change here could affect {len(reach)} function{'s' if len(reach) != 1 else ''}")
for n, step in sorted(reach.items(), key=lambda item: item[1])[:25]:
    st.write(f"`{functions[n]['short']}` in {functions[n]['path']} ({step} step{'s' if step > 1 else ''} away)")
st.caption("Based on reading the code up to 3 steps. It can miss links and include wrong ones.")
