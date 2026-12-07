# SUMO Ağı ve Seçilen Kavşaklar

**Kaynak:** `sumo/data/map.osm` (OpenStreetMap) → `netconvert` ile `sumo/data/net.net.xml`
**netconvert seçenekleri:** `--geometry.remove --junctions.join --tls.guess-signals --tls.join --tls.default-type static --keep-edges.by-vclass passenger --remove-edges.isolated --no-turnarounds.tls`

Ağ, Gazi Mustafa Kemal Bulvarı (Mehmet Ali Paşa – Yenişehir) çevresini kapsar. Bulvar ortası ayrılmış (refüjlü) bir arter olduğu için iki yöndeki düğümler `--junctions.join` ve `--tls.join` ile tek bir kavşak ve tek bir sinyal kontrolcüsünde birleştirilmiştir. Tüm sinyaller sabit zamanlı (static) olarak üretilmiştir; bu plan, deneylerdeki sabit zamanlı karşılaştırma tabanıdır (Plan A).

## Seçilen 3 kavşak

Üç kavşak aynı bulvar üzerinde art arda yer alır; aralarındaki mesafe yaklaşık 200 m (J2–J3) ve 420 m (J3–J4)'dür. Bu yakınlık nedeniyle bir kavşakta oluşan kuyruk komşu kavşağın akışını doğrudan etkiler.

| Kısa ad | Konum | TLS id | Faz | Çevrim | Faz süreleri (s) |
|---|---|---|---|---|---|
| J2 | Mehmet Ali Paşa, bulvar × yan sokaklar | `cluster_2043023758_2161447954_6518077559_6518077561_#6more` | 4 | 90 s | 39 / 6 / 39 / 6 |
| J3 | Bulvar × Adnan Menderes Bulvarı | `cluster_1823532836_2161447957_2161447964_2161447965_#4more` | 4 | 90 s | 39 / 6 / 39 / 6 |
| J4 | Yenişehir, bulvar × yan sokaklar | `cluster_13584503354_13584503355_2161448000_2161448007_#2more` | 4 | 90 s | 42 / 3 / 42 / 3 |

Faz yapısı her üç kavşakta aynıdır: **faz 0** bulvar yönü yeşil, **faz 1** sarı, **faz 2** yan yol (J3'te Adnan Menderes Bulvarı) yeşil, **faz 3** sarı. Faz durum dizileri `docs/tls_list.txt` dosyasındadır.

Ağın batı ucundaki Mehmet Ali Paşa T kavşağı da sinyalizedir ancak üç kollu olduğu için yedek olarak bırakılmıştır.

![SUMO ağı ve seçilen kavşaklar](img/network.png)
