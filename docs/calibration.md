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