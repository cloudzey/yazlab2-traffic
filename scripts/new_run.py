"""Yeni bir RUN_ID üretir (.env'ye yazar) ve boru hattı servislerini (spark, decision, sink) o RUN_ID ile yeniden başlatır.
NEDEN: Spark pencereleri simülasyon zamanına (0'dan başlar) bağlı. Aynı RUN_ID'yi tekrar kullanırsan eski verilerle
karışır ve yeni veri "geç gelmiş" sayılıp atılır. Kural: her yeni deneme = yeni RUN_ID.
Kullanım:
    python scripts/new_run.py dev                      # dev12345 gibi benzersiz bir ad üretir
    python scripts/new_run.py normal_fixed_s1 --exact  # adı aynen kullanır (resmi deney koşuları)
    python scripts/new_run.py dev --no-restart         # sadece .env'yi günceller"""
import re
import subprocess
import sys
import time

name = sys.argv[1] if len(sys.argv) > 1 else "dev"
rid = name if "--exact" in sys.argv else f"{name}{int(time.time()) % 100000}"
txt = open(".env").read()
if re.search(r"(?m)^RUN_ID=", txt):
    txt = re.sub(r"(?m)^RUN_ID=.*$", f"RUN_ID={rid}", txt)
else:
    txt += f"\nRUN_ID={rid}\n"
open(".env", "w").write(txt)
print("Yeni RUN_ID:", rid)
if "--no-restart" not in sys.argv:
    import os
    svc = ["spark"] + [x for x in ("decision", "sink") if os.path.exists(f"{x}/Dockerfile")]   # henüz yazılmamış servisi atla
    subprocess.run(["docker", "compose", "up", "-d", "--build", "--force-recreate"] + svc, check=True)
    print("Başlatılan servisler:", ", ".join(svc))
    print("Servisler yeniden yaratıldı. Spark'ın hazır olması için ~45 sn bekle, sonra simülasyonu / dummy_producer'ı başlat.")