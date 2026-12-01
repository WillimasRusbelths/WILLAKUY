# Diseño de la administración documental web

## Context

La base de planificación es el PR #60, commit 381244477752fd9e84f2088135eafaa6342cff64.
El candidato backend es #80 (7295be0d5002d71b81c2781862797589783fe307) y el cliente
es #81 (1da11fc4b47693a65257b220ec857af7e1f1fdec). Son referencias de análisis,
no una rama integrada ni autorización para fusionarlas. Revisar también #79 antes
de resolver cambios de presentación. La evidencia y los bloqueos se detallan en el informe.

## Goals / Non-Goals

Entregar un encargado capaz de autenticarse, delegar acceso, cargar un PDF,
revisarlo, publicarlo y retirarlo, con original recuperable, fuente exacta y auditoría.
Conservar consulta pública, catálogo, plazas, citas y avisos por instalación.

No incorporar roles Editor/Revisor, usuarios públicos, otro framework frontend,
Ollama, Redis/Celery obligatorios, OCR por lotes de cinco páginas, ni reintentos
automáticos. No pagar ni crear cuentas externas con esta planificación.

## Decisions

### Acceso y presentación

Reutilizar tema, logo y componentes del cliente #81. En web, pointer-down inicia
un temporizador de 2000 ms; soltar antes, cancelar o arrastrar lo cancela. Abrir
un solo modal aunque la pulsación continúe. No basta onLongPress con su duración
predeterminada. El clic ordinario conserva la navegación existente.

Modal blanco centrado, ancho máximo orientativo de 440 px, fondo oscurecido,
logo, título Acceso administrativo y botón oficial Continuar con Google.
Escape, X y Volver al portal lo cierran. Foco contenido y restaurado al logo.
El botón oficial de Google se renderiza conforme a su SDK y reglas, no como una
copia de su página de contraseñas. /admin abre el mismo acceso y permite recuperar
la pantalla tras refrescar; soportar Enter sobre el logo sin mostrar enlaces nuevos.

El panel tiene Documentos, Administradores e Historial; Ver portal público y
Cerrar sesión. Escritorio muestra tabla y PDF/texto juntos; navegador móvil usa
tarjetas y pestañas para PDF y texto. No implementar Google dentro de un WebView
ni añadir administración al APK. Los mocks visuales son referencia, no capturas reales.

### Identidad, autorización y sesiones

Google autentica; PostgreSQL autoriza. Verificar con biblioteca mantenida firma,
issuer, audience configurado, expiración y nonce de un solo uso; vincular por sub,
no por un correo proporcionado por el navegador. Separar estrictamente la cookie
administrativa de willakuy_instalacion y de su Bearer Android.

Para el piloto admitir cuentas Gmail y Google Workspace cuya dirección Google
pueda verificar como autoridad (email_verified y, para Workspace, hd coherente).
Una cuenta Google con correo de tercero requiere prueba adicional de titularidad:
rechazar su vinculación automática en esta primera versión. El contrato debe
documentar los dominios admitidos sin asumir que DREA tenga Workspace.

Primer administrador: comando de operación autenticado del servidor registra una
autorización pendiente para un correo verificado esperado; no usar primer visitante
como administrador ni incluir un correo real en Git. La primera verificación válida
consume esa autorización y la vincula al sub. Las autorizaciones posteriores las
crea un administrador activo; el invitado completa la misma vinculación segura.
No enviar correos automáticamente. Documentar recuperación extraordinaria si se
pierde la cuenta Google del último administrador mediante operación autorizada del
servidor, verificación del responsable y auditoría; no habilitar un bypass web.

Sesión opaca aleatoria, hash en servidor, cookie HttpOnly/Secure/SameSite=Strict,
path /api/v1/admin, vencimiento absoluto propuesto 8 h e inactividad 30 min.
Origen único mediante el proxy /api de #80. Usar el callback JavaScript oficial
para enviar credential al backend del mismo origen; no depender de que una cookie
SameSite=Strict acompañe un POST de retorno desde otro sitio. Comprobar Origin/CSRF en mutaciones,
rotar sesión al autenticar, no guardar tokens en localStorage ni URLs ni logs.
Revalidar administrador activo en cada operación. Revocar invalida todas sus sesiones.
Autorizar/revocar exige confirmación explícita y autenticación Google reciente
(máximo 5 minutos). Proteger al último administrador activo con bloqueo transaccional,
incluida revocación concurrente; impedir autorizaciones duplicadas.
No tratar el MFA de Google como algo que el código de WILLAKUY ya imponga.

Registrar solo actor, acción, recurso, fecha y resultado necesarios, no credenciales,
PDF o texto completo en logs. Historial consultable solo por administradores.

### Originales y almacenamiento

La DB actual guarda texto, páginas, hash y fuente_url, no el archivo PDF.
Añadir un adaptador de objetos con operaciones guardar inmutable, leer, comprobar
integridad y respaldar. PDF fuera del repositorio y fuera del disco efímero de Render.
Persistir clave de objeto, hash, tamaño, páginas y vínculo documento/versión;
objetos privados por defecto. Verificar integridad al cargar y restaurar.

Supabase Storage es candidato, NO proveedor integrado ni contratado. ADM-02 decide
proveedor autorizado y comprueba cuota, transferencia, pausa, región, privacidad,
cuenta institucional, restricciones y acceso de respaldo. No migrar PostgreSQL ni
añadir Supabase Auth por elegir su almacenamiento. Probar con muestras sintéticas.
La DB y los objetos requieren respaldo coherente y comprobación de hashes.

Borradores solo por ruta autenticada. Para originales publicados usar URL estable
de WILLAKUY por documento y hash; resolver a objeto privado autorizado al consultar.
No guardar una URL firmada que caduca como fuente permanente. Si se usa redirección
temporal, conservar como procedencia la URL estable. Implementar descarga acotada,
Content-Type application/pdf y soporte suficiente del visor, sin descarga de URL
arbitraria. Separar fuente_oficial_url opcional de URL de copia; no presentar como
oficial un documento sintético ni sustituir la URL histórica de fuentes existentes.

### Carga, revisión y estados

Conservar 10 MiB = 10 * 1024 * 1024 bytes y 1..20 páginas, sin contraseña.
Validar bytes reales y estructura PDF, no solo extensión/MIME. Validar también
en servidor antes del OCR, rechazar 413 por tamaño y 422 por estructura/páginas.
La infraestructura debe admitir ese límite sin buffering ilimitado. Límite
de respuesta OCR existente: 2 MiB. Aumentar límites requiere cambio y pruebas.

Un solo trabajo OCR en curso para el piloto, coordinado en PostgreSQL y no con
un flag de memoria. Reutilizar hash para mismo documento/versión sin otra extracción.
No borrar originales ni versiones al cambiar metadatos. Ante colisión de IDs o
duplicados con metadatos incompatibles devolver 409 y pedir resolución explícita.
No deduplicar referencias entre documentos de modo que exponga borradores ajenos.

Estados de presentación nuevos: borrador, pendiente, procesando, por_revisar,
publicado, retirado, error. No reemplazar el enum OCR actual con nombres de UI:
mapearlo en DTO y distinguir estado de intento, revisión y visibilidad.

La publicación exige extracción completa y confirmación de páginas utilizables.
Páginas vacías no pueden marcarse revisadas; una aprobación parcial debe quedar
explícita (páginas excluidas) y no presentarse como revisión integral. Las páginas
no aprobadas nunca entran en respuestas. Cambios de texto se guardan como revisión
derivada auditada y requieren revisión; no alterar silenciosamente texto ya publicado.
Conservar la salida OCR original y snapshots/revisión de lo publicado para trazabilidad.
Si se corrige el PDF, se crea nueva versión hash. Fe de erratas separada, vinculada.

### Procesamiento y recuperación OCR

Reutilizar MistralOcr.extraer_paginas y RecuperadorSql.incorporar: una solicitud
por PDF, páginas completas y ordenadas. El candidato #80 no incluye el adaptador
#64; integrarlo explícitamente con su fábrica/configuración y pruebas, sin cambiar
a mistral-ocr-latest. MODELO actual: mistral-ocr-2512.

Primera versión: ejecución acotada iniciada por administrador, intento persistente
y recuperación manual. El panel espera/pregunta por el intento; desconectarse no
inicia otro. Una repetición concurrente devuelve el mismo trabajo o 409, no otra llamada.
Timeout del servidor superior al plazo efectivo del proveedor más margen y control
del proxy; si la infraestructura no lo admite, registrar bloqueo y dividir ejecución
en otra entrega, sin fingir un worker permanente gratuito.

Al vencer el intento o reiniciar el proceso, marcar interrumpido/resultado_incierto
según corresponda y ofrecer reintento explícito informado; no asumir que Mistral no
procesó/cobró. 429 espera decisión del operador y respeta Retry-After si está disponible.
Nunca reintentar automáticamente tras timeout. Capturar intentos, fechas y código
seguro; la base no puede quedar pendiente_ocr bloqueada indefinidamente.
No publicar páginas parciales ni reemplazar la versión activa cuando falla OCR.

### Publicación, visibilidad y avisos

La recuperación SQL actual filtra activo y revisada pero no c.publica; retirar
solo la ficha deja evidencia recuperable. El servicio administrativo debe ocultar
atómicamente ficha y evidencia nueva en búsqueda/respuesta y en sus descargas.
Mantener compatibilidad para corpus históricos sin catálogo mediante política
explícita del perfil; no romper regresión E5/S5. Añadir pruebas directas de privacidad.

RecuperadorSql usa psycopg y confirma su propia transacción; catálogo usa
SQLAlchemy Session. No componer dos commits independientes como publicación
atómica. Juanjo define unidad transaccional compartida para revisión, activación,
ficha pública, vínculos y auditoría reutilizando la lógica existente.

Los triggers de 0006 generan avisos, no duplicarlos desde Flutter ni otra cola.
Para activar una nueva versión, la ficha debe resultar visible al dispararse el
trigger. Establecer visibilidad/metadatos antes de activar dentro de la misma
transacción. Publicar dos veces genera el mismo evento. El trigger de ficha pública
en #80 ya contempla relaciones pendientes, pero el orden sigue importando para el
evento de versión; ensayar ambos recorridos y rollback.

Retiro requiere motivo y confirmación: excluir nuevas consultas, catálogo y descarga
interna pública, conservar original/auditoría para administración. No prometer borrar
respuestas ya vistas o revocar un enlace oficial externo. Versiones históricas antes
publicadas conservan su copia por hash para citas si el documento sigue público;
un borrador histórico nunca se vuelve descargable por conocer el hash.
Sin borrado definitivo en esta fase.

### Fechas y compatibilidad

No renombrar fecha_publicacion del contrato público ni cambiar su significado sin
revisión. ADM-01 documenta su semántica actual y mapea la fecha documental utilizada
por catálogo; añadir cargado_en y publicado_en separados. Una fecha oficial desconocida
puede quedar NULL administrativamente, pero el catálogo actual requiere fecha: bloquear
publicación hasta dato verificable o acordar explícitamente una evolución nullable con
sus consumidores; nunca rellenar con fecha de carga. Instantes UTC, presentación
America/Lima; fechas documentales son date y no se desplazan por huso horario.

### Orden de integración y coordinación

Planificación nueva apilada sobre #60. Backend de implementación parte del candidato
#80 y frontend del #81 una vez confirmadas sus bases; #79 es revisión UI separada.
Integración nueva debe combinar ambas líneas por PR controlado y fijar hashes de
dependencias en CI. Las migraciones nuevas se numeran después de reconciliar
0006; Juanjo coordina la secuencia y evita heads paralelos. No mezclar #78 completo
sin revisar diferencias heredadas. Jhonathan integra workflows con #77/#78.
Elio consolida checklist al contrastar evidencia; todos prueban su propia entrega.

## Risks / Trade-offs

- Mistral gratuito bloqueado en #72: no prometer OCR real ni sustituirlo por mocks
  de producción. UI y contrato pueden avanzar; cierre proveedor exige acceso válido.
- Google exige proyecto, client ID, orígenes/callback y primer administrador; configurar
  fuera de Git. Sin esos datos no cerrar acceso real.
- Proveedor de originales y autorización institucional pendientes: sin ellos no
  recibir PDF institucional ni afirmar persistencia/aceptación pública.
- Render documenta suspensión y expiración de su base el 2026-12-28: preparar
  recuperación y registrar vigencia antes de aceptar operación continua.
- Estimaciones no implican terminar el módulo en una semana; son adicionales al piloto.

## Migration Plan

1. Contratos y pruebas negativas independientes, diseño UI, validación de proveedor.
2. Integrar esquema aditivo y sesiones; aplicar upgrade 0006 a nueva revisión en copia aislada.
3. Carga con almacenamiento sintético, OCR y revisión, publicación/retirada atómica.
4. Aceptación de Google y OCR reales cuando sus cuentas lo permitan; respaldo DB+objetos
   restaurado y recorrido desde navegador con los mismos hashes.
5. PR de integración y revisión conjunta. Rollback de aplicación conservando tablas
   y objetos; no ejecutar downgrade destructivo automático en producción.
