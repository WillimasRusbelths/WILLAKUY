# Evidencia de proveedores — piloto nube, tarea 1.3

Fecha: 2026-11-27 (America/Lima).
Responsable: Jhonathan — Jhonatan Conde Taquiri.
Estado: evidencia preparada para revisión; OCR gratuito bloqueado.

## Render

- Cuenta Hobby sin tarjeta; cargos acumulados del mes: USD 0.
- Incluye 750 horas de instancia gratuita, 5 GB de transferencia y
  500 minutos de pipeline; consumo observado: cero.
- Web Service permite seleccionar Docker y Free:
  USD 0/mes, 0.1 CPU y 512 MB RAM.
- La pantalla indica suspensión por inactividad y ausencia de SSH,
  escalado, trabajos puntuales y discos persistentes.
- PostgreSQL Free: 0.1 CPU, 256 MB RAM y 1 GB de almacenamiento.
- La base gratuita expira 30 días después de su creación.
- No se creó la base: aún no existe una fecha efectiva de expiración.
- El operador indicó seleccionar PostgreSQL 16; falta evidencia de
  esa selección y verificar vector para el historial de migraciones.
- Static Site: formulario accesible con el repositorio WILLAKUY.
  No se compiló ni publicó el cliente.
- No se crearon servicios ni se modificó polleria-lena-carbon.

## Groq

Plan Free observado. Clave del piloto conservada fuera del repositorio.
Modelo: openai/gpt-oss-20b.

| Límite observado | Valor |
|---|---|
| Solicitudes por minuto | 30 |
| Solicitudes por día | 1000 |
| Tokens por minuto | 8000 |
| Tokens por día | 200000 |

Prueba autenticada realizada desde PowerShell:
GET https://api.groq.com/openai/v1/models

Resultado:
- Conexion: correcta.
- Modelo disponible: openai/gpt-oss-20b.

Esto verifica autenticación y listado del modelo.
Generación, JSON estricto y citas quedan pendientes de la tarea 1.6.
Vencimiento efectivo de la clave: pendiente de confirmar.

## Mistral: bloqueo reproducible

La cuenta muestra Free. En Suscripción, el apartado API requiere
activar pay-as-you-go para usar la API en ese plan. No se activó.

La asignación de USD 10 corresponde a Vibe & Studio; no acredita
crédito gratuito de OCR por API.

Límites mostrados: 625 páginas OCR/minuto y 100 MB por documento.
Estos valores no prueban gratuidad ni acceso a mistral-ocr-2512.

Reproducción:
1. Acceder a la administración de Mistral con la cuenta del operador.
2. Abrir Suscripción y comprobar Free.
3. Leer el requisito de activar API pay-as-you-go.
4. Conservar la facturación desactivada.

No se creó una clave ni se ejecutó OCR. No se atribuye un error HTTP.
Acceso real a OCR 3 y cuota gratuita utilizable: no validados.
El ensayo real requiere resolver este bloqueo con el equipo.

## Respaldo y vencimiento

Responsable operativo: Jhonathan, encargado de infraestructura y 3.4.
Al crear la base se registrará vencimiento, ubicación autorizada del
respaldo, última copia y resultado de restauración antes de la demo.
No se realizó respaldo ni restauración de una base de nube en esta tarea.

## Continuidad y pendientes

Pueden continuar contratos, fixtures sintéticas, pruebas aisladas de
adaptadores, búsqueda SQL y frontend.

La tarea 1.8 depende de 1.3, 1.5 y 1.7; generación depende de 1.6.
El Compose inspeccionado en origin/main monta E5 local en /models;
no demuestra el perfil de nube sin modelos locales.

Antes de publicar se verificarán PORT, migraciones controladas,
SQL, CORS, API_BASE_URL y salud desde las URL desplegadas.
No se habilitó facturación ni se envió corpus institucional.

## Evidencia y revisión

Fuentes: pantallas de las cuentas y salida de PowerShell compartidas
por el operador el 2026-11-27. Capturas no incorporadas al repositorio.
Los valores corresponden a esas cuentas y fecha, no son garantías
permanentes de los proveedores.

Plan consultado: origin/codex/piloto-nube-documentos-escaneados,
openspec/changes/piloto-nube-documentos-escaneados/tasks.md.

No se incluyen credenciales. Esta evidencia no acredita aprobación,
integración ni cierre. Elio coordina la actualización del checklist
después de contrastar la entrega.
