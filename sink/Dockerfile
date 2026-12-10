FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir confluent-kafka python-dotenv clickhouse-connect
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
COPY common/ /app/common/
COPY sink/ /app/sink/
CMD ["python", "-m", "sink.main"]