# Interfaz administrativa en Flutter Web

## ADDED Requirements

### Requirement: Acceso discreto desde el logo

Flutter Web SHALL abrir el modal administrativo después de 2000 ms de pulsación
continua sobre el logo. SHALL conservar clic ordinario, cancelar ante pointer cancel,
arrastre o liberación temprana y ofrecer /admin y activación por teclado. El gesto
MUST NOT conceder permisos ni añadir una pestaña al menú público.

#### Scenario: Pulsación corta o cancelada

- **WHEN** el usuario suelta antes de dos segundos o cancela/arrastra
- **THEN** el modal administrativo no se abre.

#### Scenario: Pulsación completa

- **WHEN** la persona mantiene el logo dos segundos
- **THEN** se abre un único modal centrado con botón oficial Continuar con Google, X y Volver al portal.

#### Scenario: Teclado y cierre

- **WHEN** se activa el logo por teclado o se abre /admin y después se cierra con Escape
- **THEN** el acceso es operable sin gesto y el foco vuelve al control de origen.

### Requirement: Panel y estados administrativos

El panel SHALL ofrecer Documentos, Administradores, Historial, Ver portal público
y Cerrar sesión, usando tema y componentes del cliente existente. SHALL distinguir
carga, vacío, error, sesión vencida y acceso denegado sin mostrar datos previos de
otra sesión. SHALL preservar formularios ante un fallo recuperable.

#### Scenario: Sesión vencida con formulario

- **WHEN** vence la sesión durante una operación
- **THEN** la acción no se publica, se explica que debe autenticarse y no se expone el borrador a otra cuenta.

#### Scenario: Navegador móvil

- **WHEN** el encargado usa el panel desde el navegador de un teléfono
- **THEN** puede cargar PDF y revisar original/texto mediante tarjetas y vistas adaptadas, sin requerir administración nativa del APK.

### Requirement: Acciones explícitas y verificables

La interfaz SHALL mostrar estado del OCR, confirmar publicación, retiro y cambios
de administradores, y evitar solicitudes duplicadas. MUST NOT simular progreso
porcentual no disponible ni reintentar OCR automáticamente tras un timeout incierto.

#### Scenario: Doble clic en publicar

- **WHEN** la persona pulsa Publicar repetidamente durante una petición
- **THEN** la interfaz no inicia publicaciones paralelas y el backend mantiene idempotencia.

#### Scenario: Texto y original

- **WHEN** el encargado revisa un documento en escritorio
- **THEN** compara PDF y texto en paralelo y distingue edición de texto de modificación del original.
