"""Ağdaki trafik ışıklarını (TLS) listeler. Kullanım:
    python tools/list_tls.py sumo/data/net.net.xml
Çıktıdan 3 bağlantılı kavşağın TLS id'lerini seçip .env içindeki TLS_IDS'e yazarsın."""
import sys
import sumolib

net = sumolib.net.readNet(sys.argv[1], withPrograms=True)
for tls in net.getTrafficLights():
    nodes = tls.getNodes() if hasattr(tls, "getNodes") else []
    for pid, prog in tls.getPrograms().items():
        phases = prog.getPhases()
        print(f"TLS id={tls.getID()!r} program={pid!r} type={prog.getType()} "
              f"faz_sayısı={len(phases)} çevrim={sum(p.duration for p in phases):.0f}s")
        for i, p in enumerate(phases):
            print(f"    faz {i}: {p.duration:>5.0f}s  {p.state}")
