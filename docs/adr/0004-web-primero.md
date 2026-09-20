# ADR-0004: comprometer Flutter web primero

- Estado: aceptado para el horizonte de 13 semanas
- Alcance: canal cliente

## Contexto

Probar web y aplicaciones instalables como entregables equivalentes multiplica
matrices de compatibilidad, distribución y soporte. El plan conserva Flutter, pero
compartir código no elimina las pruebas específicas de cada plataforma.

## Decisión

Construir y validar primero una aplicación Flutter web adaptable a celular y
escritorio. El bootstrap demostrará una conexión real con FastAPI desde web.

## Consecuencias

El equipo concentra accesibilidad, estados y pruebas en una superficie. Un APK
Android será una ampliación condicionada, no un resultado implícito. iOS, tiendas
y modo offline quedan fuera del horizonte actual.
