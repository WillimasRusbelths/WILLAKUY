# Evidencia de cierre S2

La ejecución completa procede del [PR #21](https://github.com/WillimasRusbelths/WILLAKUY/pull/21)
y del [run 40793128304](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40793128304).
`resumen-ci.json` distingue head, checkout de CI y merge y verifica el mismo árbol.
Los JSON/Markdown `real-*`, `resultado`, `metadata-real`, `disponibilidad-*` y
`proceso-*` son copias exactas del artefacto descargado y verificado por SHA-256.
El ZIP original se puede obtener desde ese run; su nombre histórico `evidencia-s1`
no limita las pruebas a S1: contiene la aceptación vigente de S2.

## Línea base y comparación

`origen-pr14-*` conserva sin cambios el dataset y los reportes aportados en el
[PR #14](https://github.com/WillimasRusbelths/WILLAKUY/pull/14), commit
`6d044213dc7a4307d555c5199758c2036e36b3d7`, carpeta original
`.artifacts/s2/evaluacion/real-3b3783d4b691/`. Los reportes se generaron en el
checkout `81586b683d0755fe7c9d661d543d24f6697a442d`, antes de H1/H2.
Se verificó el blob de retrieval en ese checkout: no contiene los métodos de
preparación/disponibilidad. Sus IDs, PDF, revisión y firma E5 son compatibles
con la ejecución final. Los metadatos originales que dicen «contraste pendiente»
se preservan como registro histórico, complementado por estas comparaciones.

`comparacion-pre-s2-final-*.json/.md` se generó con `comparar_reportes` del evaluador
integrado. Conserva los denominadores de los 18 casos comunes y separa RAG-019.
No atribuye el aumento de citas al motor ni promete abstención generativa.

Para repetir la comparación desde la raíz del repositorio:

```bash
uv run --no-sync python - <<'PYTHON'
import json
from pathlib import Path
from tecnologia.rag.tests.evaluation.core import comparar_reportes, markdown_comparacion
root = Path('docs/00-gestion/evidencia-s2-cierre')
for estado in ('cargado', 'vacio'):
    base = json.loads((root / f'origen-pr14-base-real-{estado}.json').read_text())
    final = json.loads((root / f'real-{estado}.json').read_text())
    comparison = comparar_reportes(base, final)
    print(markdown_comparacion(comparison))
PYTHON
```

## Alcance y reproducibilidad

Usar [la guía operativa](../arranque-s1.md) para repetir la suite y aceptación
con PostgreSQL 16/pgvector 0.8.1, modelo E5 verificado, Flutter 3.35.7 y bases
propias. Nunca usar una base institucional para las pruebas de caída.
El [acta](../cierre-s2.md) explica autores, revisión delegada, tiempos y limitaciones.
La captura revisada está en [docs/img](../../img/aceptacion-s2-documentos.png).
No se guardan pesos, secretos, bases de datos ni credenciales en esta carpeta.

## Integridad de archivos conservados

| Archivo | SHA-256 |
|---|---|
| [comparacion-pre-s2-final-cargado.json](comparacion-pre-s2-final-cargado.json) | `45a647aac5c7303b55d0bd85642c81572647e171d5d28e216093c255c8dab9fa` |
| [comparacion-pre-s2-final-cargado.md](comparacion-pre-s2-final-cargado.md) | `81c829f4cca2017ccfe7229a393acb664ee4a45e8b034c61917799a4d04a1fe1` |
| [comparacion-pre-s2-final-vacio.json](comparacion-pre-s2-final-vacio.json) | `f6a645028d4bd1eb0f2e5bc836ef9d7c96d01ef4c32dc7e3c5be689b74b2782e` |
| [comparacion-pre-s2-final-vacio.md](comparacion-pre-s2-final-vacio.md) | `f25acde845234e6f8f0923eda3c43772b2542987f64c0d03e3f774ec6d6dd53e` |
| [disponibilidad-inicial.json](disponibilidad-inicial.json) | `2e88ebeb331c0e7558b291aefceee279158ea5ad7a05abfa3581995a9a023602` |
| [disponibilidad-reinicio.json](disponibilidad-reinicio.json) | `12506e226c9ee256d14b1d799601d79e57e866884c321ae2a522f2b5754cca5a` |
| [metadata-real.json](metadata-real.json) | `b2e01ab2a837692803a83aec8367c30c8f17c08f4fea1d72c0816d7ca1c2b915` |
| [origen-pr14-base-real-cargado.json](origen-pr14-base-real-cargado.json) | `194847df89933babc6aa65a6e56693c0c484cc54f362956e42f5cc9433f44709` |
| [origen-pr14-base-real-cargado.md](origen-pr14-base-real-cargado.md) | `a735f1414d3fad3540b3a5233ca87e3c4a4a4467bdc2224298bfe642464c0dc8` |
| [origen-pr14-base-real-vacio.json](origen-pr14-base-real-vacio.json) | `2ca8f33daecd04e8571a25794bed8cabfd14e541b554857cb0723787c79ee8f5` |
| [origen-pr14-base-real-vacio.md](origen-pr14-base-real-vacio.md) | `6ee1ca9d642e2496d1a2b352bf5c7ac9635ce129ff3f8bfdb4c4747f0e5147d6` |
| [origen-pr14-dataset.json](origen-pr14-dataset.json) | `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86` |
| [origen-pr14-ejecucion-real.json](origen-pr14-ejecucion-real.json) | `fe15cf94b6dc45e8f0bc523031f6619f80b5b901ae49c1ef4ae409ec2a3936a5` |
| [origen-pr14-metadata-real.json](origen-pr14-metadata-real.json) | `c982ee2496a45e7673f640daf2ca1d5d3c1930cddc6e69bcc15e02f4b3abae73` |
| [proceso-7190.json](proceso-7190.json) | `ed4570d7879ae751e291cbf5be7e42967861fdca3011949aa01545dfcb43a957` |
| [proceso-7431.json](proceso-7431.json) | `50af3261b88a103faee0b1c6641e4db190e9c86b0cdc2f3b0f3752c88010229e` |
| [proceso-7461.json](proceso-7461.json) | `216388b2024e85fcd1653d3a2d053301adad766c120b1d5a12a5d242261ed4a6` |
| [proceso-7487.json](proceso-7487.json) | `4105d15aef37c91fa7a2b1f81e2937f129ed8a7d7bb05474add42be9021b0bd5` |
| [real-cargado.json](real-cargado.json) | `76218f5844f16d044e93fa96b1689e3e9a11f8f2b814de8ce79a94580aeda75a` |
| [real-cargado.md](real-cargado.md) | `a1a5bd8be8921f4a90512203f3f06b41d5693597c2be02b2baa1c0fc46e847c8` |
| [real-vacio.json](real-vacio.json) | `caf4b84b5dfaa856daabbce3c9c883b6cb2239f4737f287c9bf38fec4ee19a89` |
| [real-vacio.md](real-vacio.md) | `b09e55560a00a3b9595306dff93e1c61fadab7d4a8bb74e0af791c3e1031f4bc` |
| [resultado.json](resultado.json) | `fc6259ec7ae389b12a22a5001fe2c78865a4caca2db71ead28d78c76ca0f0deb` |
| [resumen-ci.json](resumen-ci.json) | `158707ac3b4a43b83c2f8c31b6fba9fc9e29e9a63b86192267d95f18a058f37c` |
