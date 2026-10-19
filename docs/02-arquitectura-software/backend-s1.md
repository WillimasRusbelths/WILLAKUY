# Diseño mínimo del backend S1

> Registro histórico de la entrega independiente. El estado integrado, revisiones
> y resultados definitivos están en [el cierre de S1](../00-gestion/cierre-s1.md).
> Para ejecutar el proyecto usa [la guía vigente](../00-gestion/arranque-s1.md).

Responsable: Juan Josué. Revisor del backend: Henry (pendiente).
Contrato HTTP: conformidad de Williams comunicada por Juan en este chat.
Este diseño describe la implementación de la rama de Juan; no acredita integración.

```mermaid
flowchart LR
    Flutter[Flutter de Williams] --> API[FastAPI: rutas y errores]
    API --> Plazas[Consultas de plazas]
    CLI[Importador CSV local] --> Importacion[Validacion y transaccion]
    Plazas --> SQL[SQLAlchemy y PostgreSQL]
    Importacion --> SQL
    API --> Adaptador[Adaptador RAG: validacion y errores]
    Adaptador -. paquete pendiente .-> RAG[willakuy_rag de Henry]
    RAG -. migraciones pendientes .-> SQL
```

- `api.py`: HTTP, validación de parámetros, errores uniformes, dependencias y CORS
  explícito opcional. No guarda datos de prueba ni implementa embeddings.
- `schemas.py`: representación pública conforme a OpenAPI y validación de fuentes.
- `plazas.py`: consultas SQL parametrizadas y regla de vigencia, con reloj inyectable
  para tests. Filtrado y conteo se hacen en DB, no con un LLM.
- `db.py`: modelo persistente de plazas. `migrations/` es la única historia Alembic;
  no se crean tablas durante el arranque.
- `importador.py`: CLI y transacción CSV; filas inválidas reportadas, sin borrado
  de registros ni administración pública.
- `rag.py`: carga del proveedor real y traducción de indisponibilidad; valida
  metadatos sin alterarlos ni completar evidencia faltante.

## Datos estructurados

Una tabla mínima `plaza`: ID string estable, código, institución, UGEL, cargo,
fechas de publicación/cierre, estado, fuente URL y booleano `publica` interno.
Clave primaria ID; unicidad de código + institución; cierre >= publicación;
estados VIGENTE/VENCIDA/CERRADA; índice por visibilidad, estado, cierre y UGEL.
UGEL se conserva como valor del contrato S1; el catálogo se deriva de registros
públicos. No se adelantan entidades vacías para funcionalidades posteriores.

El listado solo incluye públicas VIGENTE con cierre >= día actual en Lima.
En detalle, VIGENTE con fecha pasada se representa VENCIDA, sin modificar el
registro; CERRADA explícita se conserva. HTTP excluye `publica`.

## Dependencias y decisiones pendientes

Jonathan entrega PostgreSQL 16/pgvector, Compose y CI. La prueba local con
PostgreSQL 18 no acredita esa compatibilidad final. Henry entrega las tablas RAG,
su migración propia posterior a `0001_plazas` (coordinar `down_revision`), el
paquete instalable y la composición de su proveedor.

La configuración `WILLAKUY_RAG_FACTORY=modulo:fabrica` es el punto de composición
del backend, no un nuevo nombre obligatorio del paquete de Henry. Acordar fábrica
y gestión de recursos al integrar; se mantiene la interfaz pública `buscar`.
La API puede verificar plazas/DB sin modelo; la búsqueda informa 503 si falta.

Se documenta 422 para parámetros repetidos en salud/catalogos, completando la
regla global ya existente. El mock compartido no se modifica desde esta entrega;
Jonathan debe revisar esa diferencia con la implementación. No se alteran schemas
de plaza/fragmento ni se añaden filtros o generación de respuestas.

La reconciliación completa del DEDS con RAG y con las reglas operativas de S1
permanece pendiente; este archivo y la revisión de contratos registran el diseño
de esta entrega sin afirmar haber modificado el PDF o conseguido aprobación DREA.
