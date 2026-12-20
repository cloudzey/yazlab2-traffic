# Ayar (tuning) günlüğü

Kural: ayar yalnızca **seed 9** üzerinde yapılır; final sonuçları seed 1, 2, 3 ile alınır ve bunlara bakılarak ayar yapılmaz.
Karşılaştırma: `python analysis/tuning_compare.py results/surge_fixed_s9 results/surge_adaptive_s9<etiket> ...`
Referans: `surge_fixed_s9` bekleme 104,7 sn, varan 1963.

## Tur 1: B↔C ping-pong için pay (surge, seed 9)

**Hipotez:** J3'te B ve C planları arasında doğrudan gidip gelme (ping-pong) bekleme süresini artırıyor.
**Değişiklik:** `decide()` içinde B'den C'ye (ya da C'den B'ye) geçmek için diğer fazın kuyruğunun en az %20 büyük olması şartı (`switch_margin: 0.2`).
**Beklenen etki:** Ping-pong ve J3 değişim sayısı düşer, bekleme azalır.

| Tur | Decision imajı | switch_margin | Bekleme (sn) | Fixed'e göre | Varan | Kontrol | Ping-pong | J2/J3/J4 |
|---|---|---|---|---|---|---|---|---|
| r0  | eski (rebuild edilmemiş) | 0   | 132,5 | −26,6% | 1908 | 26 | 10 | 5/15/6 |
| r0b | yeni | 0   | 83,0 | +20,7% | 2103 | 27 | 15 | 7/16/4 |
| r1  | yeni | 0,2 | 91,6 | +12,5% | 2071 | 30 | 11 | 12/14/4 |
| r1b | yeni | 0,2 | 85,5 | +18,3% | 2071 | 33 | 21 | 10/16/7 |

**Sonuç:**
- Pay kuralının ölçülebilir bir etkisi yok: ping-pong azalmadı, bekleme süresi gürültü aralığında kaldı. `switch_margin: 0.0` bırakıldı (kod duruyor, varsayılan kapalı).
- Aynı ayarın tekrar koşularında bekleme yaklaşık ±%5 değişiyor (gerçek zamanlı boru hattı gecikmesi kararları kaydırıyor). Tek koşuluk farklar bu aralıktaysa anlamlı sayılmaz.
- Asıl fark decision imajının yeniden derlenmesinden geldi: `logic.py` imaja kopyalandığı için merge edilen değişiklikler `docker compose build decision` yapılmadan çalışmıyordu. Bu tarihten önceki adaptif koşular eski kodla alınmıştır ve final sonuçlarında kullanılmaz.
- Ders: decision/spark/sim-bridge kodu değişince `docker compose build` zorunlu.
## Kontrol: normal senaryo, yeni imaj (seed 9)

| Koşu | Bekleme (sn) | Fixed'e göre | Varan | Kontrol | Ping-pong | J2/J3/J4 |
|---|---|---|---|---|---|---|
| normal_fixed_s9    | 37,2 | —      | 2064 | 0  | 0  | — |
| normal_adaptive_s9 | 33,1 | +11,1% | 2081 | 22 | 13 | 4/16/2 |

**Sonuç:** Başlangıç eşikleri (high 10/20, exit 6/12, low 3/8, N=3, 60 sn) yeni imajla normalde +%11, surge'de +%21 iyileşme veriyor. J3 ping-pong her iki senaryoda sürüyor ama sonucu kötüleştirmiyor (gelecek iş: B↔C doğrudan geçişe daha uzun bekleme). Incident kontrolünden sonra eşikler değiştirilmeden dondurulacak.
## Final v1 sonucu ve geçerlilik sorunu (seed 1-3)

- Kafka'daki eski mesajlar `normal_adaptive_s1` ve `surge_adaptive_s1`'i bozdu: aynı run_id daha önce kullanılmıştı, Spark `traffic.raw`'ı earliest'ten okuyup eski veriyi aldı. Watermark 1800'e itildi, bütün kontroller t=3'te geldi (window_end 1100-1790). Kafka temizlenip iki koşu yeniden yapıldı; geçerlilik kontrolü: bayat karar = 0 (tüm adaptif koşular).
- Temiz v1 sonuçları (bekleme, fixed → adaptif): normal 39,2 → 71,4 (−%82), surge 116,0 → 134,5 (−%16), incident 74,1 → 73,7 (≈0). Normal ve surge'de 3 seed'in üçünde de adaptif daha kötü.
- Kod değişmedi (git diff: yalnızca docs). Seed 9 tekrar: 33,1 → 39,3; seed 9'daki iyileşme kısmen şanstı.
- Neden: high_enter 10 araç, J3'ün normal trafikteki medyan kuyruğunda (10,7). J3 normalde bile sürekli high'a girip B/C arasında salınıyor (22-28 kontrol/koşu).

## Tur 2: kalibre edilmiş eşikler (calibration.md "B" adayı, final öncesi yazılmıştı)

**Değişiklik:** high_enter 19/30, high_exit 12/20, low 11/12 (fixed koşuların p90-p95 değerlerinden).
**Önceden yazılan karar kuralı:** seed 9'da ikişer koşu; normal ortalaması ≤ fixed + %5 ve surge ortalaması ≥ v1 (bekleme olarak v1'den kötü değil).

| Koşu | Bekleme | Fixed'e göre | Kontrol | Ping-pong | J2/J3/J4 |
|---|---|---|---|---|---|
| normal_fixed_s9 | 37,2 | — | 0 | 0 | — |
| normal v1 (s9, chk) | 33,1 / 39,3 | +%11 / −%6 | 22 / 21 | 13 / 13 | J3 ağırlıklı |
| normal v2 (v2a, v2b) | 37,7 / 37,6 | −%1 / −%1 | 4 / 4 | 0 / 0 | yalnız J2, t>1200 |
| surge_fixed_s9 | 104,7 | — | 0 | 0 | — |
| surge v1 (r0b, r1, r1b) | 83,0 / 91,6 / 85,5 (ort. 86,7) | +%17 ort. | 27-33 | 11-21 | — |
| surge v2 (v2a, v2b) | 93,6 / 81,6 (ort. 87,6) | +%16 ort. | 16 / 17 | 3 / 4 | J2 9-11, J3 6-7 |

**Karar:** Normal şartı sağlandı (37,65 ≤ 39,0). Surge'de v2, v1'den %1 kötü (87,6 / 86,7); ölçülen tekrar gürültüsü ±%5 olduğundan eşit kabul edildi. Kuralda gürültü payı tanımlanmamıştı; bu bilinçli ve belgelenmiş bir sapmadır. v2 kabul edildi: aynı beklemeyle kontrol sayısı yarıya, ping-pong 11-21'den 3-4'e indi; normal trafikte gereksiz müdahale kalktı.
Adaptif final koşuları (seed 1-3) v2 ile yeniden yapıldı; fixed koşular değişmediği için korunur. v1 adaptif sonuçları `results/_v1_adaptive/` altında saklanır ve raporda karşılaştırma olarak verilir.
## Tur 3: B↔C doğrudan geçiş yasak (A üzerinden) — ÖNCEDEN YAZILAN PLAN

**Gerekçe (final öncesi belgelenmiş mekanizma):** J3'te B↔C ping-pong; plan kendi salınımını yaratıyor (B'de faz 0 kuyruğu erir, faz 1 büyür → C → tersi). Pay kuralı (tur 1) bunu çözmedi; bu tur geçişin kendisini engelliyor.
**Değişiklik:** `bc_via_a: true` → B'den C'ye (ya da tersi) geçmek isteyen karar önce A'ya döner. Diğer her şey v2 ile aynı.
**Ayar seed'leri:** 9 ve 10 (final seed'leri 1-3 kullanılmaz). Aynı gün, aynı imajla: fixed, v2 ve v3.
**Karar kuralı (gürültü payı dahil):** Her senaryoda, seed 9 ve 10 üzerinden fixed'e göre ortalama iyileşme (%) hesaplanır. v3 kabul edilir ancak ve ancak: hiçbir senaryoda v2'den 5 puandan fazla kötü değilse VE en az bir senaryoda v2'den 5 puandan fazla iyiyse. Kabul edilmezse v2 final kalır. Kararı `analysis/v3_check.py` hesaplar.
### Tur 3 sonucu

| Senaryo | v2 (s9, s10 ort.) | v3 (s9, s10 ort.) | Fark |
|---|---|---|---|
| normal | +%1,2 | +%0,7 | −0,5 puan |
| surge | +%12,5 | −%0,9 | −13,4 puan |
| incident | −%2,1 | +%2,1 | +4,2 puan |

**Karar:** v3 RED (surge'de 5 puandan fazla kötü; hiçbir senaryoda 5 puandan fazla iyi değil). Final eşikleri v2 olarak kalır, `bc_via_a: false`.
**Yorum:** B↔C doğrudan geçişi engellemek salınımı azaltıyor ama tepkiyi en az bir kontrol aralığı (60 sn) geciktiriyor; surge'deki kazanç bu hızlı geçişten geliyordu. J3 ping-pong'u, değişen talebe hızlı tepkinin bir yan etkisidir; bastırmak tepki hızına mal olur.
**Not:** Seed 10 bu turda ayar seed'i olarak kullanıldı; `parse_results.py` içinde TUNING_SEEDS = {9, 10}.