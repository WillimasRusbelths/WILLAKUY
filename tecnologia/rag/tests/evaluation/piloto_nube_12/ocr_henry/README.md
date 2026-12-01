# Entrega OCR de Henry para Juanjo

El archivo [extraccion.json](extraccion.json) contiene el texto reconocido por
página de los cuatro PDF sintéticos del lote de Elio 1.2. La identificación y
el SHA-256 de cada documento provienen del inventario del lote.

La extracción se ejecutó con Tesseract 5.5.0 y el modelo español
`tessdata_fast` 4.1.0. SHA-256 del modelo
`6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464`.
Cada página se renderizó a 220 dpi. Se usó `--psm 6` para cronograma,
resolución y fe de erratas, y `--psm 11` para el cuadro de plazas. La
salida está sin correcciones manuales.

Se compararon las líneas esperadas y cada celda de las tablas con la
referencia sintética del lote, normalizando mayúsculas, tildes y espacios.
Se encontraron todas. Las celdas del cuadro se presentan como texto en
orden de lectura, por lo que su asociación debe contrastarse con el PDF.
Todas las páginas llevan `requiere_revision: true` para la revisión del
operador. La fe de erratas es un documento separado que corrige la fecha de
adjudicación del cronograma.

Para la integración con `RecuperadorSql.incorporar`, usar por documento
la lista `paginas` con las tres claves `pagina`, `texto` y
`requiere_revision`. La lista adicional `referencias_no_encontradas` es
un resultado del contraste y debe excluirse de la entrada del adaptador SQL.

Este reporte acredita el OCR local de los cuatro PDF sintéticos. El ensayo
del adaptador Mistral depende del acceso del proveedor y se registra por
separado en el PR #64.
