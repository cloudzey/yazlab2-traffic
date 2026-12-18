"""Rapor için grafikler. Kullanım:  python analysis/make_figures.py results/ figures/"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TITLES = {"waiting_time_mean": "Ortalama bekleme süresi (sn)", "queue_mean": "Ortalama kuyruk (araç)",
          "travel_time_mean": "Ortalama seyahat süresi (sn)", "throughput": "Throughput (varan araç)",
          "mean_speed": "Ortalama hız (m/s)", "stops_mean": "Araç başına duruş sayısı"}


def bar_charts(res, out):
    s = pd.read_csv(os.path.join(res, "summary.csv"))
    for met, title in TITLES.items():
        d = s[s.metric == met]
        if d.empty:
            continue
        x = np.arange(len(d)); w = 0.38
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.bar(x - w/2, d.fixed_mean, w, yerr=d.fixed_std, capsize=3, label="Fixed-time", color="#8a9bb0")
        ax.bar(x + w/2, d.adaptive_mean, w, yerr=d.adaptive_std, capsize=3, label="Adaptive", color="#2a7f8e")
        for i, (_, r) in enumerate(d.iterrows()):
            ax.text(i, max(r.fixed_mean, r.adaptive_mean) * 1.02, f"{r.improvement_pct:+.0f}%", ha="center", fontsize=8)
        ax.set_xticks(x); ax.set_xticklabels(d.scenario); ax.set_title(title); ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout(); fig.savefig(os.path.join(out, f"bar_{met}.png"), dpi=200); plt.close(fig)


def timeseries(res, out, seed=1):
    for sc in sorted({d.rsplit("_", 2)[0] for d in os.listdir(res) if os.path.isdir(os.path.join(res, d))}):
        fig, ax = plt.subplots(figsize=(6.5, 3.4))
        ok = False
        for mode, col in (("fixed", "#8a9bb0"), ("adaptive", "#2a7f8e")):
            p = os.path.join(res, f"{sc}_{mode}_s{seed}", "junction_metrics.csv")
            if not os.path.exists(p):
                continue
            df = pd.read_csv(p)
            df["bin"] = (df.sim_time // 30) * 30
            ts = df.groupby("bin").queue_length.mean()
            ax.plot(ts.index, ts.values, label=mode, color=col); ok = True
        if ok:
            ax.set_xlabel("Simülasyon zamanı (sn)"); ax.set_ylabel("Ort. kuyruk (araç)")
            ax.set_title(f"{sc}: kuyruk uzunluğu (seed {seed})"); ax.legend(frameon=False)
            ax.spines[["top", "right"]].set_visible(False)
            fig.tight_layout(); fig.savefig(os.path.join(out, f"ts_queue_{sc}.png"), dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    res, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    bar_charts(res, out); timeseries(res, out)
    print("grafikler:", sorted(os.listdir(out)))
