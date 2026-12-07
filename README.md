# yazlab2-traffic
## Kullanılan sürümler
- Spark 3.5.3 (`apache/spark:3.5.3`)
- Spark-Kafka paketi: `org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3` (Spark ile aynı sürüm olmalı, aksi halde ClassNotFound / NoSuchMethodError hatası alınır)
- Kafka 3.9.0 (`apache/kafka:3.9.0`)
- ClickHouse 24.8, Grafana 11.2.0