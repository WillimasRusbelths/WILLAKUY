# Cliente Flutter de WILLAKUY

Cliente web de plazas, asistente SQL de plazas, búsqueda de evidencia y
respuesta documental con citas. Las plazas proceden de SQL y los pasajes del
recuperador documental. La opción **Responder** requiere el servicio de
generación configurado en la API. Consulta los contratos de
[asistente de plazas](../../docs/api/asistente-plazas-interface.md),
[respuesta documental](../../docs/api/respuesta-documental-interface.md) y
[recuperación RAG](../../docs/api/rag-interface.md).

## Organización

- `lib/main.dart`: valida configuración y compone el repositorio HTTP real.
- `lib/core/app_config.dart`: valida el origen de la API.
- `lib/data/http_consulta_repository.dart`: solicitudes, timeout, traducción de
  errores y validación de respuestas, identidad, páginas, versiones y fuentes.
- `lib/domain/consulta_repository.dart`: interfaz y modelos compartidos por las
  pantallas; permite inyectar repositorios de prueba sin respuestas ficticias en producción.
- `lib/domain/respuesta_documental.dart`: estados, afirmaciones y fuentes del POST.
- `lib/presentation/`: recorridos de plazas/documentos y widgets reutilizables
  de carga, vacío, error/reintento y apertura de fuentes.
- `test/`: tests de configuración, repositorio y widgets; fixtures, repositorios
  dobles y transporte HTTP simulado existen solo en estas pruebas.

## SDK y URL de API

La [guía operativa](../../docs/00-gestion/arranque-s1.md) fija Flutter **3.35.7**
y Dart **3.9.2**, compatibles con `pubspec.yaml`. Seleccionar ese SDK para este
proyecto sin actualizar la instalación global. Restaurar con `--enforce-lockfile`;
no ejecutar actualizaciones de dependencias para solucionar el entorno.

`API_BASE_URL` se define al compilar. Debe ser un origen HTTP(S), por ejemplo
`http://127.0.0.1:8000`, sin credenciales, ruta adicional, query ni fragmento.
Cambiarlo requiere recompilar. Si falta o es inválido, la aplicación muestra
el error de configuración sin usar una API ficticia como alternativa. El origen
del cliente debe corresponder con CORS del backend según la guía.

Desde `tecnologia/app`, con el SDK seleccionado:

```bash
flutter --version
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub --reporter expanded
flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

La salida web queda en `build/web/`. Su publicación local con Compose y la
preparación de API/DB/modelo corresponden a la guía; compilar no inicia servicios
ni acredita que una URL de API esté disponible.

## Asistente de plazas

La pestaña **Asistente** acepta preguntas acotadas de plazas vigentes, catálogo de
UGEL y detalle por ID. Muestra los datos y fuentes devueltos por SQL. Distingue
listados vacíos, consultas fuera de alcance y errores del servicio. El botón
**Reintentar** vuelve a enviar la consulta que falló y conserva el borrador.

El cliente envía `POST /api/v1/asistente/plazas` de acuerdo con el
[diseño de S4](../../openspec/changes/sprint-04-asistente-plazas-sql/design.md).
La aceptación con servicios reales requiere que el backend publique ese POST y
el operador habilite la herramienta SQL. Los datos simulados de los tests
verifican el contrato propuesto y la interacción de la vista.

## Consulta documental e interacción

1. En **Documentos**, elige **Fragmentos** (modo inicial) para **Buscar evidencia**,
   o **Respuesta con citas** para **Responder**. El botón y Enter ejecutan el modo
   elegido. El POST envía una pregunta normalizada de 1 a 500 puntos de código Unicode.
2. Mientras se procesa, el campo, el selector y el botón quedan bloqueados.
   Botón, Enter y Reintentar comparten una guarda, incluso entre dos eventos
   recibidos antes del siguiente frame. La etiqueta conserva la consulta enviada.
3. Una respuesta con evidencia muestra afirmaciones. **Ver cita** abre el pasaje,
   la página y el enlace de la fuente. Si la API devuelve `sin_evidencia`, se
   muestra la abstención sin conservar la respuesta anterior.
4. Si falla la generación y la API devuelve fuentes válidas, **Evidencia recuperada**
   permite revisarlas. La pantalla conserva el error y ofrece **Reintentar**.
   Reintentar vuelve a la pregunta y operación originales aunque se haya escrito
   un borrador o cambiado de modo. Para enviar el borrador se usa el botón o Enter.
   Con la API anterior, se puede seguir usando **Buscar evidencia**.

El plazo del **GET es 15 s** y el del **POST es 30 s**. Al agotarse se habilita
el reintento. Una respuesta tardía se descarta, incluso durante un reintento o
después de abandonar la pantalla. El timeout del cliente no cancela por sí solo
el trabajo del servidor. Los códigos 429/503/504 y un fallo de conexión se
muestran como errores recuperables, separados de la falta de evidencia.

## Citas, fuentes y plazas

Cada fragmento muestra título, página física desde uno, texto seleccionable y URL
de fuente. El repositorio conserva documento, versión SHA-256 y puntuación; esta
no se presenta como probabilidad de veracidad. Los fragmentos son texto, incluso
si contienen etiquetas o instrucciones; no se ejecutan ni se muestran como una
respuesta generada. Solo se aceptan fuentes HTTP(S) sin credenciales. Abrir fuente
intenta abrir el enlace y, si falla, permite copiar la URL visible.

Plazas conserva listado, filtro UGEL, paginación y detalle del mismo ID con estado
y fuente. Sus registros y vigencia proceden de la API/SQL. La guarda documental
se limita a la pantalla de documentos.

## Verificación de W1–W3 del Sprint 3

`http_respuesta_documental_test.dart` usa los ejemplos sintéticos de J1 para
verificar el POST, los errores y el rechazo de referencias o fuentes inválidas.
`documentos_responder_test.dart` comprueba citas y abstención, evidencia
disponible ante fallo, guarda entre modos, reintento, timeout y descarte tardío.
Las pruebas de S2 conservan el presupuesto de 15 s y la regresión de plazas y
fragmentos. Las pruebas Flutter emplean transporte y repositorios controlados.

Para repetir el recorrido integrado, servir `build/web/` con el origen permitido
por CORS y usar la API con J2/J3 y el servicio H2/H3 conectados a PostgreSQL, E5 y
el perfil local preparado en I1. I3 coordina la verificación de una respuesta
con citas, una abstención, el fallo y recuperación del proveedor y la continuidad
de plazas y búsqueda. La compilación y las pruebas de Flutter verifican el
cliente. I3 registra la ejecución con el generador real.

## Entrega W1–W3 del Sprint 2 y evidencia histórica

W1 (guardas/coherencia), W2 (pruebas del comportamiento) y W3 (este documento)
se agrupan como una entrega pequeña de Williams en
`feat/s2-w1-consulta-pendiente`, basada en `75ca8a6`. Los nombres de ramas
posteriores del plan son propuestas; esta entrega no necesita crearlas.
La evidencia se entrega para revisión sin editar el checklist compartido ni el
estado del sprint: Elio coordina su actualización.

Las pruebas nuevas usan `Completer` y reloj virtual para comprobar envíos repetidos,
botón/Enter/reintento, campo bloqueado, consultas sucesivas, éxito/vacío/error,
borrador y texto restaurado, desmontaje y respuestas tardías. También ejercitan
el repositorio HTTP de producción con `MockClient`: 503, conexión, límite exacto
de 15 s y transporte que termina durante el reintento. Se mantiene la regresión
existente de citas, fuentes y plazas. Son pruebas aisladas, sin red ni DB/E5 reales.

Resultados locales nuevos del 2026-10-24 (America/Lima), con Flutter 3.35.7 /
Dart 3.9.2 y los comandos anteriores desde `tecnologia/app`:

| Comprobación | Resultado |
|---|---|
| Restauración `pub get --enforce-lockfile` | Aprobada; `pubspec.lock` sin cambios |
| Análisis `flutter analyze --no-pub` | Aprobado, sin incidencias |
| Suite `flutter test --no-pub --reporter expanded` | 32 pruebas aprobadas, incluidos 13 escenarios nuevos |
| Build web release con API local configurada | Aprobado; generado `build/web/` |

La aceptación integrada con navegador, backend, PostgreSQL y E5 no se acredita
con estos tests ni con el build. En la comprobación local de esta entrega
(2026-10-24, America/Lima), el manifiesto de pruebas estaba configurado y existía,
pero la conexión de lectura a PostgreSQL de pruebas terminó en `ConnectionTimeout`.
La aceptación completa queda bloqueada por esa conexión; no se inició su runner
ni se modificaron servicios, datos, configuración compartida o volúmenes. El
arranque frío/reinicio y la preparación E5 siguen requiriendo integración y
aceptación reales coordinadas con backend, motor e infraestructura.

## Integración final de S2

La integración conserva los cuatro archivos del PR #13 y sus 13 escenarios nuevos.
La aceptación final añade doble envío desde navegador, reintento tras 503 con un
borrador diferente y primera búsqueda de un proceso nuevo con E5/PostgreSQL reales.
El bloqueo local del 24 de octubre anterior pertenece a esa ejecución histórica.
La evidencia posterior se registra en [ejecución S2](../../docs/00-gestion/ejecucion-s2.md);
las pruebas locales con dobles y la aceptación integrada tienen alcances diferentes.

Estado de la integración: [S2 cerrado técnicamente](../../docs/00-gestion/cierre-s2.md), con evidencia y límites documentados.
