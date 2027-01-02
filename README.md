# Bug Localiser: your software, understood

A local tool that maps a Python project, points out possible problems and ranks the
functions to check for a reported bug. It reads code and never runs it.

![Project overview](docs/img/overview.png)

## Features

- **Overview:** languages, frameworks, dependencies, endpoints, tables and next steps
- **Findings:** possible secrets, risky code, calls inside loops, fragile functions, library advisories
- **Code:** a read-only Monaco editor that opens findings at the line
- **Architecture and impact:** which files call which, and what a change could affect
- **Investigate:** suspects for a traceback or a bug description
- **Changes:** compare findings between two versions
- **Docs and assistant:** a README draft, and questions answered by a local model
- Projects from a ZIP or a public GitHub link

![Code view](docs/img/code.png)
![Architecture map](docs/img/architecture.png)

## How it works

FastAPI and SQLite serve a Next.js frontend. Python's `ast` module builds the function
and call map, Ruff and custom rules produce findings, BM25 and traceback matching rank
suspects, and each project's analysis is cached.

## Evaluation of bug localisation

274 SWE-bench Lite bugs from projects not used in training:

| Method | Top 1 | Top 5 | Top 10 | MRR |
|---|---|---|---|---|
| BM25 word search | 0.182 | 0.361 | 0.434 | 0.265 |
| LightGBM reranker | 0.179 | 0.339 | 0.434 | 0.267 |

The trained reranker did not beat BM25, so the app uses word search and tracebacks.
These figures measure the original benchmark pipeline, not the app's current
filtering or the other features, which have not been evaluated for accuracy.

## Run

Needs Python 3.12 and Node.js.

    python3.12 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    (cd frontend && npm install && npm run build)
    uvicorn buglocaliser.web.server:app

Open http://127.0.0.1:8000. Run the tests with `pytest`.
For the assistant, install Ollama and run `ollama pull qwen2.5-coder:3b`.

## Limitations

- Results are suggestions; static analysis misses things and raises false alarms.
- Call links and endpoints are detected from common patterns, in Python only.
- No user accounts: run it on your own machine, not as a public server.
- The Docker files belong to an earlier version of the app.
