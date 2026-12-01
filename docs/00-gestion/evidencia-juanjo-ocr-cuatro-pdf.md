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
