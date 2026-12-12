# Resultados de los casos de estudio

Ejecutado: 2026-11-25T05:50:02+00:00 (UTC) · Python 3.11.0 · win32

**Casos correctos: 18 de 21**

| Caso | Grupo | Descripción | Esperado | Obtenido | Metadatos detectados | Correcto |
|---|---|---|---|---|---|---|
| C01 | A. Contenido | Archivo sin cambios | INTEGRO | INTEGRO | - | Sí |
| C02 | A. Contenido | Edición de un carácter | CONTENIDO_ALTERADO | CONTENIDO_ALTERADO | fecha_modificacion | Sí |
| C03 | A. Contenido | Sustitución completa con el mismo nombre | CONTENIDO_ALTERADO | CONTENIDO_ALTERADO | fecha_modificacion, tamano_bytes | Sí |
| C04 | A. Contenido | Un espacio invisible al final | CONTENIDO_ALTERADO | CONTENIDO_ALTERADO | fecha_modificacion, tamano_bytes | Sí |
| C05 | A. Contenido | Edición ocultando el rastro (mismo tamaño y fecha original) | CONTENIDO_ALTERADO | CONTENIDO_ALTERADO | - | Sí |
| C06 | A. Contenido | Binario de 1 MB con un bit invertido (fecha restaurada) | CONTENIDO_ALTERADO | CONTENIDO_ALTERADO | - | Sí |
| C07 | B. Metadatos | Solo cambia la fecha de modificación | METADATOS_MODIFICADOS | METADATOS_MODIFICADOS | fecha_modificacion | Sí |
| C08 | B. Metadatos | Archivo renombrado | METADATOS_MODIFICADOS | METADATOS_MODIFICADOS | nombre | Sí |
| C09 | B. Metadatos | Cambio de extensión .txt -> .pdf | METADATOS_MODIFICADOS | METADATOS_MODIFICADOS | extension, nombre, tipo_mime | Sí |
| C10 | B. Metadatos | Copia simple a otra carpeta (fecha nueva) | METADATOS_MODIFICADOS | METADATOS_MODIFICADOS | fecha_modificacion | Sí |
| C11 | B. Metadatos | Copia que conserva las fechas | INTEGRO | INTEGRO | - | Sí |
| C12 | B. Metadatos | Contenido restaurado sin restaurar la fecha | METADATOS_MODIFICADOS | METADATOS_MODIFICADOS | fecha_modificacion | Sí |
| C13 | B. Metadatos | Renombrado y editado (verificado con --como) | CONTENIDO_ALTERADO | CONTENIDO_ALTERADO | fecha_modificacion, nombre, tamano_bytes | Sí |
| C14 | C. Disponibilidad | Archivo registrado eliminado | ARCHIVO_NO_ENCONTRADO | ARCHIVO_NO_ENCONTRADO | - | Sí |
| C15 | C. Disponibilidad | Archivo que nunca fue registrado | SIN_REGISTRO | SIN_REGISTRO | - | Sí |
| C16 | D. Registro | Cadena sin manipular | VALIDA | rc=0 | - | NO |
| C17 | D. Registro | Metadato editado a mano en cadena.json | COMPROMETIDA | rc=3 | - | NO |
| C18 | D. Registro | hash_contenido editado a mano en cadena.json | CADENA_COMPROMETIDA | CADENA_COMPROMETIDA | - | Sí |
| C19 | D. Registro | Bloque intermedio eliminado | COMPROMETIDA | rc=3 | - | NO |
| C20 | D. Registro | Archivo falsificado y cadena recalculada (sin ancla) | INTEGRO | INTEGRO | - | Sí |
| C21 | D. Registro | Mismo ataque, verificado con el ancla externa | CADENA_COMPROMETIDA | CADENA_COMPROMETIDA | - | Sí |

Notas:

- **C05**: los metadatos quedan idénticos; solo el hash del contenido lo delata.
- **C08**: se encontró su registro por el hash del contenido.
- **C12**: la fecha delata que el archivo fue tocado.
- **C18**: el verificador se niega a usar un registro manipulado.
- **C20**: LÍMITE: con control total del registro el ataque no se detecta.
- **C21**: el ancla guardada fuera del equipo revela la reescritura.
