"""Ayar (tuning) turlarını karşılaştırır. İlk klasör referanstır (sabit zamanlı).
Kullanım: python analysis/tuning_compare.py results/surge_fixed_s9 results/surge_adaptive_s9 results/surge_adaptive_s9_r1"""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_results import parse_tripinfo  # noqa: E402

SHORT = {"cluster_2043": "J2", "cluster_1823": "J3"}   # geri kalan J4

ref = None
for d in sys.argv[1:]:
    name = os.path.basename(os.path.normpath(d))
    t = parse_tripinfo(os.path.join(d, "tripinfo.xml"))
    info = json.load(open(os.path.join(d, "run_info.json")))
    cl = pd.read_csv(os.path.join(d, "control_log.csv"))
    per, pp = "", 0
    if len(cl):
        cl = cl.sort_values("sim_time_applied")
        j = cl["junction_id"].astype(str).str[:12].map(lambda s: SHORT.get(s, "J4"))
        per = " ".join(f"{k}={v}" for k, v in j.value_counts().sort_index().items())
        prev = cl.groupby("junction_id")["target_plan"].shift()
        pp = int((cl["target_plan"].isin(["B", "C"]) & prev.isin(["B", "C"]) & (cl["target_plan"] != prev)).sum())
    w = t["waiting_time_mean"]
    ref = w if ref is None else ref
    print(f"{name:26s} bekleme={w:6.1f}  iyilesme={(ref - w) / ref * 100:+6.1f}%  seyahat={t['travel_time_mean']:6.1f}"
          f"  varan={t['throughput']}  kontrol={info['n_control_applied']}  pingpong={pp}  {per}")