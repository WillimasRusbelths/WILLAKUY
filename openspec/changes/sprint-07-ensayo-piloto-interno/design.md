## Context

El [cierre de S6](../../../docs/00-gestion/cierre-s6.md) verifica respaldo y
restauración. El [arranque integrado](../../../docs/00-gestion/arranque-s1.md)
ya define una composición con API, DB y web. Se reutiliza esa composición
para ensayar el flujo de operación con los importadores y verificadores
existentes.

## Decisions

### Composición y orígenes

Usar un proyecto Compose dedicado con volumen propio y configuración de
ejemplo. Publicar API y web en loopback, con puertos configurables. Mantener
PostgreSQL en la red Docker y acotar cualquier puerto de administración
del ensayo a loopback. Configurar `API_BASE_URL` como origen accesible desde
el navegador y `CLIENT_ORIGIN` como origen exacto de Flutter. La prueba
verifica el encabezado CORS permitido en el origen configurado y su
ausencia en un origen ajeno. Las variables privadas se configuran fuera
del repositorio. La parada actúa sobre el proyecto del ensayo.

### Datos y versión de E5

Aplicar las migraciones actuales antes de importar. Reutilizar la fixture
de plazas y su generador si existe, o preparar una copia temporal para que
`DEMO-001` esté vigente en la fecha de Lima registrada por el ensayo. La
API desplegada conserva su reloj normal. Reutilizar los inventarios base,
revisión y auxiliar de S5. Verificar la versión esperada y las exclusiones
con la matriz de EL1. Preparar E5 en el host, montar el directorio
verificado en modo solo lectura y conservar el arranque offline del
contenedor. Registrar modelo y revisión en el reporte.

### Evidencia y responsabilidad

Elio fija los resultados esperados. Juanjo comprueba salud, CORS y carga
de plazas. Henry verifica perfil y recuperación documental. Williams
reutiliza la verificación de navegador de S6 sobre los orígenes de I1.
Jhonathan ejecuta el conjunto y registra el commit, versiones, estados y
capturas. I2 podrá usar un manifiesto temporal inválido del ensayo y
reiniciar solo su API para comprobar continuidad y recuperación.

## Migration Plan

Construir Flutter con el origen acordado, levantar la DB aislada, migrar
y cargar las fixtures documentales y de plazas. Iniciar la API y web,
esperar disponibilidad y ejecutar las verificaciones. Conservar evidencia
sintética y detener la composición del ensayo. El equipo y la DREA
acordarán las condiciones del despliegue piloto en su etapa correspondiente.
