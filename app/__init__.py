"""Bot Vera — núcleo del asistente de soporte y reproceso de grabaciones.

El paquete `app` contiene la lógica agnóstica del canal:
  - config:   configuración por variables de entorno.
  - db:       capa de persistencia sobre SQLite (lee y escribe).
  - engine:   máquina de estados + compuertas de negocio G1–G5.
  - messages: textos del bot (español).

Los adaptadores (consola, webhook de WhatsApp) viven fuera del paquete y
reutilizan exactamente el mismo `engine`.
"""
