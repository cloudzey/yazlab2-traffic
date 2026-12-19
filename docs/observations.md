
## Kapalı döngü testi (Gün 6 Blok 1)

Koşu: `dev96676`, normal senaryo, seed 1, `CONTROL_MODE=adaptive`, `STEP_SLEEP=0.2`.
Eşikler test için geçici düşürüldü (high_enter queue 3 / waiting 6, high_exit 2 / 4, low 1 / 2), `consecutive_windows: 3`, `min_control_interval: 60`. Test sonunda orijinaline geri alındı.

| Kavşak | Plan değişimi (ack, ClickHouse control_events) |
|---|---|
| J2 (cluster_2043023758_…) | 15 |
| J3 (cluster_1823532836_…) | 18 |
| J4 (cluster_13584503354_…) | 19 |
| **Toplam** | **52** (run_info `n_control_applied` = 52, kayıp yok) |

- decision → control → sim-bridge uygular → ack zinciri 52/52 tamamlandı.
- `min_control_interval` karar zamanına (`window_end`) göre uygulanıyor: üç kavşakta da iki karar arası en az **60 sim-sn**.
- Uygulama zamanında (`sim_time_applied`) aralık 38 sn'ye kadar düşebiliyor. Sebebi pencere kapanışı → uygulama gecikmesinin değişken olması: ortalama **54 sim-sn** (min 34, max 80) ≈ 11 gerçek sn (`STEP_SLEEP=0.2` → 1 gerçek sn ≈ 5 sim-sn).
- Eşikler çok düşük olduğu için plan sürekli değişiyor ve en sakin kavşak J4 en çok değişen oldu. Bu sadece bir bağlantı testi; gerçek eşikler kalibrasyona göre seçilecek.

## min_control_interval etkisi (Gün 6 Blok 2)

Koşular: `mic30`, `mic60`, `mic120`. Normal senaryo, seed 1, `sim_end: 600`, `CONTROL_MODE=adaptive`, eşikler test için geçici düşürüldü (yukarıdaki ile aynı), `consecutive_windows: 3`.

| min_control_interval (sim-sn) | Plan değişimi | ack (ClickHouse) |
|---|---|---|
| 30 | 26 | 26 |
| 60 | 17 | 17 |
| 120 | 11 | 11 |

- Beklendiği gibi aralık büyüdükçe plan değişimi azalıyor; tüm kararların ack'i ClickHouse'a ulaştı.
- Azalma orantılı değil (30 → 60'ta 26 → 17): küçük aralıkta `consecutive_windows: 3` (en az 30 sn sürekli yoğunluk) ve ~54 sim-sn uygulama gecikmesi asıl sınırlayıcı oluyor.
- mic30 koşusunda SUMO "emergency braking" uyarısı verdi: plan değişimi yeşil fazı aniden kısaltabiliyor. Olası iyileştirme: planı faz sonunda (sarıdan sonra) değiştirmek.
## Incident resmi koşuları (Güngör)

`incident_fixed_s1` ve `incident_adaptive_s1`: seed 1, aynı rota dosyaları (`incident_s1_*`),
loaded değerleri iki koşuda aynı. Mevcut eşikler (high_enter 10/20).

| Metrik | Fixed | Adaptive | Değişim |
|---|---|---|---|
| Ort. bekleme (sn) | 68,5 | 90,5 | −%32 |
| Zaman kaybı (sn) | 107,4 | 127,5 | −%19 |
| Tamamlanan araç | 2019 | 1850 | −%8 |
| Ort. yolculuk (sn) | 165,1 | 161,3 | +%2 |
| Ort. kuyruk | 11,8 | 11,1 | +%5 |
| Uygulanan kontrol | 0 | 23 | |

Fixed bekleme süresi (68,5 sn) Zeynep'in kendi makinesindeki inc1 ön koşusuyla aynı; deney
tekrarlanabilir. Yolculuk süresindeki iyileşme yanıltıcı: yalnızca varan araçlar üzerinden
hesaplanıyor ve adaptive'de 169 araç daha az yolculuğunu tamamladı.

### Karar dizisi (adaptive)

- **J2:** Tek karar. Kaza başladıktan ~10 sn sonra (t≈610) B'ye geçti (kuyruk 14,1, bekleme 31 sn)
  ve kaza boyunca B'de kaldı. Beklenen davranış: kazalı bulvara öncelik.
- **J3:** 23 karar, baştan sona B→C→B→C ping-pong, A'ya hiç dönmedi. Karar anındaki kuyruk
  3,3 ile 29,9 arasında değişiyor; değişimler min_control_interval (60 sn) izin verdikçe geliyor.
  Kaza öncesinde de aynı davranış var, yani sorun senaryodan değil karar mantığından kaynaklanıyor.
- **J4:** Plan değişimi yok. Seviye low/medium/high arasında titriyor: kuyruk 1–5 iken bekleme
  24–25 sn'ye çıkıp high'ı tetikliyor. Bekleme eşiği (20) bu kavşak için düşük.

### Yorum

Adaptive'in kötü sonucu J3'ün ping-pong'undan geliyor; surge'deki bulguyla (J3 16 değişim, −%16)
aynı. İki ayar ihtiyacı var: (1) eşikleri kalibre etmek, (2) B↔C geçişine pay eklemek.
J2'nin tek ve yerinde kararı, kalibre edilmiş eşiklerle adaptive'in incident'ta fark yaratabileceğini
gösteriyor.
