FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md openenv.yaml ./
COPY incident_command_center ./incident_command_center
COPY server ./server

RUN python -m pip install --upgrade pip && \
    pip install --no-cache-dir .

ENV HOST=0.0.0.0
ENV PORT=8000

CMD ["python", "-m", "server.app"]
