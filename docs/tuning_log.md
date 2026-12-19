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