# Design

## Context

El repositorio contiene únicamente README, configuración OpenSpec y documentación
de alcance; no hay código, manifiestos ni convenciones técnicas que preservar. Ver
`proposal.md` para la motivación y `specs/arranque-reproducible/spec.md` para el
contrato observable.

El equipo trabaja con tiempo parcial y necesita que otra persona reproduzca el
entorno. La solución debe tolerar el desarrollo local sin servicios de DREA,
credenciales Firebase ni proveedor LLM. La política de PowerShell de este equipo
puede requerir `openspec.cmd`, pero no condiciona el runtime del producto.

## Goals / Non-Goals

**Goals:**

- Crear un recorrido técnico pequeño de cliente → API → PostgreSQL con fallos
  observables y pruebas automatizables.
- Dejar toolchains, versiones compatibles, configuración y comandos explícitos en
  el repositorio sin modificar instalaciones globales.
- Establecer la mínima separación que el monolito modular podrá ampliar sin crear
  módulos vacíos.
- Hacer equivalentes, dentro de lo razonable, la verificación local y la de CI.

**Non-Goals:**

- Diseñar o migrar el modelo de convocatorias y oportunidades.
- Añadir identidad, autorización, datos institucionales, panel administrativo o
  búsqueda.
- Preparar abstracciones para LLM, mensajería, caché, vectores o microservicios.
- Desplegar el piloto, configurar DNS/HTTPS, respaldos reales o secretos externos.

## Decisions

### 1. Estructura mínima del repositorio

Se usarán `apps/api/` para Python/FastAPI, `apps/client/` para Flutter, `infra/`
solo si Compose necesita archivos auxiliares, y `docs/` para operación y ADR. No
se crearán paquetes de dominio hasta su cambio correspondiente. Esta disposición
mantiene cerca cada toolchain y coincide con la estructura recomendada en la base.

Alternativa: colocar API y cliente en la raíz. Se descarta porque mezcla dos
ecosistemas y hace menos claros sus comandos, cachés y límites.

### 2. Configuración explícita y fail-fast

La API tendrá un único objeto de configuración validado al iniciar. Como mínimo
identificará entorno, host/puerto, URL de PostgreSQL y orígenes CORS locales. El
repositorio rastreará `.env.example`, ignorará `.env` y documentará cómo pasar los
valores; los valores de desarrollo no se reutilizan como secretos de piloto.
Una configuración ausente o inválida detendrá el proceso antes de servir tráfico;
una configuración válida cuyo PostgreSQL esté indisponible no impedirá iniciar los
endpoints de health.

El cliente recibirá `API_BASE_URL` mediante `--dart-define`. No habrá fallback a
una API pública ni respuesta simulada. Las pruebas podrán sustituir el transporte
dentro del proceso de test, nunca mediante un modo productivo.

Alternativa: constantes por ambiente compiladas en código. Se descarta porque
obliga a editar fuentes y aumenta el riesgo de versionar URLs o secretos.

### 3. Contratos de health separados

`/health/live` será una ruta sin dependencias externas y devolverá el contrato
mínimo estable. `/health/ready` ejecutará una consulta trivial a PostgreSQL con
timeout corto y traducirá fallos operativos a 503 sanitizado. La excepción completa
puede registrarse de forma segura para desarrollo, pero la respuesta no incluirá
host, usuario ni cadena de conexión.

El cliente consultará readiness, no liveness: “conectado” significa que el recorrido
API–BD está operativo. Cualquier timeout, no-2xx o JSON inesperado produce el mismo
estado visible de error y permite una solicitud nueva.

Alternativa: un solo `/health`. Se descarta porque un orquestador y una persona
necesitan distinguir proceso caído de dependencia no disponible.

### 4. SQLAlchemy y Alembic sin modelo especulativo

La API usará el motor síncrono de SQLAlchemy y el driver PostgreSQL mantenido que
sea compatible con las versiones fijadas. Crear el engine no abrirá
obligatoriamente una conexión durante el inicio de FastAPI: la conexión y consulta
real se comprobarán en readiness con un timeout acotado. Así, una configuración
inválida falla al iniciar, pero PostgreSQL caído permite levantar HTTP, responder
live=200 y ready=503, y recuperarse después sin reiniciar obligatoriamente la API.
Alembic compartirá la construcción de URL sin imprimirla y tendrá una revisión
inicial vacía que solo establece el punto de partida.

Las versiones efectivamente disponibles se comprobarán antes de generar los
manifiestos. La API usará `requirements.txt` y `requirements-dev.txt` con versiones
fijadas dentro de `apps/api/.venv`; no se instalarán dependencias Python
globalmente. En Windows, la guía usará directamente
`.venv\Scripts\python.exe` sin depender de `Activate.ps1`. Flutter conservará
`pubspec.yaml` y `pubspec.lock`. No se actualizará Python, Flutter, Docker ni
OpenSpec globalmente para satisfacer una preferencia.

Alternativa: crear ya tablas de institución o usuario. Se descarta porque sus
reglas pertenecen al siguiente cambio y una tabla “provisional” sería deuda de
migración sin valor para health.

### 5. Compose cubre API y PostgreSQL

La definición Compose tendrá servicios `api` y `db`, una red privada por defecto,
health check de PostgreSQL, volumen local nombrado y puertos de desarrollo
documentados. El health check de `db` será observable, pero no se usará como una
condición que impida indefinidamente crear o iniciar `api`; el orden de arranque no
convierte la salud de PostgreSQL en prerrequisito del proceso HTTP. La API podrá
levantarse también fuera del contenedor para pruebas y depuración. Iniciar `api`
con `db` no disponible permitirá probar live=200 y ready=503; al recuperar `db`,
ready deberá pasar a 200 sin reiniciar obligatoriamente la API.

Alternativa: contenerizar solo PostgreSQL. Es más simple, pero deja sin verificar
el arranque reproducible de la API que exige la base de 13 semanas.

### 6. Pantalla Flutter como máquina de estados pequeña

La pantalla inicial tendrá cuatro estados: comprobando, conectado, error y nuevo
intento. Un servicio concreto encapsulará la solicitud y validación del contrato;
el widget no hará parsing HTTP directo. Se probarán transiciones con transporte
controlado y habrá al menos una comprobación manual contra la API real.

No se añadirán navegación, gestión de estado global, tema de producto ni paquetes
de dominio. Esas decisiones se toman cuando exista más de una función real.

Alternativa: una etiqueta estática o fixture. Se descarta porque no demuestra
integración y podría ocultar una URL/CORS incorrectos.

### 7. CI pequeña con los mismos comandos locales

GitHub Actions ejecutará jobs de API y Flutter en paralelo cuando sea posible. El
job de API instalará dependencias fijadas, analizará/probará el código y aplicará
Alembic a un PostgreSQL limpio de servicio. El job Flutter ejecutará análisis y
tests con la versión documentada. Compose se validará al menos con `docker compose
config`; el arranque cruzado completo seguirá siendo una verificación documentada
de R1 si el runner no ofrece una ejecución estable del navegador.

Alternativa: una única tarea CI secuencial. Se descarta porque acopla toolchains y
retrasa feedback sin simplificar los comandos del equipo.

## Risks / Trade-offs

- **Versiones locales incompatibles** → comprobar toolchains primero, fijar las
  versiones usadas y reportar una ausencia sin actualizar globalmente.
- **Compose oculta o bloquea el caso de BD caída durante el arranque** → no hacer
  que `service_healthy` sea una barrera indefinida para `api`; iniciar HTTP con
  `db` no disponible y probar live=200, ready=503 y recuperación posterior.
- **CORS o URL distinta entre host y contenedores** → documentar URL de navegador y
  URL interna por separado y probar desde Flutter web real.
- **Health provoca carga o se queda bloqueado** → consulta mínima, timeout corto y
  sin reintentos automáticos dentro del endpoint.
- **La CI consume demasiado de la semana** → limitarla a análisis, tests y migración
  base; despliegue, rendimiento y matrices multiplataforma quedan para otros cambios.
- **Una revisión Alembic vacía parece trabajo sin valor** → conservarla porque fija
  el flujo verificable y evita que el primer modelo mezcle bootstrap con dominio.

## Migration Plan

1. Crear estructura y manifiestos con versiones verificadas.
2. Añadir configuración, API, motor, health y pruebas.
3. Añadir Compose y aplicar la revisión base en PostgreSQL limpio.
4. Crear el cliente y validar sus estados contra API real y fallida.
5. Añadir CI y ejecutar la reproducción cruzada documentada.

No existe despliegue ni base productiva que migrar. Para revertir durante R1 se
detienen los servicios y se elimina solo el volumen local nombrado mediante el
procedimiento explícito de desarrollo; no se automatizará borrado de datos.

## Open Questions

- Los números exactos de Python, Flutter y dependencias se registrarán tras leer
  los toolchains presentes al iniciar la implementación. Elegir una versión
  compatible no cambia el contrato ni permite una actualización global.
- Los puertos locales podrán ajustarse si ya están ocupados, siempre que el ejemplo
  y la guía conserven una única configuración coherente.
