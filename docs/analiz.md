# Sonuç analizi

## parse_results.py

Her koşu klasöründen (`results/<senaryo>_<mod>_s<seed>/`) metrik çıkarır: `tripinfo.xml`'den araç
başına bekleme, zaman kaybı, duruş sayısı, yolculuk süresi ve varan araç sayısı; `summary.xml`'den
ortalama hız; `junction_metrics.csv`'den ortalama/en yüksek kuyruk; `control_log.csv`'den uçtan uca
gecikme. Her koşuyu `results/summary_runs.csv`'ye yazar. Ardından ayar seed'ini (9) dışarıda bırakarak
senaryo × mod için ortalama ve standart sapmayı, fixed'e göre iyileşme yüzdesini hesaplayıp
`results/summary.csv`'ye yazar.

İyileşme yüzdesi: düşük olanın iyi olduğu metriklerde `(fixed − adaptive) / fixed × 100`, yüksek
olanın iyi olduğu metriklerde (throughput, hız) `(adaptive − fixed) / fixed × 100`. Pozitif = adaptive
daha iyi.

## make_figures.py

`summary.csv`'den her metrik için çubuk grafik çizer: senaryo başına fixed ve adaptive yan yana,
seed'ler arası standart sapma hata çubuğu, üstte iyileşme/kötüleşme yüzdesi. Ayrıca seed 1 koşularından
30 sn'lik ortalamalarla kuyruk zaman serisi çizer; surge (300–900 sn) ve kaza (600–1200 sn) aralığı
sarı bantla işaretlenir.

## Bitmemiş araçlar

Sim-bridge SUMO'yu `--tripinfo-output.write-unfinished true` ile çalıştırır; simülasyon bittiğinde
yolda olan araçlar da `tripinfo.xml`'e yazılır ve varış zamanları `arrival = -1` olur. Kod bunları
"bitmemiş" sayar (`unfinished`) ve throughput'a dahil etmez.

## Bekleme süresi neden tüm araçlardan hesaplanıyor

Bekleme süresi biten ve bitmeyen bütün araçlar üzerinden, yolculuk süresi yalnızca bitenler üzerinden
hesaplanır. Bitmeyen araçlar çoğunlukla en uzun bekleyenlerdir; yalnızca bitenleri saymak yoğun
yollarda hiç çıkamayan araçları istatistikten siler ve ölçümü iyimser yapar. Örnek: eski koddaki
incident koşusunda adaptive'in yolculuk süresi %2 iyi görünürken 169 araç daha az varmıştı; tüm
araçları sayan bekleme süresi ise −%32 ile gerçek durumu gösterdi. Bu nedenle ana metrik bekleme süresidir.

## Elle doğrulama

incident (seed 1, eski kod) için:
- Bekleme: (68,54 − 90,48) / 68,54 × 100 = −32,01 → summary.csv: −32,00
- Throughput: (1850 − 2019) / 2019 × 100 = −8,37 → summary.csv: −8,37

## Dikkat

Runner `--force` olmadan sonucu olan koşuları atlar. Eski kodla alınmış `_s1` sonuçları `results/`
altında durursa final koşusu onları yeniden koşmaz ve `parse_results.py` onları final özetine katar.
Final koşusundan önce eski `_s1/_s2/_s3` klasörleri taşınmalı ya da `--force` kullanılmalı.