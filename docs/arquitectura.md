# Arquitectura de WILLAKUY

## Vista objetivo

WILLAKUY será un monolito modular: un cliente Flutter web, una API FastAPI y una
base PostgreSQL. Los módulos separan responsabilidades en código, pero se
despliegan como una sola API y no como microservicios.

```mermaid
flowchart LR
    P[Consulta pública] --> W[Flutter web]
    O[Operador] --> W
    W --> A[API FastAPI]
    W --> F[Firebase Auth administrativo]
    A --> F
    A --> D[(PostgreSQL)]
    A -. etapa posterior .-> L[Proveedor LLM]
    D --> B[Respaldo externo]
```

| Componente | Elección | Responsabilidad |
|---|---|---|
| Cliente | Flutter/Dart | Consulta pública y panel administrativo mínimo |
| API | FastAPI/Pydantic | Contratos REST, validación y autorización |
| Persistencia | PostgreSQL, SQLAlchemy, Alembic | Única fuente de datos, consultas y migraciones |
| Identidad | Firebase Auth | Emitir identidad administrativa; el backend verifica token y rol local |
| IA posterior | Adaptador de proveedor | Extraer filtros estructurados, sin acceder directamente a la base |
| Calidad | pytest, pruebas Flutter, CI | Contratos, reglas, integración y análisis estático |

## Organización y dependencias

La estructura inicial será `apps/api/`, `apps/client/`, `infra/`, `docs/` y
`openspec/`, salvo que durante la implementación aparezca una convención existente
equivalente. En la API, las dependencias apuntan hacia adentro:

```text
routers y esquemas -> servicios -> repositorios -> PostgreSQL
                         |
                         +-> adaptadores externos justificados
```

Los routers no contendrán SQL y las pantallas no impondrán autorización. Los
servicios concentrarán publicación, vigencia y filtros. No se crearán buses,
interfaces genéricas ni capas vacías para operaciones simples.

Los módulos de negocio posteriores serán instituciones, convocatorias,
oportunidades, administración, búsqueda y auditoría. IA llegará después como
adaptador; ninguno de esos módulos se implementa en el bootstrap.

## Topología del bootstrap

Docker Compose levantará PostgreSQL y la API de desarrollo. El cliente Flutter se
ejecutará con una URL de API explícita para facilitar recarga y depuración web. El
flujo que debe probar un segundo integrante es:

```text
clon limpio -> configuración de ejemplo -> Compose API + PostgreSQL
           -> Alembic hasta head -> Flutter web -> estado real de health
```

`/health/live` informa si el proceso HTTP responde y no depende de PostgreSQL.
`/health/ready` realiza una comprobación acotada de la base: responde éxito solo
cuando la API puede usarla y responde indisponibilidad cuando falla. Ninguno
expone credenciales, host interno ni trazas.

La configuración de API se valida al iniciar. Campos requeridos ausentes o mal
formados detienen el proceso con un mensaje sanitizado. Con configuración válida,
crear el engine SQLAlchemy no abre obligatoriamente una conexión: PostgreSQL se
comprueba en readiness. Por eso una BD indisponible no impide levantar HTTP;
live responde 200 y ready 503 hasta que la conexión se recupere.

El health check de `db` en Compose sirve para observabilidad y no debe impedir
indefinidamente el inicio de `api` esperando el estado healthy. Debe poder probarse
el arranque de API con PostgreSQL no disponible y su recuperación sin reiniciar
obligatoriamente el proceso. La URL del cliente se inyecta por configuración de
build/ejecución; si falta o es inválida, el cliente muestra error de configuración
sin simular conexión ni usar una URL pública por defecto.

Las dependencias Python se instalarán solo en `apps/api/.venv`. En Windows, los
comandos documentados podrán invocar `.venv\Scripts\python.exe` directamente sin
requerir `Activate.ps1`.

## Persistencia y modelo posterior

Alembic será la única vía para evolucionar el esquema. El bootstrap tendrá una
revisión base sin tablas de negocio y deberá migrar una base vacía de forma
repetible. El cambio posterior de dominio separará convocatoria y oportunidad e
incorporará institución, operador local y auditoría. No se anticiparán tablas de
favoritos, conversaciones, embeddings o mensajería.

La zona de negocio será `America/Lima`; las marcas de auditoría se almacenarán en
UTC. Las reglas detalladas de vigencia, publicación y concurrencia se especificarán
en los cambios del dominio, no en bootstrap.

## Seguridad y operación

- Secretos solo mediante variables o mecanismo externo al repositorio; los
  ejemplos contienen valores locales inocuos.
- PostgreSQL no se expondrá públicamente en el piloto y HTTPS será obligatorio.
- La API verificará Firebase y el rol activo en PostgreSQL; nunca confiará en roles
  enviados por el cliente.
- No habrá bypass de identidad habilitable en producción. Mocks y fixtures quedan
  dentro de tests.
- Logs y errores incluirán contexto útil o `request_id`, no tokens ni cadenas de
  conexión completas.
- El piloto parte de objetivos propuestos, aún no SLA: respaldo diario, RPO de 24
  horas, RTO de 4 horas de atención y siete copias diarias retenidas.

## Decisiones registradas

- [ADR-0001: monolito modular](adr/0001-monolito-modular.md)
- [ADR-0002: PostgreSQL como almacén único](adr/0002-postgresql-unico.md)
- [ADR-0003: carga manual verificada](adr/0003-carga-manual-verificada.md)
- [ADR-0004: web primero](adr/0004-web-primero.md)
