"""
Medición del tiempo de cálculo del SHA-256 según el tamaño del archivo.

Uso:
    python rendimiento.py                 # 1, 10, 50 y 100 MB
    python rendimiento.py 1 10 100 500    # tamaños en MB a elección

Crea un archivo temporal por tamaño (necesita ese espacio libre en disco),
mide la mediana de 5 ejecuciones, lo borra y guarda los resultados en
rendimiento.csv.
"""
import csv
import os
import platform
import statistics
import sys
import time

from huella import hash_contenido

TAMANOS_MB = [int(x) for x in sys.argv[1:]] or [1, 10, 50, 100]
TEMPORAL = "archivo_temporal_rendimiento.bin"
filas = []

print(f"Equipo: {platform.processor() or platform.machine()} | {platform.system()} {platform.release()} "
      f"| Python {platform.python_version()}")
print(f"{'Tamaño (MB)':>11} | {'Mediana (s)':>11} | {'MB/s':>7}")
try:
    for mb in TAMANOS_MB:
        bloque = os.urandom(1024 * 1024)
        with open(TEMPORAL, "wb") as f:
            for _ in range(mb):
                f.write(bloque)
        tiempos = []
        for _ in range(5):
            t0 = time.perf_counter()
            hash_contenido(TEMPORAL)
            tiempos.append(time.perf_counter() - t0)
        m = statistics.median(tiempos)
        filas.append({"tamano_mb": mb, "mediana_s": round(m, 4), "mb_por_s": round(mb / m)})
        print(f"{mb:>11} | {m:>11.4f} | {mb / m:>7.0f}")
finally:
    if os.path.exists(TEMPORAL):
        os.remove(TEMPORAL)

with open("rendimiento.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["tamano_mb", "mediana_s", "mb_por_s"])
    w.writeheader()
    w.writerows(filas)
print("Resultados guardados en rendimiento.csv")
