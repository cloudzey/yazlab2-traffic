# Eşik kalibrasyonu

Veri: `run_id=m1_fixed` (normal senaryo, seed 1, CONTROL_MODE=fixed, 1800 sim-sn, 537 pencere).
Değerler 10 sn'lik pencere ortalamalarının yüzdelikleridir.

| Kavşak | p50_q | p90_q | p95_q | p50_w (sn) | p90_w (sn) | p95_w (sn) |
|---|---|---|---|---|---|---|
| J2 (`cluster_2043023758_...#6more`) | 8.9 | 20.8 | 24.2 | 8.8 | 25.7 | 30.6 |
| J3 (`cluster_1823532836_...#4more`) | 10.3 | 16.9 | 18.2 | 11.8 | 22.8 | 27.4 |
| J4 (`cluster_13584503354_...#2more`) | 2.0 | 4.7 | 5.2 | 7.6 | 18.0 | 20.7 |

q = avg_queue (araç), w = avg_waiting (sn).

## Gözlem

Mevcut eşiklerle (high_enter: queue 10, waiting 20) decision servisi normal trafikte
30 dakikada 24 karar üretti: J3 15, J2 9, J4 0. J3'ün medyan kuyruğu (10.3) giriş eşiğinin
üstünde olduğu için zamanın yarısında "yoğun" sayılıyor ve B/C arasında sık gidip geliyor.
J4 sakin bir kavşak; p95 kuyruğu bile 5.2.

## Öneri (yoğun senaryo ile doğrulanacak)

Normal trafikte nadir tetiklenmesi için giriş eşiği yoğun kavşakların p90 değerleri civarında:

- high_enter: avg_queue 18, avg_waiting 25
- high_exit: avg_queue 12, avg_waiting 15

Karar için 3 ardışık pencere gerektiğinden tetiklenme p90'dan daha nadir olacaktır.
Nihai değer surge senaryosu ölçüldükten sonra seçilecek.
## Senaryo bazlı kalibrasyon (fixed koşular, window_start > 300)

Normal ve surge: Zeynep (normal_fixed_s1, surge_fixed_s1). Incident: Güngör (incident_fixed_s1).

### Kuyruk (araç)

| Kavşak | Normal p50 / p90 / p95 | Surge p95 | Incident p50 / p90 / p95 |
|---|---|---|---|
| J2 | 10,9 / 21,9 / 25,3 | 27,0 | 24,4 / 40,6 / 42,7 |
| J3 | 10,7 / 17,4 / 18,5 | 24,3 | 14,0 / 21,9 / 22,9 |
| J4 | 2,3 / 5,0 / 5,5 | 8,0 | 2,0 / 4,6 / 5,1 |

### Bekleme (sn)

| Kavşak | Normal p50 / p90 / p95 | Surge p95 | Incident p50 / p90 / p95 |
|---|---|---|---|
| J2 | 9,6 / 27,1 / 33,2 | 35,3 | 18,4 / 76,8 / 88,7 |
| J3 | 12,0 / 23,1 / 27,7 | 26,4 | 13,9 / 24,3 / 27,3 |
| J4 | 8,6 / 18,1 / 20,9 | 21,7 | 6,5 / 17,6 / 20,3 |

### Bulgular

- **J2:** Incident açıkça ayrışıyor; incident medyanı (24,4) normal p95 (25,3) düzeyinde,
  bekleme p90'ı 27 → 77 sn.
- **J3:** Ayrım dar; incident p90 (21,9) normal p95'in (18,5) biraz üstünde.
- **J4:** Üç senaryoda da aynı; hiçbir eşik onu tetiklememeli. Bekleme p95'i (~21) mevcut
  bekleme eşiğinin (20) üstünde olduğu için seviye titriyor.
- **Bekleme süresi** yalnızca J2-incident'ta ayırıcı; diğer durumlarda normal ile bozulmuş
  arasında fark yok. Kararı kuyruk vermeli, bekleme eşiği yüksek tutulmalı.

### Eşik adayları

| Aday | high_enter (q / w) | high_exit (q / w) | low (q / w) | Not |
|---|---|---|---|---|
| A | 18 / 25 | 12 / 15 | — | Gün 5 önerisi; w=25 J2 normal p90'ının altında |
| **B** | **19 / 30** | **12 / 20** | **11 / 12** | **İlk denenecek.** J4 hiç tetiklenmez, incident'ta J2 sık tetiklenir |
| C | kavşak başına | | | B yetmezse; decision'da küçük kod değişikliği |

B'nin zayıf noktası: J2 normal p90'ı (21,9) 19'un üstünde, normal trafikte J2 %10'dan fazla
tetiklenebilir. Tek bir küresel eşik her kavşağa uymuyor.

Eşikler J3'teki B↔C ping-pong'unu tek başına çözmez; ayrıca B↔C geçişine pay gerekir
(ör. diğer yönün kuyruğu en az %20 fazlaysa değiştir).

`thresholds.yaml` henüz değiştirilmedi; ayar bloğunda denenecek.