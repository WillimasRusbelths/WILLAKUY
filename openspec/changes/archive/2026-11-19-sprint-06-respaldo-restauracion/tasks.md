## 1. Williams

Rama sugerida `feat/s6-williams-verificacion-flutter`.

- [x] 1.1 (W1) Preparar la guía de comprobación web. Responsable Williams. Rutas previstas: tecnologia/app/README.md. Dependencia: Independiente. Usar el cliente y los contratos de main; acordar ejemplos con EL1. Estimación: 2 h. Aceptación: La guía indica qué consultar, qué datos y fuentes observar y cómo registrar el resultado del entorno restaurado. Evidencia: Recorrido manual con la base de prueba disponible.

- [x] 1.2 (W2) Adaptar la comprobación de Flutter para la restauración. Responsable Williams. Rutas previstas: tecnologia/infra/acceptance_restauracion_flutter.py. Dependencia: W1 y casos EL1. El módulo se prepara con los runners web existentes y se ejecuta en I2 con la base de I1. Estimación: 2 h. Aceptación: El navegador muestra el detalle de la plaza, ID y versión del documento y abre la URL de la fuente esperada. Evidencia: Resultado por escenario y capturas asociadas al commit.

## 2. Henry

Rama sugerida `test/s6-henry-recuperacion-restaurada`.

- [x] 2.1 (H1) Definir el contraste de recuperación documental. Responsable Henry. Rutas previstas: tecnologia/rag/tests/evaluation/. Dependencia: Independiente. Reutilizar el lote de S5 y acordar los casos con EL1. Estimación: 2 h. Aceptación: La comprobación identifica documento, hash, página y URL y detecta si un fragmento excluido entra en el resultado. Evidencia: Prueba enfocada de la comparación con casos válidos y discrepantes.

- [x] 2.2 (H2) Comprobar procedencia y aislamiento tras la restauración. Responsable Henry. Rutas previstas: tecnologia/rag/tests/evaluation/. Dependencia: H1 y EL1. El contraste real se ejecuta en I2 sobre las bases de I1. Estimación: 2 h. Aceptación: La versión activa y la fuente coinciden antes y después. La versión anterior y el corpus auxiliar quedan excluidos de la consulta principal. Evidencia: Reporte por caso con el manifiesto E5 y los identificadores comparados.

## 3. Juanjo

Rama sugerida `test/s6-juanjo-api-restaurada`.

- [x] 3.1 (J1) Verificar esquema y compatibilidad de la base restaurada. Responsable Juanjo. Rutas previstas: tecnologia/backend/tests/. Dependencia: Independiente. Usar Alembic, pgvector y el contrato de salud de main. Estimación: 2 h. Aceptación: La prueba detecta una revisión de Alembic o extensión incompatible antes de aceptar la restauración. Evidencia: Prueba con una base compatible y un caso incompatible.

- [x] 3.2 (J2) Verificar plazas por API después de restaurar. Responsable Juanjo. Rutas previstas: tecnologia/backend/tests/. Dependencia: J1 y EL1. El contraste real se ejecuta en I2 sobre las bases de I1. Estimación: 2 h. Aceptación: El detalle público esperado conserva su ID, campos y URL de fuente. El contrato de disponibilidad diferencia el caso incompatible del restaurado. Evidencia: Resultado HTTP comparado con el origen y campos verificados.

## 4. Jhonathan

Rama sugerida `feat/s6-jhonathan-respaldo-restauracion`.

- [x] 4.1 (I1) Preparar respaldo y restauración aislados. Responsable Jhonathan. Rutas previstas: tecnologia/infra/ y docs/00-gestion/ejecucion-s6.md. Dependencia: Independiente. Usar PostgreSQL 16, pgvector y utilidades de prueba de main. Acordar la interfaz con W2, H2 y J2. Estimación: 2 h. Aceptación: Genera hash del respaldo y restaura de forma transaccional en un destino nuevo y distinto. Rechaza un archivo inválido y un destino ocupado. Evidencia: Comandos, registros de prueba y comprobación de que el estado original se conserva al fallar.

- [x] 4.2 (I2) Ejecutar la aceptación integrada. Responsable Jhonathan. Rutas previstas: tecnologia/infra/ y flujo de CI. Dependencia: I1, J2, H2, W2 y EL1. Estimación: 2 h. Aceptación: Siembra los datos en el origen, restaura, arranca la API y ejecuta el contraste SQL, documental y web. Publica commit, resultados, versiones, hash y tiempos observados. Evidencia: Reporte real de restauración y capturas de Flutter.

## 5. Elio

Rama sugerida `docs/s6-elio-casos-restauracion`.

- [x] 5.1 (EL1) Fijar fixtures y matriz esperada. Responsable Elio. Rutas previstas: docs/01-analisis-de-sistema/06-respaldo-restauracion.md. Dependencia: Independiente. Partir de las fixtures versionadas de plazas y documentos S5. Estimación: 2 h. Aceptación: Define plaza pública, evidencias por documento, versiones a excluir y resultados esperados para los casos de fallo. Evidencia: Matriz versionada con pasos, identificadores y fuentes esperadas.

- [x] 5.2 (EL2) Contrastar la evidencia y registrar la decisión. Responsable Elio. Rutas previstas: docs/01-analisis-de-sistema/06-respaldo-restauracion.md y checklist. Dependencia: EL1, I2 y revisión del equipo. Estimación: 2 h. Aceptación: Cada caso aprobado tiene evidencia vinculada. Se registran observaciones, decisión y asuntos que quedan para el despliegue del piloto. Evidencia: Matriz final, enlaces al reporte, revisión y checklist actualizado.

[I2 y decisión técnica de EL2](../../../../docs/00-gestion/cierre-s6.md).
