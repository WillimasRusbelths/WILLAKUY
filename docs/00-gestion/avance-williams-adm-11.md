# Williams · ADM-11 · Acceso administrativo web

## Resultado

El cliente del PR #81 incorpora acceso administrativo por pulsación continua de
2000 ms sobre el logo. Soltar antes, arrastrar o cancelar no abre el acceso; un
clic ordinario conserva la navegación al inicio. Enter/Espacio y la ruta /admin
son alternativas. El modal está centrado, usa el tema existente, se cierra con X,
Escape o Volver al portal y restaura el foco al logo.

La identidad se verifica mediante el botón oficial de Google Identity Services.
El SDK se carga al preparar un acceso, usa el nonce del desafío y entrega la
credencial al backend del mismo origen. No hay formulario de contraseña, One Tap,
selección automática de cuenta, token persistido en localStorage ni Bearer de
Seguimientos usado como permiso administrativo. Desafío y sesión mantienen sus
tokens CSRF separados y las cookies HttpOnly quedan a cargo del navegador.

Se implementan consulta de sesión, desafío, ingreso y cierre según #83/#84.
Un 403 de cuenta no autorizada permite usar otra cuenta; el vencimiento borra la
identidad mostrada y exige acción explícita; conexión, cuota y fallo de Google
permiten reintentar con un desafío nuevo. No se aceptan redirecciones ni respuestas
HTML del proxy como una sesión. Un doble callback no duplica el ingreso y las
respuestas tardías tras cancelar no abren el panel. Cerrar sesión solo se confirma
tras respuesta del servidor; un fallo conserva la posibilidad de reintentar.

El navegador renueva la comprobación al regresar a primer plano y la interfaz
oculta el acceso privado mientras la confirma. No hay sondeo que mantenga viva
indefinidamente una sesión inactiva. El temporizador usa vence_en del servidor.

Tras entrar se muestra una pantalla mínima de sesión confirmada con correo,
Ver portal público y Cerrar sesión. Documentos, revisión e historial pertenecen
a ADM-12/13/14 y no se simulan aquí. La administración nativa Android no se habilita.

## Compatibilidad y configuración

- Cliente base #81: 1da11fc4b47693a65257b220ec857af7e1f1fdec.
- Contrato #83 consultado: 0b17d60f01bf6ae6344d3386d1a37b0392a9ca28.
- Backend #84 fijado en aceptación: 60cb81541f15820de41dc3ebf2ea5fc298323589.
- Revisar #79 por separado al integrar; no se fusiona su mejora visual aquí.
- Flutter 3.35.7 / Dart 3.9.2. Se declara web 1.1.1, que ya estaba en el lockfile,
  como dependencia directa, y flutter_web_plugins del SDK para rutas sin hash.
  No se actualizan versiones de paquetes existentes.

Compilar con API_BASE_URL y ADMIN_GOOGLE_CLIENT_ID. Este último es el identificador
OAuth público, nunca un client secret. La configuración del backend y el primer
administrador pertenecen a ADM-02/03. Si falta el identificador frontend, se explica
que el acceso no está configurado y no se solicita ninguna credencial.

```text
flutter pub get --enforce-lockfile
flutter build web --release --no-web-resources-cdn --dart-define=API_BASE_URL=https://ORIGEN_CONFIGURADO --dart-define=ADMIN_GOOGLE_CLIENT_ID=CLIENTE_CONFIGURADO.apps.googleusercontent.com
```

Los marcadores anteriores no son servicios disponibles. El servidor estático debe
resolver /admin a index.html y el proxy debe reenviar /api/* antes del fallback de
la SPA, al backend #84 con el origen HTTPS correcto. El cliente administrativo usa
siempre el origen del portal, aunque la API pública anterior use otro origen.
Las cookies no deben copiarse a JavaScript. No se incluyen claves ni cuentas reales.

## Comprobación y límites

Las pruebas Flutter verifican transporte, validación, CSRF, errores, gesto, teclado,
cancelación, foco, rutas, cuenta denegada, restauración, expiración y cierre. Se
prueba el acceso a 320 px y texto 1.6. Los dobles solo existen en pruebas.

El workflow williams-admin.yml construye el cliente y ejecuta acceptance_admin.py
contra un checkout independiente del backend #84 y PostgreSQL temporal real.
Chromium usa el frontend release y cookies reales. Se intercepta la interfaz de
Google y su certificado de prueba: la biblioteca backend verifica JWT firmado
con clave sintética, nonce, issuer, audience y expiración. No se desactiva TLS ni
se envían credenciales reales. La API se ejecuta mediante TestClient/ASGI y sus
respuestas se transportan al navegador por el harness; esto no acredita proxy
público ni funcionamiento en una cuenta de Google real.

Se comprueban ingreso denegado y autorizado, cierre con fallo/recuperación, /admin
tras refrescar, cookies HttpOnly y vencimiento por inactividad. El artefacto
evidencia-adm-11 guarda reporte y capturas reales de Flutter con identidad sintética.
Los resultados de cada ejecución están en el PR; la existencia del runner no
equivale a aceptación aprobada.

Para cerrar ADM-11 faltan configurar Google y el origen autorizado, probar en
navegador una cuenta autorizada y otra sin permiso, revisar visualmente las
capturas y realizar revisión conjunta. Elio conserva la consolidación del
checklist del PR #82. No se marca esa tarea terminada ni se fusiona a main.
