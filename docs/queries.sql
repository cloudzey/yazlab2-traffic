-- Aşama aşama gecikme (bir koşu için; run_id'yi değiştir)
SELECT
  round(avg(t_spark_ms    - t_emit_ms))     AS spark_ms,
  round(avg(t_decision_ms - t_spark_ms))    AS decision_ms,
  round(avg(t_applied_ms  - t_decision_ms)) AS apply_ms,
  round(avg(e2e_ms))                        AS e2e_avg_ms,
  round(quantile(0.95)(e2e_ms))             AS e2e_p95_ms,
  count()                                   AS n
FROM traffic.control_events
WHERE run_id = 'lat1';

-- İşlenen kayıt/saniye (sistem metriği)
SELECT round(avg(n)) AS avg_records_per_s, max(n) AS max_records_per_s
FROM (
  SELECT intDiv(t_sink_ms, 1000) AS s, count() AS n
  FROM traffic.raw_events
  WHERE run_id = 'lat1'
  GROUP BY s
);