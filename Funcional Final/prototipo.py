"""
Parte 3 - Prototipo de registro y verificación de integridad de archivos
mediante una blockchain privada mínima.

Uso (desde la carpeta del proyecto):
    python prototipo.py registrar  <archivo> [--responsable "Nombre"]
    python prototipo.py verificar  <archivo> [--responsable "Nombre"] [--ancla ARCHIVO_O_TEXTO]
                                             [--como NOMBRE_REGISTRADO]
    python prototipo.py validar    [--ancla ARCHIVO_O_TEXTO]
    python prototipo.py historial
    python prototipo.py exportar
    python prototipo.py anclar

Opción global: --registro CARPETA  (por defecto ./registro)

Códigos de salida de verificar:
    0 INTEGRO                 1 METADATOS_MODIFICADOS
    2 CONTENIDO_ALTERADO o ARCHIVO_NO_ENCONTRADO
    3 CADENA_COMPROMETIDA     4 SIN_REGISTRO o error
"""
import argparse
import os
import sys

from cadena import Cadena, ahora_utc
from huella import contexto_registro, huella_completa
from trazabilidad import ETIQUETAS, escribir_log, escribir_reporte, exportar_csv

try:  # evita errores con tildes en consolas antiguas de Windows
    sys.stdout.reconfigure(errors="replace")
except AttributeError:
    pass

CODIGOS = {"INTEGRO": 0, "METADATOS_MODIFICADOS": 1, "CONTENIDO_ALTERADO": 2,
           "ARCHIVO_NO_ENCONTRADO": 2, "CADENA_COMPROMETIDA": 3, "SIN_REGISTRO": 4}


def leer_ancla(valor):
    """El ancla puede darse como texto 'indice:hash' o como ruta a un archivo que la contiene."""
    if not valor:
        return None
    if os.path.isfile(valor):
        with open(valor, encoding="utf-8") as f:
            return f.read().strip()
    return valor.strip()


def comparar_metadatos(registrados, actuales):
    cambios = []
    for campo in sorted(set(registrados) | set(actuales)):
        if registrados.get(campo) != actuales.get(campo):
            cambios.append({"campo": campo, "registrado": registrados.get(campo),
                            "actual": actuales.get(campo)})
    return cambios


# ------------------------------------------------------------------ órdenes
def registrar(cadena, carpeta, archivo, responsable):
    valida, motivo = cadena.es_valida()
    if not valida:
        print(f"[ERROR] La cadena está comprometida ({motivo}). No se registra nada.")
        escribir_log(carpeta, "REGISTRO", os.path.basename(archivo), "RECHAZADO", motivo)
        return 3
    if not os.path.isfile(archivo):
        print(f"[ERROR] No existe el archivo: {archivo}")
        return 4

    h = huella_completa(archivo, responsable)
    nombre = h["metadatos"]["nombre"]
    bloque = cadena.agregar("REGISTRO", archivo=nombre, **h)
    escribir_log(carpeta, "REGISTRO", nombre, "OK",
                 f"bloque #{bloque['indice']} | {h['responsable']}@{h['equipo']}")
    print(f"[REGISTRO] {nombre} -> bloque #{bloque['indice']}")
    print(f"  hash_contenido : {h['hash_contenido']}")
    print(f"  hash_metadatos : {h['hash_metadatos']}")
    print(f"  tamaño         : {h['metadatos']['tamano_bytes']} bytes")
    print(f"  modificado     : {h['metadatos']['fecha_modificacion']}")
    print(f"  hash_bloque    : {bloque['hash_bloque']}")
    return 0


def verificar(cadena, carpeta, archivo, responsable, ancla, como=None):
    nombre = os.path.basename(archivo)
    ctx = contexto_registro(responsable)
    informe = {"fecha": ahora_utc(), "archivo": nombre, **ctx,
               "resultado": None, "motivo": None, "registrado": None, "actual": None,
               "campos_modificados": [], "bloque_referencia": None, "bloque_verificacion": None}

    # 1. Antes de confiar en el registro, se comprueba que no fue manipulado.
    valida, motivo = cadena.es_valida(ancla)
    if not valida:
        informe.update(resultado="CADENA_COMPROMETIDA", motivo=motivo)
        return cerrar_verificacion(cadena, carpeta, informe, agregar_bloque=False)

    # 2. Se busca el registro por nombre (o por el nombre indicado con --como);
    #    si no existe y el archivo sí, se busca por contenido (renombrados).
    registro = cadena.ultimo_registro_por_nombre(como or nombre)
    actual = huella_completa(archivo, responsable) if os.path.isfile(archivo) else None
    if registro is None and actual is not None:
        registro = cadena.ultimo_registro_por_contenido(actual["hash_contenido"])

    if registro is None:
        informe.update(resultado="SIN_REGISTRO",
                       motivo="no hay un registro con ese nombre ni con ese contenido")
        return cerrar_verificacion(cadena, carpeta, informe, agregar_bloque=False)

    informe["bloque_referencia"] = registro["indice"]
    informe["registrado"] = {k: registro[k] for k in ("hash_contenido", "hash_metadatos", "metadatos")}

    # 3. Comparación.
    if actual is None:
        informe["resultado"] = "ARCHIVO_NO_ENCONTRADO"
    else:
        informe["actual"] = {k: actual[k] for k in ("hash_contenido", "hash_metadatos", "metadatos")}
        informe["campos_modificados"] = comparar_metadatos(registro["metadatos"], actual["metadatos"])
        if actual["hash_contenido"] != registro["hash_contenido"]:
            informe["resultado"] = "CONTENIDO_ALTERADO"
        elif actual["hash_metadatos"] != registro["hash_metadatos"]:
            informe["resultado"] = "METADATOS_MODIFICADOS"
        else:
            informe["resultado"] = "INTEGRO"
    return cerrar_verificacion(cadena, carpeta, informe, agregar_bloque=True)


def cerrar_verificacion(cadena, carpeta, informe, agregar_bloque):
    """Deja constancia en la cadena (si es confiable), en la bitácora y en un reporte."""
    if agregar_bloque:
        act = informe["actual"] or {}
        bloque = cadena.agregar(
            "VERIFICACION", archivo=informe["archivo"],
            hash_contenido=act.get("hash_contenido"), metadatos=act.get("metadatos"),
            hash_metadatos=act.get("hash_metadatos"),
            responsable=informe["responsable"], equipo=informe["equipo"],
            resultado=informe["resultado"],
            campos_modificados=[c["campo"] for c in informe["campos_modificados"]],
            bloque_referencia=informe["bloque_referencia"])
        informe["bloque_verificacion"] = bloque["indice"]

    detalle = informe["motivo"] or ", ".join(c["campo"] for c in informe["campos_modificados"])
    escribir_log(carpeta, "VERIFICACION", informe["archivo"], informe["resultado"], detalle)
    ruta_reporte = escribir_reporte(carpeta, informe)

    print(f"[VERIFICACIÓN] {informe['archivo']}")
    if informe["bloque_referencia"] is not None:
        print(f"  registrado en el bloque #{informe['bloque_referencia']}")
    print(f"  Resultado: {informe['resultado']}")
    print(f"  {ETIQUETAS[informe['resultado']]}")
    if informe["motivo"]:
        print(f"  Motivo: {informe['motivo']}")
    for c in informe["campos_modificados"]:
        print(f"    - {c['campo']}: {c['registrado']} -> {c['actual']}")
    print(f"  Reporte: {ruta_reporte}")
    return CODIGOS[informe["resultado"]]


def validar(cadena, carpeta, ancla):
    valida, motivo = cadena.es_valida(ancla)
    escribir_log(carpeta, "VALIDACION", "cadena.json", "VALIDA" if valida else "COMPROMETIDA",
                 motivo or f"{len(cadena.bloques)} bloques" + (" | con ancla externa" if ancla else ""))
    if valida:
        print(f"[VALIDACIÓN] Cadena válida: {len(cadena.bloques)} bloques"
              + (" (coincide con el ancla externa)" if ancla else ""))
        return 0
    print(f"[VALIDACIÓN] Cadena COMPROMETIDA: {motivo}")
    return 3


def historial(cadena):
    print(f"{'#':<4} {'Fecha (UTC)':<26} {'Acción':<13} {'Archivo':<24} {'Resultado':<22} Hash bloque")
    for b in cadena.bloques:
        print(f"{b['indice']:<4} {b['fecha_registro']:<26} {b['accion']:<13} "
              f"{str(b.get('archivo', '-')):<24} {str(b.get('resultado') or '-'):<22} {b['hash_bloque'][:16]}...")
    return 0


def anclar(cadena, carpeta):
    valida, motivo = cadena.es_valida()
    if not valida:
        print(f"[ERROR] No se ancla una cadena comprometida ({motivo}).")
        return 3
    u = cadena.ultimo()
    ancla = f"{u['indice']}:{u['hash_bloque']}"
    ruta = os.path.join(carpeta, "ancla_externa.txt")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(ancla + "\n")
    escribir_log(carpeta, "ANCLA", "cadena.json", "GENERADA", ancla)
    print(f"[ANCLA] {ancla}")
    print(f"  Guardada en {ruta}")
    print("  Copie este texto FUERA del equipo (correo, documento impreso y firmado,")
    print("  repositorio público). Mientras esté solo en esta carpeta no protege nada.")
    return 0


# ---------------------------------------------------------------------- main
def main(argv=None):
    p = argparse.ArgumentParser(description="Registro y verificación de integridad con blockchain")
    p.add_argument("--registro", default="registro",
                   help="carpeta donde se guardan cadena.json y la trazabilidad")
    sub = p.add_subparsers(dest="orden", required=True)

    r = sub.add_parser("registrar", help="registra un archivo en la cadena")
    r.add_argument("archivo")
    r.add_argument("--responsable")

    v = sub.add_parser("verificar", help="verifica un archivo contra su registro")
    v.add_argument("archivo")
    v.add_argument("--responsable")
    v.add_argument("--ancla", help="texto indice:hash o archivo que lo contiene")
    v.add_argument("--como", help="nombre con el que se registró (si el archivo fue renombrado)")

    va = sub.add_parser("validar", help="comprueba que la cadena no fue manipulada")
    va.add_argument("--ancla", help="texto indice:hash o archivo que lo contiene")

    sub.add_parser("historial", help="muestra todos los bloques")
    sub.add_parser("exportar", help="exporta la cadena a historial.csv")
    sub.add_parser("anclar", help="genera el ancla externa del último bloque")

    args = p.parse_args(argv)
    carpeta = args.registro
    os.makedirs(carpeta, exist_ok=True)
    cadena = Cadena(os.path.join(carpeta, "cadena.json"))

    if args.orden == "registrar":
        return registrar(cadena, carpeta, args.archivo, args.responsable)
    if args.orden == "verificar":
        return verificar(cadena, carpeta, args.archivo, args.responsable,
                         leer_ancla(args.ancla), args.como)
    if args.orden == "validar":
        return validar(cadena, carpeta, leer_ancla(args.ancla))
    if args.orden == "historial":
        return historial(cadena)
    if args.orden == "exportar":
        ruta = exportar_csv(carpeta, cadena.bloques)
        escribir_log(carpeta, "EXPORTACION", "historial.csv", "OK", f"{len(cadena.bloques)} bloques")
        print(f"[EXPORTAR] {len(cadena.bloques)} bloques -> {ruta}")
        return 0
    if args.orden == "anclar":
        return anclar(cadena, carpeta)


if __name__ == "__main__":
    sys.exit(main())
