# Bug Localiser

**Live demo:** https://bug-localiser-dhwani.streamlit.app

Ranks the Python functions most likely to need fixing for a bug report.

## How it works

BM25 word search shortlists 100 functions. A LightGBM LambdaRank model reorders
them using search score, position, name and path matches, error traces and length.

## Results

### Final test: 274 SWE-bench Lite bugs from projects not used in training

| Method | Top 1 | Top 5 | Top 10 | MRR |
|---|---|---|---|---|
| BM25 word search | 0.182 | 0.361 | 0.434 | 0.265 |
| LightGBM ranker | 0.179 | 0.339 | 0.434 | 0.267 |

The ranker did not beat BM25. The 95% interval for its change in top 5 is
-0.062 to 0.018.

### Validation: 37 bugs, used to compare methods

| Method | Top 1 | Top 5 | MRR |
|---|---|---|---|
| BM25 word search | 0.405 | 0.676 | 0.501 |
| UniXcoder (not fine-tuned) | 0.189 | 0.351 | 0.269 |
| BM25 + UniXcoder | 0.243 | 0.405 | 0.351 |
| LightGBM ranker | 0.432 | 0.649 | 0.530 |

## Limitations

- Scores were measured before a parser fix (decorators are now read, and `django/test`
  style packages are no longer skipped), so current results may differ slightly.

- Test scores are far lower than validation: the small validation set was optimistic.
- The ranker was trained on only 98 bugs.
- 26 of 300 test bugs had no function-level answer and were not scored.
- A bug counts as found if any one changed function is ranked high enough.
- Python only. It suggests where to look and does not fix bugs.

## Run

    python3.12 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    streamlit run ui/app.py

To rebuild the data or rerun experiments: `pip install -e ".[experiments]"`

The dashboard needs the labelled data, built with `scripts/build_records.py`
and then `scripts/label_all.py`. On macOS, LightGBM also needs `brew install libomp`.

With Docker: `docker compose up --build`
