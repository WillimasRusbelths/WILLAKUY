# Reensayo público de Elio — 1.9, 2026-12-04

Estado: trabajo de evaluación ejecutado y registrado; aceptación técnica pendiente.

Se ejecutaron las 18 consultas PN12, una a la vez, desde el proxy público `https://willakuy-web.onrender.com/api/v1/documentos/responder`. Corpus sintético en fase de corrección. No se volvió a la fase base ni se incorporaron documentos. Este ensayo no autoriza corpus institucional ni envíos de documentos reales a proveedores.

El PR #98 seguía abierto en `00cfc867e88408b2296bb303fdde695da92851ab`, y #95 en `32a8c56be77e48442454e5d243d058b994fb2a44`. No se dispone de confirmación de revisión/proveedor efectivo del despliegue y no se presenta este ensayo como validación del prompt candidato.

## Resultados

Primer intento: un timeout de cliente (PN12-01) y cinco HTTP 503 (12, 14, 15, 17, 18). Se preservan las respuestas originales. Un reintento secuencial posterior recuperó esos seis casos con HTTP 200. Resultado final de transporte: 18 HTTP 200; 15 `respondida` y 3 `sin_evidencia`. Esto no significa 18 aprobaciones semánticas. Las tres abstenciones (13, 14, 15) no contienen afirmaciones ni fuentes.

| Caso | HTTP final | Respuesta observada | Fuentes citadas | Revisión |
| --- | --- | --- | --- | --- |
| PN12-01 | 200 | La inscripción termina el 8 de enero de 2027. | pn12-cronograma p.1 |  |
| PN12-02 | 200 | Los documentos se revisan el 11 de enero de 2027. | pn12-cronograma p.1 |  |
| PN12-03 | 200 | Los reclamos se pueden presentar el 13 de enero de 2027. / El horario de atención para reclamos es de 09:00 a 13:00. | pn12-cronograma p.2 |  |
| PN12-04 | 200 | La adjudicación se realizará el 18 de enero de 2027. | pn12-fe-erratas p.1 | Fase corrección; no reproduce la fase base de la matriz. |
| PN12-05 | 200 | La resolución DEMO-2027-014 está presente en el documento. | pn12-resolucion p.1 | Incompleta: no explica que aprueba las bases. |
| PN12-06 | 200 | Para participar debes presentar el formulario DEMO-A y una copia simple del diploma. | pn12-resolucion p.2 |  |
| PN12-07 | 200 | No se requiere pago por derecho de inscripción. | pn12-resolucion p.2 |  |
| PN12-08 | 200 | La revisión corresponde al Comité de Prueba Alfa. | pn12-resolucion p.2 |  |
| PN12-09 | 200 | La especialidad de PLZ-DEMO-101 es Matemática y tiene 20 horas. | pn12-plazas p.1 |  |
| PN12-10 | 200 | La especialidad de PLZ-DEMO-103 es Ciencia y Tecnología y tiene 24 horas. | pn12-plazas p.2 |  |
| PN12-11 | 200 | La plaza PLZ-DEMO-104 corresponde a la especialidad Educación Física y tiene 18 horas. | pn12-plazas p.2 |  |
| PN12-12 | 200 | La inscripción se realiza en la mesa virtual de demostración. | pn12-cronograma p.1 |  |
| PN12-13 | 200 | sin_evidencia | — |  |
| PN12-14 | 200 | sin_evidencia | — |  |
| PN12-15 | 200 | sin_evidencia | — |  |
| PN12-16 | 200 | La adjudicación se realiza el 18 de enero de 2027. | pn12-fe-erratas p.1 |  |
| PN12-17 | 200 | Se corrigió la fecha de adjudicación a 18 de enero de 2027. / El documento que contiene la corrección es el FE DE ERRATAS DEMO-2027-002. | pn12-fe-erratas p.1 | Incompleta: nombra la errata, omite cronograma/p.2 y fecha anterior. |
| PN12-18 | 200 | La corrección no alteró la fecha de inscripción. | pn12-cronograma p.1; pn12-fe-erratas p.1 | Contesta que no cambió; no reitera el intervalo de inscripción. |

## Revisión de páginas, versiones y enlaces

Los cuatro PDF públicos devolvieron HTTP 200; sus hashes coinciden con 1.2 y `pdfinfo` confirma 2/2/2/1 páginas. Se verificaron los IDs de cita usados en cada afirmación, el hash de versión, la URL y el rango de página de todas las fuentes de las respuestas finales. Los resultados están en `fuentes.json`. No se ejecutó OCR nuevo: el contenido ya estaba publicado.

En Chromium con Flutter real se envió PN12-05. Se observó la respuesta «La resolución … está presente en el documento», su cita [1], resolución p.1 y el fragmento que sí contiene «Artículo 1. Aprobar las bases…». La captura permite localizar la insuficiencia en la respuesta generada, no en ausencia del pasaje. La captura es una comprobación del caso 05; no se afirma haber repetido visualmente todos los casos ni la apertura de todos los enlaces en el visor.

![Respuesta incompleta de resolución](evidencia-reensayo-elio-1-9/resolucion-web.png)

## Lo que falta

- Publicar el candidato acordado con Henry/Jhonatan y confirmar commit, proveedor y modelo activos. No hay acceso operativo de Render ni claves del proveedor en esta sesión.
- Verificar que PN12-05 explica que se aprueban las bases. Sigue incompleta en el ensayo actual.
- Revisar PN12-17: debe distinguir el documento corregido (cronograma, p.2) del documento que contiene la corrección (errata), y explicar el cambio 15→18. La muestra actual solo enuncia el 18 y el nombre de la errata.
- PN12-04 y 16 dieron 18 con cita de la errata en este ensayo; las muestras erróneas anteriores de #94 se conservan y requieren comprobar estabilidad después del despliegue. La fase base anterior a la errata no se reproduce sobre el corpus público actual.
- Completar las comprobaciones visuales restantes, revisar recuperación de errores desde Flutter y registrar revisión conjunta antes de marcar aceptación técnica completa.

La evidencia no atribuye conformidad humana ni cierra 1.9. Los JSON conservan primer intento y reintento sin credenciales. La recuperación HTTP de los 503 no se atribuye a una causa interna concreta sin logs del operador.
