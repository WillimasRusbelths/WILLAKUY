# Preparación del ensayo de restauración 3.4

Responsable: Jhonatan Conde Taquiri.
Base de trabajo: rama de avisos de Juanjo (8fbf500). No acredita su aprobación ni merge.

## Alcance de esta primera comprobación

El script `tecnologia/infra/probar_restauracion_piloto.ps1` crea un contenedor
PostgreSQL 16/pgvector exclusivo con puerto local aleatorio. La prueba crea bases
con nombres aleatorios y aplica las migraciones hasta 0006. El contenedor y sus
volúmenes se retiran al terminar; no se modifican los contenedores existentes.

Se reutiliza `tecnologia/infra/respaldo.py` exclusivamente para el ensayo local.
Este módulo no sirve para respaldar Render mediante una URL remota: sus comandos
pg_dump/pg_restore conectan al socket del contenedor, no al host de esa URL.
El ensayo comprueba que la base aleatoria creada existe en ese contenedor antes
de efectuar el respaldo. No se introducen cambios en el flujo de Sprint 6.

La extracción se sustituye por un doble definido únicamente en el test. El PDF
sintético se genera con una página vacía; los textos controlados no son OCR real.
No se contacta a Mistral ni a Groq ni se requieren modelos locales.

La prueba compara origen y destino mediante los servicios SQL reales de búsqueda,
plazas, seguimiento y avisos. Comprueba hash del dump, destino vacío, rechazo de
archivo inválido y de origen=destino, lectura persistente, aislamiento entre dos
instalaciones, deduplicación, bajas y nuevos avisos después de restaurar. Estos
últimos verifican triggers y secuencias, además de conservar filas.

## Ejecución

Desde la raíz del repositorio, con su entorno Python instalado y Docker Desktop:

```powershell
python -m ruff check tecnologia/infra/tests/test_restauracion_piloto.py
python -m ruff format --check tecnologia/infra/tests/test_restauracion_piloto.py
& .\tecnologia\infra\probar_restauracion_piloto.ps1
```

El resultado se guarda en `.artifacts/piloto-3-4/<nombre-aleatorio>/` con JUnit,
commit base, estado del árbol y hashes de los archivos de prueba. `resultado.json`
solo se escribe después de superar todas las aserciones. Las credenciales
sintéticas de instalación no se escriben en ese informe. El dump es temporal.

Fuera del script, el test se omite salvo que WILLAKUY_ENSAYO_PILOTO=1. Una omisión
no acredita el ensayo. No ejecutar Python con optimización (-O).

## Estado y pendientes

Este paquete es preparación; aún requiere ejecutar el ensayo en el entorno del
autor. No cierra la tarea 3.4. Falta adaptar y verificar la descarga remota del
respaldo de Render, conservar y restaurar las copias PDF originales, documentar
el reemplazo de la demo y verificar HTTP/cliente sobre el destino restaurado.
El hash de los PDF generados se comprueba, pero aún no se prueba su restauración
como paquete separado. El dump SQL no contiene automáticamente los PDF.

Mantener el bloqueo de Mistral registrado y distinguir este ensayo controlado de
la aceptación OCR/generación. Elio coordina el checklist después de la revisión.
