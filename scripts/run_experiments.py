"""Deney koşucusu: senaryo x mod x seed döngüsünü otomatik çalıştırır.
Her koşuda boru hattı servisleri (spark, decision, sink) yeni RUN_ID ile yeniden başlatılır.

Her koşudan önce Kafka topic'leri silinip yeniden oluşturulur ve o RUN_ID'nin ClickHouse satırları silinir.
Böylece --force ile aynı RUN_ID tekrar koşulduğunda önceki denemenin mesajları (Spark ve consumer'lar
earliest'ten okuduğu için) yeni koşuya karışmaz.

Kullanım (repo kökünden, docker compose'un çalıştığı makinede):
    python scripts/run_experiments.py --scenarios normal surge incident --modes fixed adaptive --seeds 1 2 3
"""
import argparse
import itertools
import os
import subprocess
import sys
import time

from dotenv import dotenv_values

KAFKA_TOPICS_SH = ["docker", "compose", "exec", "-T", "kafka",
                   "/opt/kafka/bin/kafka-topics.sh", "--bootstrap-server", "kafka:9092"]


def sh(cmd, env):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, env=env)


def list_topics(env):
    out = subprocess.run(KAFKA_TOPICS_SH + ["--list"], env=env, capture_output=True, text=True)
    return set(out.stdout.split())


def wait_topics(env, topics, present, timeout=60):
    """present=True: hepsi oluşana kadar, False: hepsi silinene kadar bekle."""
    for _ in range(timeout):
        existing = list_topics(env)
        ok = all(t in existing for t in topics) if present else not any(t in existing for t in topics)
        if ok:
            return
        time.sleep(1)
    raise RuntimeError(f"Kafka topic'leri {'oluşmadı' if present else 'silinmedi'}: {topics}")


def temizle(run_id, topics, dot, env):
    """Önceki denemelerin izlerini sil: Kafka topic'leri ve bu RUN_ID'nin ClickHouse satırları."""
    print(f"[temizle] {run_id}: Kafka topic'leri sıfırlanıyor", flush=True)
    sh(["docker", "compose", "stop", "spark", "decision", "sink"], env)
    for t in topics:
        subprocess.run(KAFKA_TOPICS_SH + ["--delete", "--if-exists", "--topic", t], env=env)
    wait_topics(env, topics, present=False)
    sh(["docker", "compose", "up", "-d", "--force-recreate", "kafka-init"], env)
    wait_topics(env, topics, present=True)

    print(f"[temizle] {run_id}: ClickHouse satırları siliniyor", flush=True)
    user, pw = dot.get("CH_USER") or "traffic", dot.get("CH_PASSWORD") or "traffic"
    db = dot.get("CH_DB") or "traffic"
    for table in ("raw_events", "window_metrics", "control_events"):
        q = f"ALTER TABLE {db}.{table} DELETE WHERE run_id = '{run_id}' SETTINGS mutations_sync = 1"
        sh(["docker", "compose", "exec", "-T", "clickhouse", "clickhouse-client",
            "--user", user, "--password", pw, "-q", q], env)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="+", default=["normal", "surge", "incident"])
    ap.add_argument("--modes", nargs="+", default=["fixed", "adaptive"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--warmup", type=int, default=45, help="Spark ayağa kalkma bekleme süresi (sn)")
    ap.add_argument("--force", action="store_true", help="bitmiş koşuları da yeniden çalıştır")
    ap.add_argument("--net", default=None)
    ap.add_argument("--tag", default="", help="ayar turu etiketi, örn. _r1 (RUN_ID benzersiz kalsın)")
    a = ap.parse_args()

    dot = dotenv_values(".env")
    net = a.net or dot.get("SUMO_NET", "sumo/data/net.net.xml")
    topics = [dot.get("TOPIC_RAW") or "traffic.raw", dot.get("TOPIC_METRICS") or "traffic.metrics",
              dot.get("TOPIC_CONTROL") or "traffic.control", dot.get("TOPIC_ACK") or "traffic.control_ack"]
    for scenario, seed, mode in itertools.product(a.scenarios, a.seeds, a.modes):
        run_id = f"{scenario}_{mode}_s{seed}{a.tag}"
        if os.path.exists(f"results/{run_id}/run_info.json") and not a.force:
            print(f"[atla] {run_id} zaten var")
            continue
        base = f"sumo/routes/{scenario}_s{seed}"
        if not os.path.exists(base + "_bg.rou.xml"):      # rota dosyası ilk kez üretilir; fixed ve adaptive AYNISINI kullanır
            sh([sys.executable, "scripts/gen_routes.py", "--net", net, "--scenario", scenario,
                "--seed", str(seed), "--out", "sumo/routes"], os.environ.copy())
        env = {**os.environ, **{k: v for k, v in dot.items() if v is not None},
               "RUN_ID": run_id, "SCENARIO": scenario, "CONTROL_MODE": mode, "SEED": str(seed),
               "SUMO_ROUTES": f"{base}_bg.rou.xml,{base}_flows.rou.xml"}
        print(f"\n===== {run_id} =====", flush=True)
        temizle(run_id, topics, dot, env)
        sh(["docker", "compose", "up", "-d", "--force-recreate", "spark", "decision", "sink"], env)
        time.sleep(a.warmup)
        sh(["docker", "compose", "run", "--rm", "sim-bridge"], env)
        time.sleep(10)   # son mesajların ClickHouse'a akmasını bekle
    print("\nTüm koşular bitti.")


if __name__ == "__main__":
    main()