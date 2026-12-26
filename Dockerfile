FROM python:3.14.4-slim AS api
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN grep -E '^(starlette|uvicorn|pydantic|httpx2)==' requirements.txt > service.txt && \
    pip install --no-cache-dir --only-binary=:all: -r service.txt && pip check && \
    mkdir -p data/private && chown 10001:10001 data/private
COPY src/serving/ src/serving/
COPY prototypes/editorial.html prototypes/
COPY scripts/compose_api.py scripts/demo_review.py scripts/smoke_compose.py scripts/
USER 10001:10001
CMD ["python","-m","uvicorn","scripts.compose_api:application","--factory","--host","0.0.0.0","--port","8000","--no-access-log"]

FROM python:3.12-slim AS registry
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 DO_NOT_TRACK=1
COPY requirements-ranking.txt requirements-tracking.txt requirements-monitoring.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && \
    pip install --no-cache-dir -r requirements-tracking.txt -r requirements-monitoring.txt psycopg2-binary==2.9.10 && \
    pip check && mkdir -p data/synthetic_tracking && chown 10001:10001 data/synthetic_tracking
COPY scripts/compose_registry.py scripts/check_synthetic_training.py scripts/monitor_synthetic.py \
     scripts/synthetic_handoff.py scripts/synthetic_rollback.py scripts/track_synthetic.py \
     scripts/xente_policy.py scripts/xente_quality.py scripts/xente_ranking.py scripts/audit_integrity.py \
     scripts/check_policy_design.py scripts/policy_queue.py scripts/split_feasibility.py scripts/
USER 10001:10001
CMD ["python","-m","scripts.compose_registry","serve"]
