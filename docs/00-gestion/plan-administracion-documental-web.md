# Plan del módulo administrativo documental

Fecha de revisión: 2026-12-01. Preparado por Codex a petición de Williams.
Estado: propuesta de planificación, sin implementación ni aprobación conjunta.

## Resultado de la revisión

Sí es posible repartir trabajo independiente, pero el cierre del módulo depende
de reconciliar las ramas, habilitar Google/OCR, elegir almacenamiento autorizado y
comprobar publicación, privacidad y respaldo. No basta añadir pantallas al cliente.

Se revisaron reglas raíz, constitución, alcance, OpenSpec, metadatos de #60–#81,
parches de #60/#64/#75/#78/#80/#81 y #76, contratos públicos, recuperación SQL,
catálogo, triggers y documentación de operación. No se afirma auditoría de seguridad
completa ni acceso a cuentas externas, secretos o contenido actual de producción.
La comprobación se hizo con el conector GitHub; el ejecutor local no estaba disponible.

## Inventario de PR del piloto

| PR | Entrega | Estado observado | Head |
| --- | --- | --- | --- |
| [#60](https://github.com/WillimasRusbelths/WILLAKUY/pull/60) | docs(openspec): planificar piloto en la nube con documentos escaneados | Abierto | `3812444` |
| [#61](https://github.com/WillimasRusbelths/WILLAKUY/pull/61) | docs(backend): contrato documental y OCR del piloto en la nube | Abierto | `ffda5b5` |
| [#62](https://github.com/WillimasRusbelths/WILLAKUY/pull/62) | feat(flutter): portada y consulta adaptable del piloto (Williams 1.7) | Abierto | `b557103` |
| [#63](https://github.com/WillimasRusbelths/WILLAKUY/pull/63) | feat(documentos): recuperación documental en PostgreSQL (Juanjo 1.5) | Abierto | `0944c87` |
| [#64](https://github.com/WillimasRusbelths/WILLAKUY/pull/64) | feat(ocr): implementar Mistral OCR por página (Henry 1.4) | Abierto, borrador | `93522a3` |
| [#65](https://github.com/WillimasRusbelths/WILLAKUY/pull/65) | feat(rag): conectar Groq con citas verificadas (Henry 1.6) | Abierto, borrador | `89647d7` |
| [#66](https://github.com/WillimasRusbelths/WILLAKUY/pull/66) | test(rag): escaneos sintéticos y referencias del piloto (Elio 1.2) | Integrado | `71f17d8` |
| [#67](https://github.com/WillimasRusbelths/WILLAKUY/pull/67) | feat(flutter): catálogo HTTP y fichas verificadas (Williams 2.2) | Abierto | `addb62f` |
| [#68](https://github.com/WillimasRusbelths/WILLAKUY/pull/68) | feat(android): preparar cliente Flutter y HTTPS (Williams 2.3) | Abierto, borrador | `916024d` |
| [#69](https://github.com/WillimasRusbelths/WILLAKUY/pull/69) | docs(api): contrato del catálogo de publicaciones (Juanjo 2.1) | Abierto | `4297690` |
| [#70](https://github.com/WillimasRusbelths/WILLAKUY/pull/70) | feat(catálogo): implementar API de publicaciones y fichas (Juanjo 2.1) | Abierto | `1d5f07b` |
| [#71](https://github.com/WillimasRusbelths/WILLAKUY/pull/71) | fix(rag): recuperar evidencia para preguntas completas del piloto | Abierto | `5a0c83d` |
| [#72](https://github.com/WillimasRusbelths/WILLAKUY/pull/72) | docs(piloto): verificar proveedores gratuitos — tarea 1.3 | Abierto | `66fca37` |
| [#73](https://github.com/WillimasRusbelths/WILLAKUY/pull/73) | chore(infra): preparar Render y registrar pruebas locales  tarea 1.8 | Abierto | `d60867e` |
| [#74](https://github.com/WillimasRusbelths/WILLAKUY/pull/74) | feat(seguimientos): credencial de instalación y seguimiento idempotente (Juanjo 3.1) | Abierto | `b48cfa6` |
| [#75](https://github.com/WillimasRusbelths/WILLAKUY/pull/75) | feat(avisos): registrar eventos al publicar y exponer avisos (Juanjo 3.2) | Abierto | `f02f503` |
| [#76](https://github.com/WillimasRusbelths/WILLAKUY/pull/76) | chore(piloto): integrar SQL, Flutter y Groq para desplegar en Render | Abierto | `02c5b5c` |
| [#77](https://github.com/WillimasRusbelths/WILLAKUY/pull/77) | ci(android): automatizar APK firmado del piloto y documentar instalación | Abierto | `23b5e5d` |
| [#78](https://github.com/WillimasRusbelths/WILLAKUY/pull/78) | test(infra): verificar respaldo y restauracion del piloto 3.4 | Abierto | `07916e9` |
| [#79](https://github.com/WillimasRusbelths/WILLAKUY/pull/79) | feat(flutter): unificar Plazas con el diseño del piloto y mostrar fechas legibles | Abierto | `25f9de4` |
| [#80](https://github.com/WillimasRusbelths/WILLAKUY/pull/80) | chore(piloto): preparar despliegue de seguimientos y avisos en Render | Abierto | `7295be0` |
| [#81](https://github.com/WillimasRusbelths/WILLAKUY/pull/81) | feat(flutter): activar seguimientos y avisos en web y Android | Abierto | `1da11fc` |

Las entregas están repartidas en ramas apiladas. CI aprobada no equivale a merge,
despliegue actualizado, cierre humano ni prueba real de proveedores.
El PR #66 figura integrado en la rama del plan; no implica que todo el piloto esté en main.
Las instrucciones raíz/README conservan descripciones históricas; el perfil nuevo
está en #60–#81 y no debe confundirse con el anterior basado en Ollama.

## Reutilización comprobada

| Pieza | Referencia | Reutilización / límite |
| --- | --- | --- |
| Versiones SQL | #63 y #80, documento_sql_version / documento_sql_pagina | Texto, páginas, hash, revisión y versión activa; no bytes originales. |
| OCR | [#64](https://github.com/WillimasRusbelths/WILLAKUY/pull/64) | MistralOcr, modelo mistral-ocr-2512, 10 MiB/20 páginas, respuesta 2 MiB, una petición por intento. |
| Incorporación/publicación | [recuperacion_sql.py](https://github.com/WillimasRusbelths/WILLAKUY/blob/7295be0d5002d71b81c2781862797589783fe307/tecnologia/rag/src/willakuy_rag/recuperacion_sql.py) | Hash repetido reutilizable, fallos registrados, revisión por página. Su transacción debe coordinarse con catálogo. |
| Catálogo | [#70](https://github.com/WillimasRusbelths/WILLAKUY/pull/70), incluido en #80 | Metadatos, relaciones y 20 por página; fecha_publicacion es obligatoria en contrato actual. |
| Avisos | [#75](https://github.com/WillimasRusbelths/WILLAKUY/pull/75), incluido en #80 | Triggers transaccionales y deduplicación; no enviar de nuevo desde el panel. |
| Cliente | [#81](https://github.com/WillimasRusbelths/WILLAKUY/pull/81) | Tema, consulta, catálogo, Android y seguimientos. Administración será web adaptable. |
| UI adicional | [#79](https://github.com/WillimasRusbelths/WILLAKUY/pull/79) | Cambios visuales sobre #67 que deben revisarse al integrar; no asumir que #81 los incluye. |
| Operación/respaldo | [#76](https://github.com/WillimasRusbelths/WILLAKUY/pull/76), [#78](https://github.com/WillimasRusbelths/WILLAKUY/pull/78), #80 | Proxy, migraciones, respaldo SQL y copias sintéticas; falta ciclo de objetos originales del nuevo módulo. |

Los PDF sintéticos de #66 y del respaldo #78 no son corpus institucional.
La evidencia pública de #76 registra web/API, salud y CORS, pero no acredita PDF
publicado con OCR/cita. El documento de operación de #80 aún pide desplegar
seguimientos/proxy. Este informe no prueba que el servicio público siga en ese estado hoy.

## Hallazgos que condicionan el módulo

1. **Identidad distinta de la instalación.** La credencial de Seguimientos autoriza
   solo datos de una instalación, no es una cuenta del personal. Añadir Google,
   autorización por sub, sesiones y cookies distintas, CSRF y revocación.
2. **Acceso Google aún sin configurar.** Falta proyecto/client ID, orígenes,
   vinculación del primer administrador y prueba de cuenta no autorizada.
   Mantener secretos fuera de Git y no conceder permisos por email escrito.
3. **OCR real bloqueado según #72.** #64 tiene pruebas con transporte controlado.
   La extracción real queda pendiente de acceso válido. No contratar planes ni
   sustituir resultados con fixtures de producción para cerrar el módulo.
4. **Límites reales menores que la recomendación inicial del chat.** Conservar
   10 MiB y 20 páginas; no anunciar 20 MB/50 páginas sin modificar y probar el
   adaptador. Tampoco existen lotes persistentes de cinco páginas.
5. **Política de reintento.** El plan del piloto prohíbe reenvío automático tras
   timeout incierto; el adaptador hace una petición por intento. Conservar reintento
   explícito, añadir registro recuperable para no dejar pendiente_ocr indefinidamente.
6. **Originales sin almacenamiento integrado.** El pipeline recibe bytes y conserva
   fuente_url y texto, no copia durable del archivo. La tarea de proveedor y respaldo
   es nueva; Supabase es candidato, no requisito aprobado.
7. **Visibilidad de retiro.** Catálogo comprueba c.publica, pero buscar SQL comprueba
   v.activo/p.revisada sin consultar c.publica. En el nuevo escenario administrativo,
   retirar solo la ficha no basta: coordinar retiro en todos los canales y probar
   borradores/retirados en consulta y descarga.
8. **Publicación y avisos.** Psycopg del recuperador y Session del catálogo no son
   una sola transacción por llamar ambas funciones consecutivamente. Unificar la
   operación de publicación. El trigger de ficha pública de #80 ya recoge relaciones
   pendientes; el de versión exige ficha visible al activar la versión. Probar orden,
   idempotencia y rollback, sin introducir un segundo emisor de avisos.
9. **Fechas y compatibilidad.** No renombrar fecha_publicacion ni rellenarla con
   carga. Separar fechas administrativas y acordar semántica/nullable antes de
   modificar contratos; por defecto bloquear publicación sin fecha verificable.
10. **Ramas y migraciones.** #80 backend y #81 frontend no constituyen un único head.
    Coordinar secuencia posterior a 0006 y revisar #79/#77/#78. No fusionar ramas
    completas por nombre ni alterar el checklist del piloto anterior.
11. **Operación gratuita.** La documentación registra expiración de DB el 2026-12-28;
    verificar fecha efectiva y restauración. No prometer un trabajador permanente
    gratuito ni almacenamiento ilimitado. Respaldar también los nuevos originales.

## Comprobaciones de CI consultadas

- #64: [45823415774](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/45823415774), concluido success.
- #75: [46223750581](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46223750581), concluido success.
- #79: [46556870934](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46556870934), concluido success.
- #80: [46559487559](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46559487559), concluido success.
- #81: [46664121902](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46664121902) y
  [46664121937](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46664121937), concluidos success.

Son ejecuciones de los respectivos heads. No prueban el módulo administrativo,
que aún no existe, ni autorizan declarar completas sus tareas. No se repitieron
pruebas funcionales para escribir este plan.

## Reparto y entrada al trabajo

El [checklist nuevo](../../openspec/changes/administracion-documental-web/tasks.md)
define 18 tareas, 63 h orientativas con pruebas propias. Juanjo: contrato,
identidad, permisos, carga/revisión/publicación; Henry: intentos y OCR real;
Williams: acceso y cuatro recorridos de panel; Jhonathan: proveedor, objetos,
Google operativo, proxy y respaldo; Elio: matriz, aceptación y cierre coordinado.

Pueden comenzar contrato, investigación de infraestructura, componentes visuales
y matriz de aceptación. La UI utiliza dobles solo en tests/desarrollo. La carga
institucional y el cierre real esperan autorización de almacenamiento y proveedores.

No se crean aquí issues asignadas, invitaciones ni mensajes a integrantes; el reparto
queda documentado para revisión del equipo. No se habilitan cuentas reales,
contratan servicios, editan checkboxes previos ni fusionan PR a main.
