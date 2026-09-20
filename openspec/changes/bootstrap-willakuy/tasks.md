# Tasks

Las estimaciones orientan una semana de 30 horas-persona y consumen la capacidad
nominal semanal completa del equipo; no sustituyen el registro de tiempo real ni
prometen que la asistencia de IA elimine pruebas, revisión o correcciones. La
coordinación, las reuniones o las incidencias pueden trasladar tareas a otra
semana, sin ampliar el alcance para compensarlo.

## 1. Preparación reproducible

- [ ] 1.1 Registrar versiones disponibles de Python, Flutter/Dart y Docker Compose, sin actualizarlas globalmente, y verificar que `python --version`, `flutter --version` y `docker compose version` coinciden con los prerrequisitos documentados (estimación: 45 min)
- [ ] 1.2 Crear únicamente la estructura `apps/api`, `apps/client` y los auxiliares de infraestructura necesarios, y verificar que no existan módulos, pantallas ni tablas del dominio (estimación: 60 min)
- [ ] 1.3 Crear `apps/api/.venv`, definir y fijar dependencias compatibles en `apps/api/requirements.txt`, `apps/api/requirements-dev.txt`, `apps/client/pubspec.yaml` y su lockfile, e instalar Python solo mediante el intérprete del entorno local; verificar desde `apps/api` con `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt` en Windows, sin exigir `Activate.ps1` ni instalar dependencias globalmente, y verificar `flutter pub get` desde `apps/client` (estimación: 75 min)

## 2. Configuración y health de la API

- [ ] 2.1 Implementar el objeto único de configuración, `.env.example` inocuo e ignores locales, y verificar mediante tests que valores válidos cargan y valores ausentes o inválidos detienen el arranque sin filtrar secretos (estimación: 75 min)
- [ ] 2.2 Crear la aplicación FastAPI mínima y `GET /health/live`, y verificar con test HTTP que responde 200 y `{"status":"ok"}` sin consultar PostgreSQL (estimación: 60 min)
- [ ] 2.3 Configurar el motor SQLAlchemy síncrono y `GET /health/ready` con timeout y error sanitizado, y verificar con tests que una consulta exitosa devuelve 200/`ready` y un fallo devuelve 503/`not_ready` (estimación: 90 min)
- [ ] 2.4 Añadir CORS local configurable y manejo de logs/errores sin datos sensibles, y verificar con tests de configuración/origen y revisión de salidas que no aparece la URL completa de base de datos (estimación: 75 min)
- [ ] 2.5 Completar pruebas de API para configuración inválida, timeout y arranque de FastAPI con PostgreSQL no disponible: el proceso HTTP inicia, live responde 200, ready responde 503 y ready se recupera a 200 tras volver la BD sin reiniciar obligatoriamente la API; verificar que `pytest` pasa sin requerir servicios institucionales (estimación: 90 min)

## 3. PostgreSQL, Compose y Alembic

- [ ] 3.1 Crear el contenedor reproducible de la API con sus versiones fijadas, y verificar que su build termina correctamente y arranca con la configuración de desarrollo documentada (estimación: 75 min)
- [ ] 3.2 Declarar servicios `api` y `db`, health checks, red y volumen local en Compose; exigir variables obligatorias con validación equivalente a `${VARIABLE:?mensaje}` y valores de ejemplo inocuos, sin credenciales reales; evitar que esperar `db` healthy bloquee indefinidamente el inicio HTTP de `api`; y verificar con `docker compose config`, arranque sano y arranque de API con BD no disponible (estimación: 90 min)
- [ ] 3.3 Configurar Alembic y una revisión base vacía, y verificar dos ejecuciones de `alembic upgrade head` sobre PostgreSQL limpio, `alembic current` en head y ausencia de tablas de dominio (estimación: 90 min)
- [ ] 3.4 Verificar el recorrido real deteniendo y recuperando `db`: live permanece en 200, ready cambia a 503 dentro del timeout y vuelve a 200 después de la recuperación; guardar comandos y resultados para la guía (estimación: 90 min)

## 4. Cliente Flutter web

- [ ] 4.1 Generar el cliente Flutter web mínimo sin funciones de dominio y leer `API_BASE_URL` mediante `--dart-define`; verificar que `flutter analyze` acepta la configuración y que un valor ausente o inválido produce un estado visible de error de configuración, sin simular conexión ni solicitar una URL pública por defecto (estimación: 90 min)
- [ ] 4.2 Implementar un servicio pequeño que solicite y valide `/health/ready`, y verificar con tests unitarios éxito, timeout, no-2xx, cuerpo inválido y error de red (estimación: 60 min)
- [ ] 4.3 Implementar la pantalla con estados comprobando, conectado, error y reintento, y verificar mediante widget tests el texto/acción y las transiciones sin respuestas hardcodeadas en código de aplicación (estimación: 90 min)
- [ ] 4.4 Probar que reintento crea una solicitud nueva y puede pasar de error a conectado, y verificar que `flutter test` y `flutter analyze` terminan correctamente (estimación: 90 min)
- [ ] 4.5 Ejecutar Flutter web contra la API y PostgreSQL reales de Compose y luego contra una URL o servicio no disponible, y registrar evidencia de éxito, error visible y recuperación (estimación: 60 min)

## 5. Integración continua

- [ ] 5.1 Crear el job de API con instalación fijada, análisis, `pytest` y `alembic upgrade head` sobre PostgreSQL limpio, y verificar que el workflow usa los mismos comandos locales y falla si uno devuelve error (estimación: 90 min)
- [ ] 5.2 Crear el job Flutter con versión documentada, `flutter pub get`, `flutter analyze` y `flutter test`, y verificar sintaxis/rutas del workflow y ejecución local de todos sus comandos (estimación: 75 min)

## 6. Guía, revisión y transferencia

- [ ] 6.1 Ampliar README con prerrequisitos, configuración, build/arranque/parada, migración, URLs health, Flutter y comandos de prueba, y verificar cada comando desde el estado documentado (estimación: 90 min)
- [ ] 6.2 Documentar diagnóstico de configuración inválida, BD caída y cliente sin conexión, además del borrado explícito y seguro del volumen solo para desarrollo; verificar que no se sugiera borrar datos o usar fixtures en producción (estimación: 75 min)
- [ ] 6.3 Validación humana: pedir a un segundo integrante real que reproduzca desde un clon limpio API/BD/migración/cliente/pruebas, registrar el resultado y corregir cualquier paso que requiera conocimiento oral; Codex SHALL dejar esta tarea pendiente hasta recibir esa evidencia, sin simularla ni marcarla como completada (estimación: 90 min)
- [ ] 6.4 Ejecutar `openspec.cmd validate bootstrap-willakuy --type change --strict --no-interactive`, `git diff --check`, pruebas de ambos toolchains y revisión de alcance/secretos; corregir hallazgos y dejar evidencia sin hacer commit, push ni despliegue (estimación: 75 min)
