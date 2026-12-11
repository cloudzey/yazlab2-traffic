# Sinyal Planları (A / B / C)

Üretim: `python tools/make_plans.py --net sumo/data/net.net.xml --tls <3 TLS id> --delta 12 --out sumo/tls/plans.add.xml`
Doğrulama: `python tools/check_plans.py` (TLS id'lerini `.env`'den okur)

- **Plan A** = ağın mevcut sabit planı (SUMO programID `0`)
- **Plan B** = 1. yeşil faz (bulvar) +12 sn, 2. yeşil faz −12 sn
- **Plan C** = 2. yeşil faz (yan yol) +12 sn, 1. yeşil faz −12 sn
- Sarı fazlara dokunulmaz; çevrim süresi üç planda da **90 sn**.

| Kavşak | TLS id (kısa) | A | B | C |
|---|---|---|---|---|
| J2 | cluster_2043023758_… | 39/6/39/6 | 51/6/27/6 | 27/6/51/6 |
| J3 | cluster_1823532836_… | 39/6/39/6 | 51/6/27/6 | 27/6/51/6 |
| J4 | cluster_13584503354_… | 42/3/42/3 | 54/3/30/3 | 30/3/54/3 |

## Hangi faz hangi yön?

| Kavşak | Yeşil faz 1 (bulvar, 2 şeritli) | Yeşil faz 2 (yan yol, tek şeritli) |
|---|---|---|
| J2 | 193786250#4_0/1, 206145855#4_0/1 | -206422736#2_0, 206422734#11_0 |
| J3 | 193786250#10_0/1, 228663719#8_0/1 | 1154015686#3_0, 206145868#8_0 |
| J4 | 171298028#5_0/1, 228663719#1_0/1 | -228516547#1_0, 206145951#0_0 |

**Yorum:** Surge akışı (`694260539#4 → 171298028#8`) ve incident kenarı (`193786250#8`) bulvar üzerindedir, yani bu durumlarda **Plan B** kuyruğu azaltmalıdır. Incident senaryosundaki side_join akışı (`206145868#7 → …`) J3'e yan yoldan girer, dolayısıyla J3'te yan yol kuyruğu büyürse **Plan C** uygundur.

Not: `sumo/tls/plans.add.xml` yüklenince SUMO en son tanımlanan programı (C) aktif yapar; sim-bridge başlangıçta baz planı (`0`) açıkça seçer.