FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv/revenueos
COPY apps/api/pyproject.toml ./
RUN pip install --upgrade pip && pip install '.[postgres,worker]'
COPY apps/worker ./apps/worker
CMD ["celery", "-A", "apps.worker.celery_app.celery_app", "worker", "--loglevel=INFO", "--concurrency=2"]
