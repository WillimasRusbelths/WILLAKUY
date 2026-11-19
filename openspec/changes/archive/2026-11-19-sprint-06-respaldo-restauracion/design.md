## Context

El [cierre de S5](../../../../docs/00-gestion/cierre-s5.md) acredita la recuperación
en PostgreSQL y E5 reales. El [arranque existente](../../../../docs/00-gestion/arranque-s1.md)
proporciona la API, el cliente y la preparación del modelo. Este ensayo verifica
que esos componentes puedan consultar una restauración del mismo conjunto de datos.

## Decisions

### Respaldo y destino

Usar `pg_dump` en formato personalizado y `pg_restore` de PostgreSQL 16 en un
entorno de pruebas con pgvector compatible. Identificar explícitamente DB de
origen y destino, comprobar que sean distintas y que el destino esté vacío.
Restaurar esquema y datos juntos sobre la base nueva, con parada ante error y
transacción única. Conservar la versión de PostgreSQL, pgvector, la revisión
de Alembic y el SHA-256 del respaldo en el reporte. Si un respaldo o destino
es inválido, registrar el fallo y conservar el estado original de ambas bases.

E5 se prepara aparte con su manifiesto fijo. El respaldo contiene los registros
y embeddings almacenados en PostgreSQL. El contraste usa la misma configuración
de recuperación y el mismo corpus en las dos ejecuciones.

### Contraste

Elio elige la plaza pública, la página esperada y los casos negativos de los
datos sintéticos ya versionados. Juanjo verifica versión de esquema, extensión,
disponibilidad y campos de la plaza. Henry compara ID, hash, página y enlace
de la evidencia y comprueba exclusión de versiones anteriores y corpus ajeno.
Williams adapta las comprobaciones existentes de navegador a la API restaurada
y documenta el recorrido manual. Cada entrega conserva sus pruebas enfocadas.

Jhonathan coordina un único ensayo integrado, siembra las fixtures mediante
los procedimientos existentes y guarda el reporte por comprobación con commit,
versiones, hashes y tiempos observados. La restauración no se valida mediante
reingesta posterior. Los respaldos de prueba quedan en el entorno aislado.
El reporte registra el fallo del caso negativo sin incluir credenciales.

### Dependencias

EL1 coordina los datos compartidos. J1, H1, W1 e I1 pueden empezar con el
contrato, los datos y las utilidades vigentes. Cada autor prueba su componente.
I2 reúne J2, H2, W2, I1 y EL1. EL2 contrasta esa evidencia.

## Migration Plan

Preparar el origen con las migraciones vigentes y cargar las fixtures. Obtener
el respaldo y restaurarlo en una base temporal nueva. Arrancar la API y Flutter
sobre la restauración, ejecutar los contrastes y eliminar las bases temporales
al terminar. Las decisiones de hospedaje y acceso del piloto se validan con DREA
en su etapa de despliegue.
