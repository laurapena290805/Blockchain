"""
Parte 5 - Casos de estudio.

Ejecuta 21 escenarios cerrados en la carpeta casos_estudio/ (se borra y se
crea de nuevo en cada ejecución). Cada orden del prototipo se lanza como un
proceso independiente, igual que si el usuario abriera una terminal nueva,
para comprobar también que la cadena persiste en disco.

Uso:
    python casos_estudio.py

Genera en casos_estudio/:
    archivos/                archivos de prueba
    registro/                cadena.json, trazabilidad.log, reportes/, historial.csv
    resultados_casos.csv     una fila por caso (esperado, obtenido, correcto)
    resultados_casos.md      la misma tabla, lista para el informe
    salida_consola.txt       todo lo que imprimió el prototipo
"""
import csv
import json
import os
import random
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from cadena import calcular_hash_bloque          # noqa: E402
from huella import extraer_metadatos, hash_contenido, hash_metadatos  # noqa: E402

PROTO = os.path.join(BASE, "prototipo.py")
TRABAJO = os.path.join(BASE, "casos_estudio")
ARCH = os.path.join(TRABAJO, "archivos")
REG = os.path.join(TRABAJO, "registro")
CADENA = os.path.join(REG, "cadena.json")

TEXTO_ORIGINAL = ("ACTA DE PRUEBA No. 001\n"
                  "Responsable: Practica Investigativa\n"
                  "Contenido: registro de integridad de archivos digitales.\n")
# Fecha fija para los archivos de prueba: así cualquier reescritura posterior
# produce una fecha distinta sin necesidad de esperar.
FECHA_FIJA = datetime(2026, 11, 1, 12, 0, 0, tzinfo=timezone.utc).timestamp()

resultados = []
consola = []


# ------------------------------------------------------------------ utilidades
def ruta(nombre):
    return os.path.join(ARCH, nombre)


def escribir(nombre, texto, fecha=None):
    with open(ruta(nombre), "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    if fecha is not None:
        os.utime(ruta(nombre), (fecha, fecha))


_BINARIO = None


def binario_original():
    """1 MB pseudoaleatorio, siempre el mismo (semilla 42), simula una foto."""
    global _BINARIO
    if _BINARIO is None:
        _BINARIO = random.Random(42).getrandbits(8 * 1024 * 1024).to_bytes(1024 * 1024, "big")
    return _BINARIO


def restaurar():
    """Deja los archivos registrados exactamente como al registrarlos."""
    for n in os.listdir(ARCH):
        if n not in ("evidencia.txt", "foto.bin"):
            os.remove(ruta(n))
    escribir("evidencia.txt", TEXTO_ORIGINAL, FECHA_FIJA)
    with open(ruta("foto.bin"), "wb") as f:
        f.write(binario_original())
    os.utime(ruta("foto.bin"), (FECHA_FIJA, FECHA_FIJA))


def ejecutar(*args):
    p = subprocess.run([sys.executable, PROTO, *args], cwd=TRABAJO,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    salida = p.stdout + p.stderr
    consola.append(f"$ python prototipo.py {' '.join(args)}\n{salida}")
    print(salida.rstrip())
    return p.returncode, salida


def resultado_de(salida, rc):
    m = re.search(r"Resultado: (\w+)", salida)
    if m:
        return m.group(1)
    if "[VALIDACIÓN] Cadena válida" in salida:
        return "VALIDA"
    if "[VALIDACIÓN] Cadena COMPROMETIDA" in salida:
        return "COMPROMETIDA"
    return f"rc={rc}"


def campos_de(salida):
    return [m.group(1) for m in re.finditer(r"^\s+- (\w+):", salida, re.M)]


def caso(codigo, grupo, descripcion, esperado, args, nota=""):
    print(f"\n=== {codigo} {descripcion} ===")
    consola.append(f"\n=== {codigo} {descripcion} ===")
    rc, salida = ejecutar(*args)
    obtenido = resultado_de(salida, rc)
    ok = obtenido == esperado
    resultados.append({"caso": codigo, "grupo": grupo, "descripcion": descripcion,
                       "esperado": esperado, "obtenido": obtenido,
                       "metadatos_detectados": ", ".join(campos_de(salida)),
                       "correcto": "Sí" if ok else "NO", "nota": nota})
    print(f"--> esperado={esperado}  obtenido={obtenido}  {'OK' if ok else 'FALLA'}")


def leer_cadena():
    with open(CADENA, encoding="utf-8") as f:
        return json.load(f)


def guardar_cadena(bloques):
    with open(CADENA, "w", encoding="utf-8") as f:
        json.dump(bloques, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------- preparación
shutil.rmtree(TRABAJO, ignore_errors=True)
os.makedirs(ARCH)
restaurar()

print("=== Preparación: registro de los archivos de prueba ===")
consola.append("=== Preparación: registro de los archivos de prueba ===")
ejecutar("registrar", "archivos/evidencia.txt", "--responsable", "Investigador")
ejecutar("registrar", "archivos/foto.bin", "--responsable", "Investigador")
ejecutar("anclar")
# Se simula guardar el ancla fuera del equipo (correo, papel firmado, etc.).
shutil.copy(os.path.join(REG, "ancla_externa.txt"), os.path.join(TRABAJO, "ancla_fuera_del_equipo.txt"))

# ------------------------------------------------------- A. contenido
caso("C01", "A. Contenido", "Archivo sin cambios", "INTEGRO",
     ["verificar", "archivos/evidencia.txt"])

escribir("evidencia.txt", TEXTO_ORIGINAL.replace("No. 001", "No. 002"))
caso("C02", "A. Contenido", "Edición de un carácter", "CONTENIDO_ALTERADO",
     ["verificar", "archivos/evidencia.txt"])
restaurar()

escribir("evidencia.txt", "Documento totalmente diferente.\n")
caso("C03", "A. Contenido", "Sustitución completa con el mismo nombre", "CONTENIDO_ALTERADO",
     ["verificar", "archivos/evidencia.txt"])
restaurar()

escribir("evidencia.txt", TEXTO_ORIGINAL + " ")
caso("C04", "A. Contenido", "Un espacio invisible al final", "CONTENIDO_ALTERADO",
     ["verificar", "archivos/evidencia.txt"])
restaurar()

escribir("evidencia.txt", TEXTO_ORIGINAL.replace("No. 001", "No. 002"), FECHA_FIJA)
caso("C05", "A. Contenido", "Edición ocultando el rastro (mismo tamaño y fecha original)",
     "CONTENIDO_ALTERADO", ["verificar", "archivos/evidencia.txt"],
     "los metadatos quedan idénticos; solo el hash del contenido lo delata")
restaurar()

datos = bytearray(binario_original())
datos[500_000] ^= 0x01
with open(ruta("foto.bin"), "wb") as f:
    f.write(datos)
os.utime(ruta("foto.bin"), (FECHA_FIJA, FECHA_FIJA))
caso("C06", "A. Contenido", "Binario de 1 MB con un bit invertido (fecha restaurada)",
     "CONTENIDO_ALTERADO", ["verificar", "archivos/foto.bin"])
restaurar()

# ------------------------------------------------------- B. metadatos
os.utime(ruta("evidencia.txt"), (FECHA_FIJA - 30 * 86400, FECHA_FIJA - 30 * 86400))
caso("C07", "B. Metadatos", "Solo cambia la fecha de modificación", "METADATOS_MODIFICADOS",
     ["verificar", "archivos/evidencia.txt"])
restaurar()

os.rename(ruta("evidencia.txt"), ruta("evidencia_final.txt"))
caso("C08", "B. Metadatos", "Archivo renombrado", "METADATOS_MODIFICADOS",
     ["verificar", "archivos/evidencia_final.txt"], "se encontró su registro por el hash del contenido")
restaurar()

os.rename(ruta("evidencia.txt"), ruta("evidencia.pdf"))
caso("C09", "B. Metadatos", "Cambio de extensión .txt -> .pdf", "METADATOS_MODIFICADOS",
     ["verificar", "archivos/evidencia.pdf"])
restaurar()

os.makedirs(ruta("usb"), exist_ok=True)
shutil.copy(ruta("evidencia.txt"), ruta("usb/evidencia.txt"))      # copy: fecha nueva
caso("C10", "B. Metadatos", "Copia simple a otra carpeta (fecha nueva)", "METADATOS_MODIFICADOS",
     ["verificar", "archivos/usb/evidencia.txt"])
shutil.rmtree(ruta("usb"))

os.makedirs(ruta("usb"), exist_ok=True)
shutil.copy2(ruta("evidencia.txt"), ruta("usb/evidencia.txt"))     # copy2: conserva la fecha
caso("C11", "B. Metadatos", "Copia que conserva las fechas", "INTEGRO",
     ["verificar", "archivos/usb/evidencia.txt"])
shutil.rmtree(ruta("usb"))

escribir("evidencia.txt", TEXTO_ORIGINAL.replace("No. 001", "No. 002"))
escribir("evidencia.txt", TEXTO_ORIGINAL)                           # contenido restaurado, fecha nueva
caso("C12", "B. Metadatos", "Contenido restaurado sin restaurar la fecha", "METADATOS_MODIFICADOS",
     ["verificar", "archivos/evidencia.txt"], "la fecha delata que el archivo fue tocado")
restaurar()

os.rename(ruta("evidencia.txt"), ruta("informe.txt"))
with open(ruta("informe.txt"), "a", encoding="utf-8") as f:
    f.write("Linea agregada.\n")
caso("C13", "B. Metadatos", "Renombrado y editado (verificado con --como)", "CONTENIDO_ALTERADO",
     ["verificar", "archivos/informe.txt", "--como", "evidencia.txt"])
restaurar()

# ------------------------------------------------------- C. disponibilidad
os.rename(ruta("evidencia.txt"), os.path.join(TRABAJO, "evidencia_oculta.txt"))
caso("C14", "C. Disponibilidad", "Archivo registrado eliminado", "ARCHIVO_NO_ENCONTRADO",
     ["verificar", "archivos/evidencia.txt"])
os.remove(os.path.join(TRABAJO, "evidencia_oculta.txt"))
restaurar()

escribir("nuevo.txt", "Nunca fue registrado.\n")
caso("C15", "C. Disponibilidad", "Archivo que nunca fue registrado", "SIN_REGISTRO",
     ["verificar", "archivos/nuevo.txt"])
restaurar()

# ------------------------------------------------------- D. registro (cadena.json)
caso("C16", "D. Registro", "Cadena sin manipular", "VALIDA", ["validar"])
respaldo = leer_cadena()

b = leer_cadena()
b[1]["metadatos"]["fecha_modificacion"] = "2020-01-01T00:00:00+00:00"
guardar_cadena(b)
caso("C17", "D. Registro", "Metadato editado a mano en cadena.json", "COMPROMETIDA", ["validar"])
guardar_cadena(respaldo)

b = leer_cadena()
b[1]["hash_contenido"] = "f" * 64
guardar_cadena(b)
caso("C18", "D. Registro", "hash_contenido editado a mano en cadena.json", "CADENA_COMPROMETIDA",
     ["verificar", "archivos/evidencia.txt"], "el verificador se niega a usar un registro manipulado")
guardar_cadena(respaldo)

b = leer_cadena()
del b[4]
guardar_cadena(b)
caso("C19", "D. Registro", "Bloque intermedio eliminado", "COMPROMETIDA", ["validar"])
guardar_cadena(respaldo)

# Ataque completo: se falsifica el archivo, se reescribe su registro y se
# recalculan TODOS los hashes de la cadena para que vuelva a ser coherente.
escribir("evidencia.txt", TEXTO_ORIGINAL.replace("No. 001", "No. 999"), FECHA_FIJA)
b = leer_cadena()
b[1]["hash_contenido"] = hash_contenido(ruta("evidencia.txt"))
b[1]["metadatos"] = extraer_metadatos(ruta("evidencia.txt"))
b[1]["hash_metadatos"] = hash_metadatos(b[1]["metadatos"])
for i, bloque in enumerate(b):
    if i > 0:
        bloque["hash_anterior"] = b[i - 1]["hash_bloque"]
    bloque["hash_bloque"] = calcular_hash_bloque(bloque)
guardar_cadena(b)
caso("C20", "D. Registro", "Archivo falsificado y cadena recalculada (sin ancla)", "INTEGRO",
     ["verificar", "archivos/evidencia.txt"],
     "LÍMITE: con control total del registro el ataque no se detecta")
caso("C21", "D. Registro", "Mismo ataque, verificado con el ancla externa", "CADENA_COMPROMETIDA",
     ["verificar", "archivos/evidencia.txt", "--ancla", "ancla_fuera_del_equipo.txt"],
     "el ancla guardada fuera del equipo revela la reescritura")
guardar_cadena(respaldo)
restaurar()

# ---------------------------------------------------------- cierre y reportes
print("\n=== Exportación del historial ===")
ejecutar("exportar")

with open(os.path.join(TRABAJO, "resultados_casos.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(resultados[0].keys()))
    w.writeheader()
    w.writerows(resultados)

correctos = sum(r["correcto"] == "Sí" for r in resultados)
md = ["# Resultados de los casos de estudio", "",
      f"Ejecutado: {datetime.now(timezone.utc).isoformat(timespec='seconds')} (UTC) · "
      f"Python {sys.version.split()[0]} · {sys.platform}", "",
      f"**Casos correctos: {correctos} de {len(resultados)}**", "",
      "| Caso | Grupo | Descripción | Esperado | Obtenido | Metadatos detectados | Correcto |",
      "|---|---|---|---|---|---|---|"]
for r in resultados:
    md.append(f"| {r['caso']} | {r['grupo']} | {r['descripcion']} | {r['esperado']} | "
              f"{r['obtenido']} | {r['metadatos_detectados'] or '-'} | {r['correcto']} |")
notas = [r for r in resultados if r["nota"]]
if notas:
    md += ["", "Notas:", ""] + [f"- **{r['caso']}**: {r['nota']}." for r in notas]
with open(os.path.join(TRABAJO, "resultados_casos.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
with open(os.path.join(TRABAJO, "salida_consola.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(consola) + "\n")

print("\n=== Resumen ===")
for r in resultados:
    print(f"{r['caso']} | {r['descripcion']:<58} | {r['esperado']:<22} | {r['obtenido']:<22} | {r['correcto']}")
print(f"\nCasos correctos: {correctos} de {len(resultados)}")
print(f"Archivos generados en: {TRABAJO}")
