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

## Güngör ölçümleri (normal senaryo, seed 1)

| STEP_SLEEP | avg (ms) | p95 (ms) | avg (sim-sn) | p95 (sim-sn) |
|---|---|---|---|---|
| 0.1 | 6824 | 8695 | ~68 | ~87 |
| 0.2 | 7781 | 9809 | ~39 | ~49 |
| 0.3 | 8172 | 10125 | ~27 | ~34 |

Gecikme = `t_spark_ms - t_emit_ms` (window_metrics). sim-sn = ms / (STEP_SLEEP * 1000).
0.2 satırı aynı RUN_ID'ye iki simülasyon yazıldığı bir koşudan geldiği için yaklaşık değerdir.

### Yorum

STEP_SLEEP 0.1'den 0.3'e çıkarken gerçek zamanlı gecikme yalnızca 6,8 sn'den 8,2 sn'ye
çıktı; yani STEP_SLEEP'ten büyük ölçüde bağımsız ve 10 sn'lik pencere ile 5 sn'lik watermark
tarafından belirleniyor. Küçük artış, watermark gecikmesinin (5 sim-sn) gerçek zamanda
STEP_SLEEP ile uzamasıyla açıklanabilir (bu bir hipotezdir, ayrıca doğrulanmadı). Simülasyon
saniyesi cinsinden gecikme ise STEP_SLEEP küçüldükçe belirgin büyüyor (0.1'de ~68 sim-sn,
0.3'te ~27 sim-sn): simülasyon hızlı akarsa karar gelene kadar simülasyonda daha çok zaman
geçiyor ve kararın etkisi gecikiyor. 0.2 hem gerçek zamanlı gecikmeyi (~7,8 sn) hem de
sim-sn gecikmesini (~39 sn) dengeliyor, ayrıca tam simülasyon yaklaşık 6 dakikada bitiyor.
Bu yüzden nihai değer olarak 0.2 öneriyoruz.

## Gecikme zinciri (Gün 6 Blok 3)

Koşu: `lat1`, normal senaryo, seed 1, `CONTROL_MODE=adaptive`, `STEP_SLEEP=0.2`, eşikler test için geçici düşürüldü. 59 karar.
Kaynak: `results/lat1/control_log.csv` ve ClickHouse `control_events` (iki kaynak aynı sonucu veriyor). Sorgular: `docs/queries.sql`.

| Aşama | Ortalama | Min | Max | Pay |
|---|---|---|---|---|
| Spark (`t_spark_ms - t_emit_ms`) | 10 301 ms | 7 348 | 13 722 | %78 |
| Decision (`t_decision_ms - t_spark_ms`) | 2 714 ms | 485 | 5 824 | %21 |
| Apply (`t_applied_ms - t_decision_ms`) | 121 ms | 2 | 252 | %1 |
| **Uçtan uca (e2e)** | **13 136 ms** | 9 104 | 18 608 | p95: 17 016 ms |
| Pencere kapanışı → uygulama (sim-sn) | 56,9 | 39 | 82 | |

**İşlenen kayıt/sn (raw_events, sink zamanına göre):** ortalama 13, en fazla 17 (beklenen ≈ 3 kavşak × 5 sim-adım/sn).

**Yorum:**
- Baskın aşama Spark (%78): pencere (10 sim-sn) kapanmadan ve watermark (5 sim-sn) geçmeden sonuç yazılamaz; üstüne mikro-batch işleme süresi eklenir (ARM64 + Docker'da birkaç sn).
- Decision'daki 2,7 sn karar hesabından değil beklemeden geliyor: Kafka `poll(1.0)` aralığı ve Spark'ın sonuçları toplu yazması.
- Apply neredeyse anlık: sim-bridge her adımda (0,2 sn) kontrol mesajlarına bakıyor.
- `STEP_SLEEP=0.2` ile 1 gerçek sn ≈ 5 sim-sn olduğundan 13 sn'lik gecikme simülasyonda ≈ 57 sim-sn'ye karşılık geliyor; karar, yaklaşık 1 sim-dakika önceki trafiğe göre veriliyor.
