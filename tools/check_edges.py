"""scenarios.yaml'daki edge'lerin ağda var olduğunu ve birbirine bağlı olduğunu kontrol eder."""
import sumolib
import yaml

net = sumolib.net.readNet("sumo/data/net.net.xml")
cfg = yaml.safe_load(open("config/scenarios.yaml", encoding="utf-8"))["scenarios"]


def route(a, b):
    path, cost = net.getShortestPath(net.getEdge(a), net.getEdge(b))
    return [e.getID() for e in path] if path else None


surge = cfg["surge"]["flows"][0]
side = cfg["incident"]["flows"][0]
inc = cfg["incident"]["incident"]["edge"]

for e in (surge["from"], surge["to"], side["from"], side["to"], inc):
    print("var" if net.hasEdge(e) else "YOK", e)

p = route(surge["from"], surge["to"])
print("\nSURGE yolu:", "BULUNAMADI" if not p else f"{len(p)} edge")
if p:
    print("  incident edge bu yolda mı?", inc in p)
q = route(side["from"], side["to"])
print("SIDE yolu:", "BULUNAMADI" if not q else f"{len(q)} edge -> {q}")
