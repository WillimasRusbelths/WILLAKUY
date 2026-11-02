# Ejecución Sprint 3 — Evidencia de infraestructura (E4)

## I1. Aceptación del servidor y modelo local de generación

### Servidor y modelo
| Elemento | Valor |
|---|---|
| Servidor | Ollama 0.40.13 (instalación local de Windows) |
| Modelo | `qwen2.5:1.5b-instruct-q4_K_M` |
| Digest completo | `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b` |
| Tamaño en disco | 986 061 892 bytes |
| Origen | Descarga explícita con `ollama pull`; no se versionan pesos en el repositorio |
| Equipo | AMD Ryzen 7 5800H (8 núcleos, 16 hilos), 15,4 GB de RAM |

El digest y la versión son los observados en este equipo. La fijación oficial del perfil
(licencia, plantilla, digests de artefactos) corresponde a H1 y no queda sustituida por esta tabla.

### Preparación del modelo
- El primer `ollama pull` falló al 59 % por un error de DNS ("no such host") hacia el almacenamiento del registro.
- Se repitió el mismo comando y la descarga terminó con el digest verificado.
- Ese tiempo de descarga no se midió. El script nuevo lo mide cuando se usa `--descargar`.
- Los pesos quedan fuera del repositorio y no se exponen a Internet.

### Parámetros de referencia del diseño (D1) y soporte efectivo
Se usa `POST /api/chat` con `stream: false` y salida estructurada (esquema JSON).

| Parámetro | Solicitado | Resultado observado |
|---|---|---|
| Temperatura | 0 | Aceptada sin error |
| Seed | 42 | Aceptada sin error; ver "Repetibilidad" |
| Contexto (`num_ctx`) | 8192 | Efectivo: `/api/ps` informa `context_length` 8192 |
| Salida máxima (`num_predict`) | 256 | Ninguna consulta quedó truncada |

Recursos con el modelo cargado: 1 367 059 988 bytes en memoria, todos en GPU (`size_vram` igual a `size`).

### Mediciones reales (script `preparar_ollama.py`, equipo E4)
| Ejecución | Consulta | Total | Carga del modelo | Tokens | Tokens/s |
|---|---|---|---|---|---|
| 1 (arranque en frío) | primera | 5,67 s | 4,95 s | 78 | 137,4 |
| 1 (arranque en frío) | segunda | 0,80 s | 0,00 s | 113 | 151,8 |
| 2 (modelo caliente) | primera | 1,81 s | 0,00 s | 113 | 125,2 |
| 2 (modelo caliente) | segunda | 0,81 s | 0,02 s | 113 | 151,7 |

La preparación (carga del modelo) y la latencia de respuesta se reportan por separado.
Los tiempos son de este equipo y no son una promesa de rendimiento para otros.

### Salud y exposición de red
- Salud: `GET /api/version` y `GET /api/tags` responden; el modelo aparece con el digest esperado.
- Red: `netstat` muestra escucha solo en `127.0.0.1:11434`; el script rechaza cualquier URL que no sea local.

### Repetibilidad
Con temperatura 0 y seed 42, en la ejecución 1 la primera consulta (la que cargó el modelo) produjo un
texto distinto de las tres siguientes, que fueron idénticas entre sí. Es una sola observación con un
arranque en frío: no se conoce la causa ni se generaliza. Consecuencia: H3 y EL2 no deben suponer que
la primera respuesta tras cargar el modelo se repite; deben registrar cada ejecución y no compararla
contra una salida fija.

### Límites observados
- Sin fragmentos documentales el modelo inventa: en una prueba preliminar definió RAG como
  "Recurrent Neural Machine Translation". La respuesta final debe apoyarse solo en fragmentos recuperados
  y mostrar citas verificables.
- Una salida mostró un defecto de texto ("quese" sin espacio). La calidad en español no queda
  demostrada por esta evidencia; la evalúa EL2.

### Pruebas preliminares (no son las de referencia)
Antes del script se probó `POST /api/generate` con contexto 2048, temperatura 0,1 y salida máxima 120:
respuesta "Hola!" en 7 s con carga inicial y 0,7 s con el modelo cargado (77 tokens, 100 % GPU).
Sirvieron para comprobar que el servidor responde; no usan los parámetros del diseño.

### Cómo reproducir
Con el entorno del proyecto activo (`uv sync --locked --all-packages --group acceptance`):

    python -m tecnologia.infra.llm.preparar_ollama
    python -m tecnologia.infra.llm.preparar_ollama --digest-esperado <digest completo>
    python -m tecnologia.infra.llm.preparar_ollama --descargar

- Sin `--descargar` solo verifica; si el modelo falta, falla y pide prepararlo explícitamente.
- `--descargar` prepara el modelo y mide ese tiempo aparte. Ninguna solicitud de WILLAKUY descarga modelos.
- La evidencia se escribe en `.artifacts/s3/aceptacion/llm-i1.json` (ignorado por git).

### Pendiente
- Contrastar este digest con el perfil que fije H1 y fijar la identidad final del servidor.
- Medir el tiempo de preparación (descarga) la próxima vez que se prepare el modelo con `--descargar`.