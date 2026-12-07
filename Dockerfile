# ChargeWise — reproducible Python 3.11 image; default CMD runs tests
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml README.md LICENSE ./
COPY config ./config
COPY src ./src
COPY tests ./tests
COPY scripts ./scripts
COPY results ./results
COPY docs ./docs

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e ".[dev]"

CMD ["pytest", "-q"]
