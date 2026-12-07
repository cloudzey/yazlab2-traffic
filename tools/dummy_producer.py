"""Sahte trafik verisi üretir (SUMO olmadan boru hattını denemek için).
Kullanım:   python tools/dummy_producer.py            # sakin trafik
            python tools/dummy_producer.py --high 60   # 60. sim-sn'den sonra J1'de yoğunluk
Her sim-saniye için her kavşağa 1 mesaj yollar; schema.md'deki traffic.raw formatıyla aynıdır."""
import argparse
import random
import sys
import time

sys.path.insert(0, ".")
from common import kafka_io as kio  # noqa: E402
from common.config import get  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--high", type=int, default=None, help="bu sim-sn'den sonra J1 yoğun olsun")
ap.add_argument("--seconds", type=int, default=600)
ap.add_argument("--sleep", type=float, default=0.2)
a = ap.parse_args()

run_id = get("RUN_ID", "dev")
topic = get("TOPIC_RAW", "traffic.raw")
prod = kio.make_producer()
for t in range(1, a.seconds + 1):
    for j in ("J1", "J2", "J3"):
        busy = a.high is not None and j == "J1" and t >= a.high
        q = random.randint(12, 18) if busy else random.randint(0, 5)
        msg = {"run_id": run_id, "scenario": "dummy", "mode": "adaptive", "seed": 1, "junction_id": j,
               "sim_time": float(t), "t_emit_ms": kio.now_ms(), "active_plan": "A",
               "queue_length": q, "waiting_time": q * 2.0, "mean_speed": 3.0 if busy else 9.0,
               "occupancy": 0.4 if busy else 0.1, "vehicle_count": q + 3,
               "queue_p0": q // 2 + 1, "queue_p1": q // 3}
        kio.send_json(prod, topic, msg, key=j)
    time.sleep(a.sleep)
prod.flush(5)
print("bitti")