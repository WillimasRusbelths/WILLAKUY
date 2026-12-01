# Administración documental web de WILLAKUY

## Why

El piloto ya incorpora PDF y guarda versiones y texto por página, pero el encargado
de la DREA necesita hacerlo desde una interfaz autenticada y conservar el archivo
original. No existe todavía un módulo de cuentas administrativas ni una ruta de
carga en el contrato revisado. Añadir pantallas sin esos controles no completa el flujo.

## What Changes

- Añadir acceso web mediante clic o pulsación sostenida de 2 segundos sobre el logo,
  modal centrado y Google Identity Services. Ofrecer /admin y acceso por teclado como
  alternativas; no añadir una pestaña administrativa al menú público.
- Introducir una identidad administrativa independiente de la instalación anónima:
  un solo rol Administrador, con autorización, revocación y auditoría.
- Añadir carga privada, conservación del PDF original y administración de sus
  metadatos, revisión, publicación, nuevas versiones y retiro.
- Reutilizar RecuperadorSql.incorporar/publicar, catálogo, Mistral OCR y triggers de
  avisos. Corregir coordinadamente los límites de visibilidad y transacción que el
  flujo administrativo exige, sin reemplazar motores ni cambiar IDs públicos.
- Mantener inicialmente los límites del adaptador: 10 MiB y 20 páginas por PDF,
  una petición OCR por intento y reintento explícito del operador.
- Añadir pruebas, respaldo de objetos y aceptación web con fuentes históricas.

## Capabilities

### New Capabilities

- `acceso-administrativo`: identidad Google, autorización local, sesiones y delegación.
- `gestion-documental-administrativa`: carga privada, revisión, publicación, retiro y trazabilidad.
- `panel-administrativo-web`: recorrido de escritorio y navegador móvil en Flutter.
- `operacion-documental-administrativa`: almacenamiento, límites, intentos OCR y recuperación.

### Modified Capabilities

Ningún delta histórico se reescribe en esta planificación. Los cambios concretos a
la recuperación SQL, catálogo y avisos se contrastarán con sus especificaciones y
pruebas al integrar este cambio con el piloto activo; no se presume consolidación en main.

## Impact

Se amplía el monolito FastAPI/PostgreSQL y Flutter Web existentes. La administración
nativa del APK, cuentas públicas, otros roles, correo de invitación, extracción
automática de plazas desde tablas, push y migración del motor RAG quedan fuera.
Una plaza seguirá saliendo del importador SQL, aunque se publique un PDF de plazas.

Acuerdos del usuario: acceso discreto por logo, login Google, administrador con
todos los permisos y capacidad de delegar. Las cuentas, autorizaciones institucionales,
proveedor de archivos y disponibilidad del equipo NO están aprobados por esta propuesta.
Ver [auditoría](../../../docs/00-gestion/plan-administracion-documental-web.md),
[diseño](design.md), [tareas](tasks.md) y
[contrato propuesto](../../../docs/api/administracion-documental-propuesta.md).

Esta entrega contiene planificación; no implementa autenticación ni modifica producción.
