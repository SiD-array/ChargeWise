# ChargeWise — run tests in a reproducible Python 3.11 image
FROM python:3.11-slim

WORKDIR /app

# System deps sometimes needed by torch / scipy wheels on slim images
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml README.md LICENSE ./
COPY config ./config
COPY src ./src
COPY tests ./tests
COPY scripts ./scripts

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e .

# Default: run the test suite
CMD ["pytest", "-q"]
