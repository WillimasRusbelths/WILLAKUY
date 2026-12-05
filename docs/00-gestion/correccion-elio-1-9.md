# Corrección de las regresiones de aceptación 1.9

Fecha: 2026-12-04. Estado: corrección candidata, aceptación pública pendiente.
Base probada: `32a8c56be77e48442454e5d243d058b994fb2a44` (PR #95), más los cambios de este PR. Se usó una copia de trabajo en scratch de esa revisión para conservar intacto el checkout previo con cambios ajenos.

## Diagnóstico

El GET público de búsqueda para «¿Cuándo es la adjudicación?» recupera `pn12-fe-erratas`, página 1, y `pn12-cronograma`, página 2. Por tanto el fallo observado en #94 no se explica, en este ensayo, por ausencia de la corrección en la recuperación. El prompt compartido no indicaba cómo resolver una corrección explícita ni exigía contenido sustantivo al buscar un documento. La validación del servidor es estructural, no demuestra respaldo semántico por sí sola.

El ensayo HTTP público de esta fecha, ANTES de desplegar el candidato, devolvió:

| Consulta | Observación |
| --- | --- |
| ¿Cuándo es la adjudicación? | 18 de enero de 2027 con cita de la errata, p.1. Esta muestra no borra el resultado incorrecto de #94 ni acredita estabilidad. |
| Busca RESOLUCIÓN DEMO-2027-014. | Solo «La resolución … está presente en el documento»; sigue sin explicar que aprueba las bases. |
| ¿Qué fecha de adjudicación figuraba originalmente en el cronograma? | 15 de enero de 2027, cronograma p.2. |
| ¿Cuál es el correo de la mesa virtual? | `sin_evidencia`, sin afirmaciones ni fuentes. |

Las respuestas reales están en `tecnologia/rag/tests/evaluation_respuestas/evidencia_piloto_19_20261204/http-publico-antes.json`. Son muestras sintéticas; no contienen credenciales.

## Cambio

Las instrucciones comunes a GPT y Groq ahora indican que una corrección explícita determina el dato vigente, aunque no se diga «ahora», y que ese dato debe citar la corrección. El dato sustituido solo se presenta como histórico; se conserva la distinción si la pregunta es histórica. No se supone que el orden de recuperación expresa vigencia y, si no puede resolverse la contradicción, se pide abstención. La corrección solo afecta lo que declara cambiar.

Al buscar o mostrar un documento, se pide identificar y resumir su contenido sustantivo respaldado, por ejemplo qué aprueba o dispone. No se introducen fechas PN12, identificadores ni respuestas esperadas en las instrucciones de producción. El presupuesto sigue siendo 6000 bytes y los fragmentos siguen saliendo completos; el test de truncamiento utiliza fragmentos de 2000 caracteres para conservar el escenario de dos fuentes incluidas y una excluida con el mayor coste de instrucciones.

Se incorpora un evaluador HTTP secuencial para las dos regresiones, una consulta histórica y una abstención. Exige contenido y cita a documento/página en la misma afirmación; rechaza errores técnicos como abstenciones. En la consulta vigente, cualquier mención del día histórico impide la aprobación automática y requiere revisión humana. Es un filtro mínimo: no sustituye revisión semántica, comprobación de hashes/enlaces ni los 18 casos de aceptación.

## Validación ejecutada

- 176 pruebas aprobadas: contexto/validación, servicio, adaptador, GPT, Groq y nuevas regresiones del evaluador/transporte.
- Ruff check y formato correctos en los archivos modificados.
- Pruebas de transporte: ambos proveedores reciben los pasajes original/corrección completos y separados de las reglas, incluso en consultas históricas y de búsqueda. Los dobles solo comprueban contrato; no acreditan comportamiento de modelos reales.
- Las regresiones del oráculo rechazan la fecha 15 como vigente, la mera existencia de la resolución, una cita desconocida y una página equivocada.

No hay claves de OpenAI/Groq ni acceso operativo de Render en esta sesión. No se ha ejecutado el prompt candidato contra un modelo real ni se ha desplegado. La causa propuesta y el cambio de instrucciones deben confirmarse con esa evaluación; no se declara resuelta en producción la variabilidad de la fecha ni la respuesta incompleta.

## Verificación tras publicar

Desde la raíz con el entorno del proyecto preparado:

```bash
uv run --no-sync python -m tecnologia.rag.tests.evaluation_respuestas.piloto_19_regresion --origen https://willakuy-web.onrender.com --salida work/resultado-regresion-19.json
```

Crear `work/` si falta. El comando devuelve código 1 si hay un error o un resultado no cumple el filtro; no reintenta automáticamente, no envía respuestas esperadas al generador y no imprime secretos. Para un candidato local ya configurado, usar su origen HTTP local mediante `--origen`.

Después revisar las afirmaciones y sus pasajes manualmente, repetir los 18 casos con el corpus en fase de corrección y comprobar en Flutter las citas y los PDF. Confirmar revisión efectiva de API/web y proveedor/modelo, y adjuntar el resultado de revisión conjunta. La 1.9 sigue abierta hasta acreditar esos pasos. No modifica el cierre administrativo de 3.5 ni elimina los pendientes de #97. El corpus institucional sigue requiriendo autorización antes de enviarlo a proveedores.

## Ampliación: respuesta completa sobre correcciones (PN12-17)

Se extiende la regla común: al explicar una corrección, distinguir el documento afectado del que publica la errata, identificar la página afectada y explicar el dato anterior y el nuevo si constan en las fuentes. La regla no incorpora fechas ni nombres PN12 al prompt de producción. La corrección de PN12-05 sigue pidiendo contenido sustantivo, no solo existencia del documento.

El evaluador HTTP ahora incluye también la pregunta PN12-17 (cinco casos en total). Para este caso exige documento corregido, página y cambio de fecha en afirmaciones citadas a la errata; rechaza la respuesta real incompleta del reensayo. También rechaza una negación del contenido de la resolución. Son filtros mínimos sujetos a revisión humana, no un verificador semántico general.

Verificación de esta ampliación: 181 pruebas aprobadas y Ruff check/formato correctos. Incluye cinco regresiones adicionales (respuesta incompleta, cita a otro documento, ausencia de documento/página/fecha anterior, negación). Las pruebas de transporte permanecen controladas y no acreditan salida de un modelo real. La validación de presupuesto de contexto conserva sus resultados.

El código candidato sigue pendiente de publicación y verificación real en Render. El reensayo público del informe separado conserva sus resultados anteriores; no se reescribe como si hubiera probado esta versión nueva.
