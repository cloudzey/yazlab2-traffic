# Senaryolar ve Trafik Talebi

Talep `scripts/gen_routes.py` ile üretilir: SUMO `randomTrips.py` ile ağ genelinde rastgele arka plan trafiği (`*_bg.rou.xml`) ve senaryoya özel akışlar (`*_flows.rou.xml`). Fixed-time ve adaptive koşuları aynı rota dosyalarını kullanır. Ayarlar: `config/scenarios.yaml`.

## Genel parametreler

| Parametre | Değer | Açıklama |
|---|---|---|
| `sim_end` | 1800 s | Her koşu 30 dakika simülasyon süresi |
| `background_period` | 0.8 s | Her 0.8 sn'de bir rastgele araç (~2250 araç / koşu). 2.5 sn ile ağ çok boştu (anlık 16-33 araç, kuyruk yok); 0.8 ile anlık 110-140 araç ve J3'te kırmızıda ~7 araçlık kuyruk gözlendi, kilitlenme yok. |

## Seçilen kenarlar (edge)

| Rol | Edge id | Konum |
|---|---|---|
| Surge FROM | `694260539#4` | Gazi Mustafa Kemal Bulvarı batı ucu, doğuya giden yön |
| Surge TO | `171298028#8` | Bulvarın J4 doğusundaki kısmı, doğuya giden yön |
| Incident edge | `193786250#8` | J2 ile J3 arası, doğuya giden yön |
| Yan katılım FROM | `206145868#7` | Adnan Menderes Bulvarı, kuzeybatıdan J3'e gelen yön |
| Yan katılım TO | `171298028#2` | J3 ile J4 arası bulvar, doğuya giden yön |

`tools/check_edges.py` ile doğrulandı: surge rotası 22 edge'den oluşur ve incident edge'inden geçer; yan katılım rotası 5 edge'dir.

## Senaryolar

- **normal:** Yalnızca arka plan trafiği.
- **surge (yoğunluk senaryosu 1):** 300–900. sn arasında bulvarın batı ucundan doğu ucuna 1100 araç/saat ek akış (ana yönde ani talep artışı).
- **incident (yoğunluk senaryosu 2):** 600–1200. sn arasında J2–J3 arasındaki kenarda hız 2 m/s'ye düşürülür (kapasite azalması); 400–1000. sn arasında Adnan Menderes Bulvarı'ndan bulvara 500 araç/saat yan yol katılımı.

Surge ve incident parametreleri Gün 7'de gözlemle ayarlanacak.

## Surge gözlemi (fixed, seed 1) — "yoğunluk senaryosu 1"

Koşu: `surge1` (fixed), karşılaştırma: `dev19841` (normal, fixed). Surge: `694260539#4 → 171298028#8`, t=300–900 sn, 1100 araç/saat.

**Kuyruk (10 sn pencere ortalaması, araç)**

| Kavşak | Önce (0–300) normal / surge | Surge sırası (300–900) normal / surge | Sonrası (900–1800) normal / surge | En yüksek normal / surge |
|---|---|---|---|---|
| J2 | 1,9 / 1,9 | 8,5 / **12,6** (+%48) | 14,1 / 10,9 | 39 / 37 |
| J3 | 5,3 / 5,3 | 8,9 / 9,6 | 13,1 / **18,3** (+%40) | 22 / **31** |
| J4 | 0,9 / 0,9 | 2,2 / 3,6 | 2,7 / 3,0 | 8 / 9 |

**Yolculuk (SUMO tripinfo)**

| Koşu | Tamamlanan araç | Ort. bekleme | Ort. yolculuk |
|---|---|---|---|
| normal (dev19841) | 2249 | 40,5 sn | 141,4 sn |
| surge (surge1) | 2427 | **105,5 sn** (×2,6) | **220,4 sn** (+%56) |

**Gözlemler**
- 0–300 dilimi iki koşuda birebir aynı: fark yalnızca surge'den geliyor.
- Etki önce J2'de (surge girişi), gecikmeli olarak J3'te görülüyor; J3'ün kuyruğu surge bittikten (t=900) sonra da büyümeye devam ediyor (spillback).
- Surge bitiminden hemen sonra (t=965'ten itibaren) SUMO 11 araç "teleport" etti (`waited too long (yield)`): ışıksız yan bağlantılarda araçlar ana yola 300 sn boyunca giremedi.
- Ort. bekleme ×2,6 artarken ölçülen kuyruk %40–50 arttı: sensörler yalnızca 3 ışıklı kavşağın girişlerini ölçtüğü için ışıksız yan bağlantılardaki bekleme kuyruk metriğine yansımıyor (ölçüm kapsamı sınırı).
- Tek seed; kesin karşılaştırma deney günlerinde çoklu seed ve adaptive modla yapılacak.
## Incident (kaza) senaryosu

**Parametreler** (`config/scenarios.yaml`, `incident`):

| Parametre | Değer | Anlamı |
|---|---|---|
| edge | `193786250#8` | J2 ile J3 arasında bulvar üzerindeki yol |
| start / end | 600 / 1200 sn | Kaza 10. dakikada başlar, 10 dakika sürer |
| speed | 2.0 m/s (~7 km/s) | Normalde ~14 m/s; şerit kapanmasını taklit eder |
| side_join | 500 araç/saat | Aynı sırada yan yoldan artan katılım |

**Gerekçe:** Gerçek bir kazada yol tamamen kapanmaz, araçlar yavaşça geçer. Hızı düşürmek kapasite kaybını
taklit etmenin en basit yolu. Yan yoldan katılım, kazadan kaçıp alternatif güzergâha yönelen trafiği
temsil eder. Sabit plan bu durumdan habersiz 39/39 vermeye devam ettiği için adaptive kontrolün farkının
en net görüleceği senaryo budur.

**Gözlem (sumo-gui, Güngör):** 600. sn'de INCIDENT başladı mesajı geldi. Kazalı yolda araçlar yavaşladı,
arkasında oluşan kuyruk bulvar boyunca J2'ye doğru taştı (iki şerit dolu). Ağdaki eşzamanlı araç sayısı
~260'tan ~290'a çıktı. 1200. sn'de INCIDENT bitti.

**Ön koşu sonuçları (inc1, fixed, Zeynep)** normal koşuyla (dev19841) karşılaştırma:

| Kavşak | Normal: önce / sırasında / sonra | Incident: önce / sırasında / sonra | Max kuyruk |
|---|---|---|---|
| J2 | 4,0 / 13,0 / 13,7 | 4,2 / 27,2 / 29,7 | 39 → 50 |
| J3 | 7,0 / 9,1 / 15,1 | 7,6 / 12,8 / 18,2 | 22 → 30 |
| J4 | ~2,5 | ~2,5 (etkisiz) | — |

(Kuyruk = 10 sn pencere ortalaması, araç. "Önce/sırasında/sonra" = 0–600 / 600–1200 / 1200–1800 sn.)

Tripinfo: ortalama bekleme 40,5 → 68,5 sn (×1,7), ortalama yolculuk 141 → 173 sn. Teleport yok.

**Bulgu:** J2'nin kuyruğu kaza bittikten sonra da düşmüyor (27,2 → 29,7). Sabit plan kaza sırasında
biriken kuyruğu eritemiyor. Adaptive kontrolün (bulvara Plan B) en büyük farkı bu dönemde beklenir.
J4 kazanın akış yönünde değil, etkilenmiyor.