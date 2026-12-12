# Prototipo de registro y verificación de integridad de archivos con blockchain

Prototipo en Python que registra la huella SHA-256 de un archivo **y sus metadatos**
en una cadena de bloques privada mínima, y luego verifica si el archivo fue alterado.
Solo usa la biblioteca estándar: no hay que instalar nada aparte de Python 3.8 o superior.

## Archivos del proyecto

| Archivo | Parte | Qué hace |
|---|---|---|
| `huella.py` | 1 | Calcula el hash del contenido, extrae los metadatos y calcula su hash |
| `cadena.py` | 2 | Bloques, enlace `hash_anterior`, validación y persistencia en `cadena.json` |
| `prototipo.py` | 3 | Programa principal: registrar, verificar, validar, historial, exportar, anclar |
| `trazabilidad.py` | 4 | Bitácora `trazabilidad.log`, reportes por verificación e `historial.csv` |
| `casos_estudio.py` | 5 | Ejecuta los 21 casos de estudio y genera sus resultados |
| `rendimiento.py` | - | Mide el tiempo del SHA-256 según el tamaño del archivo |

Todos los archivos `.py` deben estar **en la misma carpeta**.

## Cómo correrlo

Abra una terminal dentro de la carpeta del proyecto. En Windows use `python` o `py`;
en Mac y Linux, `python3`.

### 1. Casos de estudio (todo automático)

```
python casos_estudio.py
```

Crea la carpeta `casos_estudio/` con:

```
casos_estudio/
├── archivos/                  archivos de prueba (evidencia.txt, foto.bin)
├── registro/
│   ├── cadena.json            la blockchain
│   ├── trazabilidad.log       bitácora de eventos
│   ├── reportes/              un .txt y un .json por verificación
│   ├── historial.csv          la cadena en tabla (se abre en Excel)
│   └── ancla_externa.txt      ancla del último bloque
├── ancla_fuera_del_equipo.txt copia del ancla (simula guardarla fuera)
├── resultados_casos.csv       resultado de cada caso
├── resultados_casos.md        la misma tabla, lista para el informe
└── salida_consola.txt         todo lo que imprimió el prototipo
```

### 2. Uso manual

```
python huella.py mi_archivo.txt                          # ver la huella sin registrar
python prototipo.py registrar mi_archivo.txt --responsable "Su nombre"
python prototipo.py verificar mi_archivo.txt
python prototipo.py validar
python prototipo.py historial
python prototipo.py exportar
python prototipo.py anclar
```

El registro se guarda en la carpeta `registro/`. Para empezar de cero, bórrela.

Opciones útiles:

- `verificar archivo_nuevo.txt --como nombre_original.txt`: verifica un archivo
  renombrado contra el registro del nombre original.
- `validar --ancla ancla_externa.txt` o `--ancla "3:abc123..."`: comprueba además
  que la cadena coincide con el ancla guardada fuera del equipo.
- `--registro OTRA_CARPETA` (antes de la orden): usa otra carpeta de registro.

### 3. Rendimiento

```
python rendimiento.py              # 1, 10, 50 y 100 MB
python rendimiento.py 1 10 100 500
```

## Resultados posibles de una verificación

| Resultado | Significado | Código de salida |
|---|---|---|
| `INTEGRO` | Contenido y metadatos sin cambios | 0 |
| `METADATOS_MODIFICADOS` | Contenido idéntico; cambió el nombre, la extensión, la fecha o el tipo | 1 |
| `CONTENIDO_ALTERADO` | El contenido cambió | 2 |
| `ARCHIVO_NO_ENCONTRADO` | El archivo registrado ya no existe | 2 |
| `CADENA_COMPROMETIDA` | `cadena.json` fue manipulado; no se puede confiar en él | 3 |
| `SIN_REGISTRO` | No hay un registro con ese nombre ni con ese contenido | 4 |

## Qué se registra en cada bloque

```
indice, fecha_registro, accion, archivo, responsable, equipo,
hash_contenido   SHA-256 de los bytes del archivo
metadatos        nombre, extension, tamano_bytes, fecha_modificacion (UTC), tipo_mime
hash_metadatos   SHA-256 de los metadatos (JSON con claves ordenadas)
hash_anterior    hash del bloque previo
hash_bloque      SHA-256 de todos los campos anteriores
```

## Problemas comunes

- **No se imprime nada:** pruebe `python -c "print('hola')"`. Si no responde, use `py`
  o reinstale Python desde python.org marcando "Add Python to PATH".
- **`ModuleNotFoundError: No module named 'huella'`:** los `.py` no están todos en la
  misma carpeta, o la terminal no está ubicada en ella (use `cd`).
- **`CADENA_COMPROMETIDA` sin haber tocado nada:** se editó `registro/cadena.json`.
  Borre la carpeta `registro/` y registre de nuevo.
