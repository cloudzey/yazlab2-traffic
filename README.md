# yazlab2-traffic
## Kullanılan sürümler
- Spark 3.5.3 (`apache/spark:3.5.3`)
- Spark-Kafka paketi: `org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3` (Spark ile aynı sürüm olmalı, aksi halde ClassNotFound / NoSuchMethodError hatası alınır)
- Kafka 3.9.0 (`apache/kafka:3.9.0`)
- ClickHouse 24.8, Grafana 11.2.0
## Çalıştırma

Gereksinimler: Docker Desktop (çalışır durumda), Python 3.13, Git. Komutlar PowerShell içindir.

1. **Ortam dosyasını hazırla:** `Copy-Item .env.example .env`. İçindeki `TLS_IDS`, haritadaki 3 trafik ışığı kavşağıdır; haritayı değiştirmediysen dokunma. `DRY_RUN` değişkenini `.env` içine **yazma**.
2. **Python ortamını kur:** `py -3.13 -m venv .venv`, sonra `.\.venv\Scripts\Activate.ps1` ve `pip install confluent-kafka python-dotenv pyyaml eclipse-sumo traci sumolib pytest`. numpy pandas matplotlib.
3. **Altyapıyı başlat:** `docker compose up -d kafka kafka-init kafka-ui clickhouse grafana`. Kafka, Kafka UI (http://localhost:8080), ClickHouse ve Grafana (http://localhost:3000, admin/admin) kalkar; `kafka-init` topic'leri açıp kapanır (`exited (0)` normaldir).
4. **İmajları derle:** `docker compose build`. Spark dışındaki servislerin (decision, sink, sim-bridge) Docker imajlarını hazırlar.
5. **Trafik rotalarını üret:** `python scripts/gen_routes.py --net sumo/data/net.net.xml --scenario normal --seed 1 --out sumo/routes`. Seçilen senaryo için SUMO route dosyalarını `sumo/routes/` altına yazar (git'e girmez, her makinede üretilir).
6. **Yeni koşu başlat:** `python scripts/new_run.py dev`. Yeni bir `RUN_ID` üretip `.env`'ye yazar, Spark, decision ve sink'i bu RUN_ID ile yeniden başlatır. Spark'ın hazır olması için yaklaşık 45 sn bekle. Her yeni deneme için bu adımı tekrarla.
7. **Simülasyonu çalıştır:** `docker compose run --rm sim-bridge`. SUMO'yu başlatır, verileri Kafka'ya gönderir ve karar servisinin planlarını uygular. Sonunda `bitti: 5400 raw mesaj` yazar (`STEP_SLEEP=0.2` ile yaklaşık 6 dk).
8. **Sonucu izle:** `docker compose logs -f spark decision sink` ile servis loglarını izle; Grafana'da `Traffic` dashboard'unda kuyruk grafiğini, Kafka UI'da topic mesajlarını gör. ClickHouse sayımı için: `docker compose exec clickhouse clickhouse-client --user traffic --password traffic -q "SELECT count() FROM traffic.raw_events WHERE run_id='<RUN_ID>'"`.
9. **Durdur:** `docker compose down` (veriler silinmez).

Testler: `pytest` (karar mantığı testleri).
Sonuç analizi: `python analysis/parse_results.py results/` (fixed/adaptive karşılaştırma tablosu; numpy, pandas, matplotlib gerekir).
**Önemli:** `decision`, `sink`, `spark_job` veya `sim_bridge` kodu değiştiğinde (ör. bir PR merge'ünden
sonra) koşudan önce imajları yeniden derle: `docker compose build` ve `docker compose build sim-bridge`.
Kod imajın içine kopyalandığı için derlenmeden yapılan koşular eski kodu çalıştırır.
sim-bridge `sim` profilinde olduğu için `docker compose build` onu atlar; ayrıca derlenmesi gerekir.