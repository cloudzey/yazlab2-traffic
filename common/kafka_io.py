import json
import os
import time


def now_ms():
    return int(time.time() * 1000)


class DryProducer:
    def __init__(self):
        self.n = 0

    def produce(self, topic, value=None, key=None):
        self.n += 1
        if self.n <= 3 or self.n % 300 == 0:
            print(f"[DRY] #{self.n} -> {topic}: {value.decode()[:200]}")

    def poll(self, t=0):
        return 0

    def flush(self, t=0):
        return 0


class DryConsumer:
    def poll(self, timeout=0.0):
        return None

    def close(self):
        pass


def _dry():
    return os.environ.get("DRY_RUN", "0") == "1"


def make_producer():
    if _dry():
        return DryProducer()
    from confluent_kafka import Producer
    return Producer({"bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"], "linger.ms": 5})


def make_consumer(topics, group_id, offset="earliest"):
    if _dry():
        return DryConsumer()
    from confluent_kafka import Consumer
    c = Consumer({
        "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
        "group.id": group_id,
        "auto.offset.reset": offset,
        "enable.auto.commit": True,
    })
    c.subscribe(topics)
    return c


def send_json(producer, topic, obj, key=None):
    producer.produce(topic, value=json.dumps(obj).encode("utf-8"),
                     key=key.encode("utf-8") if key else None)
    producer.poll(0)


def poll_json(consumer, timeout=0.0):
    """Bir mesaj varsa dict döner, yoksa None."""
    msg = consumer.poll(timeout)
    if msg is None or msg.error():
        return None
    try:
        return json.loads(msg.value().decode("utf-8"))
    except ValueError:
        return None