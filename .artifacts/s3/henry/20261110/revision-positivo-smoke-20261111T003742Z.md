# Revisión del caso positivo — smoke-beatapi-20261111T003742Z.json

- Informe revisado (solo lectura, no modificado): SHA-256 `940d655ed94321c555d242820dccbbe9eb883509c56d0cfd36ce4fb38d3c0c61`
- Revisor: **el asistente de IA (Claude) en la sesión de Henry**, el 2026-11-10 (America/Lima). **No es una
  revisión humana ni del equipo**; el informe conserva `revision_semantica: "no realizada"`.
- Fuente de comparación: `tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf` (SHA-256
  `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`, igual a la `version` de los fragmentos
  ingeridos) y los fragmentos almacenados en la base `willakuy_henry_s3_smoke_test`.
- Limitación: el informe no guarda el texto del pasaje enviado; se tomó de la base, donde cada página es un único
  fragmento (orden 0–2) y la ingesta es determinista. El informe sí registra `F1` → `doc-demo-001`, página 2.

## Afirmación y cita
"Para postular se requiere el formulario DEMO-A, junto con una copia del diploma." — cita `F1` (página 2).

## Pasaje completo de la página 2 (fragmento de 180 caracteres, sin recortes)
```
DOCUMENTO SINTETICO: Requisitos de demostracion.
Para postular se requiere el formulario DEMO-A y una copia del diploma.
Los documentos se presentan en la mesa de partes de prueba.
```

## Juicio
**Respaldada.** El pasaje dice «se requiere el formulario DEMO-A y una copia del diploma»; la afirmación solo
cambia «y» por «, junto con». Cubre ambos hechos sin añadir información. La cita apunta a la página correcta y
la respuesta pasó la validación estricta (una afirmación, una cita, ID suministrado, fuente copiada del servidor).
Una sola afirmación sobre un documento de tres páginas no estima fidelidad general (eso corresponde a EL2).
