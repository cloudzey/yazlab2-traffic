# Baseline Notları (sabit zamanlı kontrol)

İlk baseline koşusu: SUMO tek başına (Kafka/Spark olmadan), ağdaki sabit zamanlı sinyal planlarıyla (Plan A).

| Senaryo | Seed | Kontrol | Araç sayısı | Ort. bekleme (sn) | Ort. seyahat süresi (sn) |
|---|---|---|---|---|---|
| normal | 1 | fixed-time | 2249 | 40.5 | 141.4 |

**Koşu komutu:**
`sumo -n sumo/data/net.net.xml -r sumo/routes/normal_s1_bg.rou.xml,sumo/routes/normal_s1_flows.rou.xml --seed 1 --end 1800 --no-step-log true --tripinfo-output results/test_tripinfo.xml --tripinfo-output.write-unfinished true --summary-output results/test_summary.xml`

**Notlar:**
- `background_period: 0.8` (bkz. `docs/scenarios.md`).
- Bekleme süresi = `tripinfo.xml` içindeki `waitingTime` (aracın 0.1 m/s altında kaldığı toplam süre); seyahat süresi = `duration`. Bitmemiş araçlar da dahildir (`--tripinfo-output.write-unfinished true`), böylece kuyrukta kalan araçlar ortalamadan düşmez.
- Ortalama, ağdaki tüm araçlar üzerinden hesaplanmıştır. Adaptive kontrolle karşılaştırma aynı yöntemle yapılacaktır.
- Bu tek seed'li bir ön ölçümdür; final sonuçlar 3 seed (1, 2, 3) ortalamasıyla raporlanacaktır.

## Kavşak kuyrukları (normal, seed 1, fixed, 300. sn sonrası)

`python -m sim_bridge.main` (DRY_RUN=1) çıktısı `junction_metrics.csv` üzerinden:

| Kavşak | Ort. kuyruk (araç) | Maks. kuyruk (araç) |
|---|---|---|
| J2 | 11.9 | 39 |
| J3 | 11.4 | 22 |
| J4 | 2.5 | 8 |

J2 ve J3 hedeflenen 5-15 araç aralığında; J4 normal trafikte daha sakin. `background_period: 0.8` korunmuştur.
