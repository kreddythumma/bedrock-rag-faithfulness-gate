FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY pyproject.toml Makefile ./
COPY config ./config
COPY contracts ./contracts
COPY src ./src
COPY tests ./tests
COPY experiments ./experiments
COPY tools ./tools
COPY scripts ./scripts
COPY docs ./docs
COPY README.md CHANGELOG.md LICENSE ./

RUN chmod +x scripts/verify.sh

ENTRYPOINT ["python3", "-m", "bedrock_rag_faithfulness_gate.cli"]
CMD ["compare", "--format", "table"]
