# Ensayo público de Elio — tarea 1.9

Fecha: 2026-12-02 (America/Lima); peticiones registradas el 2026-12-03 UTC.
Estado: aceptación parcial; no acredita cierre ni revisión conjunta.

## Entorno y alcance

Se consultó https://willakuy-web.onrender.com/api/v1/documentos/responder por HTTPS real, con el generador configurado en Render. La búsqueda por DEMO-2027-014 devuelve las páginas 1 y 2 de la resolución. La API directa agotó el tiempo de espera; el proxy web respondió. La revisión desplegada no se infiere del último commit de las ramas: debe confirmarla el operador.

Matriz original: `tecnologia/rag/tests/evaluation/piloto_nube_12/casos.json` en `008a51ff7af51cb245844d22d8d1164dec813ca3`. Se ejecutaron sus 18 consultas. El corpus público ya incluye la errata: este ensayo no reproduce la fase base anterior a su publicación. En particular PN12-04 no puede aprobarse como prueba histórica de fase base sobre este estado.

Solo se usaron documentos sintéticos PN12. Este ensayo no autoriza ni incorpora corpus institucional. Su uso requeriría autorización del titular y del envío de PDF a OCR y pasajes a generación. No se invocó nuevamente Mistral: se comprobó la recuperación del OCR ya publicado, no una ingesta OCR nueva.

## Resultados y reintentos

El primer lote con concurrencia 2 recibió 13 HTTP 429. Al repetir secuencialmente, cinco casos devolvieron 503 `GENERACION_NO_DISPONIBLE` con fuentes conservadas: PN12-11, 14, 15, 17 y 18. Se conservaron esas respuestas completas. La API pública no identifica el motivo interno exacto del 503: no se atribuye a cuota o formato sin logs del operador.

Una repetición posterior secuencial de los cinco casos devolvió HTTP 200: PN12-11 respondió Educación Física y 18 horas; PN12-14 y 15 se abstuvieron con cero fuentes y afirmaciones; PN12-17 identificó la corrección y PN12-18 confirmó que la inscripción no cambió. PN12-13 también se abstuvo. Se acreditan las tres abstenciones y la recuperación HTTP tras el fallo, sin atribuir recuperación visual a Flutter.

| Caso | HTTP final | Estado | Afirmaciones | Fuentes |
| --- | --- | --- | --- | --- |
| PN12-01 | 200 | respondida | La inscripción termina el 8 de enero de 2027. | pn12-cronograma p.1 |
| PN12-02 | 200 | respondida | Los documentos se revisan el 11 de enero de 2027. | pn12-cronograma p.1 |
| PN12-03 | 200 | respondida | Puedes reclamar el 13 de enero de 2027, entre las 09:00 y las 13:00 (hora de Perú, UTC-5). | pn12-cronograma p.2 |
| PN12-04 | 200 | respondida | La adjudicación se realiza el 15 de enero de 2027. | pn12-fe-erratas p.1; pn12-cronograma p.2 |
| PN12-05 | 200 | respondida | La resolución DEMO-2027-014 está presente en el documento. | pn12-resolucion p.1 |
| PN12-06 | 200 | respondida | Para participar debes presentar el formulario DEMO-A y una copia simple del diploma. | pn12-resolucion p.2 |
| PN12-07 | 200 | respondida | No se requiere pago por derecho de inscripción. | pn12-resolucion p.2 |
| PN12-08 | 200 | respondida | La revisión corresponde al Comité de Prueba Alfa. | pn12-resolucion p.2 |
| PN12-09 | 200 | respondida | La especialidad de PLZ-DEMO-101 es Matemática. / PLZ-DEMO-101 tiene 20 horas. | pn12-plazas p.1 |
| PN12-10 | 200 | respondida | La especialidad de PLZ-DEMO-103 es Ciencia y Tecnología y tiene 24 horas. | pn12-plazas p.2 |
| PN12-11 | 200 | respondida | La plaza PLZ-DEMO-104 corresponde a la especialidad Educación Física y tiene 18 horas. | pn12-plazas p.2 |
| PN12-12 | 200 | respondida | La inscripción se realiza en la mesa virtual de demostración. | pn12-cronograma p.1 |
| PN12-13 | 200 | sin_evidencia | Sin afirmaciones | — |
| PN12-14 | 200 | sin_evidencia | Sin afirmaciones | — |
| PN12-15 | 200 | sin_evidencia | Sin afirmaciones | — |
| PN12-16 | 200 | respondida | La adjudicación se realiza el 18 de enero de 2027. | pn12-fe-erratas p.1 |
| PN12-17 | 200 | respondida | Se corrigió la fecha de adjudicación a 18 de enero de 2027. / El documento corregido es el CRONOGRAMA DEMO-2027-001. | pn12-fe-erratas p.1 |
| PN12-18 | 200 | respondida | La corrección no modificó la fecha de inscripción. | pn12-fe-erratas p.1 |

## Defectos y límites

- **Bloqueo funcional: fecha vigente.** PN12-04, `¿Cuándo es la adjudicación?`, respondió primero el 15 junto con una referencia al cambio a 18; una repetición posterior respondió únicamente «La adjudicación se realiza el 15 de enero de 2027». La errata está publicada. PN12-16, con «ahora», sí responde 18 y cita la errata p.1. Una pregunta general debe distinguir la fecha histórica y priorizar la vigente sin exigir «ahora». Responsable de generación: Henry, con Juanjo para revisar recuperación/relaciones. La causa exacta requiere contrastar las fuentes de la respuesta y la selección de evidencia; no se declara un fallo OCR.
- **Respuesta incompleta PN12-05.** Recupera resolución p.1 y cita su existencia, pero no enuncia «Aprueba las bases», que figura en la respuesta esperada. Requiere revisión de suficiencia por el equipo; no se cuenta como aprobación semántica completa.
- Los 503 no equivalen a abstenciones. Las respuestas exitosas de reintento se conservan junto a los fallos originales.
- En Chromium headless con Flutter público se escribió PN12-16, se envió desde el formulario y se capturó la respuesta del 18 de enero de 2027, cita [1], título de la errata, página 1 y pasaje de la corrección. Al pulsar «Abrir PDF» se abrió otra pestaña con `https://willakuy-web.onrender.com/fixtures/piloto-nube-12/fe-erratas.pdf`. Se conserva `cita-web.png`. El visor PDF headless no mostró la página antes de la captura: se acredita el destino y los bytes descargados, no la renderización del visor. No se repitieron visualmente todos los casos ni el estado de reintento ante 503.
- No se cambia el checklist de 1.9: queda pendiente resolver la fecha vigente, revisión visual y revisión conjunta.

## Fuentes PDF

Se descargaron las cuatro URL públicas del mismo origen bajo `/fixtures/piloto-nube-12/`. Los hashes coinciden con el inventario de 1.2:

| PDF | Páginas esperadas | SHA-256 |
| --- | --- | --- |
| cronograma.pdf | 2 | 16507b73dafa7450dd162193ede5c3aa45d919c61efef958e6be2cb08e9c621a |
| resolucion.pdf | 2 | 987f03465a69916381c42ba36ab2ddeb0f54e89586fd13646aa3eaf38b6ac7e1 |
| plazas.pdf | 2 | bfccd297ad10014f1c76c04a21fc8c85b748bde4aeedc9287ea3a099ead6e250 |
| fe-erratas.pdf | 1 | 787be3db6b283506caf14d3c2082a5d310bb569f305f810c66b531010d24f5b8 |

Se verificó con `pdfinfo` la paginación 2/2/2/1, y con un control independiente la correspondencia de todos los IDs de cita, versiones/hash, URL y rangos de página de las respuestas finales. Esto no sustituye evaluar la suficiencia semántica señalada arriba.

Los registros JSON adjuntos contienen preguntas, resultados reales, páginas, versiones y URL; no contienen credenciales. Para reproducir, enviar una consulta a la vez con `POST /api/v1/documentos/responder`, JSON `{"consulta":"..."}`, esperando a que termine antes de continuar. No cargar casos ni respuestas esperadas como corpus.
