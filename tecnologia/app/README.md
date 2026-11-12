# Cliente Flutter de WILLAKUY

Cliente web de plazas, asistente de plazas y recuperación documental. Muestra registros SQL y
fragmentos con citas; no genera respuestas con LLM. Contratos vigentes:
[HTTP/OpenAPI](../../docs/api/openapi.yaml) y
[recuperación RAG](../../docs/api/rag-interface.md). El cliente consume HTTP;
no importa el motor Python ni consulta PostgreSQL directamente.

## Organización

- `lib/main.dart`: valida configuración y compone el repositorio HTTP real.
- `lib/core/app_config.dart`: valida el origen de la API.
- `lib/data/http_consulta_repository.dart`: solicitudes, timeout, traducción de
  errores y validación de respuestas, identidad, páginas, versiones y fuentes.
- `lib/domain/consulta_repository.dart`: interfaz y modelos compartidos por las
  pantallas; permite inyectar repositorios de prueba sin respuestas ficticias en producción.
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

1. Introducir una consulta y enviar con Buscar o Enter. Se eliminan espacios
   exteriores; el texto enviado se conserva como copia estable y etiqueta de resultados.
2. Mientras esa solicitud está pendiente, se bloquean el campo y Buscar y se
   muestra carga. Botón, Enter y Reintentar comparten una guarda, incluso ante
   eventos recibidos antes del siguiente frame. El reintento deja de mostrarse
   al pasar a carga; no puede crear otra solicitud pendiente en esa pantalla.
3. Al terminar, se libera la interacción en éxito, vacío, error o timeout. Una
   búsqueda nueva oculta los fragmentos anteriores durante la espera, para no
   atribuirlos a la nueva etiqueta.
4. Ante conexión fallida, HTTP 503 o timeout se muestra error recuperable. Puede
   editarse un borrador; Reintentar vuelve a enviar la última consulta enviada y
   restaura ese texto visible, reemplazando el borrador. Para enviar el borrador
   como otra consulta se usa Buscar o Enter cuando ya no hay solicitud pendiente.

El timeout HTTP sigue siendo **15 segundos**. Agotarlo permite volver a interactuar,
pero no promete cancelar el trabajo en el servidor. Una respuesta de transporte
tardía de la solicitud agotada no sustituye la del reintento. Si se descarta la
pantalla, su finalización no llama `setState` sobre el estado descartado ni afecta
a una pantalla nueva. No hay polling documental ni cambios del contrato HTTP.

La consulta admite 1–500 caracteres según el contrato y la validación del
repositorio; la recuperación admite un límite de 1–5 fragmentos (cinco por defecto).
Los errores de servicio no se convierten en un corpus vacío ni en éxito de ejemplo.

## Citas, fuentes y plazas

Cada fragmento muestra título, página física desde uno, texto seleccionable y URL
de fuente. El repositorio conserva documento, versión SHA-256 y puntuación; esta
no se presenta como probabilidad de veracidad. Los fragmentos son texto, incluso
si contienen etiquetas o instrucciones; no se ejecutan ni se muestran como una
respuesta generada. Solo se aceptan fuentes HTTP(S) sin credenciales. Abrir fuente
intenta abrir el enlace y, si falla, permite copiar la URL visible.

Plazas conserva listado, filtro UGEL, paginación y detalle del mismo ID con estado
y fuente. Sus registros y vigencia proceden de la API/SQL. La guarda documental
no cambia ese recorrido ni los widgets compartidos de resultados.

## Entrega W1–W3 y evidencia histórica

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
