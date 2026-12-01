# Tareas de administración documental web

Reparto propuesto a petición de Williams. IDs ADM son locales, no tickets de Jira.
Todas las tareas están pendientes. Cada autor implementa, prueba y documenta;
Elio coordina el checklist tras contrastar evidencia y revisión conjunta.
Horas orientativas de entrega (incluyen prueba propia); confirmar capacidad.
No se cierran ni renumeran tareas del piloto anterior.

## 1. Contratos, cuentas y almacenamiento

- [ ] ADM-01 **Juanjo · 3 h · independiente.** Acordar contrato administrativo, DTOs, semántica de fechas y unidad transaccional. Rutas: docs/api/administracion-documental-propuesta.md y futura extensión coordinada de docs/api/openapi.yaml. Aceptación: rutas, 401/403/409/413/422/429/503/504, fechas y compatibilidad documentadas con ejemplos sintéticos; cada consumidor puede construir sin inventar campos. Evidencia: PR de contrato y pruebas de ejemplos; registrar conformidad técnica sin atribuir aprobación humana.
- [ ] ADM-02 **Jhonathan · 3 h · independiente.** Verificar proveedor de objetos y acceso de Google/Mistral. Rutas: docs/00-gestion/ y tecnologia/infra/. Aceptación: elección motivada de almacenamiento autorizado, cuotas, pausas, transferencia, respaldo, dueño y restricciones; proyecto Google y orígenes identificados sin secretos; bloqueo OCR de #72 confirmado o resuelto con evidencia. No contratar planes. Evidencia: registro de comprobaciones y bloqueos por servicio.
- [ ] ADM-03 **Juanjo · 4 h · depende ADM-01; Google real ADM-02.** Implementar verificación Google, bootstrap y sesiones administrativas separadas. Rutas: tecnologia/backend/src/willakuy_backend/admin/, migrations/ y tests/. Aceptación: firmas/audience/issuer/nonce/exp inválidos rechazados; email externo no autoritativo no autoasigna permisos; primer visitante no se convierte en admin; cookie segura, CSRF y expiración verificados. Evidencia: pruebas unitarias e integración PostgreSQL; login real en entorno autorizado.
- [ ] ADM-04 **Juanjo · 3 h · depende ADM-03.** Autorizar/vincular/revocar administradores e historial de acceso. Rutas: backend/admin/, migrations/ y tests/. Aceptación: sesión revocada deja de operar, instalación pública no accede; reautenticación reciente en cambios de acceso; dos revocaciones concurrentes no eliminan al último admin. Evidencia: pruebas de concurrencia y persistencia, sin correos reales en fixtures.
- [ ] ADM-05 **Jhonathan · 4 h · depende ADM-01/02.** Implementar adaptador de objetos privados y descarga/restauración por hash. Rutas: tecnologia/backend/src/willakuy_backend/almacen_archivos.py, tecnologia/infra/ y pruebas correspondientes. Juanjo coordina sus tablas en ADM-06. Aceptación: guardar/leer inmutable, hash íntegro, credenciales solo servidor, privados inaccesibles anónimamente; almacenamiento no depende del contenedor. Evidencia: prueba con proveedor elegido y objetos sintéticos, más restauración por hash.

## 2. Ingesta, revisión y publicación

- [ ] ADM-06 **Juanjo · 4 h · depende ADM-01/03/05.** Añadir carga, metadatos y DTO de estado usando esquema aditivo después de 0006. Rutas: backend/admin/, migrations/ y tests/. Aceptación: límite 10 MiB/20 páginas, PDF real/sin contraseña, 413/422 antes de OCR, duplicado sin nueva versión, conflicto 409, fallos de carga no dejan publicación visible; migración conserva datos previos. Evidencia: PostgreSQL real y pruebas de almacenamiento con limpieza controlada de huérfanos.
- [ ] ADM-07 **Henry · 4 h · depende ADM-01; integración ADM-06 y #64.** Adaptar incorporación a intento persistente, concurrencia y recuperación manual. Rutas: tecnologia/rag/src/willakuy_rag/ingestion/, recuperacion_sql.py y tests/. Juanjo mantiene DDL coordinado. Aceptación: una llamada por intento, timeout incierto sin autoenvío, reinicio recuperable, 429 distinto de timeout, versión activa conservada; no afirmar trabajo por lotes ni worker autónomo. Evidencia: fallos e interrupción reproducibles con transporte controlado y PostgreSQL real.
- [ ] ADM-08 **Henry · 3 h · depende ADM-07; proveedor real ADM-02.** Ejecutar OCR del corpus sintético con Mistral real y fijar configuración efectiva. Rutas: tecnologia/rag/tests/ y evidencia docs/00-gestion/. Aceptación: páginas, modelo, límites y revisión contrastados sin respuestas esperadas en entrada; cuota/costo observados o bloqueo reproducible. Evidencia: reporte redactado sin secretos; no cerrar OCR real con mocks.
- [ ] ADM-09 **Juanjo · 4 h · depende ADM-06/07.** Persistir revisiones derivadas, auditoría de texto y consulta de historial. Rutas: backend/admin/, migrations/ y tests/. Aceptación: original y OCR crudo inmutables, corrección no modifica silenciosamente evidencia publicada, páginas vacías no aprobables, aprobación parcial explícita; instantáneas verificables. Evidencia: tests de revisiones y recuperación de versión anterior.
- [ ] ADM-10 **Juanjo · 4 h · depende ADM-09 y #75/#80.** Publicar/relacionar/retirar con visibilidad y avisos en una transacción. Rutas: backend/admin/, catalogo_publicaciones.py, rag/recuperacion_sql.py, migrations/ y tests/. Aceptación: publicar dos veces un aviso, rollback ninguno, orden ficha/activación correcto, retiro excluye buscar/responder/catálogo/descarga, cita histórica pública exacta y borrador nunca accesible. Evidencia: PostgreSQL real y regresión de catálogos, recuperación y avisos.

## 3. Interfaz web

- [ ] ADM-11 **Williams · 3 h · independiente con contrato ADM-01; integración ADM-03.** Implementar logo 2000 ms, modal centrado, teclado, /admin y sesión. Rutas: tecnologia/app/lib/presentation/admin/, widgets de marca, data/domain y test/. Base cliente #81; revisar #79. Aceptación: clic corto y arrastre no abren; una apertura por pulsación; foco/Escape/cierre correctos; usar botón oficial de Google sin formulario falso de contraseña; 401/403 y sesión expirada diferenciados. Evidencia: widgets y capturas de escritorio/navegador móvil, login real tras configurar Google.
- [ ] ADM-12 **Williams · 4 h · depende contrato ADM-01; HTTP real ADM-06.** Panel Documentos y Nueva publicación. Rutas: app/lib/presentation/admin/, data/domain y test/. Aceptación: listado administrativo paginado de 20, estados, búsqueda, metadatos/fechas, validación, carga y reintento sin doble envío; borrador no aparece en portal; navegación conserva formulario. Evidencia: widgets y HTTP con backend real y objetos sintéticos.
- [ ] ADM-13 **Williams · 4 h · depende ADM-12; HTTP real ADM-07/09/10.** Revisión PDF/texto, estado de intento, publicación y retiro. Rutas: app/lib/presentation/admin/, data/domain y test/. Aceptación: visor autenticado, páginas numeradas, corrección separada, confirmación de páginas parciales, timeout sin reintento automático, confirmación de publicación/retiro, doble clic seguro. Evidencia: navegador con backend/DB y fuente exacta; probar fallo y recuperación.
- [ ] ADM-14 **Williams · 3 h · depende ADM-11; HTTP real ADM-04/09.** Administradores e Historial. Rutas: app/lib/presentation/admin/, data/domain y test/. Aceptación: autorizar/revocar con reautenticación y confirmación, último admin protegido, filtro/paginación de auditoría, datos administrativos no visibles sin sesión; diseño adaptable. Evidencia: widgets y recorrido de dos cuentas autorizadas, datos de identidad redactados.

## 4. Integración, operación y aceptación

- [ ] ADM-15 **Elio · 3 h · independiente con ADM-01.** Preparar matriz y corpus sintético del módulo. Rutas: tecnologia/backend/tests/, tecnologia/rag/tests/evaluation/ y docs/00-gestion/. Aceptación: casos de privacidad, fuente/página, fechas, duplicados, límite, revocación, retiro, timeout incierto, relación/aviso y errores de autenticación con resultado esperado. Evidencia: matriz trazable sin usar oráculos como OCR de producción.
- [ ] ADM-16 **Jhonathan · 4 h · depende ADM-03/05/06 y candidatos #80/#81.** Integrar proxy del mismo origen, secretos, almacenamiento, compilación web y respaldo conjunto. Rutas: tecnologia/infra/, .github/workflows/ y docs/00-gestion/. Aceptación: /admin y refresh funcionan, cookie administrativa no interfiere con Seguimientos; DB+objetos restaurados con hash idéntico, objetos privados siguen privados; registrar revisión/esquema/expiración. Coordinar #77/#78, sin mezclarlos ciegamente. Evidencia: CI y restauración aislada real.
- [ ] ADM-17 **Elio · 4 h · depende ADM-08/10/11/12/13/14/16.** Aceptar extremo a extremo y consolidar evidencia. Rutas: docs/00-gestion/ y evaluadores. Aceptación: Google real autorizado/no autorizado, PDF con OCR real, revisión, publicación, cita/PDF, aviso único, nueva versión, retiro, revocación y restauración desde web; ensayar escritorio y navegador móvil. Evidencia: reporte por caso y límites; si falta proveedor no cerrar ensayo real.
- [ ] ADM-18 **Elio · 2 h · depende ADM-17 y PR de cada autor.** Coordinar revisión conjunta, manual y actualización del checklist. Rutas: este tasks.md y docs/00-gestion/. Aceptación: evidencia contrastada, pendientes explicitados y plan integrado solo con autorización; ninguna aprobación inventada. Evidencia: acta y enlaces a PR/runs, sin secretos.

## Capacidad y orden

Total orientativo: **63 h de entrega** (Juanjo 22, Jhonathan 11, Henry 7,
Williams 14, Elio 9). Con la referencia de 20 h semanales de entrega del equipo,
son al menos cuatro semanas agregadas, sujetas a disponibilidad, dependencias y
trabajo pendiente del piloto; no es un compromiso de calendario. Las estimaciones
por tarea incluyen prueba propia y deben recalibrarse antes de adoptar fechas.

Inicio independiente: ADM-01, ADM-02, ADM-11 (diseño/componentes sin backend ficticio
en producción) y ADM-15. ADM-07 puede construir pruebas aisladas del adaptador.
La integración real espera contratos, proveedor de objetos, Google y OCR.
