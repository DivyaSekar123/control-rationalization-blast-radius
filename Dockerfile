FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml Makefile ./
COPY src/ src/
COPY configs/ configs/
COPY data/ data/
COPY scripts/ scripts/
COPY experiments/ experiments/
COPY tools/ tools/
COPY tests/ tests/
COPY docs/ docs/
COPY README.md CHANGELOG.md LICENSE ./

ENV PYTHONPATH=/app/src
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python3", "-m", "control_blast_radius.cli"]
CMD ["audit", "--compare"]
