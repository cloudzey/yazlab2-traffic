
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
