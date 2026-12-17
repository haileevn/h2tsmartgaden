FROM python:3.12-slim AS build
WORKDIR /build
COPY apps/telegram-bot/requirements.lock.txt ./requirements.txt
RUN pip wheel --wheel-dir /wheels -r requirements.txt
FROM python:3.12-slim
RUN useradd -m h2t
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
WORKDIR /app
ENV PYTHONPATH=/app
COPY apps/api/h2t /app/h2t
COPY apps/telegram-bot/main.py /app/main.py
USER h2t
CMD ["python","main.py"]
