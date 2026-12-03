# Sprint 7 · Verificación de API y plazas sintéticas

## J1 · Salud y CORS

`verificar_salud_y_cors` en
[`verificacion_api_piloto.py`](../../tecnologia/backend/tests/verificacion_api_piloto.py)
recibe un cliente HTTP con la dirección de la API del ensayo y los orígenes web
permitido y ajeno. Revisa el estado y el cuerpo de ambas rutas, y devuelve
solo el código HTTP y el valor de `Access-Control-Allow-Origin` de cada solicitud.

| Situación | Salud SQL | Disponibilidad documental | Cabecera CORS |
| --- | --- | --- | --- |
| Manifiesto E5 válido y preparado | 200 | 200 | Origen web exacto para el autorizado y ausente para el ajeno |
| Manifiesto E5 inválido | 200 | 503 con `SERVICIO_NO_DISPONIBLE` | Origen web exacto para el autorizado y ausente para el ajeno |

En I2, esperar la disponibilidad tras arrancar con el manifiesto válido antes
de consultar el caso de éxito. Tras arrancar con el manifiesto inválido,
ejecutar el diagnóstico con `documento_disponible=False`.

## J2 · Carga y comprobación de plazas

Tras migrar la base aislada del ensayo, usar el `DATABASE_URL` de esa base.
Desde la raíz del repositorio, ejecutar:

```sh
uv run --no-sync python -m tecnologia.infra.plazas_piloto
```

La carga usa la [fixture sintética vigente](../../tecnologia/rag/tests/fixtures/plazas-sinteticas.csv)
y el importador de plazas. En la copia temporal, la fecha de publicación de
`demo-001` coincide con la fecha de Lima y el cierre se fija siete días después.
El comando imprime la fecha, el resumen de importación y la plaza esperada.
`--fecha AAAA-MM-DD` permite reproducir los datos de una fecha registrada.
El listado y la vigencia de la API siguen usando el reloj normal.

En una base nueva, el importador acepta cuatro registros y rechaza el registro
sintético deliberadamente inválido que carece de fuente. Al repetir la carga
en la misma fecha, reconoce los cuatro registros existentes. La función
`verificar_plaza_piloto` recibe `plaza_esperada` y comprueba el detalle, el
listado filtrado de plazas vigentes y la URL pública de la fuente.

Estas comprobaciones usan `DEMO-001`, la plaza indicada en el plan de S7.
Para I2 se debe contrastar la selección con la matriz EL1.

## Evidencia de la entrega

El 20 de noviembre de 2026 se ejecutaron las 16 pruebas de PostgreSQL del
backend en una base temporal migrada, con PostgreSQL, pgvector y E5 reales.
La prueba de J1 obtuvo los estados y cabeceras de la tabla con ambos
manifiestos. La de J2 verificó detalle y listado HTTP 200 para la plaza
vigente y la misma URL de fuente que en la fixture. OpenSpec aprobó los
ocho elementos en modo estricto.
