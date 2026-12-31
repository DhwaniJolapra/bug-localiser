# Bug Localiser

Ranks the Python functions most likely to need fixing for a bug report.

## How it works

BM25 word search shortlists 100 functions. A LightGBM LambdaRank model reorders
them using search score, position, name and path matches, error traces and length.

## Results

37 validation bugs from 3 projects not used in training (98 training bugs).

| Method | Top 1 | Top 5 | MRR |
|---|---|---|---|
| BM25 word search | 0.405 | 0.676 | 0.501 |
| UniXcoder (not fine-tuned) | 0.189 | 0.351 | 0.269 |
| BM25 + UniXcoder | 0.243 | 0.405 | 0.351 |
| LightGBM ranker | 0.432 | 0.649 | 0.530 |

The ranker is not shown to be better than BM25: the 95% interval for its change
in top 5 is -0.108 to 0.054.

## Limitations

- Small validation set, and it was used to compare methods. No final test yet.
- A bug counts as found if any one changed function is ranked high enough.
- For 16% of bugs no correct function reached the top 100.
- Python only. It suggests where to look and does not fix bugs.

## Run

    python3.12 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    streamlit run ui/app.py

The dashboard needs the labelled data, built with `scripts/build_records.py`
and then `scripts/label_all.py`. On macOS, LightGBM also needs `brew install libomp`.
