""" Kafka'daki raw / metrics / control_ack mesajlarını ClickHouse'a yazar.
(Spark imajına Python paketi kurma derdi olmasın diye ayrı küçük servis.)"""
import time
from datetime import datetime, timezone

import clickhouse_connect

from common.config import get
from common import kafka_io as kio

RUN_ID = get("RUN_ID", "dev")
T_RAW = get("TOPIC_RAW", "traffic.raw")
T_MET = get("TOPIC_METRICS", "traffic.metrics")
T_ACK = get("TOPIC_ACK", "traffic.control_ack")


def ts(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).replace(tzinfo=None)


def connect():
    for i in range(30):
        try:
            return clickhouse_connect.get_client(
                host=get("CH_HOST", "clickhouse"), port=get("CH_HTTP_PORT", "8123", int),
                username=get("CH_USER", "traffic"), password=get("CH_PASSWORD", "traffic"),
                database=get("CH_DB", "traffic"))
        except Exception as e:  # ClickHouse henüz hazır değil
            print("[sink] ClickHouse bekleniyor...", e)
            time.sleep(2)
    raise RuntimeError("ClickHouse'a bağlanılamadı")


def main():
    ch = connect()
    cons = kio.make_consumer([T_RAW, T_MET, T_ACK], group_id=f"sink-{RUN_ID}")
    buf = {"raw": [], "met": [], "lat": []}
    last = time.time()
    print(f"[sink] hazır, run_id={RUN_ID}")
    while True:
        m = kio.poll_json(cons, 0.5)
        now = kio.now_ms()
        if m is not None and m.get("run_id") == RUN_ID:
            if "queue_length" in m:                      # traffic.raw
                buf["raw"].append([m["run_id"], m["scenario"], m["mode"], m["seed"], m["junction_id"],
                                   m["sim_time"], ts(m["t_emit_ms"]), m["t_emit_ms"], now, m["queue_length"],
                                   m["waiting_time"], m["mean_speed"], m["occupancy"], m["vehicle_count"],
                                   m["active_plan"]])
            elif "avg_queue" in m:                       # traffic.metrics
                buf["met"].append([m["run_id"], m["junction_id"], m["window_start"], m["window_end"],
                                   ts(m["t_spark_ms"]), m["avg_queue"], m["max_queue"], m["avg_waiting"],
                                   m["avg_speed"], m["avg_occupancy"], m["t_emit_ms"], m["t_spark_ms"]])
            elif "t_applied_ms" in m:                    # traffic.control_ack
                buf["lat"].append([m["run_id"], m["decision_id"], m["junction_id"], m["target_plan"],
                                   m["level"], ts(m["t_applied_ms"]), m["window_end"], m["sim_time_applied"],
                                   m["t_emit_ms"], m["t_spark_ms"], m["t_decision_ms"], m["t_applied_ms"],
                                   m["t_applied_ms"] - m["t_emit_ms"]])
        if time.time() - last >= 1.0:
            last = time.time()
            if buf["raw"]:
                ch.insert("raw_events", buf["raw"], column_names=[
                    "run_id", "scenario", "mode", "seed", "junction_id", "sim_time", "ts", "t_emit_ms",
                    "t_sink_ms", "queue_length", "waiting_time", "mean_speed", "occupancy", "vehicle_count",
                    "active_plan"])
            if buf["met"]:
                ch.insert("window_metrics", buf["met"], column_names=[
                    "run_id", "junction_id", "window_start", "window_end", "ts", "avg_queue", "max_queue",
                    "avg_waiting", "avg_speed", "avg_occupancy", "t_emit_ms", "t_spark_ms"])
            if buf["lat"]:
                ch.insert("control_events", buf["lat"], column_names=[
                    "run_id", "decision_id", "junction_id", "target_plan", "level", "ts", "window_end",
                    "sim_time_applied", "t_emit_ms", "t_spark_ms", "t_decision_ms", "t_applied_ms", "e2e_ms"])
            buf = {"raw": [], "met": [], "lat": []}


if __name__ == "__main__":
    main()