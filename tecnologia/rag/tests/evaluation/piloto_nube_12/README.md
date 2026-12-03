# Elio 1.2: escaneos sintéticos del piloto en la nube

Lote independiente de los fixtures históricos de S1–S7. No modifica sus casos,
PDFs, evaluadores ni los adaptadores de producción. Preparado por Codex a petición
de Williams para la tarea asignada a Elio. Pendiente revisión conjunta del equipo;
no acredita aprobación institucional ni cierre del checklist.

## Material entregado

Los originales están en [`../../fixtures/piloto-nube-12/`](../../fixtures/piloto-nube-12/).

| Archivo | Páginas | Comprobación que habilita |
| --- | --- | --- |
| cronograma.pdf | 2 | Fechas, horarios y referencia a página física 2. |
| resolucion.pdf | 2 | Identificador, requisitos y negación de pago; sellos girados de prueba. |
| plazas.pdf | 2 | Cuatro filas con código, centro ficticio, UGEL, especialidad y horas. |
| fe-erratas.pdf | 1 | Nueva publicación: adjudicación del 15 al 18 de enero de 2027. |

Siete páginas A4 rasterizadas a 180 dpi en gris: cada página contiene una imagen,
sin capa de texto ni OCR previo. No son fotografías de originales institucionales.
Todo está marcado DOCUMENTO SINTÉTICO y SIN VALIDEZ OFICIAL; no contiene personas,
credenciales, sellos oficiales ni ofertas de empleo reales.

`inventario.json` registra identidad estable, título, hash SHA-256 del PDF, número
de páginas, origen, uso permitido, copia local, URL de referencia y relación de
corrección. Es un inventario de evaluación; no se presenta como entrada compatible
con el importador anterior de PDFs con texto ni como contrato nuevo de producción.
`referencia.json` transcribe el contenido creado y las celdas de las tablas para
contrastar OCR. No contiene resultados obtenidos de Mistral.

Las URLs apuntan al archivo del repositorio privado en la rama de la entrega y
requieren acceso GitHub. La copia local es la referencia reproducible. Para el
ensayo público de 1.8/1.9, servir estas mismas copias en el origen de pruebas y
registrar su URL efectiva sin cambiar los hashes; no entregar credenciales del
repositorio al OCR. No afirmar accesibilidad pública a partir de estos enlaces.

## Casos y uso

[`casos.json`](casos.json) y [`matriz.md`](matriz.md): **18 casos**, 15 con evidencia
y 3 de abstención. Incluyen fecha, identificador exacto, paráfrasis, negación,
tablas, corrección y evidencia combinada. Las preguntas sin respuesta enumeran
las páginas revisadas: correo, remuneración y ganador no figuran en el lote.
Un buscador puede recuperar distractores; la abstención se evalúa sobre respaldo
de la respuesta, no se exige que el buscador devuelva cero resultados.

1. Fase `base`: incorporar cronograma, resolución y cuadro (seis páginas).
2. Revisar el OCR contra la transcripción y las imágenes: fechas, códigos, negación
   de pago y correspondencia de celdas. Una discrepancia crítica queda pendiente
   de revisión y fuera de la evidencia elegible; no corregir el oráculo para que
   coincida con una extracción equivocada.
3. Ejecutar los casos base sobre el perfil SQL/Groq cuando estén disponibles.
4. Publicar la fe de erratas como **otro documento**, vinculado al cronograma,
   conservando el PDF anterior. No es una nueva versión binaria del cronograma.
5. Ejecutar la fase `correccion`: la fecha actual es 18, la histórica es 15. La
   respuesta actual debe citar la corrección; conservar la inscripción original.
6. Contrastar cada afirmación con documento/hash, página física desde 1, URL y
   pasaje. Admitir diferencias de espacios y saltos de línea del OCR sin perder
   cifras, negaciones ni asociación entre columnas. Registrar OCR, recuperación
   y generación por separado para atribuir fallos.

Solo se envían los PDFs al OCR y los pasajes revisados al generador: no cargar
`referencia.json`, `casos.json` ni esta matriz como corpus, pues filtrarían las
respuestas esperadas. El cuadro documental no se usa para sembrar plazas SQL.

## Verificación reproducible

Desde la raíz, con el entorno del workspace existente:

```bash
uv run --no-sync python -m unittest discover -s tecnologia/rag/tests -p test_corpus_piloto_nube.py -v
uv run --no-sync ruff check tecnologia/rag/tests/test_corpus_piloto_nube.py tecnologia/rag/tests/evaluation/piloto_nube_12/generar.py
uv run --no-sync ruff format --check tecnologia/rag/tests/test_corpus_piloto_nube.py tecnologia/rag/tests/evaluation/piloto_nube_12/generar.py
```

Resultado local del 26-11-2026: dos pruebas aprobadas. Comprueban hashes,
paginación, imagen raster, ausencia de texto extraíble, anotaciones localizadas,
cobertura de categorías, relación de corrección y ausencias anotadas. Se revisaron
visualmente las siete páginas renderizadas: texto, tablas y sellos legibles.
Ruff y formato aprobados. Esto acredita integridad del lote, **no** calidad OCR,
recuperación SQL ni llamadas reales a Mistral/Groq (tareas 1.4–1.6 y 1.9).

`generar.py` permite regenerar offline con ReportLab y PyMuPDF; son dependencias
opcionales de autoría ya disponibles en esta sesión, no dependencias del backend.
Versiones de la sesión registradas en `autoria.json`. Los PDFs terminados y sus
hashes se versionan; una regeneración con otras versiones debe revisar los hashes
y las imágenes. La prueba de integridad solo necesita pypdf del workspace.
