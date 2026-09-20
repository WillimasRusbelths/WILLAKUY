# ADR-0001: adoptar un monolito modular

- Estado: aceptado para el horizonte de 13 semanas
- Alcance: arquitectura de aplicación

## Contexto

Cinco integrantes disponen de 30 horas-persona semanales totales y deben construir,
probar, operar y transferir un piloto. Separar despliegues añadiría contratos,
observabilidad y operación distribuida sin una necesidad medida.

## Decisión

Construir una sola API FastAPI organizada por módulos de negocio y capas simples,
un cliente Flutter y una base PostgreSQL. La separación modular es de código, no
de procesos desplegables.

## Consecuencias

El arranque, las transacciones y el despliegue son más simples. Los módulos deben
evitar dependencias circulares y reglas en routers. Escalar o extraer un servicio
requerirá evidencia y un ADR futuro; microservicios, Redis y workers no se crean
por anticipado.
