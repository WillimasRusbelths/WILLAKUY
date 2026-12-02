# Evidencia publica del piloto Render - Tarea 1.8

Responsable: Jhonatan Conde Taquiri.
Fechas de verificacion: 2026-12-01 y 2026-12-02.
Estado: infraestructura verificada, pendiente de revision conjunta.

## 1. Servicios publicados

- Backend: https://willakuy-api.onrender.com
- Frontend: https://willakuy-web.onrender.com
- Base de datos: willakuy-db.
- PostgreSQL 16, region Oregon, plan Free.
- Expiracion de PostgreSQL: 2026-12-28.

## 2. Revisiones desplegadas

Backend:
008a51ff7af51cb245844d22d8d1164dec813ca3

Frontend:
02c5b5c4f741b76c02a2e68b55f3c614b7e7485a

Ambos servicios finalizaron su despliegue en estado Live.

## 3. Configuracion verificada

- RAG_CORPUS: piloto.
- WILLAKUY_LLM_ENABLED: true.
- WILLAKUY_RAG_FACTORY:
  willakuy_rag.recuperacion_sql:crear_retriever
- API_BASE_URL: https://willakuy-web.onrender.com
- Perfil SQL sin necesidad de modelos E5 locales.
- Secretos configurados fuera del repositorio.

## 4. Migraciones

El arranque de la API completo las migraciones.

Se verifico directamente en PostgreSQL mediante psql:

SELECT version_num FROM alembic_version;

Resultado: 0006_avisos_publicacion.

Conexion externa mediante SSL comprobada.

## 5. Proxy web

Regla Rewrite configurada en Render:

Origen: /api/v1/*
Destino: https://willakuy-api.onrender.com/api/v1/*

Flutter fue recompilado con el origen web.

Chrome DevTools confirmo:

- Request URL:
  https://willakuy-web.onrender.com/api/v1/documentos/responder
- Metodo: POST.
- Estado: HTTP 200.
- Content-Type: application/json.

## 6. Pruebas publicas

| Prueba | Resultado |
| --- | --- |
| Salud mediante proxy | HTTP 200 |
| Consulta documental POST | HTTP 200 |
| Registro de instalacion | HTTP 201 |
| Cookie HttpOnly | True |
| Cookie Secure | True |
| Cookie SameSite=Strict | True |
| Avisos sin sesion | HTTP 401 |
| Avisos con sesion | HTTP 200 |
| Preflight CORS permitido | HTTP 200 |

Origen CORS permitido:
https://willakuy-web.onrender.com

La consulta documental devolvio sin_evidencia antes de
la carga del corpus PN12.

## 7. Coordinacion del equipo

- Henry: cargador documental preparado en el PR #88.
- Juanjo: acceso a PostgreSQL coordinado por privado.
- Juanjo: responsable de ejecutar la carga documental.
- Elio: responsable de la aceptacion y de la tarea 1.9.

## 8. Validacion del corpus PN12 - 2026-12-02

Se verifico desde el proxy web publico:

GET /api/v1/publicaciones

Resultado: total = 4.

- pn12-cronograma.
- pn12-resolucion.
- pn12-plazas.
- pn12-fe-erratas.

GET /api/v1/publicaciones/pn12-cronograma

Resultado: la propiedad relacionadas contiene
pn12-fe-erratas.

POST /api/v1/documentos/responder

Consulta: Cual es la fecha vigente de adjudicacion
de la convocatoria DEMO-2027-001?

Resultados:

| Indicador | Resultado |
| --- | --- |
| Estado | respondida |
| Fecha corregida | 18 de enero de 2027 |
| Cita | F3 |
| Documento | pn12-fe-erratas |
| Pagina | 1 |

Fuente:
https://willakuy-web.onrender.com/fixtures/piloto-nube-12/fe-erratas.pdf

Se confirma la recuperacion documental y la
generacion de respuestas con citas en Render.

Se observaron caracteres mal interpretados en
PowerShell. Queda por comprobar su visualizacion
en la interfaz web.

## 9. Rotacion de credenciales - 2026-12-02

- Credencial anterior revocada.
- Nueva conexion interna configurada en Render.
- Backend desplegado correctamente.
- Conexion externa con SSL verificada.
- Migracion 0006_avisos_publicacion confirmada.
- Nuevo acceso entregado a Juanjo por canal privado.
- Catalogo publico y proxy web operativos.

No se registran contrasenas ni URLs de conexion
con credenciales en esta evidencia.

## 10. Alcance y pendientes

La evidencia acredita el despliegue publico,
las migraciones, el proxy, las sesiones,
la carga del corpus PN12 y una respuesta
documental correcta con citas.

Pendientes:

- Verificar rechazo CORS de un origen no autorizado.
- Verificar recuperacion tras inactividad.
- Coordinar prueba de deduplicacion de avisos
  en Render con Juanjo y Williams.
- Revision conjunta del checklist general.

Auto-Deploy del backend permanece desactivado
por el despliegue de un commit especifico.

La aceptacion de los 18 casos y el cierre de
la tarea 1.9 permanecen bajo responsabilidad
de Elio.
