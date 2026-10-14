# Evidencia de comprobaciones de S1-01

Base remota: `60932b47dcd34070528b2f980fd52e89306d7667`.
Entorno usado: Python 3.12.14; pypdf 6.10.0. Fecha: 2026-10-14 UTC.
Revisión humana de Henry: pendiente. No son resultados institucionales.

| Comando o comprobación | Resultado observado |
|---|---|
| Extracción PDF con `pypdf.PdfReader` y SHA-256 | 3 páginas; `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`; texto coincide con `api.json` |
| `python -m unittest discover -s tecnologia/rag/tests/evaluation -p 'test_*.py' -v` | 30 tests pasan; salida 0; detalle en `unittest-evaluador.txt` |
| `python -m unittest discover -s tecnologia/infra/dev -p 'test_*.py' -v` | Los 4 tests existentes del mock pasan; salida 0 |
| CLI con `doubles:referencia`, `--modo doble` | 18 casos; 0 incidencias; salida 0; `doble-referencia.json/.md` |
| CLI con `doubles:vacio`, `--modo doble --corpus-estado vacio` | 18 consultas vacías correctas; salida 0; `doble-vacio.json/.md` |
| CLI con `doubles:fallos`, `--modo doble` | 16 casos con incidencias detectadas; salida 1 esperada; `doble-fallos.json/.md` |
| Búsqueda local del paquete `willakuy_rag` mediante `importlib.util.find_spec` | No instalado (`None`); rama de Henry sin implementación en el commit revisado |
| `openspec validate --all --strict --no-interactive` | No ejecutable: `openspec: command not found` (127); no se declara validación OpenSpec aprobada |
| Flutter del cliente Williams | No reejecutado; ejecutable no disponible. Se realizó revisión estática de archivos del commit `5ecd7f9` |

Los comandos completos del evaluador están en el README y en
`comando_argumentos` de cada JSON. Los porcentajes del doble oracular verifican
cálculo y detección de errores; no acreditan calidad del buscador real.

Antes de integrar, el equipo ejecuta OpenSpec 1.14.1, las pruebas del evaluador
y las comprobaciones que correspondan al entorno integrado. CI remota no se
presenta como ejecutada por estas comprobaciones locales.
