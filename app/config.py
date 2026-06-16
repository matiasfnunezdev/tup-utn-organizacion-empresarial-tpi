"""Configuración del bot, leída de variables de entorno (con defaults seguros).

En local alcanza con los defaults. En Cloud Run, las credenciales de WhatsApp (Meta)
y de Twilio se inyectan como variables de entorno (o desde Secret Manager).
"""
import os

# Raíz del proyecto del bot (carpeta que contiene este paquete `app/`).
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- Base de datos -------------------------------------------------------------
# Ruta a la muestra SQLite anonimizada que consume el bot.
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "data", "muestra.sqlite"))

# --- Regla de negocio (compuerta G5) -------------------------------------------
# Tope de reintentos de reproceso antes de escalar a soporte N2.
MAX_ATTEMPTS = int(os.environ.get("MAX_ATTEMPTS", "3"))

# --- WhatsApp Cloud API (Meta) -------------------------------------------------
# Token de acceso del número (System User / temporal). NO se hardcodea.
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
# Phone Number ID del número emisor de prueba que da Meta.
WHATSAPP_PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
# Token de verificación del webhook (lo elegís vos; debe coincidir en el panel de Meta).
WHATSAPP_VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "vera-tpi-verify")
# Versión de la Graph API.
GRAPH_API_VERSION = os.environ.get("GRAPH_API_VERSION", "v21.0")

# --- Twilio WhatsApp (alternativa a Meta; el sandbox no requiere Business de Meta) ---
# Credenciales de la cuenta Twilio (panel > Account Info). No se hardcodean.
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
# Número emisor (por defecto el del sandbox de Twilio), formato 'whatsapp:+1...'.
TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
