import traci

traci.start(["sumo", "-n", "sumo/demo/net.net.xml", "-r", "sumo/demo/routes.rou.xml"])
for _ in range(200):
    traci.simulationStep()
    print(f"sim saniyesi: {traci.simulation.getTime()} | yoldaki arac sayisi: {traci.vehicle.getIDCount()}")
traci.close()
