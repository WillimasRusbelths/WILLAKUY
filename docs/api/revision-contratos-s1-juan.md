# Revisión de contratos S1 — Juan Josué

> Registro histórico de la entrega independiente. El estado integrado, revisiones
> y resultados definitivos están en [el cierre de S1](../00-gestion/cierre-s1.md).
> Para ejecutar el proyecto usa [la guía vigente](../00-gestion/arranque-s1.md).

Fecha: 2026-10-12. Rama: `feat/s1-api-plazas`.
Estado: conformidad de Williams comunicada por Juan en el chat;
revisión de Henry pendiente. Implementación independiente del backend disponible
en esta rama; aceptación integrada todavía pendiente.

## Objetivo y fuentes

Preparar el punto 2 del trabajo individual de Juan: revisar entradas, respuestas,
errores y dependencias antes de construir el backend. Corresponde a la parte
documental de 2.1 en `openspec/changes/sprint-01-base-plazas-rag/tasks.md`.
La tarea también exige implementación y tests de contrato; su avance posterior
se registra al final de este documento.

Fuentes operativas: `openapi.yaml`, `rag-interface.md`, constitución técnica,
alcance y propuesta/diseño/specs/tareas de `sprint-01-base-plazas-rag`.
El DEDS v0.1 sirve como referencia de requisitos y diseño; sus diferencias con
esta base se registran abajo. Juan confirmó mantener RAG en MVP1 y actualizar
el DEDS. S1 entrega recuperación de fragmentos; la generación se incorpora después.

Esta revisión conserva los contratos y las fixtures existentes. Las propuestas
de aclaración requieren revisión de sus consumidores antes de incorporarse.

## Contrato HTTP existente

Todas las operaciones usan GET, prefijo `/api/v1` y respuestas JSON.
API objetivo local: `http://127.0.0.1:8000`; mock de desarrollo: puerto 8010.
La presencia del contrato no significa que la API objetivo ya esté disponible.

| Operación | Entrada | Respuesta correcta | Errores documentados |
|---|---|---|---|
| `/salud` | Sin parámetros definidos | 200, `{estado: disponible}`, tras consultar DB | 422 por repetidos, 503 |
| `/catalogos` | Sin parámetros definidos | 200, `{ugels: [...]}` | 422 por repetidos, 503 |
| `/plazas` | `ugel` opcional; `pagina` entero >=1, defecto 1 | 200, `{total, pagina, tamano: 20, plazas}` | 422, 503 |
| `/plazas/{id}` | ID de tipo string no vacío | 200, objeto `Plaza` | 404, 422, 503 |
| `/documentos/buscar` | `q` obligatorio, 1–500 caracteres con al menos uno no blanco; `limite` entero 1–5, defecto 5 | 200, `{consulta, resultados}` | 422, 503 |

Los errores contienen exactamente `codigo`, `mensaje` e `id_solicitud`.
Los ejemplos usan `ENTRADA_INVALIDA`, `NO_ENCONTRADO` y
`SERVICIO_NO_DISPONIBLE`; el schema permite códigos string, no los enumera.
El backend debe traducir los errores de validación al objeto acordado, incluido
el error 422 de FastAPI, sin exponer secretos ni cadenas de conexión.

### Plazas

- `Plaza` exige `id`, `codigo`, `institucion`, `ugel`, `cargo`,
  `fecha_publicacion`, `fecha_cierre`, `estado` y `fuente_url`.
- Fechas ISO 8601 de tipo date. La fecha de cierre es obligatoria y no admite
  null en el contrato actual.
- Estados HTTP: `VIGENTE`, `VENCIDA`, `CERRADA`. El schema no decide por sí
  solo cómo se persiste o calcula cada estado.
- Listado: solo registros públicos VIGENTE con cierre >= hoy en America/Lima;
  total de coincidencias y hasta 20 elementos por página.
- Detalle: un registro público vencido/cerrado conserva su fuente y muestra
  estado actual; un registro privado o inexistente devuelve 404.
- `publica` es un campo de importación/persistencia, no de respuesta HTTP.
- Identidad de reimportación en S1: `codigo + institucion`.
- Una UGEL sin coincidencias devuelve lista vacía; no se sustituye el filtro.
- Las plazas proceden de SQL. No se importan fixtures ni mock como fallback
  de producción. Fuente ausente/inválida se rechaza en la importación.

### Evidencia documental

- Cada resultado exige `documento_id`, `titulo`, `version`, `pagina`, `texto`,
  `fuente_url` y `puntuacion`. `version` es SHA-256, 64 caracteres hexadecimales
  minúsculos; `pagina` física empieza en 1.
- El proveedor ordena por similitud y devuelve como máximo `limite` elementos.
  El schema HTTP limita el array a cinco; el adaptador debe comprobar también
  el límite solicitado, por ejemplo uno cuando `limite=1`.
- Corpus vacío devuelve `resultados: []`. Una pregunta sin respuesta no
  implica necesariamente lista vacía: no hay umbral de recuperación acordado.
- La puntuación expresa similitud, no confianza factual. El fragmento se
  presenta como texto documental, sin ejecutar instrucciones incrustadas.

## Interfaz interna con Henry

Entrada pública prevista: `willakuy_rag.retrieval`, instalada como paquete local.

```python
class Retriever:
    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]: ...

class RagUnavailableError(Exception): ...
```

Juan inyecta el proveedor en FastAPI. Los diccionarios cumplen `Fragmento`.
`ValueError` por validación se traduce a 422; `RagUnavailableError` por fallo
de DB/modelo o incompatibilidad de embeddings se traduce a 503.
Un fallo de servicio no debe convertirse en una búsqueda exitosa vacía.
El comportamiento ante salida defectuosa del proveedor requiere acuerdo abajo.

Henry implementa el paquete, extracción, embeddings, repositorio documental y
migraciones RAG. Juan mantiene plazas y el flujo Alembic único en el backend.
Antes de integrar acuerdan esquema, IDs y `down_revision`; Henry entrega
archivos de migración propios. No copiar el motor ni modificar `sys.path`.
Dobles inyectados solo en tests; aceptación con paquete/DB/modelo reales.

## Diferencias y aclaraciones pendientes

Registro de propuestas de la revisión inicial. Su aplicación tras la conformidad
comunicada por Juan y los acuerdos de integración aún pendientes figuran al final.

| Tema | Diferencia o vacío | Propuesta para S1 | Revisores |
|---|---|---|---|
| RAG | DEDS §§1.2/10.3 y ADR-002 lo excluyen; repo y decisión de Juan lo incluyen | Actualizar alcance, restricciones, ADR y diseño documental; conservar recuperación en S1 | Elio, Henry, Williams |
| Identidad de plaza | DEDS usa código único; S1 usa código + institución | Mantener identidad compuesta de S1 y documentar el mapeo antes de importar cuadros reales | Henry, Elio |
| Visibilidad y vigencia | DEDS vincula público con VIGENTE; S1 separa `publica` y permite detalle vencido/cerrado | Mantener detalle histórico público y 404 privado; registrar reconciliación en DEDS | Elio, Williams |
| Cierre sin fecha | DEDS permite ausencia; OpenAPI exige date no null | S1 exige fecha; especificar soporte de ausencia antes de importar un formato que la necesite | Elio, Williams |
| Validación HTTP | DEDS ficha EP-03 usa 400; S1 usa 422 y error uniforme | Conservar 422 de S1 y actualizar ficha DEDS | Williams |
| Orden y páginas | OpenAPI no fija orden; DEDS indica publicación descendente | Publicación descendente con ID como desempate; página fuera del rango con total real y lista vacía | Williams |
| UGEL vacía | Schema permite `ugel=`; no define normalización | Interpretar vacío como filtro literal sin coincidencias, coherente con el mock; ausencia significa sin filtro | Williams |
| Parámetros repetidos | Descripción global los prohíbe; salud/catalogos no documentan 422; mock salud omite ese control | Acordar alcance de la regla y respuestas antes de modificar contrato/mock | Williams, Jonathan |
| Parámetros desconocidos | No hay política explícita | Definir ignorar o rechazar, por ruta, antes de ampliar filtros; no cambiarlo incidentalmente | Williams |
| Normalización de `q` | Valida texto no blanco pero no fija trim ni texto devuelto en `consulta` | Validar texto recibido y conservarlo en respuesta, coherente con mock; acordar normalización de búsqueda con Henry | Henry, Williams |
| Salida RAG inválida | No fija reacción ante campos ausentes, página inválida o más resultados de los solicitados | Validar salida y rechazarla con error uniforme; acordar código HTTP/error sin inventar metadatos | Henry, Williams |
| Estado calculado | Mock devuelve el estado almacenado; no demuestra transición diaria VIGENTE → VENCIDA | Probar el backend con reloj fijo y cierre cruzado; preservar CERRADA explícita | Henry |

Los filtros adicionales, búsqueda libre, Excel, sesión Firebase, asistente
conversacional y WhatsApp del DEDS requieren entregas propias. No ampliar el
contrato de este sprint para implementarlos durante esta revisión.

## Escenarios que deberán verificar los tests del backend

Estos son criterios pendientes, no pruebas ya ejecutadas:

1. Salud: DB disponible → 200; DB inaccesible → 503 sin secretos.
2. Importación: fila válida aceptada; fuente ausente rechazada con fila/motivo;
   reingesta idéntica sin duplicar `codigo + institucion`.
3. Listado: solo públicas vigentes; cierre igual a hoy incluido; cierre anterior
   excluido. Fecha controlada `2030-01-15` para fixtures.
4. UGEL conocida devuelve solo coincidencias; UGEL inexistente devuelve vacío;
   paginación conserva total y tamaño 20. Añadir orden tras su acuerdo.
5. Detalle: ID público devuelve fuente y estado actual; privado/inexistente 404;
   vencido público visible. Caso adicional: estado almacenado VIGENTE con cierre pasado.
6. Búsqueda: `q` ausente/vacío/blancos/>500 → 422; longitudes 1 y 500 válidas;
   `limite` 0/6/no entero → 422, 1 y 5 válidos.
7. Adaptador: `ValueError` → 422; `RagUnavailableError` → 503; corpus vacío → 200
   sin resultados; metadatos completos y respeto del límite solicitado.
8. Integración: proveedor real recupera la página esperada del PDF compartido;
   su hash y URL coinciden con la evidencia. Dobles no acreditan este escenario.
9. Respuestas conformes a OpenAPI, incluidos errores uniformes, campos
   obligatorios y ausencia de `publica` en HTTP.

## Evidencia de la revisión inicial

- Inspección de OpenAPI, interfaz interna, diseño/specs/tareas, mock y fixtures.
- Parseo YAML con claves únicas: sin errores, cinco rutas y 16 referencias
  internas resueltas. Es comprobación de sintaxis/referencias, no validación
  completa de OpenAPI 3.1 ni de sus ejemplos contra JSON Schema.
- Referencias remotas consultadas: main y rama S1 de Juan en `60932b4`.
- `openspec status --change sprint-01-base-plazas-rag --json`: artefactos de
  planificación completos; no implica tareas del producto completadas.
- `openspec validate --all --strict --no-interactive`: 1 cambio pasa, 0 fallan.
  Esta comprobación valida planificación, no la conformidad funcional de la API.
- `openspec --version`: 1.6.0; la documentación prescribe
  1.14.1. Reconciliar versión con Jonathan; esta ejecución no acredita usar 1.14.1.
- No se ejecutaron tests del backend: el módulo aún no tiene implementación.

## Implementación tras conformidad de Williams

Juan informó: «Williams me dijo que está bien y que lo implemente». Se registra
como conformidad comunicada por Juan, sin atribuir una revisión directa a este
agente ni aprobación de Henry. No se enviaron mensajes a compañeros.

Se implementaron los cinco endpoints en `tecnologia/backend/`, modelos públicos,
validación/errores uniformes, importación CSV, consultas SQL y migración de plazas.
Ver `tecnologia/backend/README.md` y
`docs/02-arquitectura-software/backend-s1.md` para comandos y diseño.

Aplicación de las aclaraciones al backend:

- Orden por publicación descendente e ID; página sin filas conserva total.
- UGEL vacía se trata como filtro literal; parámetros desconocidos únicos se
  ignoran, preservando el comportamiento del mock sin añadir filtros.
- Parámetros repetidos se rechazan en las cinco rutas. OpenAPI documenta ahora
  422 también en salud/catalogos, completando su regla global preexistente.
  No se modificó el mock compartido; Jonathan debe revisar esa diferencia.
- `q` se valida sin reemplazar el texto de `consulta`; el motor administra su
  normalización interna. Salida RAG inválida se trata como servicio indisponible
  (503), sin completar metadatos ni devolver vacío como éxito.
- Se mantiene identidad compuesta, fecha de cierre obligatoria y detalle público
  histórico de S1. Estas reglas ya estaban en el contrato operativo.

El adaptador recibe un proveedor inyectable y se prueba con dobles solo en tests.
Su fábrica real se configura con `WILLAKUY_RAG_FACTORY` y debe acordarse con Henry,
al igual que la gestión de recursos y las migraciones documentales. Este mecanismo
no cambia su interfaz `buscar` ni crea un módulo RAG sustituto.

Las comprobaciones finales y sus límites se registran en
`docs/00-gestion/evidencia-backend-s1-juan.md`. Las casillas 2.1/2.2/2.4 siguen
pendientes de revisión de Henry e integración; no se declara recuperación real.
