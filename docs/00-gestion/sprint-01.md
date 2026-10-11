# Sprint 01 — plazas y recuperación RAG

## Objetivo común

Desde un clon limpio, iniciar API, PostgreSQL y Flutter, consultar una plaza
importada y recuperar un fragmento de PDF con página y fuente mediante embeddings
reales. Este incremento entrega recuperación; la generación de respuestas sigue
siendo parte del MVP1 y se especifica por separado.

Un sprint para los cinco. Inicio, cierre y disponibilidad: acordar en planificación.
Juan coordina contratos y artefactos; cada autor prueba su módulo y marca solo
sus tareas verificadas en `openspec/changes/sprint-01-base-plazas-rag/tasks.md`.

## Reparto y ramas

| ID | Integrante | Entrega técnica | Rama | Revisor |
|---|---|---|---|---|
| S1-01 | Elio | Casos, evaluador y reporte de recuperación/citas | `test/s1-evaluacion-rag` | Henry |
| S1-02 | Jonathan | PostgreSQL/pgvector, entorno reproducible y CI gradual | `chore/s1-entorno-ci` | Juan |
| S1-03 | Juan Josué | Backend, plazas/importación, migraciones y adaptador RAG | `feat/s1-api-plazas` | Henry; Williams para contrato |
| S1-04 | Henry | Motor RAG: extracción, chunks, embeddings, persistencia y búsqueda | `feat/s1-rag-pdf` | Juan |
| S1-05 | Williams | Flutter: plazas/detalle y consulta de evidencia | `feat/s1-flutter-consulta` | Elio para UX; Juan para contrato |

IDs locales, no tickets Jira. Ramas por tarea, no permanentes por persona.
Dividir PR mayores de tres días. Elio conserva su responsabilidad de producto,
pero en esta entrega desarrolla evaluación técnica. Actualizar el documento
Overleaf y reconciliar la constitución externa queda pendiente; no es requisito
para que nadie comience a programar. RAG permanece en el alcance y en el repositorio.

## Cómo avanzar sin esperar al compañero

La base compartida incluye:

- `docs/api/openapi.yaml`: cinco endpoints, schemas, errores y ejemplos.
- `docs/api/rag-interface.md`: interfaz pública `willakuy_rag.retrieval`, método
  asíncrono `buscar`, metadatos y errores; propiedad de migraciones.
- `tecnologia/rag/tests/fixtures/`: PDF sintético de tres páginas, CSV, respuestas
  de API y preguntas con páginas esperadas. No son datos institucionales.
- `tecnologia/infra/dev/mock_api.py`: servidor HTTP local para desarrollo del cliente.

Se puede comenzar inmediatamente con estos contratos. Los consumidores no deben
esperar a que el autor termine el proveedor. Los cambios incompatibles necesitan
revisión de sus consumidores; cada módulo evita editar archivos del otro.

| Integrante | Primer trabajo independiente | Comprobación final que requiere integración |
|---|---|---|
| Elio | Amplía preguntas y escribe el evaluador con un proveedor de prueba inyectado | Ejecutar reporte con motor/DB/modelo reales de Henry |
| Juan | API de plazas y adaptador de búsqueda; doble RAG únicamente en tests | Conectar paquete real y comprobar migraciones desde cero |
| Henry | Extracción, chunks, embeddings y repositorio RAG usando PDF compartido | Persistir/buscar con pgvector y migraciones integradas |
| Williams | Flutter y estados de pantalla contra el mock HTTP | Repetir recorridos con API/DB/RAG reales |
| Jonathan | DB en Compose y CI de OpenSpec/tests existentes | Incorporar servicios y jobs reales en cada PR de módulo |

El trabajo de construcción es paralelo; la aceptación de extremo a extremo
requiere unir componentes. Un mock no demuestra que RAG recupera evidencia real
ni que la DB está disponible. No cerrar tareas de integración con pruebas aisladas.

## Clonar y empezar

Cada integrante trabaja en su propia computadora, con acceso de colaborador:

```bash
git clone https://github.com/WillimasRusbelths/WILLAKUY.git
cd WILLAKUY
git fetch origin
```

Ejecutar solo la línea propia:

| Integrante | Comando | Sección de tasks.md |
|---|---|---|
| Elio | `git switch --track origin/test/s1-evaluacion-rag` | S1-01, grupo 1 |
| Jonathan | `git switch --track origin/chore/s1-entorno-ci` | S1-02, grupo 3 |
| Juan Josué | `git switch --track origin/feat/s1-api-plazas` | S1-03, grupo 2 |
| Henry | `git switch --track origin/feat/s1-rag-pdf` | S1-04, grupo 4 |
| Williams | `git switch --track origin/feat/s1-flutter-consulta` | S1-05, grupo 5 |

Con clon/rama existentes, revisar `git status`, conservar cambios propios y usar
`git switch nombre-de-rama`. Elio empieza su nueva tarea en la rama de evaluación;
la rama anterior `docs/s1-alcance-rag` se conserva como antecedente.
Después de confirmar o guardar cambios, sincronizar al inicio y tras cada merge:

```bash
git fetch origin
git merge origin/main
```

Sin reset hard ni force-push. Ante conflictos, revisar con el responsable del archivo.

## API de ejemplo para empezar hoy

Desde la raíz, con Python 3.12, sin dependencias adicionales:

```bash
python tecnologia/infra/dev/mock_api.py
```

En Windows se puede usar `py -3.12` en lugar de `python`.
Escucha en `http://127.0.0.1:8010` y permite desarrollo Flutter web local.
Ejemplo: `/api/v1/documentos/buscar?q=requisitos&limite=5`.
La búsqueda devuelve un fragmento fijo de la página 2; no realiza RAG ni embeddings.
Todas las respuestas llevan `X-Willakuy-Mode: mock-sintetico`.
La salud también es simulada; no comprueba PostgreSQL.

Detener con Ctrl+C y reiniciar para probar vacío o errores:

```bash
python tecnologia/infra/dev/mock_api.py --scenario empty
python tecnologia/infra/dev/mock_api.py --scenario unavailable
```

Ejecutar uno a la vez. Se puede cambiar el puerto con `--port 8011`.
El mock usa fecha fija `2030-01-15`, no la fecha de la computadora.
Williams configura esa URL únicamente para desarrollo; producción debe apuntar
al backend real y nunca sustituir errores por fixtures. Las pruebas de backend y
evaluación usan dobles inyectados en tests, no este servidor como proveedor real.

Comprobar la herramienta local:

```bash
python -m unittest discover -s tecnologia/infra/dev -p 'test_*.py' -v
```

Este comando comprueba el mock, no la aplicación final.

## Qué implementa cada uno

### Elio — evaluación del RAG

1. Leer PDF y casos compartidos; ampliar preguntas con páginas y evidencia verificadas.
2. Crear `tecnologia/rag/tests/evaluation/`: evaluador que recibe un proveedor
   `buscar` conforme al contrato, sin importar detalles internos del motor.
3. Medir documento/página correcta en top-5 y validez de citas; probar que detecta
   fallos usando dobles controlados. Preparar comando y reporte reproducibles.
4. Cuando se integre Henry, ejecutar el mismo evaluador con DB/modelo reales y
   adjuntar resultados; revisar UX con Williams.

Elio edita evaluación/casos; Henry edita extracción, embeddings y búsqueda. No
modificar fixtures compartidas incompatiblemente sin revisión. Preguntas sin
respuesta permiten analizar distractores, no presuponen un umbral de abstención
que aún no se ha acordado. La generación se evalúa cuando esté implementada.

### Juan Josué — backend y plazas

1. Implementar FastAPI/configuración y salud real de DB según OpenAPI.
2. Crear Alembic y migraciones de plazas; acordar archivos RAG separados con Henry.
3. Importar CSV compartido con reporte, idempotencia y validación; listado, filtro,
   detalle, vigencia America/Lima y fuente. Fijar reloj en tests sintéticos.
4. Implementar adaptador de búsqueda con proveedor inyectable; probar 422/503 y
   metadatos con doble únicamente en tests. Conectar proveedor real al integrar.

Rutas: `tecnologia/backend/`; coordina `docs/api/`. Las pruebas de plazas no
necesitan RAG. Los datos de producción proceden de SQL, sin fixtures de fallback.

### Henry — motor RAG

1. Crear paquete instalable `willakuy_rag`, extracción por página y fragmentación
   usando PDF sintético; incluir rechazo de archivo inválido/sin texto.
2. Fijar modelo multilingüe CPU real, revisión, dimensión y normalización;
   producir embeddings reproducibles con manifiesto/lockfile.
3. Crear repositorio documental y método `buscar`, conservar hash/página/fuente;
   proponer migraciones RAG propias coordinadas con Alembic de Juan.
4. Probar recuperación real, corpus vacío, duplicados, errores e incompatibilidad;
   facilitar a Elio su proveedor público y a Jonathan comandos para CI.

Rutas: `tecnologia/rag/` excepto evaluador de Elio. No necesita esperar ni la
actualización de Overleaf ni la API de plazas para desarrollar el motor.

### Williams — Flutter

1. Crear Flutter web con versión/lockfile y URL configurable según contrato.
2. Desarrollar listado/filtro/detalle y evidencia con título/página/fuente contra mock.
3. Probar carga, vacío, errores y reintento con tests de widgets y escenarios locales.
4. Cambiar URL a backend real y repetir ambos recorridos antes de aceptación.

Ruta: `tecnologia/app/`. Renderizar fragmentos como texto; no presentar una
respuesta fija del mock como prueba de recuperación real.

### Jonathan — infraestructura y CI

1. Entregar primero Compose de PostgreSQL 16/pgvector y ejemplo de configuración.
   No referenciar una imagen/Dockerfile API inexistente para impedir arrancar la DB.
2. Crear CI inicial para OpenSpec y tests de herramientas presentes en la base.
3. Incorporar backend/RAG/Flutter y sus jobs reales al llegar cada PR; no declarar
   tests exitosos si el módulo todavía no existe. Coordinar caché/modelo y recursos.
4. Documentar arranque, migraciones e ingestas; hacer reproducir el recorrido por
   otro integrante y registrar resultados/errores sin eliminar volúmenes silenciosamente.

Rutas: `tecnologia/infra/` y `.github/workflows/`. Cada autor entrega sus tests.

## SDD y herramientas

Constitución, alcance y artefactos están versionados. El contrato inicial necesita
revisión de sus consumidores; la planificación no equivale a código implementado
ni aprobación institucional. La reconciliación documental externa sigue pendiente.

```bash
npm install --global @fission-ai/openspec@1.14.1
openspec list --json
openspec status --change sprint-01-base-plazas-rag --json
```

Node >=20.19.0. No ejecutar `openspec init`: las integraciones ya existen.
Python/Docker/Flutter y comandos del producto se fijan en los PR de cada módulo.
La herramienta IA de cada integrante se instala por separado.

Petición inicial al agente, sustituyendo nombre y sección:

```text
Revisa rama, git status, AGENTS.md, constitución, alcance, openspec/config.yaml
 y todos los artefactos de sprint-01-base-plazas-rag. Soy Elio y trabajaré
 únicamente en S1-01, grupo 1 de tasks.md. Usa openspec-apply-change para esa
 sección. Lee OpenAPI, rag-interface.md y fixtures compartidas. Empieza por las
 tareas independientes y usa dobles solo en tests. Respeta las rutas del otro
 integrante. Ejecuta pruebas, registra evidencia y marca solo tareas propias
 plenamente verificadas. No implementes otros sprints ni cambies contratos
 incompatiblemente. No hagas commit/push/merge hasta que revise el diff y lo pida.
```

Codex: `$openspec-apply-change`; Claude: `/opsx:apply`;
Antigravity/OpenCode: `/opsx-apply`. Un único cambio común, no cinco propuestas.

## Entrega e integración

Commits convencionales, PR pequeños a main con alcance, pruebas y pendientes.
Cada autor selecciona sus archivos; no incluir cambios ajenos con `git add .`.
Ejemplo de Elio después de revisar su diff:

```bash
git add -- tecnologia/rag/tests/evaluation tecnologia/rag/tests/fixtures/evaluacion.json openspec/changes/sprint-01-base-plazas-rag/tasks.md
git commit -m "test(rag): evaluar recuperacion y citas"
git push
```

Integrar primero DB y bases de módulos; después adaptadores/consumidores y
recorrido real. Un PR independiente puede integrarse antes de que todo esté
terminado si cumple sus criterios, sus pruebas pasan y otro integrante lo revisa.
Sincronizar main tras cada merge. Archivar OpenSpec solo al completar integración,
pruebas reales y revisión del equipo.

Cierre: commit, comandos, resultados, responsable de reproducción y pendientes.
No declarar generación RAG terminada en este incremento. Las horas de las tareas
son estimaciones; dividir trabajo si hace falta, sin marcar comportamiento no probado.
