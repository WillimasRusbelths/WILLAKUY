# Ensayo y procedimiento de recuperación 3.4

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

## Resultados verificados

Ensayos realizados el 28 de noviembre de 2026:

- Ensayo local: 1 prueba aprobada, con PostgreSQL 16.12, pgvector 0.8.1
  y migración 0006_avisos_publicacion. Extracción controlada solo en el test.
- Copia real de Render: descargada con verificación TLS y restaurada sin errores
  en un contenedor aislado con PostgreSQL 16.16.
- La copia de Render contiene nueve tablas públicas y la migración
  0004_catalogo_publicaciones. El destino restaurado informa pgvector 0.8.7.
  No incluye las tablas de instalaciones, seguimientos y avisos.
- Los cuatro PDF sintéticos se descargaron desde la web pública y se copiaron a
  una carpeta de recuperación. Los hashes de ambas copias coinciden con el
  inventario de Elio. Cronograma y fe de erratas permanecen separados.

Evidencia versionada:

- [Ensayo local SQL](evidencia-piloto-3-4-jhonathan/resultado.json).
- [Restauración de Render](evidencia-piloto-3-4-jhonathan/render-restauracion.txt).
- [Recuperación local de PDF](evidencia-piloto-3-4-jhonathan/recuperacion-pdf.json).

Los archivos privados del respaldo se guardaron fuera del repositorio, en
`%USERPROFILE%/WILLAKUY-respaldos/render-20261128-214214/`:
`base.dump`, `SHA256SUMS.txt`, `restauracion-local.txt`, `pdf-originales/`,
una carpeta `pdf-recuperados-*` y `recuperacion-pdf.json`.

No se acredita todavía una segunda copia en otro dispositivo o almacenamiento.
Los PDF se respaldaron por separado; no se afirma que estén indexados en el dump.

## Compatibilidad de PostgreSQL

El primer intento de restauración en PostgreSQL 16.12 falló por la opción
interna pg_attver. El archivo se había generado con pg_dump 16.12 desde un
servidor Render 16.16. Se conservó el dump sin editar y la restauración pasó al
usar PostgreSQL 16.16 como destino.

La imagen descargada para la restauración fue pgvector/pgvector:pg16, con digest:

`sha256:484e838076e04939d27d3e176e91c86eea96236126023be8d3059761122e579f`

Para futuros respaldos, utilizar herramientas actualizadas y compatibles con
el servidor de origen; registrar versiones e imagen exacta. No reutilizar la
imagen 16.12 del ensayo controlado como destino de esta copia de Render.

El contenedor usado para la descarga necesitó instalar ca-certificates.
Se mantuvo sslmode=verify-full y la comprobación del certificado del servidor.

## Procedimiento de recuperación de la demo

Este procedimiento distingue los pasos comprobados de los pendientes:

1. Antes de perder acceso a Render, obtener un dump completo de la base vigente,
   registrar su SHA-256 y guardar los PDF originales con su inventario.
   La descarga remota debe indicar explícitamente la conexión a pg_dump.
   No usar respaldo.py para esa conexión remota ni guardar credenciales en Git.

2. Verificar el hash del dump y de cada PDF antes de restaurar. Conservar una
   copia adicional fuera del equipo; esta segunda copia está pendiente.

3. Crear un destino nuevo y vacío, con PostgreSQL y extensiones compatibles.
   Restaurar con pg_restore, --no-owner, --no-acl, --exit-on-error y
   --single-transaction. El ensayo realizado utilizó un contenedor sin red,
   sin puertos publicados y con el respaldo montado en modo solo lectura.

4. Comprobar la migración, extensiones, tablas y comportamiento recuperado.
   El ensayo local 0006 verificó búsqueda, plazas, seguimientos y avisos.
   Para el dump real de Render solo se acreditó restauración sin errores,
   lectura de la versión de migración y listado de tablas y extensiones.
   No se acreditó comparación funcional completa con el origen remoto.

5. Recuperar los PDF conservando sus bytes y hashes. Este paso se comprobó
   mediante copia local. Publicarlos en el alojamiento de reemplazo y verificar
   nuevamente sus enlaces y hashes queda pendiente. Conservar cronograma y
   fe de erratas y verificar su relación dentro del catálogo SQL.

6. Configurar la API del reemplazo con la nueva conexión mediante secretos.
   Revisar las migraciones necesarias para la versión de la aplicación antes
   de aplicarlas. Actualizar orígenes CORS y API_BASE_URL cuando cambien las URL;
   reconstruir web y APK si corresponde. Este reemplazo no se ha ejecutado.

7. Ejecutar desde HTTP y cliente los recorridos de búsqueda, citas, apertura
   de PDF, plazas, seguimientos y avisos. Registrar fallos y evidencias antes
   de declarar recuperada la demo. El ensayo con el destino remoto de reemplazo
   está pendiente; no se modificó la base original de Render.

## Estado y pendientes

La tarea 3.4 tiene evidencia parcial verificada; no se declara cerrada.

Pendientes:
- Segunda copia del paquete de respaldo fuera del equipo.
- Reemplazo de la demo y republicación verificada de los PDF.
- Integración de las migraciones posteriores a 0004 en Render.
- Corpus SQL procesado y revisado con OCR real; mantener registrado el bloqueo
  de acceso a Mistral.
- Comprobación de la relación cronograma/fe de erratas en SQL.
- Recuperación funcional completa desde HTTP y cliente sobre el destino.

La extracción controlada del test no sustituye la aceptación OCR/generación.
Elio coordina la actualización del checklist después de contrastar la evidencia.
