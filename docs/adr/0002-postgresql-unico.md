# ADR-0002: usar PostgreSQL como almacén único del producto

- Estado: aceptado para el horizonte de 13 semanas
- Alcance: persistencia

## Contexto

Convocatorias, oportunidades, roles y auditoría requieren integridad relacional,
consultas filtradas y migraciones reproducibles. Mantener datos también en
Firestore o un vector store introduciría sincronización y dos fuentes de verdad.

## Decisión

Persistir los datos del producto y roles locales en un único PostgreSQL, accedido
mediante SQLAlchemy y evolucionado exclusivamente con Alembic. Firebase se usará
después solo para verificar identidad administrativa.

## Consecuencias

Se simplifican respaldo, consistencia y diagnóstico. PostgreSQL debe estar
disponible para que la API esté lista, aunque el proceso pueda seguir vivo. La
búsqueda textual nativa se evaluará antes que pgvector; Firestore, Redis y almacenes
vectoriales quedan fuera hasta que otra especificación los justifique.
