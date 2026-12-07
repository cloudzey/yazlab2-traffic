
import os

from pyspark.sql import SparkSession, functions as F, types as T
# Kafka'dan gelen ham JSON mesajının sütunları ve veri tipleri.(Spark bunu bilmeden JSON u okuyamaz.)
RAW_SCHEMA = T.StructType([
    T.StructField("run_id", T.StringType()),
    T.StructField("scenario", T.StringType()),
    T.StructField("mode", T.StringType()),
    T.StructField("seed", T.IntegerType()),
    T.StructField("junction_id", T.StringType()),
    T.StructField("sim_time", T.DoubleType()),
    T.StructField("t_emit_ms", T.LongType()),
    T.StructField("active_plan", T.StringType()),
    T.StructField("queue_length", T.IntegerType()),
    T.StructField("waiting_time", T.DoubleType()),
    T.StructField("mean_speed", T.DoubleType()),
    T.StructField("occupancy", T.DoubleType()),
    T.StructField("vehicle_count", T.IntegerType()),
    T.StructField("queue_p0", T.IntegerType()),
    T.StructField("queue_p1", T.IntegerType()),
])


def build_metrics(df, window_s=10, watermark_s=5):
    """df: RAW_SCHEMA'ya uygun sütunlar. Pencere zamanı = simülasyon zamanı (sim_time)."""
    d = df.withColumn("ts", F.expr("timestamp_millis(cast(sim_time * 1000 as long))"))
    #mesajları kavşak başına 10 simülasyon-saniyelik zaman dilimlerine bölüp gruplar.
    agg = (d.withWatermark("ts", f"{watermark_s} seconds")
             .groupBy(F.window("ts", f"{window_s} seconds"), "run_id", "junction_id")
             #penceredeki ortalama kuyruk uzunluğu,kara servisi buna bakacak.
             .agg(F.avg("queue_length").alias("avg_queue"),
                  F.max("queue_length").alias("max_queue"),
                  F.avg("waiting_time").alias("avg_waiting"),
                  F.avg("mean_speed").alias("avg_speed"),
                  F.avg("occupancy").alias("avg_occupancy"),
                  F.avg("queue_p0").alias("avg_queue_p0"),
                  F.avg("queue_p1").alias("avg_queue_p1"),
                  F.max("t_emit_ms").alias("t_emit_ms"),
                  F.count("*").alias("n_records")))
    return agg.select(
        "run_id", "junction_id",
        F.unix_timestamp(F.col("window.start")).alias("window_start"),
        F.unix_timestamp(F.col("window.end")).alias("window_end"),
        "avg_queue", "max_queue", "avg_waiting", "avg_speed", "avg_occupancy",
        "avg_queue_p0", "avg_queue_p1", "t_emit_ms", "n_records",
        F.expr("unix_millis(current_timestamp())").alias("t_spark_ms"))


def main():
    kafka = os.environ["KAFKA_BOOTSTRAP"]
    run_id = os.environ["RUN_ID"]
    t_raw = os.environ.get("TOPIC_RAW", "traffic.raw")
    t_met = os.environ.get("TOPIC_METRICS", "traffic.metrics")
    win = int(os.environ.get("WINDOW_SECONDS", "10"))
    wm = int(os.environ.get("WATERMARK_SECONDS", "5"))

    spark = SparkSession.builder.appName(f"traffic-stream-{run_id}").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    raw = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", kafka).option("subscribe", t_raw)
           .option("startingOffsets", "earliest").option("failOnDataLoss", "false").load())
    #sadece bu denemeye ait mesajları al,önceki denemelerin eski mesajlarını ele
    parsed = (raw.select(F.from_json(F.col("value").cast("string"), RAW_SCHEMA).alias("d")).select("d.*")
                 .filter(F.col("run_id") == run_id))      # önceki koşuların mesajlarını ele

    metrics = build_metrics(parsed, win, wm)
    if os.environ.get("STREAM_OUTPUT", "kafka") == "console":      # öğrenme/deneme modu: sonucu ekrana yaz
        q = (metrics.writeStream.format("console").option("truncate", "false")
             .outputMode("append").trigger(processingTime="1 second").start())
    else:
        out = metrics.select(F.col("junction_id").alias("key"),
                             F.to_json(F.struct(*metrics.columns)).alias("value"))
        q = (out.writeStream.format("kafka")
             .option("kafka.bootstrap.servers", kafka).option("topic", t_met)
             .option("checkpointLocation", f"/tmp/chk/{run_id}")
             .outputMode("append").trigger(processingTime="1 second").start())
    q.awaitTermination()


if __name__ == "__main__":
    main()