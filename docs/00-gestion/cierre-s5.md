# Cierre técnico del Sprint 5

**18 de noviembre de 2026, hora de Lima.** Cierre por revisión técnica delegada.
Williams delegó el cierre técnico del Sprint 5 en Codex el 18 de noviembre de 2026 (hora de Lima). El acta registra el contraste técnico de Codex y conserva la
autoría de las entregas. La revisión del equipo queda identificada como pendiente
de registro.

La búsqueda documental recupera fragmentos de varios PDF sintéticos y distingue
la versión activa de cada documento y el corpus configurado. Flutter muestra
el título, ID, versión y página, y abre la fuente que devuelve la API.
Los diez ítems del [checklist archivado](../../openspec/changes/archive/2026-11-18-sprint-05-corpus-documental/tasks.md) tienen
evidencia registrada en la [matriz](../01-analisis-de-sistema/05-corpus-documental.md).

| Trabajo | Evidencia |
| --- | --- |
| J1, J2 y EL1 | Inventarios, comandos y casos del [PR #41](https://github.com/WillimasRusbelths/WILLAKUY/pull/41) |
| H1 y H2 | Recuperación, versiones y aislamiento del [PR #43](https://github.com/WillimasRusbelths/WILLAKUY/pull/43) |
| W1 y W2 | Fuentes, accesibilidad y estados de búsqueda del [PR #44](https://github.com/WillimasRusbelths/WILLAKUY/pull/44) |
| I1 e I2 | Entorno del [PR #42](https://github.com/WillimasRusbelths/WILLAKUY/pull/42) y aceptación del [PR #45](https://github.com/WillimasRusbelths/WILLAKUY/pull/45) con el lote de EL1 |
| EL2 | Contraste H2 e I2 y decisión técnica en la [matriz](../01-analisis-de-sistema/05-corpus-documental.md#acta-de-revisión-de-el2) |

La [CI de integración](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44405835073) aprobó los cinco casos con Flutter,
FastAPI, PostgreSQL/pgvector y E5 reales. En cada caso el pasaje esperado
apareció primero, se respetaron las exclusiones y el navegador abrió la URL
esperada. También aprobó el estado vacío antes de cargar el corpus principal.

El [reporte I2](evidencia-s5-cierre/aceptacion-i2.json) corresponde al checkout
`b982d52d0e5a85451af1faccdd3f060ad810fadf` de Actions, preparado con el candidato del PR `351a2b6`.
Su SHA-256 es `93545100ed9bd75e3e3bd0c9200dad827bb36022796bc1393c685a043905ba76`. Las [capturas](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44405835073/artifacts/14475121197) se conservan
en GitHub Actions. Las muestras institucionales siguen pendientes de autorización.

El resultado deja una base para planificar el Sprint 6. El Sprint 9 sigue
reservado para pruebas finales y demostración.
