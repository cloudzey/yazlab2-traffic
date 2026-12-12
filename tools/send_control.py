"""Elle kontrol mesajı yollar: karar servisi olmadan sim-bridge'in plan değiştirdiğini denemek için.
Kullanım:   python tools/send_control.py --junction B1 --plan B --run-id dev"""
import argparse
import sys

sys.path.insert(0, ".")
from common import kafka_io as kio  # noqa: E402
from common.config import get  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--junction", required=True)
ap.add_argument("--plan", required=True, choices=["A", "B", "C"])
ap.add_argument("--run-id", default=get("RUN_ID", "dev"))
a = ap.parse_args()

now = kio.now_ms()
msg = {"run_id": a.run_id, "decision_id": now % 100000, "junction_id": a.junction, "target_plan": a.plan,
       "level": "manual", "window_end": 0.0, "reason": "elle gönderildi",
       "t_emit_ms": now, "t_spark_ms": now, "t_decision_ms": now}
p = kio.make_producer()
kio.send_json(p, get("TOPIC_CONTROL", "traffic.control"), msg, key=a.junction)
p.flush(5)
print("gönderildi:", msg)
