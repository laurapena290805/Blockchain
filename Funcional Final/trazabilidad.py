"""
Parte 4 - Archivos de trazabilidad.

Genera, dentro de la carpeta de registro:
  trazabilidad.log  bitácora con una línea por cada evento
  reportes/         un reporte .txt y .json por cada verificación
  historial.csv     la cadena completa en formato de tabla (orden exportar)
"""
import csv
import json
import os
from datetime import datetime, timezone

ETIQUETAS = {
    "INTEGRO": "INTEGRIDAD CONFIRMADA: contenido y metadatos sin cambios",
    "METADATOS_MODIFICADOS": "CONTENIDO ÍNTEGRO, pero cambiaron metadatos del archivo",
    "CONTENIDO_ALTERADO": "ALERTA: el contenido del archivo fue alterado",
    "ARCHIVO_NO_ENCONTRADO": "ALERTA: el archivo registrado no se encuentra",
    "SIN_REGISTRO": "El archivo no tiene un registro previo en la cadena",
    "CADENA_COMPROMETIDA": "ALERTA: la cadena de registro fue manipulada; no es confiable",
}


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def escribir_log(carpeta, evento, archivo, resultado, detalle=""):
    """Agrega una línea a trazabilidad.log (nunca borra las anteriores)."""
    linea = f"{_ahora()} | {evento:<12} | {archivo:<28} | {resultado:<22} | {detalle}\n"
    with open(os.path.join(carpeta, "trazabilidad.log"), "a", encoding="utf-8") as f:
        f.write(linea)


def escribir_reporte(carpeta, informe):
    """Crea reportes/verificacion_<n>_<archivo>.txt y .json. Devuelve la ruta .txt."""
    destino = os.path.join(carpeta, "reportes")
    os.makedirs(destino, exist_ok=True)
    numero = informe.get("bloque_verificacion")
    if isinstance(numero, int):
        prefijo = f"{numero:04d}"
    else:  # verificación que no se agregó a la cadena: se identifica por la hora
        prefijo = "sinbloque_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    nombre_seguro = informe["archivo"].replace(".", "_")
    base = os.path.join(destino, f"verificacion_{prefijo}_{nombre_seguro}")

    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(informe, f, indent=2, ensure_ascii=False)

    reg, act = informe.get("registrado") or {}, informe.get("actual") or {}
    lineas = [
        "REPORTE DE VERIFICACIÓN DE INTEGRIDAD",
        "=" * 60,
        f"Fecha (UTC):        {informe['fecha']}",
        f"Archivo:            {informe['archivo']}",
        f"Responsable:        {informe['responsable']} ({informe['equipo']})",
        f"Resultado:          {informe['resultado']}",
        f"                    {ETIQUETAS.get(informe['resultado'], '')}",
    ]
    if informe.get("motivo"):
        lineas.append(f"Motivo:             {informe['motivo']}")
    if reg:
        lineas += [
            "",
            f"Registrado en el bloque #{informe.get('bloque_referencia')}",
            f"  hash_contenido:   {reg.get('hash_contenido')}",
            f"  hash_metadatos:   {reg.get('hash_metadatos')}",
        ]
    if act:
        lineas += [
            "Estado actual",
            f"  hash_contenido:   {act.get('hash_contenido')}",
            f"  hash_metadatos:   {act.get('hash_metadatos')}",
        ]
    cambios = informe.get("campos_modificados") or []
    if cambios:
        lineas += ["", "Metadatos modificados:"]
        for c in cambios:
            lineas.append(f"  {c['campo']:<20} {c['registrado']}  ->  {c['actual']}")
    if isinstance(numero, int):
        lineas += ["", f"Esta verificación quedó registrada en el bloque #{numero}."]
    with open(base + ".txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return base + ".txt"


def exportar_csv(carpeta, bloques):
    """Escribe historial.csv con una fila por bloque."""
    ruta = os.path.join(carpeta, "historial.csv")
    columnas = ["indice", "fecha_registro", "accion", "archivo", "resultado",
                "responsable", "equipo", "tamano_bytes", "fecha_modificacion",
                "tipo_mime", "hash_contenido", "hash_metadatos",
                "hash_anterior", "hash_bloque"]
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel lee bien las tildes
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        for b in bloques:
            m = b.get("metadatos") or {}
            w.writerow({
                **{c: b.get(c, "") for c in columnas},
                "tamano_bytes": m.get("tamano_bytes", ""),
                "fecha_modificacion": m.get("fecha_modificacion", ""),
                "tipo_mime": m.get("tipo_mime", ""),
            })
    return ruta
