# Evidencia local de infraestructura del piloto — tarea 1.8

Responsable: Jhonatan Conde Taquiri.
Estado: pruebas locales parciales; despliegue publico pendiente.

## Revisiones utilizadas

- Base de la rama de infraestructura: 73311a708b1275335a0357dec4eb1edbccfb681a
- Commit SQL exportado para la prueba: 1d5f07b0f1412f116cff827679af45666bf49375
- Infraestructura probada con cambios locales aun sin commit.
- La rama SQL se exporto a una carpeta temporal, sin fusionarla.

## Resultados observados

- Ruff check y format --check del arranque: correctos.
- Construccion de la imagen Docker de integracion: correcta.
- PORT invalido: rechazo con salida 1.
- Perfil SQL ausente en la imagen basada en main: rechazo con salida 1.
- Script web: sintaxis Bash correcta y rechazo de API_BASE_URL invalida.
- Flutter 3.35.7: descarga verificada por SHA-256 del manifiesto oficial.
- Compilacion web release: build/web generado, salida 0.
- La compilacion uso https://example.invalid; no prueba conexion a una API publica.
- PostgreSQL 16 con pgvector en contenedor aislado: healthy.
- Arranque de API con PORT=10000: correcto.
- Migraciones aplicadas: 0004_catalogo_publicaciones.
- GET /api/v1/salud: HTTP 200, estado disponible.
- CORS: origen configurado aceptado con HTTP 200.
- CORS: origen diferente rechazado con HTTP 400 y sin Allow-Origin.
- Bloqueo asesor ocupado: segundo arranque rechazado con salida 1.
- El segundo arranque no inicio otra API durante esa prueba.

## Alcance y pendientes

Las pruebas usan PostgreSQL local aislado y el perfil SQL exportado.
No acreditan despliegue en Render ni integracion de las ramas en main.

Pendiente:
configuracion y despliegue publico, salud y CORS desde las URL finales,
vencimiento de PostgreSQL Free y respaldo/restauracion del entorno.

No se probaron OCR, generacion con Groq ni consultas con corpus.
No se incluyen credenciales ni se modifica el checklist compartido.
La tarea 1.8 permanece abierta.

## Pruebas adicionales de arranque

- Reinicio del contenedor API sobre la base ya migrada: correcto.
- Salud despues del reinicio: HTTP 200, estado disponible.
- Version conservada: 0004_catalogo_publicaciones.
- Fallo controlado en otra base temporal con revision Alembic inexistente:
  el arranque detecto el fallo de migracion y termino con salida 1.
- No se inicio otra API durante el fallo de migracion.
- La base utilizada para la prueba de salud no fue modificada por este ensayo.
