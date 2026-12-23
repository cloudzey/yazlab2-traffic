# yazlab2-traffic
# Gerçek Zamanlı Büyük Veri Tabanlı Adaptif Trafik Sinyal Kontrol Sistemi

**Zeynep Güngör, Zeynep Bulut** · Bilişim Sistemleri Mühendisliği, Kocaeli Üniversitesi
Yazılım Geliştirme Laboratuvarı I — Proje II

## 1. Problem Tanımı ve Amaç

Kentsel kavşaklarda yaygın olarak kullanılan sabit zamanlı sinyal planları, yeşil süreleri önceden belirlenmiş bir döngü içinde dağıtır ve anlık trafik durumunu dikkate almaz. Bir yönde ani talep artışı, bir yolda kapasite kaybı ya da yan yoldan yoğun katılım gibi durumlarda plan değişmediğinden kuyruklar uzar; birbirine yakın kavşaklarda bu etki zincirleme olarak büyür.

Bu projede, bağlantılı kavşaklardan elde edilen trafik verisini yakın gerçek zamanlı olarak işleyen ve yoğunluk belirli eşikleri aştığında önceden tanımlanmış sinyal planlarından uygun olanı otomatik olarak devreye alan bir prototip sistem geliştirilmiştir. Karar mekanizması makine öğrenmesi kullanmaz; kuyruk uzunluğu ve bekleme süresi gibi ölçülebilir göstergelere dayanan, açıklanabilir eşik kurallarıyla çalışır.

Projenin iki amacı vardır:

1. Eşik tabanlı adaptif kontrolün, aynı trafik talebi altında sabit zamanlı kontrole kıyasla bekleme süresi, kuyruk uzunluğu, seyahat süresi ve tamamlanan yolculuk sayısı üzerindeki etkisini ölçmek.
2. SUMO, Apache Kafka, Spark Structured Streaming, ClickHouse ve Grafana bileşenlerinden oluşan veri işleme hattının ölçümden sinyal değişikliğine kadar oluşturduğu gecikmeyi ve bu gecikmenin hangi aşamada ortaya çıktığını belirlemek.

## 2. Çalışma Alanı ve Yol Ağı

### 2.1 Konum

Simülasyon alanı olarak İzmit'te (Kocaeli) Gazi Mustafa Kemal Bulvarı'nın Mehmet Ali Paşa ile Yenişehir arasında kalan kesimi seçilmiştir (merkez 40,7678 K, 29,9545 D; yaklaşık 1,8 km × 0,8 km). Bu kesimde aynı ana arter üzerinde art arda dizilmiş sinyalize kavşaklar bulunur ve kavşaklar arası mesafe 200–450 m'dir. Bu yakınlık nedeniyle bir kavşakta oluşan kuyruk komşu kavşağın akışını doğrudan etkiler. Bulvarın Adnan Menderes Bulvarı gibi yan arterlerden katılım alması, ani talep ve yan yoldan katılım senaryolarının kurgulanmasına elverişlidir. Karmaşık geometriye sahip büyük kavşaklar (Kandıra Yolu kesişimi, D100 bağlantıları) ağın sade tutulması için alan dışında bırakılmıştır.

### 2.2 Veri kaynağı ve ağın oluşturulması

Yol geometrisi [OpenStreetMap](https://www.openstreetmap.org)'ten (ODbL lisansı) alınmış (`sumo/data/map.osm`) ve SUMO'nun `netconvert` aracıyla simülasyon ağına (`sumo/data/net.net.xml`) dönüştürülmüştür.

| Seçenek | Amaç |
|---|---|
| `--junctions.join`, `--tls.join` | Refüjlü bulvarda iki yönün düğümlerini tek kavşak ve tek sinyal kontrolcüsünde birleştirmek |
| `--tls.guess-signals`, `--tls.default-type static` | Trafik ışıklarını tanımak, sabit zamanlı plan üretmek |
| `--keep-edges.by-vclass passenger`, `--remove-edges.isolated` | Yalnızca otomobil yollarını tutmak, bağlantısız parçaları kaldırmak |
| `--geometry.remove`, `--no-turnarounds.tls` | Geometriyi sadeleştirmek, ışıklı kavşaklarda U dönüşünü kapatmak |

### 2.3 Kontrol edilen kavşaklar

Bulvar üzerinde art arda yer alan üç sinyalize kavşak seçilmiştir. Üçünde de faz yapısı aynıdır: faz 0 bulvar yeşil, faz 1 sarı, faz 2 yan yol yeşil, faz 3 sarı. `netconvert`'in ürettiği bu sabit plan, deneylerde sabit zamanlı kontrolün temelidir (Plan A). Ağın batı ucundaki üç kollu sinyalize kavşak kontrol dışında bırakılmıştır.

| Kavşak | Konum | Çevrim | Faz süreleri (sn) |
|---|---|---|---|
| J2 | Mehmet Ali Paşa, bulvar × yan sokaklar | 90 sn | 39 / 6 / 39 / 6 |
| J3 | Bulvar × Adnan Menderes Bulvarı | 90 sn | 39 / 6 / 39 / 6 |
| J4 | Yenişehir, bulvar × yan sokaklar | 90 sn | 42 / 3 / 42 / 3 |

![Çalışma koridoru](figures/koridor.png)

*Şekil 1. Çalışma koridoru (sumo-gui ekran görüntüsü): kontrol edilen kavşaklar J2, J3, J4 ve senaryo olaylarının konumu. J2–J3 arası ≈ 200 m, J3–J4 arası ≈ 420 m.*

## 3. Trafik Talebi ve Senaryolar

### 3.1 Talebin üretilmesi

Gerçek trafik sayım verisi kullanılmamış, talep tekrarlanabilir olması için sentetik olarak üretilmiştir. `scripts/gen_routes.py` her senaryo ve tohum (seed) için iki rota dosyası üretir:

- **Arka plan trafiği** (`<senaryo>_s<seed>_bg.rou.xml`): SUMO'nun `randomTrips` aracıyla ağ genelinde rastgele başlangıç–bitiş noktaları arasında her 0,8 saniyede bir araç (≈ 4500 araç/saat).
- **Senaryo akışları** (`<senaryo>_s<seed>_flows.rou.xml`): senaryoya özgü, belirli bir kaynaktan belirli bir hedefe, belirli zaman aralığında tanımlı akışlar.

Aynı tohum her seferinde aynı araçları üretir. Sabit zamanlı ve adaptif koşular aynı rota dosyalarını kullandığından iki yöntem birebir aynı talep altında karşılaştırılır. Tüm senaryolar 1800 simülasyon saniyesi (30 dk) sürer. Parametreler `config/scenarios.yaml` dosyasındadır.

### 3.2 Senaryolar

- **Normal:** Yalnızca arka plan trafiği; referans durum.
- **Ani talep (surge):** 300–900. saniyeler arasında bulvar boyunca batıdan doğuya saatte 1100 araçlık ek akış. Mesai çıkışı ya da etkinlik sonrasında tek yönde oluşan yığılmayı temsil eder; 10 dakikada yaklaşık 184 ek araç bulvar fazlarına yük bindirir.
- **Kaza (incident):** J2 ile J3 arasındaki bulvar kesiminde (`193786250#8`) 600–1200. saniyeler arasında azami hız 2 m/s'ye düşürülür (normalde ≈ 14 m/s). Yol kapanmaz, araçlar yavaşça geçer; şerit kapanmasından kaynaklanan kapasite kaybını temsil eder. Ayrıca 400–1000. saniyeler arasında Adnan Menderes Bulvarı'ndan saatte 500 araçlık katılım vardır.

| Senaryo | Olay | Zaman (sn) | Ek talep | Beklenen etki |
|---|---|---|---|---|
| Normal | — | — | — | — |
| Ani talep | Bulvarda batı→doğu ek akış | 300–900 | 1100 araç/sa | J2–J4 bulvar fazı |
| Kaza | Bulvarda hız 2 m/s | 600–1200 | — | J2 |
| | Adnan Menderes'ten katılım | 400–1000 | 500 araç/sa | J3 yan yol fazı |

Sabit zamanlı ön denemede kaza senaryosu J2'deki ortalama kuyruğu kaza süresince yaklaşık iki katına çıkarmış, kuyruk kaza bittikten sonra da azalmamıştır. J4 kazanın akış yönünde olmadığından etkilenmemiştir.

## 4. Sistem Mimarisi

![Sistem mimarisi](figures/mimari.png)

*Şekil 2. Sistem mimarisi ve veri akışı. Kesikli ok, sim-bridge'in kontrol komutunu uyguladığını bildiren onay mesajını (traffic.control_ack) gösterir.*

Sistem, Docker Compose ile birlikte başlatılan bağımsız servislerden oluşur. Analiz ve kontrol katmanları ayrıdır: Spark yalnızca gösterge hesaplar, sinyal kararları ayrı bir karar servisinde verilir. Servisler birbirleriyle yalnızca Kafka konuları üzerinden haberleşir.

| Topic | Üreten | Tüketen | İçerik |
|---|---|---|---|
| `traffic.raw` | sim-bridge | Spark, sink | Kavşak başına saniyelik ölçümler |
| `traffic.metrics` | Spark | karar servisi, sink | 10 sn pencere göstergeleri |
| `traffic.control` | karar servisi | sim-bridge | Kavşak ve hedef plan |
| `traffic.control_ack` | sim-bridge | sink | Uygulanan karar ve zaman damgaları |

- **sim-bridge** (`sim_bridge/`): SUMO'yu TraCI ile adım adım çalıştırır. Her simülasyon saniyesinde her kavşak için kuyruk, bekleme, hız, doluluk, araç sayısı, faz bazında kuyruk ve aktif planı `traffic.raw`'a yazar. Adaptif modda `traffic.control`'ü dinler, planı TraCI ile uygular ve `traffic.control_ack` yayınlar. Sabit modda kontrol mesajlarını yok sayar, böylece iki modda hattın yükü aynı kalır. Geçersiz bir kontrol mesajı simülasyonu durdurmaz, uyarı olarak atlanır.
- **Spark Structured Streaming** (`spark_job/`): Her kavşak için 10 saniyelik simülasyon zamanı pencerelerinde ortalama/en yüksek kuyruk, ortalama bekleme, hız, doluluk ve faz bazında kuyruk hesaplar. Geç gelen kayıtlar için 5 saniyelik watermark kullanır.
- **Karar servisi** (`decision/`): Pencere göstergelerine eşik kurallarını uygular (Bölüm 5).
- **sink** (`sink/`): Dört topic'i ClickHouse'taki `raw_events`, `window_metrics` ve `control_events` tablolarına saniyede bir toplu yazar.
- **Grafana** (`grafana/`): Üç kavşağın anlık kuyruk ve beklemesi, seçili plan, pencere ortalamaları, kontrol zaman çizelgesi, uçtan uca gecikme ve kayıt/sn panelleri. Dashboard otomatik yüklenir.

**Yapılandırma ve tekrarlanabilirlik:** Kafka adresi, topic adları, kavşak kimlikleri, eşikler ve senaryolar kod içine gömülmemiştir; `.env`, `config/thresholds.yaml` ve `config/scenarios.yaml`'dan okunur. Her koşu benzersiz bir `RUN_ID` ile çalışır; servisler yalnızca kendi koşularının mesajlarını işler. Deney koşucusu (`scripts/run_experiments.py`, bkz. `docs/runner.md`) her koşu için senaryo, mod ve tohumu ortam değişkeni olarak vererek servisleri yeniden başlatır; Docker Compose kabuktaki değişkeni `.env`'dekine tercih ettiğinden koşular elle yapılandırma gerekmeden sırayla yürür. Mesajlara her aşamada eklenen zaman damgaları (ölçüm, pencere, karar, uygulama), uçtan uca gecikmenin aşamalara ayrılarak ölçülmesini sağlar.

## 5. Eşik Tabanlı Karar Mantığı

### 5.1 Yoğunluk seviyeleri ve hysteresis

Karar servisi her kavşak ve her 10 sn'lik pencere için ortalama kuyruk `q` (araç) ve ortalama bekleme `w` (sn) değerlerine bakar. Her kavşak **düşük**, **orta** ya da **yüksek** seviyededir. Yüksek seviyeye girmek ve çıkmak için farklı eşikler kullanılır (hysteresis); böylece göstergeler tek bir eşik etrafında dalgalandığında seviye sürekli değişmez.

- **Yüksek seviyeye giriş:** `q ≥ q_gir` **veya** `w ≥ w_gir`
- **Yüksek seviyeden çıkış:** `q ≤ q_çık` **ve** `w ≤ w_çık`; çıkıştan sonra seviye düşük ya da orta olur
- **Düşük seviye:** `q ≤ q_düş` **ve** `w ≤ w_düş`
- Diğer tüm durumlar **orta** seviyedir

| Parametre | v1 (başlangıç) | v2 (final) | Anlam |
|---|---|---|---|
| `q_gir` / `w_gir` | 10 / 20 | **19 / 30** | Yüksek seviyeye giriş (araç / sn) |
| `q_çık` / `w_çık` | 6 / 12 | **12 / 20** | Yüksek seviyeden çıkış |
| `q_düş` / `w_düş` | 3 / 8 | **11 / 12** | Düşük seviye |
| `N` (`consecutive_windows`) | 3 | 3 | Plan değişimi için ardışık yüksek pencere sayısı |
| `T_min` (`min_control_interval`) | 60 | 60 | Aynı kavşakta iki plan değişimi arası en kısa süre (sim-sn) |

Final değerler `config/thresholds.yaml` dosyasında, `thresholds-v2` etiketiyle dondurulmuştur.

### 5.2 Sinyal planları

Plan B bulvar yeşilini 12 sn uzatıp yan yolunkini aynı miktarda kısaltır; Plan C tersini yapar. Sarı süreler ve 90 sn'lik çevrim tüm planlarda korunur (`sumo/tls/plans.add.xml`). Çevrimin sabit tutulması, adaptif kontrolün kazancının çevrimin uzamasından değil, yeşilin yönler arasında yeniden dağıtılmasından gelmesini güvence altına alır.

| Plan | Öncelik | J2, J3 (sn) | J4 (sn) |
|---|---|---|---|
| A (temel) | Eşit | 39 / 6 / 39 / 6 | 42 / 3 / 42 / 3 |
| B | Bulvar | 51 / 6 / 27 / 6 | 54 / 3 / 30 / 3 |
| C | Yan yol | 27 / 6 / 51 / 6 | 30 / 3 / 54 / 3 |

### 5.3 Karar algoritması (`decision/logic.py`)

Her yeni pencere için her kavşakta:

1. `q` ve `w` ile yoğunluk seviyesi güncellenir (5.1).
2. Seviye yüksekse ardışık yüksek pencere sayacı artırılır, değilse sıfırlanır.
3. Son plan değişiminden bu yana en az `T_min` sim-sn geçip geçmediğine bakılır.
4. Seviye yüksek, sayaç ≥ `N` ve süre dolmuşsa iki yeşil fazın şeritlerindeki ortalama kuyruklar karşılaştırılır: bulvar fazınınki büyük ya da eşitse **Plan B**, yan yolunki büyükse **Plan C** hedeflenir.
5. Seviye düşük, mevcut plan A değil ve süre dolmuşsa **Plan A**'ya dönülür.
6. Orta seviyede plan değişmez. Hedef mevcut plandan farklıysa karar `traffic.control`'e yayınlanır, değişim zamanı kaydedilir ve sayaç sıfırlanır.

`N` kısa süreli dalgalanmalara tepki verilmesini, `T_min` planların çok sık değişmesini, hysteresis de seviyenin eşik etrafında titremesini engeller.

### 5.4 Eşiklerin belirlenmesi

Başlangıç eşikleriyle (v1) J3 normal trafikte bile sık plan değiştiriyordu; J3'ün medyan kuyruğu giriş eşiğinin üzerindeydi. Bu yüzden eşikler, sabit zamanlı koşuların 10 sn'lik pencere göstergelerinden kalibre edildi (ilk 300 sn ısınma olarak dışarıda bırakıldı; senaryo ve kavşak başına p50/p90/p95). Giriş eşiği normal trafikte nadiren (≈ p90–p95), bozulma senaryolarında sık aşılacak şekilde seçildi. Bekleme süresi normal ile bozulmuş durumları kuyruktan zayıf ayırdığı için bekleme eşikleri yüksek tutuldu; karar ağırlıklı olarak kuyruğa dayanıyor. Yüzdelik tabloları `docs/calibration.md` dosyasındadır.

Ayar yalnızca final deneylerde kullanılmayan tohumlar (9, 10) üzerinde yapıldı ve her değişikliğin kabul ölçütü denemeden önce yazıldı (`docs/tuning_log.md`). İki ek kural da denendi: (i) B↔C geçişini diğer fazın kuyruğunun belirli oranda büyük olmasına bağlamak (`switch_margin`), (ii) B↔C doğrudan geçişini yasaklayıp önce A'ya dönmek (`bc_via_a`). Birincisinin ölçülebilir etkisi olmadı. İkincisi ani talep senaryosunda tepkiyi geciktirip performansı düşürdüğü için önceden belirlenen ölçüte göre reddedildi. Final sistemde ikisi de kapalıdır.

## 6. Deneysel Tasarım

**Karşılaştırılan yöntemler:**
- **Sabit zamanlı:** Tüm kavşaklar Plan A ile çalışır. Veri hattı ve karar servisi çalışmaya devam eder ama sim-bridge kararları uygulamaz.
- **Adaptif:** Karar servisinin kararları Bölüm 5'teki kurallarla uygulanır.

**Koşu matrisi:** 3 senaryo × 2 yöntem × 3 tohum (1, 2, 3) = **18 koşu**. Ayar tohumları (9, 10) final sonuçlarına girmez (`analysis/parse_results.py` içinde `TUNING_SEEDS`).

**Adil karşılaştırma koşulları:**
- Aynı senaryo ve tohum için iki yöntem aynı rota dosyalarını kullanır; yüklenen araç sayısının eşit olduğu doğrulandı.
- Ağ, sinyal planları ve simülasyon süresi (1800 sn) tüm koşularda aynıdır.
- Her simülasyon saniyesinden sonra 0,2 sn gerçek zaman beklenir (`STEP_SLEEP`); kararların simülasyona yakın gerçek zamanlı dönebilmesi için hatta zaman tanır, tüm koşularda aynıdır.
- Adaptif sonuç veri hattı gecikmesine bağlı olduğundan tüm final koşuları aynı bilgisayarda yapıldı.
- Her koşu yeni bir `RUN_ID` ile, servisler yeniden başlatılarak yürütüldü; kod değişikliğinden sonra imajlar yeniden derlendi.

**Metrikler:**

| Tür | Metrik | Tanım |
|---|---|---|
| Trafik | Bekleme süresi | Araç başına ortalama bekleme (sn), **tüm araçlar** |
| | Zaman kaybı | Serbest akışa göre araç başına kayıp (sn) |
| | Seyahat süresi | Varan araçların ortalama yolculuk süresi (sn) |
| | Throughput | Simülasyon süresinde varan araç sayısı |
| | Duruş sayısı | Araç başına ortalama duruş |
| | Kuyruk | Kavşak başına ortalama kuyruk (araç) |
| | Ortalama hız | Ağdaki ortalama hız (m/s) |
| Sistem | Uçtan uca gecikme | Ölçümden plan uygulamasına geçen süre (ms) |
| | Aşama gecikmeleri | Spark, karar ve uygulama aşamalarının payları |
| | Kayıt/sn | Saniyede işlenen ham kayıt sayısı |

Simülasyon sonunda hâlâ yolda olan araçlar da `tripinfo.xml`'e yazdırılır (`arrival = -1`). Bekleme süresi bu bitmemiş araçlar dahil tüm araçlardan hesaplanır: yalnızca varanları saymak, yoğun yollarda hiç çıkamayan ve en çok bekleyen araçları istatistikten silerek ölçümü iyimser yapar. Seyahat süresi tanımı gereği yalnızca varan araçlardan hesaplanır. Bu yüzden ana karşılaştırma metriği **bekleme süresidir**. Ayrıntılar: `docs/analiz.md`.

**İyileşme hesabı:** Her senaryo ve metrik için üç tohumun ortalaması alınır. Düşük değerin iyi olduğu metriklerde:

```
İyileşme (%) = (sabit − adaptif) / sabit × 100
```

Yüksek değerin iyi olduğu metriklerde (throughput, hız) pay ters çevrilir. Pozitif değer adaptifin daha iyi olduğunu gösterir. Adaptif kontrolde kararların zamanlaması veri hattı gecikmesine bağlı olduğundan, aynı tohumla tekrarlanan koşularda bekleme süresi %5–15 arasında değişebilmektedir (bkz. 8.3). Bu nedenle sonuçlar yalnızca üç tohumun ortalamasıyla değil, tohum bazında iyileşmenin yönünün tutarlı olup olmadığıyla birlikte değerlendirilmiştir.

## 7. Sonuçlar

Tüm sonuçlar final eşiklerle (v2) ve Bölüm 6'daki koşu matrisiyle alınmıştır. Tablolar `results/summary.csv`, `docs/final_table.md` ve `docs/system_metrics.md` dosyalarından üretilmiştir.

### 7.1 Veri geçerliliği

Her adaptif koşuda, uygulanan her kararın ait olduğu pencerenin bitişi (`window_end`) ile uygulandığı simülasyon zamanı karşılaştırıldı; uygulama anından ileride bir pencereye ait karar "bayat" sayıldı. Final koşuların tamamında bayat karar sayısı 0'dır ve her koşuda 5400 ham kaydın (1800 sn × 3 kavşak) tamamı işlenmiştir. Sabit zamanlı koşular deterministiktir: aynı tohum iki farklı bilgisayarda aynı sonucu vermiştir (`incident_fixed_s1` bekleme süresi 68,5 ve 68,54 sn). Bu kontrolün neden gerektiği 8.3'te anlatılmıştır.

### 7.2 Trafik performansı (tohum 1–3, ortalama ± std)

| Metrik | Senaryo | Sabit zamanlı | Adaptif | İyileşme |
|---|---|---|---|---|
| Bekleme süresi (sn) | Normal | 39,2 ± 4,0 | 39,0 ± 3,1 | +%0,6 |
| | Ani talep | 116,0 ± 27,7 | 124,3 ± 12,7 | −%7,1 |
| | Kaza | 74,1 ± 6,8 | 69,5 ± 9,0 | +%6,2 |
| Seyahat süresi (sn) | Normal | 138,8 ± 3,7 | 138,3 ± 2,8 | +%0,4 |
| | Ani talep | 201,2 ± 9,2 | 206,6 ± 7,4 | −%2,7 |
| | Kaza | 164,3 ± 2,1 | 162,0 ± 3,5 | +%1,4 |
| Kuyruk (araç) | Normal | 7,11 ± 0,92 | 7,02 ± 0,93 | +%1,3 |
| | Ani talep | 10,03 ± 1,68 | 10,17 ± 1,36 | −%1,4 |
| | Kaza | 11,71 ± 0,47 | 10,87 ± 1,27 | +%7,1 |
| Throughput (varan araç) | Normal | 2051 ± 11 | 2048 ± 8 | −%0,2 |
| | Ani talep | 1960 ± 143 | 1936 ± 54 | −%1,2 |
| | Kaza | 1974 ± 45 | 1997 ± 37 | +%1,2 |
| Ortalama hız (m/s) | Normal | 8,07 ± 0,30 | 8,08 ± 0,26 | +%0,1 |
| | Ani talep | 5,69 ± 0,50 | 5,55 ± 0,26 | −%2,4 |
| | Kaza | 6,52 ± 0,25 | 6,66 ± 0,29 | +%2,1 |

Tohumlar arasında talep farkı büyük olduğundan (ani talepte sabit zamanlı bekleme tohum 2'de 147 sn, tohum 3'te 95 sn), her tohum kendi sabit zamanlı koşusuyla eşleştirilerek de karşılaştırıldı (bekleme süresi iyileşmesi):

| Senaryo | Tohum 1 | Tohum 2 | Tohum 3 | Eşleştirilmiş ort. |
|---|---|---|---|---|
| Normal | +%1,8 | +%2,0 | −%2,5 | +%0,4 |
| Ani talep | −%9,1 | +%5,9 | −%25,1 | −%9,4 |
| Kaza | +%13,7 | +%9,7 | −%4,9 | +%6,1 |

Bekleme süresi ve kuyruk karşılaştırması Şekil 3 ve 4'te, iki bozulma senaryosundaki kuyruk zaman serileri Şekil 5 ve 6'da verilmiştir.

![Ortalama bekleme süresi](figures/bar_waiting_time_mean.png)

*Şekil 3. Ortalama bekleme süresi (sn). Çubuklar üç tohumun ortalaması, hata çizgileri standart sapmadır; etiketler adaptif kontrolün iyileşmesini (yeşil) ya da kötüleşmesini (kırmızı) gösterir.*

![Ortalama kuyruk](figures/bar_queue_mean.png)

*Şekil 4. Ortalama kuyruk uzunluğu (araç), Şekil 3 ile aynı gösterim.*

![Kaza senaryosu: kuyruk zaman serisi](figures/ts_queue_incident.png)

*Şekil 5. Kaza senaryosu, tohum 1: üç kavşağın 30 sn'lik ortalama kuyruğu. Sarı bant kaza aralığını (600–1200 sn) gösterir.*

![Ani talep senaryosu: kuyruk zaman serisi](figures/ts_queue_surge.png)

*Şekil 6. Ani talep senaryosu, tohum 1: üç kavşağın 30 sn'lik ortalama kuyruğu. Sarı bant ani talep aralığını (300–900 sn) gösterir.*

- **Normal trafikte** iki yöntem arasında fark yoktur; üç tohumda da fark ±%3 içindedir. Adaptif kontrol sakin trafikte sistemi bozmamaktadır.
- **Kaza senaryosunda** adaptif kontrol üç tohumun ikisinde belirgin biçimde daha iyidir (+%14, +%10); ortalama kuyruk %7 daha kısadır. Yön olumludur, ancak üç tohumla kesin bir iyileşme iddia edilmemektedir.
- **Ani talep senaryosunda** −%7'lik ortalama fark %5–15'lik tekrar gürültüsü içinde kalmakta ve tohumlar arasında yön tutarlı değildir (−%25 ile +%6 arası); bu nedenle tutarlı bir etki olarak yorumlanmamıştır.

### 7.3 Eşik kalibrasyonunun etkisi (v1 → v2)

Başlangıç eşikleriyle (v1, Bölüm 5.1) aynı protokolle yapılan final koşuların sonuçları:

| Senaryo | v1 eşleştirilmiş ort. | v2 eşleştirilmiş ort. | Plan değişimi / koşu (v1 → v2) |
|---|---|---|---|
| Normal | −%88,3 | +%0,4 | 24–28 → 11–15 |
| Ani talep | −%16,0 | −%9,4 | 26–28 → 16–20 |
| Kaza | +%1,5 | +%6,1 | 19–26 → 16–21 |

v1'de normal trafikte bile koşu başına 24–28 plan değişimi yapılmış; tohum 3'te bekleme 34,7 sn'den 101,6 sn'ye çıkmıştır. Kalibrasyonla (Bölüm 5.4) gereksiz müdahale azalmış ve adaptif kontrol üç senaryoda da sabit zamanlı seviyeye gelmiştir. Bu çalışmada adaptif kontrolün başarısını belirleyen en önemli etken eşik kalibrasyonu olmuştur.

### 7.4 Sistem metrikleri (adaptif final koşular, n = 9)

| Senaryo | Uçtan uca gecikme ort. (sn) | p95 (sn) | Pencere sonu → uygulama (sim-sn) | Kayıt/sn | Plan değişimi / koşu |
|---|---|---|---|---|---|
| Normal | 12,1 | 14,7 | 51,7 | 13,1 | 12,3 |
| Ani talep | 12,3 | 16,1 | 51,6 | 13,0 | 18,0 |
| Kaza | 12,9 | 15,9 | 53,8 | 12,9 | 18,0 |
| **Tümü** | **12,4** | **15,5** | **52,4** | **13,0** | **16,1** |

Uçtan uca gecikme, SUMO'da ölçümün üretilmesinden kararın SUMO'da uygulanmasına kadar geçen gerçek zamandır. Aşama ölçümünde (`docs/latency_notes.md`) bu sürenin yaklaşık %78'i Spark aşamasında (10 sim-sn'lik pencerenin kapanması, 5 sim-sn'lik watermark ve mikro-batch işleme), %21'i karar servisinde (çoğunlukla Kafka yoklama aralığı), %1'i TraCI ile uygulamada geçmiştir; ikinci bir bilgisayarda yapılan bağımsız ölçüm de benzer bir dağılım vermiştir (%80 / %19 / %1). `STEP_SLEEP` = 0,2 ile koşular 1800 sim-sn'yi yaklaşık 400–430 sn'de tamamladığından simülasyon gerçek zamanın yaklaşık 4,2–4,5 katı hızda ilerler; 12,4 sn'lik gecikme simülasyonda yaklaşık 52–56 sn'ye karşılık gelir ve tablodaki ölçülen 52 sim-sn ile uyumludur. Veri akışı tüm koşularda kesintisizdir (saniyede ≈ 13 kayıt; 3 kavşak × ≈ 4,3 sim-adım/sn ile uyumlu).

Veri akışının sürekliliği ClickHouse kayıtları üzerinden kontrol edilmiştir. Final koşuların tamamında ham akışta boşluk yoktur: her kavşak için her simülasyon saniyesinde bir ölçüm bulunur (ardışık kayıtlar arasındaki en büyük fark 1 sim-sn). Spark pencerelerinde de atlanan pencere yoktur (ardışık pencereler arasındaki en büyük fark 10 sim-sn). Her kavşağın son penceresi, simülasyon bittikten sonra yeni veri gelmediği için watermark ilerlemediğinden kapanmaz; bu nedenle koşu başına 540 yerine 537 pencere (179 × 3) yazılır. Ayar ve ön deneme koşularının birkaçında tek tük pencere atlanmıştır (en büyük fark 20–30 sim-sn); bu koşular raporlanan sonuçlarda kullanılmamıştır.

### 7.5 Gösterge paneli

![Grafana gösterge paneli](figures/grafana_dashboard.png)

*Şekil 7. Kaza senaryosunda (tohum 1, adaptif) koşu sırasında Grafana gösterge paneli.*

Şekil 7'deki panel, seçilen `run_id` için 5 sn'de bir yenilenir. Üst sırada üç kavşağın anlık kuyruğu, ortalama beklemesi ve seçili sinyal planı (A mavi, B turuncu, C yeşil) yer alır. Orta sırada 10 sn'lik pencere ortalamasıyla kuyruklar ve her kararın uçtan uca gecikmesi (bu koşuda 10–17 sn) gösterilir. Alt sırada plan değişikliklerinin zaman çizelgesi, her kararın kavşak, plan, seviye ve gecikmesini listeleyen kontrol olayları tablosu ve saniyede işlenen kayıt sayısı (≈ 13, kesintisiz) bulunur. Plan çizelgesinde J3'ün B ve C arasındaki salınımı (bkz. 8.2) doğrudan görülebilmektedir.

## 8. Tartışma

### 8.1 Bulguların yorumu

Eşik tabanlı adaptif kontrol, bu ağda ve bu plan setiyle sabit zamanlı kontrolü genel olarak geçememiştir. Ancak davranışı senaryoya göre farklılaşmaktadır: sakin trafikte zarar vermemekte, kalıcı ve yerel bir bozulmada (kaza) olumlu yönde etki göstermekte, bulvar boyunca kavşaktan kavşağa kayan bir talep artışında (ani talep) ise tutarlı bir kazanç sağlayamamaktadır.

### 8.2 Kazancın sınırlı kalmasının nedenleri

1. **Tepki süresi ve bozulmanın örüntüsü.** İlk plan değişikliği için üç ardışık yüksek pencere (30 sim-sn) ve hat gecikmesi (~52 sim-sn), yani yaklaşık 80 sim-sn gerekir; en az 60 sim-sn'lik kontrol aralığı ise iki değişiklik arasında uygulanır. İki bozulma da yaklaşık 10 dakika sürer (ani talep 300–900 sn, kaza 600–1200 sn), ancak örüntüleri farklıdır: kaza tek bir noktada kalıcı bir darboğaz yaratır ve aynı kavşakta uzun süre geçerli kalan bir karar işe yarar. Ani talepte ise yük bulvar boyunca kavşaktan kavşağa kayar; bir kavşak için verilen karar uygulandığında yoğunluk çoğu zaman bir sonraki kavşağa geçmiş olur.
2. **Plan farklarının küçüklüğü.** Alternatif planlar 90 sn'lik çevrimde bir faza yalnızca 12 sn ek yeşil verir; temel plan zaten makul olduğunda kazanılabilecek alan sınırlıdır.
3. **J3'te B↔C salınımı.** B planı bulvar kuyruğunu eritirken yan yol kuyruğu büyür ve sistem C'ye geçer; ardından tersi olur. Bu salınım, değişen talebe hızlı tepki vermenin bir yan etkisidir: doğrudan geçişi yasaklamak (`bc_via_a`) salınımı azaltmış, ancak ani talepteki kazancı da ortadan kaldırmıştır (ayar tohumlarında +%12,5 → −%0,9).
4. **Tek küresel eşik.** Kavşakların yük profilleri farklıdır (normal trafikte kuyruk p90 değeri J2'de 21,9, J4'te 5,0 araç); tek bir eşik her kavşağa aynı ölçüde uymamaktadır.

### 8.3 Geliştirme sürecinden çıkan dersler

- **Derlenmemiş imaj.** Karar servisinin kodu Docker imajına kopyalandığından, birleştirilen değişiklikler imaj yeniden derlenmeden çalışmıyordu. Bir ayar tohumunda adaptif kontrol yalnızca imajın yeniden derlenmesiyle −%27'den +%21'e çıktı.
- **Kafka'daki eski mesajlar.** Aynı `RUN_ID` ile tekrarlanan iki koşuda Spark, topic'i baştan okuyup önceki koşunun verisini aldı; watermark 1800 sn'ye ilerledi ve yeni koşunun verisi geç sayılarak atıldı. Bütün kararlar t = 3 sn'de, 1100–1790 sn'lik pencerelerden geldi. Bu durum 7.1'deki kontrolle tespit edildi, koşular yeniden yapıldı; runner her koşudan önce topic'leri ve o `RUN_ID`'nin ClickHouse kayıtlarını temizleyecek şekilde düzeltildi.
- **Tek koşuyla ayar yanıltıcıdır.** Aynı ayar ve tohumla tekrarlanan koşular arasında bekleme süresi %5–15 farklılaşabilmektedir (tohum 9, normal: 33,1 ve 39,3 sn), çünkü kararların zamanlaması hat gecikmesine bağlıdır. Bu nedenle sonraki ayar turları iki tohumda, tekrarlı ve önceden yazılmış kabul ölçütüyle yapıldı.

### 8.4 Sınırlamalar

- Her senaryo üç tohumla koşulmuştur; ani talepteki tohum değişkenliği karşısında istatistiksel anlamlılık iddiası için yetersizdir.
- Trafik talebi sentetiktir ve gerçek sayım verisiyle doğrulanmamıştır.
- Simülasyon gerçek zamana bağlı ilerlediğinden karar gecikmesi ve dolayısıyla sonuçlar, bilgisayarın hızından etkilenebilir.
- Eşikler iki ayar tohumu ve sınırlı sayıda turla seçilmiştir.

### 8.5 Gelecek çalışmalar

- Kavşak başına eşikler (`docs/calibration.md`, aday C).
- Daha belirgin alternatif planlar ya da yeşil süresini kuyruk oranına göre sürekli ayarlayan bir yöntem.
- Daha kısa pencere ve watermark ile tepki süresinin kısaltılması; kuyruğun artış hızına bakan öngörülü bir kural.
- Daha fazla tohum ve eşleştirilmiş istatistiksel test (örneğin Wilcoxon) ile sonuçların güçlendirilmesi.

## Kullanılan araçlar ve kaynaklar

| Araç | Kullanım |
|---|---|
| [SUMO](https://eclipse.dev/sumo/) 1.29 + TraCI | Mikroskobik trafik simülasyonu, sinyal kontrolü |
| [OpenStreetMap](https://www.openstreetmap.org) (ODbL) | Yol geometrisi |
| [Apache Kafka](https://kafka.apache.org) 3.9 | Gerçek zamanlı veri akışı |
| [Apache Spark](https://spark.apache.org) 3.5 Structured Streaming | Pencere tabanlı akış analizi |
| [ClickHouse](https://clickhouse.com) 24.8 | Zaman serisi depolama |
| [Grafana](https://grafana.com) 11.2 | Gerçek zamanlı dashboard |
| Docker Compose | Servis orkestrasyonu |
| Python: confluent-kafka, PyYAML, pandas, numpy, matplotlib | Servisler ve analiz |

1. P. A. Lopez et al., "Microscopic Traffic Simulation using SUMO," *IEEE ITSC*, 2018.
2. J. Kreps, N. Narkhede, J. Rao, "Kafka: A Distributed Messaging System for Log Processing," *NetDB*, 2011.
3. M. Armbrust et al., "Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark," *ACM SIGMOD*, 2018.
4. M. Haklay, P. Weber, "OpenStreetMap: User-Generated Street Maps," *IEEE Pervasive Computing*, 7(4), 2008.
5. A. Wegener et al., "TraCI: An Interface for Coupling Road Traffic and Network Simulators," *CNS*, 2008.
6. F. V. Webster, "Traffic Signal Settings," Road Research Technical Paper No. 39, 1958.
## Kullanılan sürümler
- Spark 3.5.3 (`apache/spark:3.5.3`)
- Spark-Kafka paketi: `org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3` (Spark ile aynı sürüm olmalı, aksi halde ClassNotFound / NoSuchMethodError hatası alınır)
- Kafka 3.9.0 (`apache/kafka:3.9.0`)
- ClickHouse 24.8, Grafana 11.2.0
## Çalıştırma

Gereksinimler: Docker Desktop (çalışır durumda), Python 3.11+ (3.11 ve 3.13 ile denendi), Git. Komutlar PowerShell içindir.

1. **Ortam dosyasını hazırla:** `Copy-Item .env.example .env`. İçindeki `TLS_IDS`, haritadaki 3 trafik ışığı kavşağıdır; haritayı değiştirmediysen dokunma. `DRY_RUN` değişkenini `.env` içine **yazma**.
2. **Python ortamını kur:** `py -3.13 -m venv .venv` (Python 3.11 için `py -3.11`), sonra `.\.venv\Scripts\Activate.ps1` ve `pip install confluent-kafka python-dotenv pyyaml eclipse-sumo traci sumolib pytest numpy pandas matplotlib`.
3. **Altyapıyı başlat:** `docker compose up -d kafka kafka-init kafka-ui clickhouse grafana`. Kafka, Kafka UI (http://localhost:8080), ClickHouse ve Grafana (http://localhost:3000, admin/admin) kalkar; `kafka-init` topic'leri açıp kapanır (`exited (0)` normaldir).
4. **İmajları derle:** `docker compose build` ve `docker compose build sim-bridge`. İlki decision ve sink'i, ikincisi sim-bridge'i derler (sim-bridge `sim` profilinde olduğu için ilk komut onu atlar; ilk derlemede SUMO paketi indirildiği için birkaç dakika sürer).
5. **Trafik rotalarını üret:** `python scripts/gen_routes.py --net sumo/data/net.net.xml --scenario normal --seed 1 --out sumo/routes`. Seçilen senaryo için SUMO route dosyalarını `sumo/routes/` altına yazar. Final deneylerin (tohum 1–3) ve ayarın (tohum 9, 10) rota dosyaları depoda hazırdır; bu adım yalnızca başka bir tohum denenecekse gerekir.
6. **Yeni koşu başlat:** `python scripts/new_run.py dev`. Yeni bir `RUN_ID` üretip `.env`'ye yazar, Spark, decision ve sink'i bu RUN_ID ile yeniden başlatır. Spark'ın hazır olması için yaklaşık 45 sn bekle. Her yeni deneme için bu adımı tekrarla.
7. **Simülasyonu çalıştır:** `docker compose run --rm sim-bridge`. SUMO'yu başlatır, verileri Kafka'ya gönderir ve karar servisinin planlarını uygular. Sonunda `bitti: 5400 raw mesaj` yazar (`STEP_SLEEP=0.2` ile yaklaşık 6 dk).
8. **Sonucu izle:** `docker compose logs -f spark decision sink` ile servis loglarını izle; Grafana'da `Traffic` dashboard'unda kuyruk grafiğini, Kafka UI'da topic mesajlarını gör. ClickHouse sayımı için: `docker compose exec clickhouse clickhouse-client --user traffic --password traffic -q "SELECT count() FROM traffic.raw_events WHERE run_id='<RUN_ID>'"`.
9. **Durdur:** `docker compose down` (veriler silinmez).

Testler: `python -m pytest` (karar mantığı testleri). Düz `pytest` komutu repo kökünü Python yoluna eklemediği için `ModuleNotFoundError` verir.
Sonuç analizi: `python analysis/parse_results.py results/` (fixed/adaptive karşılaştırma tablosu; numpy, pandas, matplotlib gerekir). Final koşuların klasörleri depoda yoktur (yalnızca `results/summary.csv` ve `results/summary_runs.csv` vardır); analizi yeniden üretmek için önce koşuları yapın (aşağıdaki "Final deneyleri yeniden üretme").
**Final deneyleri yeniden üretme:** `python scripts/run_experiments.py --seeds 1 2 3` 18 koşuyu sırayla yapar (yaklaşık 2,5 saat; runner her koşudan önce Kafka topic'lerini ve o RUN_ID'nin ClickHouse kayıtlarını temizler). Ardından `python analysis/parse_results.py results/`, `python analysis/make_figures.py results/ figures/` ve `python analysis/system_metrics.py` ile tablolar ve grafikler üretilir. v1 karşılaştırması (`analysis/compare_versions.py`), v1 eşikleriyle alınmış adaptif koşuların `results/_v1_adaptive/` altında bulunmasını gerektirir.

**Önemli:** `decision`, `sink`, `spark_job` veya `sim_bridge` kodu değiştiğinde (ör. bir PR merge'ünden
sonra) koşudan önce imajları yeniden derle: `docker compose build` ve `docker compose build sim-bridge`.
Kod imajın içine kopyalandığı için derlenmeden yapılan koşular eski kodu çalıştırır.
sim-bridge `sim` profilinde olduğu için `docker compose build` onu atlar; ayrıca derlenmesi gerekir.