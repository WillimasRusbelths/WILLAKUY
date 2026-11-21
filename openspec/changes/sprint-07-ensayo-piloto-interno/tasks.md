## 1. Williams

Rama sugerida `test/s7-williams-flutter-piloto`.

- [x] 1.1 (W1) Documentar el arranque de Flutter para el ensayo. Responsable Williams. Ruta prevista `tecnologia/app/README.md`. Independiente, usar orígenes locales de referencia. Estimación 2 h. Aceptación: La guía especifica el build, los orígenes de web/API y el recorrido manual hasta las dos fuentes. Evidencia: Build y lista de pasos comprobados.
- [x] 1.2 (W2) Adaptar la prueba de navegador del Sprint 6 a los orígenes y casos del piloto. Responsable Williams. Rutas previstas `tecnologia/infra/acceptance_restauracion_flutter.py` y, si se requiere, un punto de entrada del ensayo en `tecnologia/infra/`. Depende de W1, EL1 y los orígenes de I1. Estimación 2 h. Aceptación: Flutter muestra `DEMO-001` y la evidencia del documento activo, y abre ambas URLs esperadas. Evidencia: Resultado por caso y dos capturas.

## 2. Henry

Rama sugerida `test/s7-henry-e5-piloto`.

- [x] 2.1 (H1) Verificar el perfil E5 del ensayo. Responsable Henry. Rutas previstas `tecnologia/rag/tests/evaluation/` y guía del ensayo. Independiente, usar el manifiesto y el montaje Compose de referencia. Estimación 2 h. Aceptación: El perfil identifica modelo y revisión, comprueba la lectura del manifiesto verificado y documenta el montaje de solo lectura y el arranque offline. Evidencia: Comprobación con el perfil válido y diagnóstico de manifiesto inválido.
- [x] 2.2 (H2) Contrastar la búsqueda documental desde la API del ensayo. Responsable Henry. Ruta prevista `tecnologia/rag/tests/evaluation/`. Depende de H1, casos de EL1 y orígenes de I1. Estimación 2 h. Aceptación: La API devuelve el pasaje, versión, página y URL esperados, y respeta las exclusiones de la versión anterior y del corpus auxiliar. Evidencia: Reporte con los resultados HTTP y la procedencia por caso acordado.

## 3. Juanjo

Rama sugerida `test/s7-juanjo-api-piloto`.

- [x] 3.1 (J1) Preparar comprobaciones de salud SQL, disponibilidad documental y CORS. Responsable Juanjo. Ruta prevista `tecnologia/backend/tests/`. Independiente, usar los contratos HTTP actuales y el perfil local de referencia. Estimación 2 h. Aceptación: El diagnóstico diferencia salud SQL y disponibilidad documental, y comprueba la cabecera CORS con el origen configurado y con uno ajeno. Evidencia: Estado HTTP y cabeceras relevantes sin secretos.
- [x] 3.2 (J2) Sembrar las plazas sintéticas del ensayo mediante el importador vigente. Responsable Juanjo. Rutas previstas `tecnologia/infra/` y `tecnologia/backend/tests/`. Depende de la plaza y los resultados acordados en EL1. Estimación 2 h. Aceptación: En una base de ensayo migrada, la consulta pública devuelve `DEMO-001` vigente para la fecha de Lima del ensayo y su URL esperada. Evidencia: Fecha de referencia, resumen de importación y resultado de la consulta.

## 4. Jhonathan

Rama sugerida `chore/s7-jhonathan-compose-piloto`.

- [x] 4.1 (I1) Preparar el perfil aislado de Compose y documentar su arranque y parada. Responsable Jhonathan. Rutas previstas `tecnologia/infra/` y `docs/00-gestion/ejecucion-s7.md`. Independiente, reutilizar Compose y el arranque vigente. Estimación 2 h. Aceptación: Proyecto y volumen propios, puertos locales configurables, migraciones ejecutables y valores de ejemplo sin credenciales reales. Evidencia: Configuración validada y arranque documentado.
- [x] 4.2 (I2) Ejecutar la aceptación integrada desde un clon limpio. Responsable Jhonathan. Rutas previstas `tecnologia/infra/` y `docs/00-gestion/ejecucion-s7.md`. Depende de I1, W2, H2, J1, J2 y EL1. Estimación 2 h. Aceptación: Se verifica el flujo web/API y el fallo controlado de E5 con plazas disponibles, seguido de recuperación documental. Evidencia: Commit, versiones, estados HTTP, resultados por caso, dos capturas y parada documentada.

## 5. Elio

Rama sugerida `docs/s7-elio-casos-piloto`.

- [x] 5.1 (EL1) Versionar la matriz de aceptación del piloto interno. Responsable Elio. Ruta prevista `docs/01-analisis-de-sistema/07-piloto-interno.md`. Independiente, reutilizar las fixtures sintéticas de plazas y S5. Estimación 2 h. Aceptación: La matriz identifica plaza y regla de vigencia, documento activo y exclusiones, condiciones de salud y CORS, fallo de E5 y recuperación. Evidencia: Casos numerados con enlaces a fixtures y resultados esperados.
- [ ] 5.2 (EL2) Contrastar la evidencia y registrar la decisión de cierre. Responsable Elio. Rutas previstas `docs/01-analisis-de-sistema/07-piloto-interno.md` y checklist de OpenSpec. Depende de EL1, I2 y revisión del equipo. Estimación 2 h. Aceptación: Cada caso queda vinculado a su evidencia y se registra la decisión del equipo, junto con las dependencias institucionales para el piloto. Evidencia: Matriz final y registro de revisión.

## Evidencia de integración

- W1/W2, H1/H2, J1/J2 e I1 conservan sus entregas en los PR #54, #56, #57 y #58.
- I2 aprobó los seis casos de EL1. Consultar el [reporte y las capturas](../../../docs/00-gestion/ejecucion-s7.md#resultado-de-i2).
- Codex publicó el [contraste técnico de EL2](../../../docs/01-analisis-de-sistema/07-piloto-interno.md#contraste-técnico-de-el2). Falta registrar la decisión de la revisión conjunta del equipo en el [PR #59](https://github.com/WillimasRusbelths/WILLAKUY/pull/59).
