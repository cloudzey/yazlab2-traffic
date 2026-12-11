import os
import traci
from dotenv import load_dotenv

load_dotenv()
IDS = [x.strip() for x in os.environ["TLS_IDS"].split(",")]

traci.start(["sumo", "-n", "sumo/data/net.net.xml", "-a", "sumo/tls/plans.add.xml", "--no-step-log", "true"])
for t in IDS:
    print("==", t[:45])
    logics = traci.trafficlight.getAllProgramLogics(t)
    for l in logics:
        durs = [int(p.duration) for p in l.phases]
        print("   program", l.programID, durs, "cycle", sum(durs))
    # baz plandaki her yeşil fazın hangi şeritlere yeşil yaktığı
    base = [l for l in logics if l.programID not in ("B", "C")][0]
    links = traci.trafficlight.getControlledLinks(t)
    g = 0
    for ph in base.phases:
        s = ph.state
        if ("G" in s or "g" in s) and "y" not in s.lower():
            g += 1
            lanes = sorted({lk[0] for i, ch in enumerate(s) if ch in "Gg" for lk in links[i]})
            print(f"   yesil faz {g}: {lanes}")
traci.close()