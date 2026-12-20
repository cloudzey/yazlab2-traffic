"""Tur 3 karar tablosu: v2 ve v3'ü, aynı seed'in fixed koşusuna göre karşılaştırır (seed 9 ve 10).
Kullanım: python analysis/v3_check.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_results import parse_tripinfo  # noqa: E402


def wait(run):
    p = os.path.join("results", run, "tripinfo.xml")
    return parse_tripinfo(p)["waiting_time_mean"] if os.path.exists(p) else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


ok_all, better_any = True, False
for sc in ("normal", "surge", "incident"):
    i2, i3 = [], []
    for s in (9, 10):
        f = wait(f"{sc}_fixed_s{s}")
        v2 = mean([wait(f"{sc}_adaptive_s{s}_v2a"), wait(f"{sc}_adaptive_s{s}_v2b")])
        v3 = wait(f"{sc}_adaptive_s{s}_v3")
        if None in (f, v2, v3):
            print(f"{sc} s{s}: EKSIK koşu (fixed={f}, v2={v2}, v3={v3})")
            continue
        a, b = (f - v2) / f * 100, (f - v3) / f * 100
        i2.append(a); i3.append(b)
        print(f"{sc:8s} s{s:<2d} fixed={f:6.1f}  v2={v2:6.1f} ({a:+5.1f}%)  v3={v3:6.1f} ({b:+5.1f}%)")
    if i2 and i3:
        d = mean(i3) - mean(i2)
        print(f"{sc:8s} ORT  v2 {mean(i2):+5.1f}%  v3 {mean(i3):+5.1f}%  fark {d:+5.1f} puan\n")
        ok_all &= d >= -5
        better_any |= d > 5
print("KARAR:", "v3 KABUL" if ok_all and better_any else "v3 RED (v2'de kal)",
      f"(hiçbir senaryoda 5 puandan fazla kötü değil: {ok_all}; en az birinde 5 puandan fazla iyi: {better_any})")