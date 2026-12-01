# Identidad y autorización administrativa

## ADDED Requirements

### Requirement: Verificación de identidad en servidor

El backend SHALL aceptar identidad Google solo después de verificar firma, issuer,
audience configurado, expiración y nonce de un solo uso. SHALL vincular identidades
por sub y comprobar autorización local activa. Un correo escrito por el cliente
o una credencial de instalación pública MUST NOT conceder administración.

#### Scenario: Correo conocido sin comprobante

- **WHEN** alguien conoce el correo autorizado pero no entrega un token Google válido
- **THEN** el backend rechaza la sesión y no permite cargar ni publicar.

#### Scenario: Identidad válida sin permiso

- **WHEN** Google autentica una cuenta sin autorización administrativa
- **THEN** el backend devuelve acceso denegado y no crea una sesión administrativa.

#### Scenario: Comprobante inválido o repetido

- **WHEN** el token tiene firma, audience, issuer, expiración o nonce incorrectos, o el nonce ya se consumió
- **THEN** no se emite una sesión y el motivo técnico se registra sin almacenar el token.

### Requirement: Sesión administrativa protegida e independiente

El sistema SHALL usar una cookie administrativa HttpOnly, Secure y SameSite=Strict
del mismo origen, con vencimiento e invalidación en servidor. SHALL validar CSRF y
origen de operaciones mutantes y el permiso activo en cada petición. MUST NOT usar
localStorage para esta sesión ni reutilizar la identidad de Seguimientos.

#### Scenario: Solicitud desde otro origen

- **WHEN** una petición mutante no tiene protección CSRF válida o procede de un origen no permitido
- **THEN** es rechazada aunque el navegador tenga cookie administrativa.

#### Scenario: Administrador revocado con sesión abierta

- **WHEN** otro administrador revoca su permiso
- **THEN** sus sesiones dejan de permitir operaciones administrativas y el portal público sigue funcionando.

### Requirement: Delegación y continuidad del acceso

El sistema SHALL permitir a un administrador activo autorizar y revocar a otros con
los mismos permisos, con confirmación y autenticación reciente. SHALL habilitar el
primer administrador mediante operación del servidor y vinculación Google verificada,
nunca por ser el primer visitante. SHALL conservar al menos un administrador activo
incluso ante operaciones concurrentes.

#### Scenario: Vinculación segura de una autorización

- **WHEN** una cuenta Gmail o Workspace verificable por Google completa una autorización pendiente
- **THEN** se vincula al sub verificado; otro correo o una cuenta de correo externo sin prueba suficiente no la consume.

#### Scenario: Revocaciones simultáneas

- **WHEN** dos operaciones podrían revocar a todos los administradores restantes
- **THEN** una operación se rechaza y queda un administrador activo.

#### Scenario: Gestión con autenticación antigua

- **WHEN** un administrador intenta cambiar accesos sin autenticación Google de los últimos cinco minutos
- **THEN** se solicita autenticación reciente antes de efectuar el cambio.
