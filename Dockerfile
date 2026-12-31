FROM python:3.12-slim

# git reads old code; libgomp1 is needed by LightGBM.
RUN apt-get update && apt-get install -y --no-install-recommends git libgomp1 \
    && rm -rf /var/lib/apt/lists/*
RUN git config --system --add safe.directory '*'

WORKDIR /app
# Only what the running app needs. Training libraries are left out to keep it small.
RUN pip install --no-cache-dir numpy pandas lightgbm fastapi uvicorn streamlit

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .
COPY ui ./ui
COPY results ./results

CMD ["uvicorn", "buglocaliser.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
