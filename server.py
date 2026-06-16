"""Webhook FastAPI con dos adaptadores de WhatsApp: Meta Cloud API y Twilio.

Reusa EXACTAMENTE el mismo `engine` que el adaptador de consola: este archivo solo
transporta mensajes (verificación del webhook, parseo de los payloads de Meta `/webhook`
y de Twilio `/twilio/webhook`, y envío de las respuestas). Ambos adaptadores comparten
el mismo engine y store de sesiones; toda la lógica de negocio vive en `app/engine.py`.

Local:   uvicorn server:app --reload --port 8080
Cloud Run: el contenedor corre `uvicorn server:app --host 0.0.0.0 --port $PORT`.
"""
import logging
import urllib.parse

from fastapi import FastAPI, Query, Request, Response

from app import config, engine, twilio, whatsapp

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("vera_bot.server")

app = FastAPI(title="Bot Vera — WhatsApp webhook", version="1.0.0")

# Sesiones conversacionales en memoria, por teléfono.
# Suficiente para la demo (Cloud Run con max-instances=1). Para alta escala se
# movería a Redis o una base externa, sin tocar el engine.
_sessions = {}


def _session_for(phone):
    if phone not in _sessions:
        _sessions[phone] = engine.new_session(phone)
    return _sessions[phone]


@app.get("/")
def health():
    return {"service": "vera-bot", "status": "ok",
            "whatsapp_configured": bool(config.WHATSAPP_TOKEN),
            "twilio_configured": bool(config.TWILIO_ACCOUNT_SID)}


@app.get("/webhook")
def verify(hub_mode: str = Query(None, alias="hub.mode"),
           hub_verify_token: str = Query(None, alias="hub.verify_token"),
           hub_challenge: str = Query(None, alias="hub.challenge")):
    """Handshake de verificación del webhook (lo llama Meta una vez al configurarlo)."""
    if hub_mode == "subscribe" and hub_verify_token == config.WHATSAPP_VERIFY_TOKEN:
        log.info("Webhook verificado por Meta.")
        return Response(content=hub_challenge or "", media_type="text/plain")
    return Response(content="forbidden", status_code=403)


@app.post("/webhook")
async def incoming(request: Request):
    """Recibe mensajes entrantes, los pasa al engine y responde por WhatsApp."""
    body = await request.json()
    for text, sender in _iter_messages(body):
        phone = sender if sender.startswith("+") else "+" + sender
        if text is None:
            whatsapp.send_text(sender, "Por ahora solo entiendo mensajes de texto 🙏")
            continue
        replies = engine.handle(_session_for(phone), text)
        for reply in replies:
            whatsapp.send_text(sender, reply)
    return {"status": "ok"}


@app.post("/twilio/webhook")
async def incoming_twilio(request: Request):
    """Recibe mensajes del sandbox de WhatsApp de Twilio (x-www-form-urlencoded).

    Twilio no manda JSON sino un form; lo parseamos a mano (sin sumar python-multipart).
    Reusa EXACTAMENTE el mismo engine y store de sesiones que el adaptador de Meta.
    """
    params = urllib.parse.parse_qs((await request.body()).decode("utf-8"))
    text = params.get("Body", [""])[0]
    sender = params.get("From", [""])[0]          # 'whatsapp:+5491155551234'
    phone = sender.replace("whatsapp:", "")
    if phone:
        if text:
            for reply in engine.handle(_session_for(phone), text):
                twilio.send_text(phone, reply)
        else:
            twilio.send_text(phone, "Por ahora solo entiendo mensajes de texto 🙏")
    return Response(content="<Response></Response>", media_type="application/xml")


def _iter_messages(body):
    """Extrae (texto|None, telefono) de cada mensaje del payload de Meta."""
    out = []
    for entry in body.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for m in value.get("messages", []):
                sender = m.get("from", "")
                if m.get("type") == "text":
                    out.append((m.get("text", {}).get("body", ""), sender))
                else:
                    out.append((None, sender))
    return out
