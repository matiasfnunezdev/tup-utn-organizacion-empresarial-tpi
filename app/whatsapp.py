"""Adaptador de salida hacia Meta WhatsApp Cloud API (envío de mensajes de texto).

Usa solo la librería estándar (urllib) para no sumar dependencias. Si el bot no
está configurado (sin token), loguea y devuelve False — útil para desarrollo local.
"""
import json
import logging
import urllib.error
import urllib.request

from . import config

log = logging.getLogger("vera_bot.whatsapp")


def send_text(to, body):
    """Envía un mensaje de texto a `to` (número en formato Meta, sin '+')."""
    if not config.WHATSAPP_TOKEN or not config.WHATSAPP_PHONE_NUMBER_ID:
        log.warning("WhatsApp sin configurar; no se envía a %s: %s", to, body)
        return False

    url = (f"https://graph.facebook.com/{config.GRAPH_API_VERSION}"
           f"/{config.WHATSAPP_PHONE_NUMBER_ID}/messages")
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": body},
    }
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
                 "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
        return True
    except urllib.error.HTTPError as e:
        log.error("WhatsApp HTTP %s: %s", e.code, e.read().decode("utf-8", "ignore"))
    except Exception as e:  # noqa: BLE001
        log.error("Error enviando a WhatsApp: %s", e)
    return False
