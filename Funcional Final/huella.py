"""
Parte 1 - Huella digital de un archivo: hash del contenido y metadatos.

Uso desde la terminal:
    python huella.py <archivo> [--responsable "Nombre"]

Solo usa la biblioteca estándar de Python.
"""
import argparse
import getpass
import hashlib
import json
import mimetypes
import os
import platform
from datetime import datetime, timezone

TAMANO_TROZO = 65536  # se lee el archivo de 64 KB en 64 KB


def hash_contenido(ruta):
    """SHA-256 de los bytes del archivo. Solo depende del contenido."""
    sha = hashlib.sha256()
    with open(ruta, "rb") as f:                       # "rb" = bytes tal cual
        for trozo in iter(lambda: f.read(TAMANO_TROZO), b""):
            sha.update(trozo)
    return sha.hexdigest()


def extraer_metadatos(ruta):
    """Metadatos del sistema de archivos que forman parte de la trazabilidad.

    No se incluyen la fecha de último acceso (cambia con solo leer el
    archivo) ni la ruta (cambia si se mueve la carpeta).
    """
    info = os.stat(ruta)
    nombre = os.path.basename(ruta)
    extension = os.path.splitext(nombre)[1].lower()
    tipo_mime, _ = mimetypes.guess_type(nombre)
    # La fecha se guarda en UTC para que no dependa de la zona horaria del equipo.
    fecha_mod = datetime.fromtimestamp(info.st_mtime, tz=timezone.utc)
    return {
        "nombre": nombre,
        "extension": extension,
        "tamano_bytes": info.st_size,
        "fecha_modificacion": fecha_mod.isoformat(timespec="seconds"),
        "tipo_mime": tipo_mime or "application/octet-stream",
    }


def hash_metadatos(metadatos):
    """SHA-256 de los metadatos serializados en JSON con claves ordenadas.

    Ordenar las claves garantiza que el mismo diccionario produzca
    siempre exactamente los mismos bytes y, por tanto, el mismo hash.
    """
    texto = json.dumps(metadatos, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def contexto_registro(responsable=None):
    """Quién registra y desde qué equipo. Describe el evento, no el archivo."""
    return {
        "responsable": responsable or getpass.getuser(),
        "equipo": platform.node(),
    }


def huella_completa(ruta, responsable=None):
    """Reúne todo lo que se guardará en un bloque de la cadena."""
    metadatos = extraer_metadatos(ruta)
    return {
        "hash_contenido": hash_contenido(ruta),
        "metadatos": metadatos,
        "hash_metadatos": hash_metadatos(metadatos),
        **contexto_registro(responsable),
    }


def main():
    p = argparse.ArgumentParser(description="Calcula la huella digital de un archivo")
    p.add_argument("archivo")
    p.add_argument("--responsable", help="nombre de quien registra")
    args = p.parse_args()

    if not os.path.isfile(args.archivo):
        print(f"[ERROR] No existe el archivo: {args.archivo}")
        return 1
    h = huella_completa(args.archivo, args.responsable)
    print(json.dumps(h, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
