# Spark'ın Kafka'yı okuyabildiğini görmek için en basit iş: gelen mesajı ekrana yazar.
import os
from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("hello").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
df = (spark.readStream.format("kafka")
      .option("kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP"])
      .option("subscribe", "traffic.raw").option("startingOffsets", "latest").load())
q = df.selectExpr("CAST(value AS STRING) AS json").writeStream.format("console").option("truncate", "false").start()
q.awaitTermination()