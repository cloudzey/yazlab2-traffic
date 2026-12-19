"""Rapor için grafikler. Kullanım:  python analysis/make_figures.py results/ figures/
- bar_<metrik>.png : senaryo başına sabit zamanlı vs adaptif (summary.csv; ayar seed'i 9 hariç)
- ts_queue_<senaryo>.png : kuyruk zaman serisi (seed 1), olay aralığı sarı bantla işaretli"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

TITLES = {"waiting_time_mean": "Ortalama bekleme süresi (sn)", "queue_mean": "Ortalama kuyruk (araç)",
          "travel_time_mean": "Ortalama seyahat süresi (sn)", "throughput": "Throughput (varan araç)",
          "mean_speed": "Ortalama hız (m/s)", "stops_mean": "Araç başına duruş sayısı"}
LABELS = {"fixed": "Sabit zamanlı", "adaptive": "Adaptif"}
COLORS = {"fixed": "#8a9bb0", "adaptive": "#2a7f8e"}
SC_NAMES = {"normal": "Normal", "surge": "Ani talep (surge)", "incident": "Kaza (incident)"}
EVENTS = {"surge": (300, 900, "ani talep"), "incident": (600, 1200, "kaza")}
GOOD, BAD = "#2e7d32", "#c62828"


def _nz(v):
    return 0.0 if pd.isna(v) else float(v)


def bar_charts(res, out):
    s = pd.read_csv(os.path.join(res, "summary.csv"))
    for met, title in TITLES.items():
        d = s[s.metric == met].reset_index(drop=True)
        if d.empty:
            continue
        x = np.arange(len(d)); w = 0.38
        fig, ax = plt.subplots(figsize=(6.5, 4))
        ax.bar(x - w/2, d.fixed_mean, w, yerr=d.fixed_std.fillna(0), capsize=3, label=LABELS["fixed"], color=COLORS["fixed"])
        ax.bar(x + w/2, d.adaptive_mean, w, yerr=d.adaptive_std.fillna(0), capsize=3, label=LABELS["adaptive"], color=COLORS["adaptive"])
        tops = [max(r.fixed_mean + _nz(r.fixed_std), r.adaptive_mean + _nz(r.adaptive_std)) for _, r in d.iterrows()]
        ymax = max(tops)
        for i, (_, r) in enumerate(d.iterrows()):
            imp = r.improvement_pct              # pozitif = adaptif daha iyi (metriğin yönüne göre)
            txt, col = ("fark yok", "#666666") if abs(imp) < 1 else (f"%{abs(imp):.0f} {'iyileşme' if imp > 0 else 'kötüleşme'}", GOOD if imp > 0 else BAD)
            ax.text(i, tops[i] + ymax * 0.03, txt, ha="center", fontsize=9, fontweight="bold", color=col)
        ax.set_ylim(0, ymax * 1.18)
        ax.set_xticks(x); ax.set_xticklabels([SC_NAMES.get(v, v) for v in d.scenario])
        ax.set_title(title)
        ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout(); fig.savefig(os.path.join(out, f"bar_{met}.png"), dpi=200); plt.close(fig)


def timeseries(res, out, seed=1):
    scs = sorted({m.group(1) for d in os.listdir(res) if (m := re.match(r"(.+)_(fixed|adaptive)_s\d+$", d))})
    for sc in scs:
        fig, ax = plt.subplots(figsize=(6.5, 3.6))
        ok = False
        if sc in EVENTS:
            a, b, name = EVENTS[sc]
            ax.axvspan(a, b, color="#f4c542", alpha=0.18, label=f"{name} ({a}-{b} sn)")
        for mode in ("fixed", "adaptive"):
            p = os.path.join(res, f"{sc}_{mode}_s{seed}", "junction_metrics.csv")
            if not os.path.exists(p):
                continue
            df = pd.read_csv(p)
            df["bin"] = (df.sim_time // 30) * 30
            ts = df.groupby("bin").queue_length.mean()
            ax.plot(ts.index, ts.values, label=LABELS[mode], color=COLORS[mode], lw=1.8); ok = True
        if ok:
            ax.set_xlabel("Simülasyon zamanı (sn)"); ax.set_ylabel("Ort. kuyruk (araç)")
            ax.set_title(f"{SC_NAMES.get(sc, sc)}: kuyruk uzunluğu (seed {seed})")
            ax.legend(frameon=False, loc="upper left")
            ax.spines[["top", "right"]].set_visible(False)
            fig.tight_layout(); fig.savefig(os.path.join(out, f"ts_queue_{sc}.png"), dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    res, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    bar_charts(res, out); timeseries(res, out)
    print("grafikler:", sorted(os.listdir(out)))