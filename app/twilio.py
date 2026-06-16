"""Adaptador de salida hacia Twilio WhatsApp (envío de mensajes de texto).

Alternativa a `app/whatsapp.py` (Meta Cloud API) con el MISMO contrato: `send_text(to, body)`.
El sandbox de Twilio no requiere crear un Business de Meta, así que sirve para la demo cuando
Meta bloquea la cuenta. Usa solo la librería estándar (urllib) para no sumar dependencias; si
el bot no está configurado (sin Account SID / token), loguea y devuelve False.
"""
import base64
import logging
import urllib.error
import urllib.parse
import urllib.request

from . import config

log = logging.getLogger("vera_bot.twilio")


def send_text(to, body):
    """Envía un WhatsApp a `to` (E.164 con '+', ej. '+5491155551234') vía Twilio."""
    if not config.TWILIO_ACCOUNT_SID or not config.TWILIO_AUTH_TOKEN:
        log.warning("Twilio sin configurar; no se envía a %s: %s", to, body)
        return False

    url = (f"https://api.twilio.com/2010-04-01/Accounts/"
           f"{config.TWILIO_ACCOUNT_SID}/Messages.json")
    data = urllib.parse.urlencode({
        "From": config.TWILIO_WHATSAPP_FROM,
        "To": to if to.startswith("whatsapp:") else f"whatsapp:{to}",
        "Body": body,
    }).encode("utf-8")
    auth = base64.b64encode(
        f"{config.TWILIO_ACCOUNT_SID}:{config.TWILIO_AUTH_TOKEN}".encode("utf-8")
    ).decode("ascii")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Authorization": f"Basic {auth}",
                 "Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
        return True
    except urllib.error.HTTPError as e:
        log.error("Twilio HTTP %s: %s", e.code, e.read().decode("utf-8", "ignore"))
    except Exception as e:  # noqa: BLE001
        log.error("Error enviando a Twilio: %s", e)
    return False
