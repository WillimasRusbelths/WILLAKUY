# Pruebas de Ollama para la integración S3

## Evaluación candidata con API y recuperación reales

La captura usó el PDF sintético, PostgreSQL 16.2 con pgvector 0.6.2,
E5, Ollama 0.40.13 en CPU y Qwen3 4B Instruct. La API seleccionó el
contexto antes de llamar al modelo. El prompt exige el dato exacto y la
cobertura de los requisitos enumerados juntos.

- [Captura de la API y del contexto enviado](captura-el2-candidata.json)
- [Revisión por afirmación y pasaje](revision-el2-codex.json)
- [Resultado del evaluador EL2](reporte-el2-candidato.md)

El evaluador registró 11/11 casos, 6/6 afirmaciones respaldadas,
6/6 citas válidas y 5/5 abstenciones correctas. Las consultas con
documentos tardaron entre 3,80 y 9,27 s tras la preparación. La base
vacía se resolvió en 6,63 ms con cero llamadas al modelo.
El evaluador devolvió código 3 por árbol local con cambios.
Quedan por contrastar el commit definitivo y el recorrido Flutter real
con interrupción y recuperación de Ollama.

## Comparaciones preliminares

- [Prueba inicial con el pasaje de J1](smoke-inicial.json)
- [Comparación Qwen 2.5 1.5B](comparacion-qwen25-1.5b.json)
- [Comparación Qwen3 4B](comparacion-qwen3-4b.json)

La prueba inicial respondió la pregunta de requisitos en 2,470 s con el modelo
preparado. Ante una consulta de remuneración, afirmó que el documento contenía
el dato. El pasaje no menciona remuneración. La recuperación vacía devolvió
abstención.

En la comparación se usaron los 11 casos EL1, con las páginas completas
del PDF como fuentes F1–F3 en los casos cargados, en orden de página, y una lista
vacía para RESP-011. Se ejecutó `ServicioGeneracion.responder` con el cliente
nativo, 8192 tokens de contexto, temperatura 0, semilla 42 y 256 tokens de
salida. Los informes conservan el digest del modelo, la versión del conjunto
de casos, los hashes de los prompts y las salidas.

| Modelo y prompt | Estado esperado | Abstenciones con distractores |
|---|---:|---:|
| Qwen 2.5 1.5B, original | 7/11 | 0/4 |
| Qwen 2.5 1.5B, ajuste | 7/11 | 0/4 |
| Qwen3 4B Instruct, ajuste | 10/11 | 3/4 |

Qwen3 4B respondió a RESP-006 con la fecha de apertura, aunque el caso pedía
la fecha de cierre. El texto reconoce que la fecha de cierre no figura, pero
el estado esperado por el contrato es `sin_evidencia`. En RESP-001 mencionó
el formulario y omitió la copia del diploma que EL1 anotó como segundo hecho.
La comparación de estados, por sí sola, no mide la cobertura de hechos.

El ajuste experimental añadió al comienzo del prompt este texto:

> Comprueba primero si un fragmento contiene explícitamente el dato solicitado.
> Si el dato falta, incluso si hay fragmentos relacionados, escribe
> {"sin_evidencia":true,"afirmaciones":[]} y termina.
> Ejemplo: pregunta "¿Qué día se publica el resultado?" y el único pasaje dice
> "La atención es de lunes a viernes". El pasaje no indica el día de publicación.
> La salida es {"sin_evidencia":true,"afirmaciones":[]}.
> Evita afirmar que el dato se encuentra en el documento sin citar el pasaje que lo dice.
