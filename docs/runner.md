# Deney koşucusu (run_experiments.py)

Senaryo × mod × seed kombinasyonlarını tek komutla, sırayla koşturur. Her koşu için RUN_ID,
SCENARIO, CONTROL_MODE, SEED ve SUMO_ROUTES'u ortam değişkeni olarak ayarlar, Spark/decision/sink'i
bu değerlerle yeniden yaratır, Spark'ın hazır olmasını bekler ve sim-bridge'i çalıştırır.
`.env` dosyasını değiştirmez.

## Kullanım

```
python scripts/run_experiments.py
```

Parametresiz çağrı varsayılanları kullanır: 3 senaryo × 2 mod × seed 1-2-3 = **18 final koşusu
(~2,5 saat)**. Tek bir koşu ya da ayar denemesi için parametreleri açıkça ver:

```
python scripts/run_experiments.py --scenarios incident --modes fixed adaptive --seeds 9
```

## Parametreler

| Parametre | Açıklama | Varsayılan |
|---|---|---|
| `--scenarios` | Koşulacak senaryolar | `normal surge incident` |
| `--modes` | Kontrol modları | `fixed adaptive` |
| `--seeds` | Rastgelelik tohumları; fixed ve adaptive aynı seed'de aynı araçları kullanır | `1 2 3` |
| `--warmup` | Spark'ın ayağa kalkması için bekleme (sn) | `45` |
| `--force` | Sonucu olan koşuları da yeniden çalıştırır. Olmadan bitmiş koşular atlanır; yarıda kalan bir seri aynı komutla kaldığı yerden devam eder | kapalı |
| `--net` | SUMO ağ dosyası | yok (`.env`'deki `SUMO_NET`) |
| `--tag` | RUN_ID'ye eklenen ayar turu etiketi (ör. `_r2`); turların sonuçları birbirini ezmez | boş |
## Ortam değişkenleri nasıl geçiyor

Runner her koşu için şu sözlüğü hazırlar: önce sistem ortamı, sonra `.env` değerleri, en son koşuya
özel değerler (RUN_ID, SCENARIO, CONTROL_MODE, SEED, SUMO_ROUTES). Sağdaki soldakini ezer.
Docker Compose bir değişkeni önce kabuk ortamında, sonra `.env` dosyasında arar; kabuktaki değer
öncelikli olduğu için `.env`'de `CONTROL_MODE=fixed` yazsa bile runner `adaptive` verdiğinde container
`adaptive` görür. Böylece `.env` elle değiştirilmez ve kaydetmeyi unutmak gibi hatalar ortadan kalkar.

## Süre

Bir koşu ≈ 8 dk (1800 sim-sn × 0,2 sn + Spark warmup + başlatma). 18 final koşusu
(3 senaryo × 2 mod × 3 seed) ≈ 2,5 saat.

## Dikkat

- Kod (decision, sink, spark, sim-bridge) değiştiyse koşudan önce `docker compose build` ve
  `docker compose build sim-bridge` yapılmalı; aksi halde container eski kodu çalıştırır.
- Komut, Docker Desktop açıkken PowerShell'den çalıştırılmalı.
- Rota dosyaları `sumo/routes/<senaryo>_s<seed>_*.rou.xml` yoksa sim-bridge `SUMO_ROUTES` hatası verir.
- Her koşudan önce runner Kafka topic'lerini silip yeniden oluşturur ve o RUN_ID'nin ClickHouse satırlarını siler. Spark ve consumer'lar Kafka'yı en baştan (earliest) okuyup RUN_ID'ye göre filtrelediği için, aksi halde `--force` ile tekrarlanan bir koşu önceki denemenin mesajlarını da işlerdi. Test: aynı koşu `--force` ile iki kez çalıştırıldığında `raw_events` 5400 satır (10800 değil).