# Migración legacy (archivo muerto)

Código de una sola vez que llevó los datos de la plataforma anterior (schema `ocs`, app `ocsa_legacy`) al esquema actual, más scripts de corrección puntuales. Ya corrió y no se volverá a correr; se conserva solo como referencia de cómo se transformó cada dato.

También guarda diagnósticos desechables de `.claude/diagnostics/` cuya tarea ya corrió y que un cambio de modelo rompió, como los de la cadena del catálogo del INPI.

No se mantiene: cuando cambien los modelos, estos archivos no se arreglan ni se actualizan. Romperse frente al código vivo es su estado esperado.

El sufijo `.py.bak` es deliberado: así ningún import, test runner, linter ni inspección del IDE los lee, y Django no lista los comandos. Cada archivo conserva la ruta relativa que tenía dentro de `api/`, para que su origen se lea en la ruta (por ejemplo, `actor/migrate/status_project.py.bak` es el archivo que vivía con ese nombre, sin el sufijo, en la app `actor`).
