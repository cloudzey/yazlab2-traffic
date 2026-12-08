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
