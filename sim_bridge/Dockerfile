FROM python:3.11-slim
WORKDIR /app
# SUMO ikili dosyasının ihtiyaç duyduğu, pip paketinin içermediği sistem kütüphaneleri (X11/GL)
RUN apt-get update && apt-get install -y --no-install-recommends \
        libx11-6 libxext6 libxrender1 libice6 libsm6 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir eclipse-sumo traci sumolib confluent-kafka python-dotenv pyyaml
ENV PYTHONPATH=/app SUMO_HOME=/usr/local/lib/python3.11/site-packages/sumo PYTHONUNBUFFERED=1
COPY common/ /app/common/
COPY sim_bridge/ /app/sim_bridge/
CMD ["python", "-m", "sim_bridge.main"]