FROM python:3.12-slim AS build
WORKDIR /build
COPY apps/api/requirements.lock.txt ./requirements.txt
RUN pip wheel --wheel-dir /wheels -r requirements.txt
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends mosquitto-clients mosquitto && rm -rf /var/lib/apt/lists/* && useradd -m h2t
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
ENV PYTHONPATH=/app
WORKDIR /app
ENV FIRMWARE_RELEASE_DIR=/app/firmware-releases/h2t-smart-pot-c3
COPY firmware/releases /app/firmware-releases
COPY firmware/boards.json /app/firmware-releases/boards.json
COPY apps/api/h2t /app/h2t
COPY apps/api/alembic.ini /app/alembic.ini
COPY apps/api/migrations /app/migrations
COPY apps/worker /app/worker
COPY scripts /app/scripts
COPY tools/device-simulator /app/simulator
USER h2t
CMD ["uvicorn","h2t.main:app","--host","0.0.0.0","--port","8000"]
