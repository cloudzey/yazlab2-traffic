""" traffic.metrics -> eşik kuralları -> traffic.control.
Karar BURADA verilir (Spark'ta değil), uygulamayı sim-bridge yapar."""
import itertools
import time

import yaml

from common.config import get
from common import kafka_io as kio
from decision.logic import JunctionState, decide

RUN_ID = get("RUN_ID", "dev")
T_METRICS = get("TOPIC_METRICS", "traffic.metrics")
T_CTRL = get("TOPIC_CONTROL", "traffic.control")
CFG = yaml.safe_load(open(get("THRESHOLDS_FILE", "config/thresholds.yaml"), encoding="utf-8"))


def main():
    consumer = kio.make_consumer([T_METRICS], group_id=f"decision-{RUN_ID}")
    producer = kio.make_producer()
    states = {}
    ids = itertools.count(1)
    print(f"[decision] hazır, run_id={RUN_ID}, eşikler={CFG}")
    while True:
        m = kio.poll_json(consumer, 1.0)
        if m is None or m.get("run_id") != RUN_ID:
            continue
        st = states.setdefault(m["junction_id"], JunctionState())
        target = decide(st, m, CFG)
        if target:
            msg = {"run_id": RUN_ID, "decision_id": next(ids), "junction_id": m["junction_id"],
                   "target_plan": target, "level": st.level, "window_end": m["window_end"],
                   "reason": f"avg_queue={m['avg_queue']:.1f} avg_waiting={m['avg_waiting']:.1f}",
                   "t_emit_ms": m.get("t_emit_ms"), "t_spark_ms": m.get("t_spark_ms"),
                   "t_decision_ms": kio.now_ms()}
            kio.send_json(producer, T_CTRL, msg, key=m["junction_id"])
            producer.flush(1)
            print(f"[decision] {m['junction_id']} -> {target} ({msg['reason']})")


if __name__ == "__main__":
    main()