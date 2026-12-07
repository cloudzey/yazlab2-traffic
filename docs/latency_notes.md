\# Spark gecikme notları



\- Ölçüm: `t\_spark\_ms - t\_emit\_ms`, bir `traffic.metrics` mesajından (dummy producer, 120 sn).

\- Sonuç: yaklaşık 9256 ms (<saniye> sn).

\- Neden: Spark pencereyi, bitişinden 5 sim-sn (watermark) sonra gelen veriyle kapatıp yazar. Ayrıca her micro-batch yaklaşık 4-5 sn sürüyor (Docker'da `local\[2]`).

\- Sonuç: Spark çıktısı pencere bitişinden birkaç saniye sonra Kafka'da görünür. Bu, uçtan uca gecikmenin bir parçası.

