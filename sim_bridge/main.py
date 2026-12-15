"""sim-bridge (Zeynep yazar): SUMO <-> Kafka köprüsü.
 - Her simülasyon saniyesinde her kavşak için metrik üretir ve traffic.raw'a gönderir.
 - traffic.control mesajı gelirse (yalnız adaptive modda) sinyal planını TraCI ile değiştirir, control_ack yollar.
 - Senaryo olayını (incident) uygular, sonuç dosyalarını RESULTS_DIR/<RUN_ID>/ altına yazar.
Çalıştırma (repo kökünden):   python -m sim_bridge.main
"""
import csv
import json
import os
import sys
import time

import traci
import yaml

from common.config import get
from common import kafka_io as kio

RUN_ID = get("RUN_ID", "dev")
SCENARIO = get("SCENARIO", "normal")
MODE = get("CONTROL_MODE", "fixed")            # fixed | adaptive
SEED = get("SEED", "1", int)
NET = get("SUMO_NET")
ROUTES = get("SUMO_ROUTES")                      # virgülle ayrılmış liste
ADDITIONAL = get("SUMO_ADDITIONAL", "sumo/tls/plans.add.xml")
TLS_IDS = [x.strip() for x in get("TLS_IDS").split(",")]
STEP_SLEEP = get("STEP_SLEEP", "0.2", float)     # her sim saniyesi sonrası bekleme (gerçek sn)
RESULTS_DIR = get("RESULTS_DIR", "results")
USE_GUI = get("SUMO_GUI", "0", bool)
SCEN_FILE = get("SCENARIOS_FILE", "config/scenarios.yaml")
T_RAW = get("TOPIC_RAW", "traffic.raw")
T_CTRL = get("TOPIC_CONTROL", "traffic.control")
T_ACK = get("TOPIC_ACK", "traffic.control_ack")

scen_cfg = yaml.safe_load(open(SCEN_FILE, encoding="utf-8-sig"))
SIM_END = int(scen_cfg["sim_end"])
INCIDENT = scen_cfg["scenarios"][SCENARIO].get("incident")


def build_junction_info():
    """Her kavşak için: gelen şeritler, baz plan id'si, yeşil faz başına şeritler."""
    info = {}
    for tls in TLS_IDS:
        lanes = sorted(set(traci.trafficlight.getControlledLanes(tls)))
        # DİKKAT: plans.add.xml yüklenince SUMO en son tanımlı programı (C) aktif yapar.
        # Baz planı (A) biz seçip açıkça başlatıyoruz: B ve C dışındaki program = baseline.
        logics = traci.trafficlight.getAllProgramLogics(tls)
        base_logic = [l for l in logics if l.programID not in ("B", "C")][0]
        base_id = base_logic.programID
        traci.trafficlight.setProgram(tls, base_id)
        logic = base_logic
        links = traci.trafficlight.getControlledLinks(tls)
        phase_lanes = []
        for ph in logic.phases:
            s = ph.state
            if ("G" in s or "g" in s) and ("y" not in s.lower()):
                ls = set()
                for i, ch in enumerate(s):
                    if ch in "Gg":
                        for link in links[i]:
                            ls.add(link[0])
                phase_lanes.append(sorted(ls))
        info[tls] = {"lanes": lanes, "plans": {"A": base_id, "B": "B", "C": "C"}, "phase_lanes": phase_lanes}
        print(f"[sim-bridge] {tls}: {len(lanes)} şerit, {len(phase_lanes)} yeşil faz, baz plan='{base_id}'")
    return info


def lane_queue(lanes):
    return sum(traci.lane.getLastStepHaltingNumber(l) for l in lanes)


def junction_metrics(inf):
    lanes = inf["lanes"]
    veh = sum(traci.lane.getLastStepVehicleNumber(l) for l in lanes)
    wait_total = sum(traci.lane.getWaitingTime(l) for l in lanes)
    speed_sum = sum(traci.lane.getLastStepMeanSpeed(l) * traci.lane.getLastStepVehicleNumber(l) for l in lanes)
    occ = sum(traci.lane.getLastStepOccupancy(l) for l in lanes) / max(1, len(lanes))
    pq = [lane_queue(pl) for pl in inf["phase_lanes"]] + [0, 0]
    return {
        "queue_length": lane_queue(lanes),
        "waiting_time": round(wait_total / veh, 3) if veh else 0.0,
        "mean_speed": round(speed_sum / veh, 3) if veh else 0.0,
        "occupancy": round(occ, 3),
        "vehicle_count": veh,
        "queue_p0": pq[0],   # 1. yeşil fazın servis ettiği şeritlerdeki kuyruk
        "queue_p1": pq[1],   # 2. yeşil faz
    }


def apply_incident(t, state):
    if not INCIDENT:
        return
    edge = INCIDENT["edge"]
    n = traci.edge.getLaneNumber(edge)
    if t >= INCIDENT["start"] and not state["on"]:
        state["orig"] = [traci.lane.getMaxSpeed(f"{edge}_{i}") for i in range(n)]
        for i in range(n):
            traci.lane.setMaxSpeed(f"{edge}_{i}", float(INCIDENT["speed"]))
        state["on"] = True
        print(f"[sim-bridge] t={t:.0f}: INCIDENT başladı ({edge})")
    if t >= INCIDENT["end"] and state["on"] and not state.get("done"):
        for i in range(n):
            traci.lane.setMaxSpeed(f"{edge}_{i}", state["orig"][i])
        state["done"] = True
        print(f"[sim-bridge] t={t:.0f}: INCIDENT bitti")


def main():
    print(f"[sim-bridge] başladı: run_id={RUN_ID} senaryo={SCENARIO} seed={SEED} mod={MODE} step_sleep={STEP_SLEEP} gui={USE_GUI}")
    out_dir = os.path.join(RESULTS_DIR, RUN_ID)
    os.makedirs(out_dir, exist_ok=True)
    cmd = ["sumo-gui" if USE_GUI else "sumo", "-n", NET, "-r", ROUTES, "--seed", str(SEED),
           "--end", str(SIM_END), "--no-step-log", "true",
           "--tripinfo-output", os.path.join(out_dir, "tripinfo.xml"),
           "--tripinfo-output.write-unfinished", "true",
           "--summary-output", os.path.join(out_dir, "summary.xml")]
    if ADDITIONAL and os.path.exists(ADDITIONAL):
        cmd += ["-a", ADDITIONAL]
    if USE_GUI:
        cmd += ["--start", "true", "--quit-on-end", "true"]
    traci.start(cmd)
    info = build_junction_info()

    producer = kio.make_producer()
    consumer = kio.make_consumer([T_CTRL], group_id=f"simbridge-{RUN_ID}")

    f_met = open(os.path.join(out_dir, "junction_metrics.csv"), "w", newline="")
    w_met = csv.writer(f_met)
    w_met.writerow(["sim_time", "junction_id", "queue_length", "waiting_time", "mean_speed", "occupancy",
                    "vehicle_count", "active_plan"])
    f_ctl = open(os.path.join(out_dir, "control_log.csv"), "w", newline="")
    w_ctl = csv.writer(f_ctl)
    w_ctl.writerow(["decision_id", "junction_id", "target_plan", "level", "sim_time_applied", "window_end",
                    "t_emit_ms", "t_spark_ms", "t_decision_ms", "t_applied_ms"])

    inc_state = {"on": False}
    n_raw, n_ctl = 0, 0
    wall0 = time.time()
    while traci.simulation.getTime() < SIM_END:
        traci.simulationStep()
        t = traci.simulation.getTime()
        apply_incident(t, inc_state)
        t_emit = kio.now_ms()
        for tls in TLS_IDS:
            m = junction_metrics(info[tls])
            plan_id = traci.trafficlight.getProgram(tls)
            plan_name = next((k for k, v in info[tls]["plans"].items() if v == plan_id), plan_id)
            msg = {"run_id": RUN_ID, "scenario": SCENARIO, "mode": MODE, "seed": SEED,
                   "junction_id": tls, "sim_time": t, "t_emit_ms": t_emit, "active_plan": plan_name, **m}
            kio.send_json(producer, T_RAW, msg, key=tls)
            n_raw += 1
            w_met.writerow([t, tls, m["queue_length"], m["waiting_time"], m["mean_speed"], m["occupancy"],
                            m["vehicle_count"], plan_name])
        # --- kontrol mesajlarını uygula (adaptive modda) ---
        while True:
            c = kio.poll_json(consumer, 0.0)
            if c is None:
                break
            if c.get("run_id") != RUN_ID or MODE != "adaptive":
                continue
            tls, plan = c.get("junction_id"), c.get("target_plan")
            if tls not in info or plan not in info[tls]["plans"]:
                print(f"[sim-bridge] t={t:.0f}: UYARI geçersiz kontrol atlandı (junction={tls}, plan={plan})")
                continue
            traci.trafficlight.setProgram(tls, info[tls]["plans"][plan])
            ack = dict(c, t_applied_ms=kio.now_ms(), sim_time_applied=t, success=True)
            kio.send_json(producer, T_ACK, ack, key=tls)
            w_ctl.writerow([c["decision_id"], tls, plan, c.get("level"), t, c.get("window_end"),
                            c.get("t_emit_ms"), c.get("t_spark_ms"), c.get("t_decision_ms"), ack["t_applied_ms"]])
            n_ctl += 1
            print(f"[sim-bridge] t={t:.0f}: {tls} -> plan {plan}")
        if STEP_SLEEP > 0:
            time.sleep(STEP_SLEEP)

    producer.flush(5)
    f_met.close(); f_ctl.close()
    traci.close()
    wall = time.time() - wall0
    json.dump({"run_id": RUN_ID, "n_raw": n_raw, "n_control_applied": n_ctl, "wall_seconds": round(wall, 2),
               "raw_per_second": round(n_raw / wall, 2)}, open(os.path.join(out_dir, "run_info.json"), "w"))
    print(f"[sim-bridge] bitti: {n_raw} raw mesaj, {n_ctl} kontrol, {wall:.0f} sn")


if __name__ == "__main__":
    main()