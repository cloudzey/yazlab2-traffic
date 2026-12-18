"""Kuyruk dağılımı: normal_fixed_s1 vs surge_fixed_s1, kavşak başına (Gün 8 Blok 3, kalibrasyon).
Kullanım: python analysis/hist_queue.py  ->  figures/hist_queue.png"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RUNS = ["normal_fixed_s1", "surge_fixed_s1"]
NAMES = {"cluster_2043": "J2", "cluster_1823": "J3", "cluster_1358": "J4"}

frames = []
for run in RUNS:
    d = pd.read_csv(f"results/{run}/junction_metrics.csv")
    d = d[d["sim_time"] > 300]                       # ilk 5 dk ısınma, ağ henüz boş
    d["kavsak"] = d["junction_id"].str[:12].map(NAMES)
    d["run"] = run
    frames.append(d)
df = pd.concat(frames)

os.makedirs("figures", exist_ok=True)
fig, axes = plt.subplots(1, 3, figsize=(15, 4), sharey=True)
for ax, j in zip(axes, ["J2", "J3", "J4"]):
    for run in RUNS:
        q = df[(df.kavsak == j) & (df.run == run)]["queue_length"]
        ax.hist(q, bins=range(0, int(df.queue_length.max()) + 2), alpha=0.5, density=True, label=run)
    qn = df[(df.kavsak == j) & (df.run == "normal_fixed_s1")]["queue_length"]
    p50, p95, p99 = qn.quantile([0.5, 0.95, 0.99])
    for p, ls in ((p50, ":"), (p95, "--"), (p99, "-.")):
        ax.axvline(p, color="k", ls=ls, lw=1)
    ax.set_title(f"{j}  (normal p50={p50:.0f}, p95={p95:.0f}, p99={p99:.0f})")
    ax.set_xlabel("kuyruk (araç)")
    print(f"{j}: normal p50={p50:.1f} p95={p95:.1f} p99={p99:.1f} | "
          f"surge p95={df[(df.kavsak == j) & (df.run == 'surge_fixed_s1')]['queue_length'].quantile(0.95):.1f}")
axes[0].set_ylabel("oran")
axes[0].legend()
plt.tight_layout()
plt.savefig("figures/hist_queue.png", dpi=150)
print("yazıldı: figures/hist_queue.png")