# Seguimiento de publicaciones

## Purpose

Permitir que una persona siga publicaciones de la DREA desde su instalación de WILLAKUY y consulte novedades verificadas al abrir la app.

## ADDED Requirements

### Requirement: Seguimiento aislado por instalación

El sistema SHALL permitir seguir y dejar de seguir un documento o convocatoria. SHALL autorizar la lectura y las modificaciones con una credencial de instalación. Repetir la misma operación SHALL conservar un solo estado.

#### Scenario: Aislamiento y repetición

- **WHEN** una instalación sigue dos veces el mismo documento y otra instalación consulta sus seguimientos
- **THEN** la primera tiene una suscripción y la segunda solo recibe sus datos propios.

### Requirement: Aviso de actualización verificada

El sistema SHALL registrar un aviso por instalación y evento verificado. SHALL avisar a los seguidores del documento al publicar una nueva versión y a los de la convocatoria al incorporar una publicación relacionada. Dejar de seguir SHALL impedir avisos futuros de ese seguimiento.

#### Scenario: Dos seguimientos y publicación repetida

- **WHEN** una instalación sigue el documento y su convocatoria y el operador reintenta publicar la misma actualización
- **THEN** esa instalación recibe un único aviso y el enlace conduce a la ficha actualizada.

#### Scenario: Baja anterior a una actualización

- **WHEN** una instalación retira todos sus seguimientos aplicables y luego se publica otra corrección
- **THEN** los avisos ya registrados siguen en el historial, sin un aviso nuevo por esa corrección.

### Requirement: Avisos dentro de la aplicación

El cliente SHALL consultar el historial y los pendientes al abrirse o volver a primer plano. SHALL permitir abrir la publicación y marcar el aviso como leído. El piloto SHALL mostrar los avisos dentro de WILLAKUY.

#### Scenario: Aplicación cerrada durante la publicación

- **WHEN** quien sigue un documento vuelve a abrir la app tras una actualización verificada
- **THEN** la campana muestra el aviso pendiente y permite abrir la actualización. La lectura se refleja en la siguiente apertura.
