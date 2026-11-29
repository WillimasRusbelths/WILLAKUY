# Entrega 2.4: APK firmado del piloto

Responsable: Jhonatan Conde Taquiri.
Fecha de prueba en telefono: 28 de noviembre de 2026.
Estado: compilacion, firma e instalacion comprobadas; pendiente de revision conjunta.
Esta evidencia no cierra la aceptacion funcional de Android 2.3 ni la aceptacion 1.9.

## Artefacto probado

- Rama: chore/jhonathan-2-4-apk.
- Commit: 1d90e25c4baa7b02de57322d1648ea64f6635d4c.
- Workflow: .github/workflows/apk-piloto.yml.
- Ejecucion: https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/46202526163
- Archivo: willakuy-piloto.apk.
- Flutter: 3.35.7.
- API configurada: https://willakuy-api.onrender.com
- SHA-256 del APK:
  DB3D190F5E376E67B93DBA3D3FD9C44F494CEB9FBA548C1FA4F3A747835E987F
- SHA-256 del certificado:
  92ccda353a457ff59dfb28499ade64711012cf5452a86ac26d8da23b10c77539

## Automatizacion y firma

GitHub Actions prepara Java 17, Flutter y Android SDK.
Ejecuta obtencion de dependencias con lockfile, analisis y pruebas Flutter,
y genera un APK release con el origen HTTPS de la API.

Los secretos de GitHub Actions son:

- ANDROID_KEYSTORE_BASE64
- ANDROID_KEYSTORE_PASSWORD
- ANDROID_KEY_PASSWORD
- ANDROID_KEY_ALIAS

El keystore se reconstruye temporalmente en el runner.
El workflow elimina el archivo temporal y el certificado exportado al salir
del paso de compilacion. No se incluyen en el artefacto de distribucion.
Las contrasenas y la clave privada permanecen fuera del repositorio.

La verificacion con apksigner fue satisfactoria mediante esquema v2.
El workflow compara el certificado del APK con el del keystore configurado.
La huella del APK descargado se contrasto localmente con SHA256SUMS.txt.

## Prueba en telefono real

- Equipo informado por el autor: Samsung Galaxy A56.
- Android: 15.
- One UI: 7.0.
- Instalacion manual del APK: realizada.
- Apertura de WILLAKUY: realizada.
- Consulta: "cuales son los requisitos de la convocatoria".
- Resultado visible:
  "No hay evidencia suficiente para responder esta consulta."

Se revisaron capturas de la consulta y de la informacion de software.
Las capturas deben adjuntarse al PR como evidencia de esta prueba.

Este resultado acredita instalacion, apertura y presentacion del estado
sin evidencia. No acredita una respuesta citada, OCR real, apertura de PDF
desde una cita ni la aceptacion completa del recorrido por datos moviles.
No se capturo el estado HTTP de la solicitud del telefono.

## Incidencia visual observada

En la captura del Samsung, la barra de navegacion del sistema se superpone
parcialmente al compositor de consulta y al boton de envio.

Pendiente de comunicar y revisar con Williams, responsable del cliente Flutter.
La observacion no se considera corregida en esta entrega.

## Distribucion interna

1. Abrir la ejecucion indicada y descargar el artefacto
   willakuy-apk-1d90e25c4baa7b02de57322d1648ea64f6635d4c.
2. Extraer el ZIP. Contiene el APK, SHA256SUMS.txt, firma.txt,
   manifest.txt y compilacion.txt.
3. Calcular SHA-256 de willakuy-piloto.apk y compararlo con SHA256SUMS.txt.
   Para este artefacto tambien debe coincidir con la huella registrada arriba.
4. Transferir solo el APK a los participantes del piloto mediante el canal
   interno acordado. Conservar la huella y el commit junto con la entrega.
5. Instalar y abrir en Android. Si el sistema solicita permiso para instalar
   desde esa fuente, habilitarlo temporalmente para esta instalacion.
6. Restablecer las restricciones de instalacion despues de terminar.
7. Registrar equipo, version Android, resultado y captura por instalacion.

No distribuir el keystore, sus contrasenas ni credenciales de proveedores.
No publicar el APK como una version de produccion.
La identidad pe.willakuy.piloto sigue siendo provisional segun la entrega 2.3.

## Conservacion y nuevas compilaciones

El workflow configura una retencion de siete dias para el artefacto.
Conservar una copia en la ubicacion interna acordada antes de su vencimiento.

Cada compilacion genera su propio APK, hash y registro de commit.
Una nueva compilacion requiere verificar su huella; la instalacion documentada
aqui corresponde exclusivamente al artefacto identificado arriba.

La indicacion "Instalacion en telefono: pendiente de verificar" de compilacion.txt
describe el estado al generar el artefacto en CI. Este documento registra la
prueba manual posterior, sin modificar el registro original.

## Pendientes para la entrega

- Adjuntar las capturas de la prueba al PR.
- Acordar la ubicacion de conservacion del APK y el respaldo privado de la firma.
- Comunicar la incidencia visual a Williams.
- Revision conjunta y actualizacion coordinada del checklist por Elio.
- Continuar la aceptacion funcional cuando OCR y corpus SQL esten disponibles.
