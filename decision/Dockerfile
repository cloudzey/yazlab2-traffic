FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir confluent-kafka python-dotenv pyyaml
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
COPY common/ /app/common/
COPY decision/ /app/decision/
CMD ["python", "-m", "decision.main"]