# Integración SQL del OCR de cuatro PDF sintéticos

Ensayo de Juanjo para la tarea 1.5 del piloto en la nube, con contraste de catálogo
y avisos de 2.1 y 3.2. Base backend [#80](https://github.com/WillimasRusbelths/WILLAKUY/pull/80).
Se usan los PDF de la tarea 1.2 y la [extracción OCR local de Henry](https://github.com/WillimasRusbelths/WILLAKUY/pull/85).

## Revisión e integración

Se renderizaron las siete páginas de los originales y se revisaron fechas,
identificadores, negación de pago y correspondencia de las cinco columnas para
los cuatro códigos del cuadro. El cronograma conserva la adjudicación del **15
de enero de 2027** en la página 2. La fe de erratas, un PDF distinto, indica
**18 de enero de 2027** en su página 1. La inscripción del 4 al 8 de enero
permanece en el cronograma, página 1. Los requisitos de la resolución están
en la página 2.

La prueba lee el OCR guardado por página, verifica el SHA-256 contra cada PDF
y usa el incorporador SQL existente. La transcripción de referencia y las
respuestas esperadas se reservan para el contraste. Cada archivo se incorpora
dos veces para comprobar la reutilización por hash. Las páginas pendientes
se excluyen de las consultas hasta su aprobación explícita. Una vez publicada,
la errata aparece vinculada al cronograma y genera un solo aviso para la
instalación que sigue la convocatoria, incluso al repetir la publicación.

El perfil SQL conserva las fuentes por hash, página y URL y mantiene
operativo el servicio estructurado de plazas sin E5. Se comprobó que la API
devuelve la página de la errata como fuente de respaldo en un 503 de generación
y que una consulta sin coincidencias devuelve el estado `sin_evidencia`.

## Contraste con la matriz de Elio

Se ejecutaron los 18 casos de [la matriz PN12](../../tecnologia/rag/tests/evaluation/piloto_nube_12/matriz.md)
contra la API y PostgreSQL, en las fases base y corrección. En las 15 consultas
con evidencia se recuperaron todos los pasajes esperados entre los cinco
fragmentos de la respuesta, con página, hash y URL exactos. Para comparar tablas
se sustituyeron los separadores del oráculo por espacios, conservando el orden
de las celdas. El oráculo se usó solo en las comprobaciones.

En los tres casos de abstención se comprobó que la API sin generador no emite
afirmaciones. Cuando hay distractores, conserva los fragmentos en el 503
recuperable. La respuesta y abstención de Groq con esos fragmentos se verificarán
en el ensayo de proveedor.

## Comprobación pública en Render

El 1 de diciembre de 2026, salud y disponibilidad documental devolvieron
`200` en el origen de la API. Las búsquedas por `DEMO-2027-014` y
`DEMO-2027-002` devolvieron `200` con cero documentos y la ficha
`pn12-cronograma` devolvió `404`. La ruta de avisos en la API y el
proxy de salud en el origen web devolvieron `404`. Estas respuestas
no permiten validar el candidato con el lote PN12 desde la web pública.

## Reproducción y alcance

Con PostgreSQL 16 y pgvector local de pruebas, configurar
`WILLAKUY_TEST_ADMIN_URL`. La prueba crea y retira su propia base temporal,
migra hasta el head del candidato e inicia la API con el perfil SQL.

```powershell
uv run --no-sync pytest tecnologia/backend/tests/test_integracion_ocr_piloto.py tecnologia/rag/tests/test_corpus_piloto_nube.py -q
openspec validate piloto-nube-documentos-escaneados --strict --no-interactive
```

Se conservaron las URL GitHub del inventario como fuentes de referencia del
ensayo. La publicación de los mismos bytes en una URL pública, el OCR real de
Mistral y una respuesta generada por Groq que cite el 18 de enero como fecha
vigente quedan pendientes de la aceptación de proveedores y despliegue.
