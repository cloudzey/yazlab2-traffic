-- Docker açılışında otomatik çalışır (/docker-entrypoint-initdb.d).
CREATE DATABASE IF NOT EXISTS traffic;

CREATE TABLE IF NOT EXISTS traffic.raw_events
(
    run_id        String,
    scenario      String,
    mode          String,
    seed          UInt16,
    junction_id   String,
    sim_time      Float64,
    ts            DateTime64(3),      -- gerçek (duvar saati) emit zamanı, Grafana bunu kullanır
    t_emit_ms     UInt64,
    t_sink_ms     UInt64,
    queue_length  UInt32,
    waiting_time  Float64,
    mean_speed    Float64,
    occupancy     Float64,
    vehicle_count UInt32,
    active_plan   String
)
ENGINE = MergeTree
ORDER BY (run_id, junction_id, sim_time);

CREATE TABLE IF NOT EXISTS traffic.window_metrics
(
    run_id        String,
    junction_id   String,
    window_start  Float64,
    window_end    Float64,
    ts            DateTime64(3),
    avg_queue     Float64,
    max_queue     Float64,
    avg_waiting   Float64,
    avg_speed     Float64,
    avg_occupancy Float64,
    t_emit_ms     UInt64,
    t_spark_ms    UInt64
)
ENGINE = MergeTree
ORDER BY (run_id, junction_id, window_end);

CREATE TABLE IF NOT EXISTS traffic.control_events
(
    run_id           String,
    decision_id      UInt32,
    junction_id      String,
    target_plan      String,
    level            String,
    ts               DateTime64(3),
    window_end       Float64,
    sim_time_applied Float64,
    t_emit_ms        UInt64,
    t_spark_ms       UInt64,
    t_decision_ms    UInt64,
    t_applied_ms     UInt64,
    e2e_ms           Int64            -- t_applied_ms - t_emit_ms (uçtan uca gecikme)
)
ENGINE = MergeTree
ORDER BY (run_id, ts);
