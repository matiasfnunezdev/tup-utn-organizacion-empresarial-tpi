# Imagen del webhook de WhatsApp (Bot Vera — adaptadores Meta y Twilio) para Cloud Run.
FROM python:3.12-slim

WORKDIR /app

# Dependencias primero (mejor cacheo de capas).
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Código + muestra anonimizada (la BD viaja dentro de la imagen).
COPY app ./app
COPY server.py ./
COPY data ./data

ENV PYTHONUNBUFFERED=1
# Cloud Run inyecta PORT (8080); uvicorn lo lee de la variable de entorno.
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8080}"]
