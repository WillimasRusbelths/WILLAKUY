# ADR-0003: iniciar con carga manual verificada

- Estado: aceptado para el piloto
- Alcance: origen y calidad de datos

## Contexto

No se ha confirmado una API institucional y las publicaciones pueden variar de
formato. OCR o scraping no garantizan campos correctos y desplazan tiempo de las
reglas, la experiencia y la validación del piloto.

## Decisión

Un operador autorizado registrará y contrastará cada publicación con su fuente
oficial antes de publicarla. Se conservarán enlaces, fecha de verificación y
trazabilidad de cambios. El sistema no descubrirá convocatorias automáticamente.

## Consecuencias

La calidad inicial es controlable, pero existe una carga operativa que necesita
responsable y frecuencia acordados. Un importador CSV solo podrá evaluarse después
del flujo manual. OCR, scraping, descarga arbitraria de URLs y RAG quedan fuera.
