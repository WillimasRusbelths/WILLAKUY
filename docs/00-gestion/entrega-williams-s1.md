# Entrega de Williams — cliente Flutter S1

> Registro histórico de la entrega independiente. El estado integrado, revisiones
> y resultados definitivos están en [el cierre de S1](../00-gestion/cierre-s1.md).
> Para ejecutar el proyecto usa [la guía vigente](../00-gestion/arranque-s1.md).

Rama: `feat/s1-flutter-consulta`. Cambio: `sprint-01-base-plazas-rag`, grupo 5.
Revisión pendiente: Elio para UX; Juan para contrato e integración.

## Implementación

- Flutter web con dos vistas: plazas y documentos.
- Catálogo UGEL, listado con filtro/paginación y detalle consultado por ID.
- Detalle con código, institución, fechas, estado y enlace a la fuente.
- Consulta documental con fragmentos como texto, título, página y fuente.
- Carga, vacío, error y reintento; conserva filtro/consulta en los recorridos.
- URL obligatoria mediante `API_BASE_URL`; sin fixtures ni fallback en producción.
- Tests de configuración, adaptador HTTP y widgets; fuentes tipográficas locales.

La estructura separa entidades/interfaz en `lib/domain/`, adaptador HTTP en
`lib/data/` y widgets en `lib/presentation/`. Dominio no importa Flutter ni HTTP.
`lib/main.dart` conecta configuración y repositorio. No define la arquitectura
global del backend ni modifica los contratos compartidos.

## Herramientas

Flutter **3.35.7**, Dart **3.9.2**. La versión Flutter está fijada en
`tecnologia/app/.flutter-version`; dependencias exactas en `pubspec.yaml` y
resolución/checksums en `pubspec.lock`. Instalar esa versión siguiendo la
distribución oficial de Flutter. No hace falta ejecutar `flutter create`.

Desde la raíz del repositorio:

```bash
cd tecnologia/app
flutter --version
flutter pub get --enforce-lockfile
flutter analyze
flutter test --reporter expanded
```

Tests leen la muestra compartida de `../rag/tests/fixtures/api.json`; ejecutar
desde `tecnologia/app`. No empaquetar esa carpeta como assets del cliente.

## Desarrollo independiente

Primera terminal, desde la raíz:

```bash
python tecnologia/infra/dev/mock_api.py
```

Segunda terminal, desde la raíz:

```bash
cd tecnologia/app
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8010
```

Si Chrome no está disponible en la computadora, usar `-d web-server` y abrir
el navegador local siguiendo la salida de Flutter. El servidor mock es únicamente
para desarrollo: datos sintéticos, fecha fija y fragmento fijo de la página 2.
No acredita SQL, disponibilidad de DB ni embeddings reales.

Detener el mock con Ctrl+C y reiniciar en otra condición para verificar UX:

```bash
python tecnologia/infra/dev/mock_api.py --scenario empty
python tecnologia/infra/dev/mock_api.py --scenario unavailable
```

Ejecutar uno a la vez en el mismo puerto; pulsar Reintentar en la pantalla con
error al restaurar el escenario normal. La consulta documental conserva el texto
original enviado aunque el usuario edite el campo antes del reintento.

## Construcción y conexión real

Construcción local de ejemplo desde `tecnologia/app`:

```bash
flutter build web --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8010
python -m http.server 8080 --bind 127.0.0.1 --directory build/web
```

`build/web` es un artefacto ignorado; no subirlo a Git. El flag incluye CanvasKit
localmente para evitar depender de un CDN al servir el cliente.
`API_BASE_URL` queda incorporado al build; al cambiar de entorno se debe reconstruir.
Usar el origen real del backend al integrar, por ejemplo `http://127.0.0.1:8000`
en desarrollo; para despliegue usar el origen HTTPS aprobado. El parámetro admite
únicamente un origen HTTP(S) sin credenciales, ruta, query ni fragmento.

Juan debe habilitar CORS para el origen concreto del cliente cuando implemente
FastAPI. Una web HTTPS requiere una API HTTPS para evitar contenido mixto.
No colocar claves privadas en `--dart-define`: el navegador puede leerlas.

Aceptación integrada todavía pendiente de los módulos de Juan/Henry/Jonathan:

1. Iniciar backend/DB/modelo reales con las instrucciones de sus módulos.
2. Aplicar migraciones e ingerir CSV/PDF autorizado o sintético de prueba identificado.
3. Compilar/configurar el cliente contra el backend real.
4. Verificar filtro, paginación, detalle del mismo ID y fuente almacenada.
5. Buscar pregunta de referencia y verificar documento/hash/página/fuente reales.
6. Detener servicios y comprobar error/reintento sin respuestas inventadas.
7. Adjuntar resultados y revisión de Elio/Juan; entonces cerrar tareas 5.2–5.4.

## Estado y evidencia

Ejecutado en este entorno con Flutter 3.35.7 y Dart 3.9.2:

- `flutter pub get --enforce-lockfile`: instalación reproducible completada.
- `flutter analyze --no-pub`: sin incidencias.
- `flutter test --no-pub --reporter expanded`: 19 pruebas pasan.
- `flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8010`: build web completado.
- Chromium local: listado/filtro, detalle con ID/fuente y búsqueda HTTP 200 con
  documento/página de referencia comprobados contra el mock; capturas de escritorio
  y móvil revisadas. Automatización del campo Flutter usando eventos de teclado.
- Build revisado sin códigos, catálogos ni respuestas de fixtures incorporados.

El flujo cloud se comprobó con el script de instalación repetible; se guardaron
`install_script` y `start_skill` para Flutter/OpenSpec en la configuración del entorno.
Guardar esa configuración no equivale a publicar un snapshot nuevo.

Tests con dobles y recorrido con mock verifican el cliente, no el motor RAG real.
Ninguna aceptación institucional ni revisión humana se da por realizada.
