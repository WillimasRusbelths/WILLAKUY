# Ejecución Sprint 3 — Evidencia de infraestructura (E4)

## I1. Aceptación del servidor y modelo local de generación

### Servidor y modelo
| Elemento | Valor |
|---|---|
| Servidor | Ollama 0.40.13 (instalación local de Windows) |
| Modelo | `qwen2.5:1.5b-instruct-q4_K_M` |
| ID (digest corto) | `65ec06548149` |
| Tamaño en disco | 986 MB |
| Origen | Descarga explícita con `ollama pull` (no se versionan pesos en el repositorio) |

### Preparación del modelo
- El primer `ollama pull` falló al 59 % por un error de DNS ("no such host") hacia el almacenamiento del registro.
- Se reintentó el mismo comando y la descarga terminó con verificación de digest correcta.
- Los pesos quedan fuera del repositorio y no se exponen a Internet.

### Parámetros fijados
| Parámetro | Valor |
|---|---|
| Contexto (`num_ctx`) | 2048 |
| Temperatura | 0.1 |
| Límite de salida (`num_predict`) | 120 (prueba de aceptación) |

### Mediciones reales (equipo del integrante E4)
| Prueba | Resultado |
|---|---|
| Salud: respuesta a "Responde solo con la palabra: hola" (carga inicial del modelo) | "Hola!" en 7 s |
| Consulta técnica nativa con modelo ya cargado | 0.7 s, 77 tokens generados |
| Recursos (`ollama ps`) | 1.1 GB en memoria, 100 % GPU, contexto 2048 |
| Exposición de red (`netstat -ano`) | Escucha solo en `127.0.0.1:11434` |

Los tiempos son de este equipo y no son una promesa de rendimiento para otros equipos.

### Límite observado
Ante una pregunta sin contexto, el modelo respondió con un dato incorrecto (definió RAG como "Recurrent Neural Machine Translation"). Un modelo de 1.5B inventa cuando no recibe fragmentos documentales. Por eso la respuesta final debe apoyarse solo en los fragmentos recuperados y mostrar citas verificables.

### Pendiente
- Fijar identidad final del servidor y digest completo cuando exista el perfil de H1.