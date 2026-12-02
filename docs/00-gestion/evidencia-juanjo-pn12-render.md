# Verificación de PN12 y de avisos del piloto

La carga del [PR #88](https://github.com/WillimasRusbelths/WILLAKUY/pull/88) está
verificada por HTTP en Render. Las cuatro fichas devolvieron `200` y la ficha
del cronograma incluyó `pn12-fe-erratas` entre sus relacionadas.

## Consultas verificadas en la web pública

Se usó el proxy del mismo origen y el generador configurado en Render.

| Consulta sintética | Resultado observado |
| --- | --- |
| ¿Cuándo es ahora la adjudicación? | HTTP 200, `respondida`. El 18 de enero de 2027 con la cita F1, página 1 de la fe de erratas. |
| ¿Cuál es el correo de la mesa virtual? | HTTP 200, `sin_evidencia`, con cero afirmaciones y cero fuentes. |

[Ficha del cronograma](https://willakuy-api.onrender.com/api/v1/publicaciones/pn12-cronograma)
· [PDF citado](https://willakuy-web.onrender.com/fixtures/piloto-nube-12/fe-erratas.pdf).

## Ensayo local del aviso al reabrir

Se compiló Flutter Web 3.35.7 en `1da11fc` ([PR #81](https://github.com/WillimasRusbelths/WILLAKUY/pull/81)).
Se ejecutó en Chromium la sección de navegador de su ensayo contra FastAPI
`7295be0` ([PR #80](https://github.com/WillimasRusbelths/WILLAKUY/pull/80)) y
PostgreSQL 16 temporal con la migración `0006_avisos_publicacion`. El código
del backend y sus migraciones coinciden con el candidato que carga PN12.

Se siguió el documento y la convocatoria desde una misma instalación. El
ensayo publicó dos veces la versión sintética y abrió el cliente en otra
pestaña de esa instalación. La campana mostró un pendiente y la lista
mostró exactamente un aviso. Al marcarlo leído, el estado persistió tras
recargar. El aviso abrió la ficha y la fuente PDF de la versión correcta.
La segunda instalación quedó aislada y se recuperó el flujo tras una
desconexión simulada. La base temporal se eliminó al terminar.

## Aceptación pendiente en Render

Para la tarea 1.9, Elio puede comprobar la
[matriz PN12](https://github.com/WillimasRusbelths/WILLAKUY/blob/008a51ff7af51cb245844d22d8d1164dec813ca3/tecnologia/rag/tests/evaluation/piloto_nube_12/matriz.md)
desde la web publicada y registrar resultados y fuentes.

Para el ensayo de avisos de 3.5, coordinar con Williams y Jhonathan una versión
sintética distinta en el entorno acordado. Activar el seguimiento desde una
instalación de prueba antes de publicar. Publicar la misma actualización dos
veces, reabrir el cliente, verificar un aviso y comprobar que lleva a la ficha
correcta. Marcarlo leído y verificar la lectura al reabrir. Registrar la revisión
desplegada y el resultado de la prueba, sin incluir las credenciales de instalación.
La fe de erratas ya activa permanece como fuente de las consultas PN12.

## Procedimiento de publicación sintética

El ensayo usa una ficha propia, `ensayo-avisos-willakuy`. Las dos páginas
sintéticas tienen horarios distintos y se publican como fuentes separadas.
El script de build web copia ambas bajo `/fixtures/ensayo-avisos/` después
de verificar sus hashes. Jhonathan integra esa copia al candidato web con
la campana del [PR #81](https://github.com/WillimasRusbelths/WILLAKUY/pull/81),
comprueba los dos PDF tras desplegar y confirma el corpus de prueba.
Juanjo ejecuta el comando con acceso privado a su base
después de configurar `DATABASE_URL` en la terminal. Para el piloto de
Render, las variables públicas de ejemplo son estas.

```powershell
$corpus = 'piloto'
$origen = 'https://willakuy-web.onrender.com'
uv run --no-sync python -m tecnologia.infra.publicar_ensayo_avisos base --corpus $corpus --origen-fixtures $origen
```

Con la base visible, Williams abre la ficha **Ensayo sintético de avisos de
WILLAKUY** y activa los seguimientos de documento y convocatoria desde
una instalación de prueba. Guarden el número inicial de avisos y cierren
el cliente. Juanjo publica la actualización y repite la misma operación.

```powershell
uv run --no-sync python -m tecnologia.infra.publicar_ensayo_avisos actualizacion --corpus $corpus --origen-fixtures $origen
uv run --no-sync python -m tecnologia.infra.publicar_ensayo_avisos actualizacion --corpus $corpus --origen-fixtures $origen
```

Al reabrir con la misma instalación debe aparecer un solo aviso nuevo.
El enlace debe abrir la ficha del ensayo y su PDF de actualización, que
indica **10:00 a 13:00**. Elio registra el resultado. El script verifica
la migración, los bytes publicados y la existencia de un seguimiento
antes de activar la actualización. Repetir la actualización reutiliza la
versión y la fase base queda bloqueada cuando la actualización está activa.
