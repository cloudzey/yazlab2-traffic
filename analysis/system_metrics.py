"""Sistem metrikleri (final adaptif koşular, seed 1-3): uçtan uca gecikme, karar gecikmesi, kayıt/sn, kontrol sayısı.
Kullanım: python analysis/system_metrics.py > docs/system_metrics.md"""
import pandas as pd

r = pd.read_csv("results/summary_runs.csv")
r = r[(r["mode"] == "adaptive") & (r["seed"].isin([1, 2, 3]))]
g = r.groupby("scenario").agg(
    n=("run_id", "count"),
    e2e=("e2e_latency_ms_mean", "mean"),
    e2e_p95=("e2e_latency_ms_p95", "mean"),
    lag=("decision_lag_sim_s", "mean"),
    rps=("raw_per_second", "mean"),
    ctl=("n_plan_changes", "mean"),
)
print("| Senaryo | Koşu | Uçtan uca gecikme ort. (sn) | p95 (sn) | Karar→uygulama (sim-sn) | Kayıt/sn | Plan değişimi / koşu |")
print("|---|---|---|---|---|---|---|")
for sc, x in g.iterrows():
    print(f"| {sc} | {int(x.n)} | {x.e2e/1000:.1f} | {x.e2e_p95/1000:.1f} | {x.lag:.1f} | {x.rps:.1f} | {x.ctl:.1f} |")
a = r
print(f"| **tümü** | {len(a)} | **{a.e2e_latency_ms_mean.mean()/1000:.1f}** | **{a.e2e_latency_ms_p95.mean()/1000:.1f}** | "
      f"**{a.decision_lag_sim_s.mean():.1f}** | **{a.raw_per_second.mean():.1f}** | **{a.n_plan_changes.mean():.1f}** |")
print("\nUçtan uca gecikme: SUMO'da ölçümün üretilmesi → kararın SUMO'da uygulanması (gerçek zaman). "
      "Karar→uygulama: pencere bitişinden planın uygulanmasına geçen simülasyon süresi.")