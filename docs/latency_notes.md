\# Spark gecikme notları



\- Ölçüm: `t\_spark\_ms - t\_emit\_ms`, bir `traffic.metrics` mesajından (dummy producer, 120 sn).

\- Sonuç: yaklaşık 9256 ms (<saniye> sn).

\- Neden: Spark pencereyi, bitişinden 5 sim-sn (watermark) sonra gelen veriyle kapatıp yazar. Ayrıca her micro-batch yaklaşık 4-5 sn sürüyor (Docker'da `local\[2]`).

\- Sonuç: Spark çıktısı pencere bitişinden birkaç saniye sonra Kafka'da görünür. Bu, uçtan uca gecikmenin bir parçası.


## STEP_SLEEP denemesi (Zeynep, sim_end=300, normal senaryo)

| STEP_SLEEP (sn) | Gerçek süre (300 sim-sn) | Spark gecikmesi ort. (ms) | p95 (ms) | Ort. gecikme (sim-sn) | Pencere |
|---|---|---|---|---|---|
| 0.05 | 20.1 s | 9004 | 11616 | ~180 | 87 |
| 0.1 | 35.5 s | 9223 | 11823 | ~92 | 87 |
| 0.2 | 66.1 s | 9982 | 12903 | ~50 | 87 |

Gecikme = `window_metrics` tablosunda `t_spark_ms - t_emit_ms`. Sim-sn karşılığı = ortalama gecikme / STEP_SLEEP.

**Yorum:** Gerçek zamanlı gecikme STEP_SLEEP'ten büyük ölçüde bağımsızdır (~9-10 sn) ve çoğunlukla Spark mikro-batch işleme süresinden (bu makinede batch başına ~6 sn) kaynaklanır. Simülasyon zamanı cinsinden gecikme ise STEP_SLEEP küçüldükçe büyür: 1 sim-saniyesi daha kısa gerçek zamana sığdığından, aynı gerçek gecikme daha fazla sim-saniyesine karşılık gelir. 0.05 ile karar ~3 sim-dakika gecikmeyle gelir ve trafik durumu çoktan değişmiş olur; 0.2 ile ~50 sim-sn olur. Final koşular için STEP_SLEEP = 0.2 önerilir (koşu başına ~7 dk, 18 koşu ~2 sa 15 dk).
