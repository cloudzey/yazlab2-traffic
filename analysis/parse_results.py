"""results/<run_id>/ klasörlerinden metrikleri hesaplar.
Çıktılar: results/summary_runs.csv (her koşu), results/summary.csv (senaryo x mod ortalama ± std, % iyileşme).
Kullanım:  python analysis/parse_results.py results/"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

LOWER_BETTER = ["waiting_time_mean", "time_loss_mean", "travel_time_mean", "stops_mean", "queue_mean"]
HIGHER_BETTER = ["throughput", "mean_speed"]
TUNING_SEEDS = {9, 10}   # ayar (tuning) seed'i: summary_runs.csv'de görünür, final özetine (summary.csv) girmez


def parse_tripinfo(path):
    wait, loss, stops, dur_fin, fin, unfin = [], [], [], [], 0, 0
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag != "tripinfo":
            continue
        finished = float(el.get("arrival")) >= 0       # arrival=-1: simülasyon bitişinde yolda olan araç
        wait.append(float(el.get("waitingTime")))
        loss.append(float(el.get("timeLoss")))
        stops.append(float(el.get("waitingCount")))
        if finished:
            fin += 1
            dur_fin.append(float(el.get("duration")))
        else:
            unfin += 1
        el.clear()
    return {"waiting_time_mean": np.mean(wait), "time_loss_mean": np.mean(loss), "stops_mean": np.mean(stops),
            "travel_time_mean": np.mean(dur_fin) if dur_fin else np.nan, "throughput": fin, "unfinished": unfin}


def parse_summary(path):
    sp = []
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag == "step" and int(el.get("running")) > 0:
            sp.append(float(el.get("meanSpeed")))
        el.clear()
    return {"mean_speed": np.mean(sp) if sp else np.nan}


def parse_run(d):
    run_id = os.path.basename(d.rstrip("/"))
    m = re.match(r"(.+)_(fixed|adaptive)_s(\d+)$", run_id)
    if not m:
        return None
    row = {"run_id": run_id, "scenario": m.group(1), "mode": m.group(2), "seed": int(m.group(3))}
    row.update(parse_tripinfo(os.path.join(d, "tripinfo.xml")))
    row.update(parse_summary(os.path.join(d, "summary.xml")))
    jm = pd.read_csv(os.path.join(d, "junction_metrics.csv"))
    row["queue_mean"] = jm["queue_length"].mean()
    row["queue_max"] = jm["queue_length"].max()
    info = json.load(open(os.path.join(d, "run_info.json")))
    row["raw_per_second"] = info["raw_per_second"]
    row["n_plan_changes"] = info["n_control_applied"]
    cl = pd.read_csv(os.path.join(d, "control_log.csv"))
    if len(cl):
        e2e = cl["t_applied_ms"] - cl["t_emit_ms"]
        row["e2e_latency_ms_mean"] = e2e.mean()
        row["e2e_latency_ms_p95"] = e2e.quantile(0.95)
        row["decision_lag_sim_s"] = (cl["sim_time_applied"] - cl["window_end"]).mean()
    return row


def main(res):
    rows = [parse_run(os.path.join(res, d)) for d in sorted(os.listdir(res)) if os.path.isdir(os.path.join(res, d))]
    runs = pd.DataFrame([r for r in rows if r])
    if runs.empty:
        print(f"{res} altında <senaryo>_<mod>_s<seed> biçiminde koşu klasörü bulunamadı; hiçbir dosya yazılmadı.\n"
              "Final koşu klasörleri depoda yoktur. Önce scripts/run_experiments.py ile koşuları yapın.")
        sys.exit(1)
    runs.to_csv(os.path.join(res, "summary_runs.csv"), index=False)

    runs = runs[~runs["seed"].isin(TUNING_SEEDS)]   # sonuçlara göre ayar suçlamasını önler
    metrics = LOWER_BETTER + HIGHER_BETTER
    g = runs.groupby(["scenario", "mode"])[metrics].agg(["mean", "std"])
    out = []
    for sc in runs["scenario"].unique():
        for met in metrics:
            f = runs[(runs.scenario == sc) & (runs["mode"] == "fixed")][met]
            ad = runs[(runs.scenario == sc) & (runs["mode"] == "adaptive")][met]
            if f.empty or ad.empty:
                continue
            fm, am = f.mean(), ad.mean()
            imp = (fm - am) / fm * 100 if met in LOWER_BETTER else (am - fm) / fm * 100
            out.append({"scenario": sc, "metric": met, "fixed_mean": fm, "fixed_std": f.std(),
                        "adaptive_mean": am, "adaptive_std": ad.std(), "improvement_pct": imp, "n_seeds": len(f)})
    summ = pd.DataFrame(out)
    summ.to_csv(os.path.join(res, "summary.csv"), index=False)
    print(summ.round(2).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results")
