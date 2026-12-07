# ChargeWise — reproducible Python 3.11 image; default CMD runs tests
FROM python:3.11-slim

WORKDIR /app

ENV PIP_DEFAULT_TIMEOUT=100 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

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

# CPU torch is far smaller than the default CUDA wheel and avoids CI/download timeouts.
RUN pip install --upgrade pip \
    && pip install --no-cache-dir torch==2.4.1 --index-url https://download.pytorch.org/whl/cpu \
    && grep -v '^torch==' requirements.txt > /tmp/requirements-notorch.txt \
    && pip install --no-cache-dir -r /tmp/requirements-notorch.txt \
    && pip install --no-cache-dir -e ".[dev]"

CMD ["pytest", "-q"]
