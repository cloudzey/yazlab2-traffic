"""Fixed / v1 / v2 bekleme süresini seed bazında karşılaştırır (eşleştirilmiş).
Kullanım: python analysis/compare_versions.py > docs/final_table.md"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_results import parse_tripinfo  # noqa: E402


def wait(path):
    return parse_tripinfo(os.path.join(path, "tripinfo.xml"))["waiting_time_mean"]


print("| Senaryo | Seed | Fixed | v1 adaptif | v1 fark | v2 adaptif | v2 fark |")
print("|---|---|---|---|---|---|---|")
for sc in ("normal", "surge", "incident"):
    d1, d2 = [], []
    for s in (1, 2, 3):
        f = wait(f"results/{sc}_fixed_s{s}")
        a1 = wait(f"results/_v1_adaptive/{sc}_adaptive_s{s}")
        a2 = wait(f"results/{sc}_adaptive_s{s}")
        p1, p2 = (f - a1) / f * 100, (f - a2) / f * 100
        d1.append(p1); d2.append(p2)
        print(f"| {sc} | {s} | {f:.1f} | {a1:.1f} | {p1:+.1f}% | {a2:.1f} | {p2:+.1f}% |")
    print(f"| **{sc} ort.** | | | | **{sum(d1)/3:+.1f}%** | | **{sum(d2)/3:+.1f}%** |")
print("\nFark = (fixed - adaptif) / fixed; pozitif = adaptif daha iyi (bekleme daha kısa).")