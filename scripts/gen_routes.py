"""Bir senaryo + seed için rota dosyalarını üretir (arka plan trafiği + senaryo akışları).
Kullanım:
    python scripts/gen_routes.py --net sumo/data/net.net.xml --scenario surge --seed 1 --out sumo/routes
Çıktı: <out>/<scenario>_s<seed>_bg.rou.xml  ve  <out>/<scenario>_s<seed>_flows.rou.xml
Fixed ve adaptive koşuları AYNI dosyaları kullanır (adil karşılaştırma)."""
import argparse
import os
import subprocess
import sys

import sumo
import yaml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--net", required=True)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="config/scenarios.yaml")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8-sig"))
    sc = cfg["scenarios"][a.scenario]
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, f"{a.scenario}_s{a.seed}")

    rt = os.path.join(sumo.SUMO_HOME, "tools", "randomTrips.py")
    subprocess.run([
        sys.executable, rt, "-n", a.net,
        "-o", base + "_trips.xml", "-r", base + "_bg.rou.xml",
        "-b", "0", "-e", str(cfg["sim_end"]), "-p", str(cfg["background_period"]),
        "--seed", str(a.seed), "--prefix", "bg",
        "--trip-attributes", 'departLane="best" departSpeed="max"',
    ], check=True, stdout=subprocess.DEVNULL)

    with open(base + "_flows.rou.xml", "w") as f:
        f.write("<routes>\n")
        for fl in sc.get("flows", []):
            f.write(f'    <flow id="{fl["id"]}" from="{fl["from"]}" to="{fl["to"]}" '
                    f'begin="{fl["begin"]}" end="{fl["end"]}" vehsPerHour="{fl["vehs_per_hour"]}" '
                    f'departLane="best" departSpeed="max"/>\n')
        f.write("</routes>\n")
    print("yazıldı:", base + "_bg.rou.xml", base + "_flows.rou.xml")


if __name__ == "__main__":
    main()
