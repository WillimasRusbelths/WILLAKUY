## Context

La [interfaz RAG](../../../../docs/api/rag-interface.md) ya devuelve ID de documento,
título, hash de versión, página y enlace. La ingesta conserva versiones y
la búsqueda usa documentos activos del corpus configurado. S5 hace verificable
ese comportamiento con más de un PDF y presenta la identidad al usuario.

## Decisions

### Inventario y datos

Cada fila del inventario identifica PDF local, ID, título, URL de fuente,
SHA-256, tipo de dato y referencia de autorización cuando corresponda.
Elio mantiene las decisiones de procedencia. Juanjo valida los campos,
la unicidad por ID y hash, el contenido local y las URLs HTTP(S).
Se registra el rechazo de archivos inválidos o sin texto. La ingesta se
realiza por documento mediante el CLI existente. Los resultados de
preparación distinguen archivos procesados y pendientes para permitir reintentos.
Para una segunda versión se mantiene el ID. Se ingiere primero la anterior
y luego la vigente, con la misma configuración de embeddings.

La aceptación incluye al menos dos documentos sintéticos de temas distintos y
una segunda versión de uno de ellos con un dato cambiado. Los PDF
institucionales y su autorización quedan fuera del repositorio salvo
permiso explícito para publicarlos.

### Recuperación y experiencia

Henry verifica en PostgreSQL que la búsqueda filtre por corpus y versión
activa. Las pruebas fijan ID, hash, página y URL. Williams consume los
campos de la respuesta vigente y muestra título, página, identidad y versión
sin ocultar el enlace. Una abreviatura del hash es válida si se puede consultar
el valor completo. La vista conserva sus estados de carga, vacío y reintento.
Las tareas de evaluación mantienen separado el acierto top-5 de la calidad
de respuestas generadas.

### Aceptación y dependencias

Jhonathan ejecuta la ingesta en una base de prueba temporal con PostgreSQL,
pgvector y E5. Luego verifica la consulta desde Flutter y conserva los
reportes. Elio establece los casos y el criterio antes de la aceptación,
incluye positivos de ambos documentos, una versión reemplazada, un corpus
distinto y casos con distractores. S5 usa el GET documental de main.
La revisión de S4 se lleva en paralelo y se registra en su propio cambio.

## Migration Plan

Preparar inventario y PDF de prueba, validar con el CLI y aplicar las pruebas
de recuperación y Flutter. Ejecutar aceptación y revisar resultados.
La configuración del corpus del piloto se acuerda con la contraparte.
