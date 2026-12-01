# Entrega de Williams: seguimientos, avisos y Android

Fecha: 1 de diciembre de 2026 (Lima).

## Alcance

Reúne el catálogo técnicamente aceptado de #67 con la preparación Android de #68.
Implementa 3.3 sobre los contratos #74/#75 y el candidato #80 de Juanjo, fijado en
`7295be0d5002d71b81c2781862797589783fe307`. No fusiona el backend ni modifica el
checklist compartido de Elio.

- Seguimientos deja de estar deshabilitado. La ficha permite seguir el documento,
  la convocatoria o ambos. Mis seguimientos abre la ficha y permite retirar cada alcance.
- La campana muestra pendientes, historial paginado y lectura explícita. El aviso
  abre la ficha vigente, conservando por separado la versión del evento.
- Se consulta al iniciar y volver a primer plano. Un fallo conserva los datos
  anteriores y Reintentar reproduce la operación fallida. Se bloquean acciones
  repetidas durante una operación; no se fabrican publicaciones ni avisos.
- Web usa la cookie HttpOnly/Secure/SameSite=Strict desde su mismo origen.
  Android cifra la credencial con AES/GCM y una clave del AndroidKeyStore,
  separada por origen del servidor. No usa texto plano ni localStorage.
  Se desactiva el respaldo Android. Perder la instalación implica perder acceso
  a sus seguimientos: el piloto no tiene cuentas ni sincronización.
- SafeArea protege el contenido móvil de la navegación del sistema; el compositor
  permanece accesible con el teclado. Android release exige HTTPS.

## Evidencia local

Flutter 3.35.7 y Dart 3.9.2; SDK oficial con SHA-256 verificado. Pub mantiene el lockfile.

- 137 pruebas de widgets, controlador y transporte aprobadas; 26 nuevas y una comprobación HTTPS heredada de #68.
- Análisis Flutter sin incidencias y compilación web release aprobada.
- Ensayo HTTP adicional aprobado desde Flutter con la API real indicada,
  PostgreSQL 16.12 y pgvector 0.8.1 reales, migrados hasta 0006. Comprueba dos
  instalaciones aisladas, alta y baja repetidas, doble alcance, un aviso al publicar
  dos veces la versión, lectura idempotente, identidad conservada al reconstruir
  el repositorio y ausencia de avisos nuevos tras retirar ambos seguimientos.
  La base temporal se eliminó al terminar.
- Los PDF son sintéticos y la extracción OCR está controlada únicamente en el test.
  No acredita OCR ni generación de proveedores reales.

`tecnologia/app/test/acceptance_seguimientos.py` crea y elimina una base propia,
utiliza el backend desde un checkout independiente y no modifica sus fuentes.
`--sin-navegador` ejecuta HTTP real desde Flutter. La ejecución completa agrega
Chromium, cookie real, doble seguimiento, lectura persistente, ficha, URL del PDF
vigente y aislamiento entre sesiones web. El workflow
`.github/workflows/williams-seguimientos.yml` ejecuta esa aceptación y compila Android.

El recorrido completo también aprobó localmente con Chromium Headless Shell
151.0.7922.34: cookie HttpOnly/Secure/Strict real, ambos alcances, un aviso, lectura
persistente tras recargar, acceso a ficha y solicitud de la URL exacta del PDF,
sesiones aisladas y desconexión/recuperación mediante el modo offline del navegador.
La base temporal volvió a eliminarse. No se acredita representación del PDF en Android.

La compilación Android debug aprobó en GitHub Actions sobre `437a7166b67bb4f6dc793b33fa71f6ab9501b0eb`,
[run 46662050757](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46662050757).
Ese primer run confirmó cookie y seguimiento web, pero el runner de navegador se
interrumpió al buscar un título que Flutter agrupa con la descripción en el nombre
accesible. Se corrigió el selector; el recorrido corregido completo aprobó en el
ensayo local anterior. Los resultados de la revisión final se enlazan en el PR.

## Publicación y teléfono

1. Jhonathan despliega migraciones 0005 y 0006 y aplica la reescritura `/api/*`
   según la guía de #80. La web solicita las rutas privadas desde su mismo origen.
2. Compilar web con `API_BASE_URL=https://willakuy-web.onrender.com`. Recompilar
   el APK de distribución con `API_BASE_URL=https://willakuy-api.onrender.com`
   mediante el workflow de firma de Jhonathan. El build debug de este PR comprueba
   compatibilidad; no reemplaza el APK firmado de #77.
3. En teléfono real por datos móviles: consulta con evidencia, PDF desde la cita,
   retorno, plazas por UGEL, seguimiento, cierre y reapertura tras una publicación
   sintética nueva. Comprobar un aviso, lectura persistente, ficha y baja.
   Cortar conexión y comprobar reintento, teclado y barra del sistema.
4. Registrar commit del APK, dispositivo, Android, resultados y capturas sin credenciales.

## Estado para revisión conjunta

1.7 y 2.2 conservan su evidencia anterior y se incorporan al consumidor entregado.
3.3 agrega implementación y pruebas propias. El cierre de 2.3 requiere el recorrido
físico anterior. El cierre formal de 3.3 depende de la aceptación del cliente y del
entorno publicado. Elio consolida `tasks.md` tras contrastar la entrega. No se
atribuye revisión humana, cierre institucional ni despliegue de este cambio en Render.

Dispositivo confirmado por Williams para la aceptación física: MTN NX3, Android 16.

La regresión heredada detectó una desincronización al inyectar texto en el editor
semántico tras vaciar el compositor. El helper `completar_consulta` de aceptación
usa ahora eventos de teclado reales, conserva la comprobación del texto y mantiene
las comprobaciones de solicitud, fallo y reintento. El recorrido no omite escenarios.
