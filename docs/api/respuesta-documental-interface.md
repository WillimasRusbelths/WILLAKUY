# Contrato de respuesta documental — S3 J1

Responsable: Juan Josué. Fecha: 2026-11-04, America/Lima. Base: `45fbb74`.
Estado: **contrato HTTP coordinado; conformidad de consumidores comunicada por Juan**.
Deriva de D1–D5 del [diseño S3](../../openspec/changes/sprint-03-respuestas-documentales-citadas/design.md).
Juan comunicó en este chat «ya confirmaron sigue» sobre el contrato presentado.
Se registra como conformidad comunicada, sin atribuir mensajes directos, firmas
ni revisiones formales de GitHub. No acredita implementación ni aceptación generativa.

El [borrador OpenAPI y ejemplos sintéticos](../../tecnologia/backend/tests/fixtures/respuesta-documental/contrato.openapi.json)
describe el POST acordado. Es un artefacto de contrato en tests. La base `main`
de J1 mantiene seis rutas; esta rama de construcción J2 añade el POST junto con
schemas, CORS y pruebas a [OpenAPI](openapi.yaml). La conexión al servicio real
H1/H2 y la regresión generativa siguen pendientes. Ningún producto importa fixtures.

## Solicitud y validación

`POST /api/v1/documentos/responder`, cuerpo JSON `{"consulta":"..."}`.
Solo se acepta un objeto con ese campo string, sin coerción de tipos ni extras;
no se admiten parámetros URL, ni siquiera únicos. Cuerpo ausente, JSON inválido,
null, listas, campos extra o consulta inválida producen 422 `Error` existente.

Se aplica `str.strip()` a la consulta antes de comprobar longitud: 1–500 puntos
de código Unicode, sin normalización NFC/NFKC ni cambios en espacios interiores.
El schema del borrador describe el objeto **normalizado**. Por ejemplo,
`"  requisitos  "` se valida y devuelve como `"requisitos"`; 500 caracteres
rodeados de espacios son válidos. Validar antes de adquirir cupo o consultar
RAG/LLM, incluso si están caídos. El cliente envía `Content-Type: application/json`.
No recibe configuración, modelo, URL del proveedor, prompts ni herramientas.

## Respuestas y errores

| HTTP / código | Cuerpo y comportamiento |
|---|---|
| 200 `respondida` | `consulta`, `estado`, `afirmaciones`, `fuentes`; 1–3 afirmaciones con texto no vacío de hasta 400 puntos Unicode y 1–5 IDs únicos por afirmación. Entre 1 y 5 fuentes. |
| 200 `sin_evidencia` | Misma consulta normalizada, `afirmaciones: []`, `fuentes: []`; recuperación vacía sin invocar LLM, o abstención explícita válida aun con distractores. |
| 422 `ENTRADA_INVALIDA` | `Error` vigente: `codigo`, `mensaje`, `id_solicitud`. Sin `fuentes`. Mensaje existente: `Revise los parametros de entrada.` |
| 429 `GENERACION_OCUPADA` | `ErrorGeneracion`, `fuentes: []`; mensaje propuesto `Ya hay una generacion en curso. Intente nuevamente.` No encola ni invoca proveedores. |
| 503 `GENERACION_NO_DISPONIBLE` | `ErrorGeneracion`; mensaje propuesto `Generacion temporalmente no disponible.` Fuentes confiables ya recuperadas o `[]` si no se obtuvieron; incluye preparación/fallo RAG, configuración ausente, fallo LLM, formato o presupuesto inválido. |
| 504 `GENERACION_AGOTADA` | `ErrorGeneracion`; mensaje propuesto `Se agoto el tiempo de generacion.` Conserva fuentes confiables ya obtenidas, o `[]` si el plazo venció antes de recuperarlas. |

`ErrorGeneracion` solo añade `fuentes` al formato de error para este POST. Los
mensajes son fijos por código: sin errores crudos, respuestas parciales del LLM,
configuración, DSN ni rutas privadas. `id_solicitud` lo genera el servidor y coincide
con `X-Request-ID`; no se usa un identificador de ejemplo en producción.
Un 503/504 con fuentes permite consultar evidencia, pero sigue siendo fallo técnico.
No debe mostrarse como respuesta generada ni como abstención exitosa.

## Fuentes, referencias y confianza

`FuenteRespuesta`: `cita_id`, `documento_id`, `titulo`, `version`, `pagina`, `texto`,
`fuente_url`. Conserva metadatos originales de `Fragmento`, sin `puntuacion`.
Versión SHA-256 hexadecimal minúscula, página entera desde 1, URL HTTP(S) válida
con host y sin credenciales ni espacios, siguiendo el validador vigente del backend.
Los campos textuales no son instrucciones ejecutables ni HTML/Markdown activo.

Se recuperan hasta cinco fragmentos del proveedor S2 ya preparado; se verifican
y deduplican por documento, versión, página y SHA-256 del texto. Se asignan IDs
F1…F5 locales a la solicitud en orden de recuperación. Retirar fragmentos por
presupuesto no obliga a renumerar IDs; nunca crear fuentes a partir de texto del LLM.

Además del schema, el servicio debe comprobar estas reglas entre campos:

- En `respondida`, IDs de fuentes únicos y conjunto de fuentes exactamente igual
  al de referencias usadas. Una misma fuente puede respaldar varias afirmaciones.
- Cada cita pertenece al contexto suministrado al generador en esa solicitud.
  Se copian documento, versión, página, pasaje completo y URL del mapa del servidor.
- En errores, fuentes únicas y confiables ya obtenidas; no exigir afirmaciones ni
  copiar salida no validada del modelo. En abstención, ambas listas quedan vacías.
- El eco de `consulta` coincide exactamente con la solicitud normalizada.

JSON Schema comprueba forma y límites; no puede demostrar pertenencia al contexto,
unicidad por `cita_id`, igualdad de conjuntos ni respaldo semántico. Esas reglas
requieren tests del servicio/backend en H2/J2/J3. EL2 comprueba el respaldo real
con casos y revisión semántica; un ID válido no demuestra veracidad.

## Frontera con Henry y límites operativos

Se conserva el [contrato RAG S2](rag-interface.md): Juan obtiene el proveedor
preparado por lifespan. Henry implementa el servicio de respuesta y el transporte
LLM; no se fija aquí un nombre de fábrica o excepción Python aún no acordado en H1.
La propuesta conceptual `generar(consulta, evidencias)` devuelve únicamente
`sin_evidencia: bool` y `afirmaciones` con `texto`/`citas`. No devuelve fuentes,
URLs ni metadatos. `sin_evidencia: true` exige afirmaciones vacías; false exige
1–3 afirmaciones válidas. IDs desconocidos, extras, JSON inválido o salida truncada
rechazan íntegramente la propuesta como 503; ninguna reparación o retry automático.

| Límite | Contrato propuesto D3/D4 |
|---|---|
| Contexto | 6000 bytes UTF-8 del conjunto de mensajes, incluida pregunta e instrucciones; retirar fragmentos completos desde el final hasta caber. Si ninguno cabe, 503. |
| Inferencia | Cero llamadas si recuperación vacía; como máximo una llamada si hay contexto. Sin streaming, descargas, redirects ni retry. |
| Transporte LLM | Total 20 s, conexión hasta 2 s; respuesta máxima 64 KiB; cierre observado. |
| Operación API | Hasta 25 s totales, incluida recuperación; un cupo por proceso, sin cola, un worker de referencia; liberación en todos los caminos. |
| Flutter | POST hasta 30 s; GET conserva 15 s. Reintento explícito conserva consulta y operación. |

Disponibilidad documental S2 sigue acreditando E5/almacenamiento, no salud LLM.
Fallo o desactivación del LLM conserva SQL, herramienta interna y GET documental.
Una solicitud nueva puede recuperar el proveedor; cancelar HTTP no garantiza
cancelar cómputo dentro del servidor LLM. Sin sesión ni memoria conversacional.

## CORS objetivo y compatibilidad

J2 añadirá POST a GET solo para los orígenes ya configurados, conservando la
política de credenciales vigente y `Content-Type` permitido. El preflight OPTIONS
es responsabilidad del middleware; no representa otra ruta pública de negocio.
No ampliar a `*` ni añadir cabeceras de autenticación por este cambio.
`X-Request-ID` sigue siendo cabecera de respuesta; no se propone exponerla a JS
mediante un cambio adicional de `expose_headers`. J2 verificará preflight válido
y origen no permitido. El cuerpo de error lleva el ID para el consumidor.

## Coordinación y evidencia J1

| Consumidor / responsable | Alcance de la coordinación comunicada por Juan |
|---|---|
| Henry | Propuesta estricta, interfaz Python pública/errores/cierre del servicio, fuentes confiables y presupuestos. Perfil H1 con identidad completa. |
| Williams | Dos estados 200, fuentes en errores, validación, guarda común y presupuestos POST/GET. |
| Jhonathan | Preflight, escenarios 422/429/503/504, límites y continuidad S2; runner contra este contrato. |
| Elio | Eco de consulta, exactitud de referencias y fuentes, distinción estructural/semántica y ejemplos para EL2. |

El PR #25 reporta contexto 2048 y temperatura 0,1; D1 propone 8192 y 0.
H1/I1 deben conciliar y medir el perfil explícitamente. No se modifica desde J1
ni se acredita como perfil definitivo. Los presupuestos son guardas, no SLO medidos.

Ejemplos identificados como sintéticos en tests, con la página 2 completa del
PDF de referencia. Las pruebas validan ejemplos 200/422/429/503/504, límites de
entrada normalizada y salidas inválidas. No arrancan API, DB, E5 o LLM ni acreditan
ejecución de la ruta propuesta. Reproducción desde la raíz:

```bash
uv run --no-sync pytest tecnologia/backend/tests/test_respuesta_documental_contrato.py -q
```

El checklist compartido lo actualiza Elio al contrastar evidencia y publicación.
La conformidad comunicada permite avanzar desde J1. La interfaz Python concreta
del servicio y su cierre siguen siendo entrega H1; no se presume que existan
por haber acordado el contrato HTTP. J2 puede construirse aisladamente y su
integración real necesita H1/H2 y un entorno I1 compatible.
