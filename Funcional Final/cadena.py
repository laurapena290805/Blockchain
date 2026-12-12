"""
Parte 2 - Cadena de bloques mínima con persistencia en JSON.

Cada bloque guarda la huella del archivo (contenido + metadatos), quién y
desde dónde se registró, y el hash del bloque anterior. El hash del bloque
se calcula sobre TODOS sus campos, de modo que alterar cualquier dato
registrado (incluidos los metadatos) rompe la cadena.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

CEROS = "0" * 64


def ahora_utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def calcular_hash_bloque(datos):
    """SHA-256 de todos los campos del bloque excepto su propio hash."""
    sin_hash = {k: v for k, v in datos.items() if k != "hash_bloque"}
    texto = json.dumps(sin_hash, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def nuevo_bloque(indice, hash_anterior, accion, **campos):
    """Crea un bloque (diccionario) y calcula su hash.

    campos: archivo, hash_contenido, metadatos, hash_metadatos,
            responsable, equipo y, en verificaciones, resultado,
            campos_modificados y bloque_referencia.
    """
    bloque = {
        "indice": indice,
        "fecha_registro": ahora_utc(),
        "accion": accion,
        **campos,
        "hash_anterior": hash_anterior,
    }
    bloque["hash_bloque"] = calcular_hash_bloque(bloque)
    return bloque


class Cadena:
    def __init__(self, ruta_json):
        self.ruta = ruta_json
        if os.path.exists(ruta_json):
            with open(ruta_json, "r", encoding="utf-8") as f:
                # Se conserva el hash guardado tal cual: si alguien editó el
                # JSON, el hash guardado ya no coincidirá con el contenido.
                self.bloques = json.load(f)
        else:
            os.makedirs(os.path.dirname(os.path.abspath(ruta_json)), exist_ok=True)
            self.bloques = [nuevo_bloque(0, CEROS, "GENESIS", archivo="-")]
            self.guardar()

    # ----------------------------------------------------------- persistencia
    def guardar(self):
        """Escritura atómica: primero a un temporal y luego se reemplaza."""
        temporal = self.ruta + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(self.bloques, f, indent=2, ensure_ascii=False)
        os.replace(temporal, self.ruta)

    # ------------------------------------------------------------- operación
    def agregar(self, accion, **campos):
        """Solo adición (append-only): nunca se modifican bloques anteriores."""
        ultimo = self.bloques[-1]
        bloque = nuevo_bloque(ultimo["indice"] + 1, ultimo["hash_bloque"], accion, **campos)
        self.bloques.append(bloque)
        self.guardar()
        return bloque

    def ultimo(self):
        return self.bloques[-1]

    # ------------------------------------------------------------- validación
    def es_valida(self, ancla=None):
        """Revisa toda la cadena. Devuelve (True, None) o (False, motivo).

        ancla: texto "indice:hash" guardado fuera del equipo. Si se da, el
        bloque con ese índice debe seguir teniendo exactamente ese hash.
        """
        if not self.bloques:
            return False, "la cadena está vacía"
        g = self.bloques[0]
        if (g.get("indice") != 0 or g.get("accion") != "GENESIS"
                or g.get("hash_anterior") != CEROS
                or g.get("hash_bloque") != calcular_hash_bloque(g)):
            return False, "bloque génesis alterado"

        for i in range(1, len(self.bloques)):
            actual, anterior = self.bloques[i], self.bloques[i - 1]
            if actual.get("indice") != anterior["indice"] + 1:
                return False, f"índice fuera de secuencia en la posición {i} (¿bloque eliminado o insertado?)"
            if actual.get("hash_bloque") != calcular_hash_bloque(actual):
                return False, f"contenido del bloque #{actual['indice']} alterado"
            if actual.get("hash_anterior") != anterior["hash_bloque"]:
                return False, f"enlace roto entre los bloques #{anterior['indice']} y #{actual['indice']}"

        if ancla:
            try:
                idx_txt, hash_ancla = ancla.strip().split(":")
                idx = int(idx_txt)
            except ValueError:
                return False, "el ancla no tiene el formato indice:hash"
            if idx >= len(self.bloques):
                return False, f"el bloque anclado #{idx} ya no existe (cadena truncada)"
            if self.bloques[idx]["hash_bloque"] != hash_ancla:
                return False, f"el bloque #{idx} no coincide con el ancla externa (cadena reescrita)"
        return True, None

    # ---------------------------------------------------------------- consulta
    def ultimo_registro_por_nombre(self, nombre):
        for b in reversed(self.bloques):
            if b["accion"] == "REGISTRO" and b.get("archivo") == nombre:
                return b
        return None

    def ultimo_registro_por_contenido(self, hash_contenido):
        for b in reversed(self.bloques):
            if b["accion"] == "REGISTRO" and b.get("hash_contenido") == hash_contenido:
                return b
        return None
