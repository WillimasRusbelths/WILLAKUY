# Cliente Flutter de WILLAKUY

## Piloto en la nube · entrega 1.7 de Williams

La portada usa azul medianoche, blanco y gris pizarra, con navegación adaptada
al ancho. La aplicación abre **Consultar** con un buscador y una sola flecha de envío.
El menú **Modo de consulta** de la cabecera permite seleccionar **Fragmentos**
antes del primer envío, sin llamar al generador. Los clientes no acceden a
Mistral o Groq directamente: se mantienen el repositorio HTTP y sus contratos.

Incluye ejemplos que rellenan el borrador sin enviarlo, consulta con fuentes,
fragmentos ante fallo de generación, reintento de la solicitud original,
acceso a Plazas y enlace oficial a
[SIDWARI](https://sidwari.dreayacucho.gob.pe/seguimiento).
El bloque **Publicaciones recientes** muestra un estado vacío hasta incorporar
el catálogo de 2.2. Explorar, Seguimientos y la campana aparecen deshabilitados
con la indicación Próximamente. Android instalable corresponde a 2.3. No hay datos de demostración en producción.

[Entrega, capturas del código y límites de verificación](../../docs/00-gestion/entrega-williams-piloto-1-7.md).


Cliente web de plazas, búsqueda de evidencia y respuesta documental con citas.
Las plazas proceden de SQL y los pasajes del recuperador documental. La opción
**Responder** consume la API descrita en el
[contrato J1](../../docs/api/respuesta-documental-interface.md). Requiere un
backend con J2 integrado para responder. Los recorridos de plazas y búsqueda
consumen el [OpenAPI vigente](../../docs/api/openapi.yaml) y el contrato de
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

## Consulta documental e interacción

1. En **Consultar**, escribe la pregunta y pulsa la flecha o Enter. Tras el envío,
   el menú **Opciones de consulta** permite buscar fragmentos de esa misma pregunta
   o responder con citas. El POST envía una pregunta normalizada de 1 a 500 puntos de código Unicode.
2. Mientras se procesa, el campo, el menú de opciones y el envío quedan bloqueados.
   Botón, Enter y Reintentar comparten una guarda, incluso entre dos eventos
   recibidos antes del siguiente frame. La etiqueta conserva la consulta enviada.
3. Una respuesta con evidencia muestra afirmaciones. La cita **[1]** desplaza
   la vista hasta su fuente y la resalta. **Abrir PDF** abre el original. Si la API devuelve `sin_evidencia`, se
   muestra la abstención sin conservar la respuesta anterior.
4. Si falla la generación y la API devuelve fuentes válidas, **Evidencia recuperada**
   permite revisarlas. La pantalla conserva el error y ofrece **Reintentar**.
   Reintentar vuelve a la pregunta y operación originales aunque se haya escrito
   un borrador o cambiado de modo. Para enviar el borrador se usa el botón o Enter.
   La opción de buscar fragmentos permite continuar sin generación.

El plazo del **GET es 15 s** y el del **POST es 30 s**. Al agotarse se habilita
el reintento. Una respuesta tardía se descarta, incluso durante un reintento o
después de abandonar la pantalla. El timeout del cliente no cancela por sí solo
el trabajo del servidor. Los códigos 429/503/504 y un fallo de conexión se
muestran como errores recuperables, separados de la falta de evidencia.

## Citas, fuentes y plazas

Cada fragmento de la búsqueda muestra título, página física desde uno, ID,
versión SHA-256 completa, texto seleccionable y URL de fuente. El ID permite
distinguir documentos del mismo título y la versión se puede seleccionar para
contrastar el archivo. La puntuación se conserva en el repositorio del cliente. Los fragmentos son texto, incluso
si contienen etiquetas o instrucciones; no se ejecutan ni se muestran como una
respuesta generada. Solo se aceptan fuentes HTTP(S) sin credenciales. Abrir fuente
intenta abrir el enlace y, si falla, permite copiar la URL visible.

Plazas conserva listado, filtro UGEL, paginación y detalle del mismo ID con estado
y fuente. Sus registros y vigencia proceden de la API/SQL. La guarda documental
se limita a la pantalla de documentos.

## Verificación de Flutter tras restaurar (Sprint 6)

Con la API apuntando a la base restaurada de prueba, espera que estén disponibles
la API SQL y la [búsqueda documental](../../docs/api/openapi.yaml). Usa el mismo
origen de API del build y el corpus `s5-principal` con la revisión de E5 fijada.
El entorno de aceptación usa como fecha de referencia el 15 de enero de 2030.

1. En **Plazas**, abre **Ver detalle** en el ejemplo `DEMO-001`. Contrasta el
   código, UGEL, estado, fechas y URL con el escenario aprobado. **Abrir fuente**
   debe abrir la URL del detalle.
2. En **Documentos**, selecciona **Fragmentos** y busca
   «¿Qué día y a qué hora atiende la hemeroteca?». Con el lote sintético de
   ejemplo, debe aparecer el horario de los jueves a las tres de la tarde,
   página 2, documento `s5-hemeroteca` y la [versión de la revisión](../rag/tests/fixtures/corpus-s5/inventario-revision.json).
   Comprueba que **Abrir fuente** apunta al PDF de la revisión.
3. Guarda el commit, los valores observados y una captura de cada pantalla.
   Usa la plaza y el caso definidos en EL1 para la aceptación final.

Desde la raíz del repositorio, con las dependencias de aceptación y Chromium de
Playwright instalados, se puede ejecutar el mismo recorrido contra los servicios
ya iniciados:

```bash
uv run --no-sync python -m tecnologia.infra.acceptance_restauracion_flutter \
  --api http://127.0.0.1:8000 --web http://127.0.0.1:8080 \
  --plaza demo-001 --caso S5-03 --output .artifacts/s6/flutter
```

El directorio de salida debe ser nuevo. Contiene el resultado JSON con el commit,
los datos observados y las URLs abiertas, además de las capturas.
I2 llama a `verificar_flutter` con los datos EL1 y los servicios de I1. El
recorrido web consulta la base que sirve la API. I1 e I2 documentan la
restauración de esa base y comparan sus datos con el origen.

## Verificación de W1 y W2 del Sprint 5

`documentos_corpus_test.dart` comprueba dos documentos del mismo título con IDs,
versiones, páginas y enlaces distintos, y una búsqueda posterior sin resultados.
La aceptación con los PDF del lote, PostgreSQL y E5 se registra en I2.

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
