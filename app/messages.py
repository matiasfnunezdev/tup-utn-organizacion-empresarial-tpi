"""Textos del bot (español). Formato compatible con WhatsApp (*negrita*, `mono`)."""

WELCOME = "👋 Hola {name}. Soy *Bot Vera*, el asistente de soporte de grabaciones."
ASK_ID = ("Pasame el *ID de la grabación* (formato `rec_...`) que querés consultar o reprocesar.\n"
          "Escribí *salir* en cualquier momento para volver al inicio.")

# Compuerta G1 — autorización
NOT_REGISTERED = ("No te tengo registrado en el sistema 🤔. "
                  "Contactá a tu supervisor para que habilite este canal.")
BLOCKED = "🚫 Tu acceso a este canal está *suspendido o no habilitado*. Hablá con tu supervisor."

# Compuerta G2 — existencia y alcance
INVALID_ID = "Mmm, `{rid}` no parece un ID válido (debería ser tipo `rec_...`). Probá de nuevo. 🙏"
NOT_FOUND = "No encontré la grabación `{rid}`. ¿La copiaste bien? Reintentá."
NOT_YOURS = ("La grabación `{rid}` no figura a tu nombre, así que no puedo operarla. "
             "Si creés que es un error, avisá a soporte.")

# Compuerta G3 — ¿requiere acción?
ALREADY_DONE = "✅ La grabación `{rid}` ya está *procesada*. Refrescá el portal y debería aparecer el análisis."
IN_PROGRESS = "⏳ La grabación `{rid}` está *en curso* (etapa: {label}). Probá de nuevo en unos minutos."
ALREADY_REPROCESSING = "🔄 Ya hay un *reproceso en marcha* para `{rid}`. No lo duplico; esperá a que termine."

# Compuerta G4/G5 — diagnóstico y confirmación
DIAGNOSIS = ("🔎 Diagnóstico de `{rid}`:\n"
             "• Estado: *error* ({label})\n"
             "• Es *reprocesable* (intento {next}/{max})\n"
             "Voy a reencolarla al pipeline `{topic}`.")
CONFIRM = "¿Confirmás el reproceso? Respondé *sí* o *no*."
CONFIRM_RETRY = "Respondé *sí* o *no*, por favor 🙂."
REPROCESS_OK = ("✅ Listo. Reencolé `{rid}` al pipeline `{topic}` (intento {n}/{max}).\n"
                "Generé el ticket #{ticket}. Te aviso cuando termine.")
CANCELLED = "Ok, no hice nada 👍. Cualquier cosa, volvé a escribirme."

# Caminos terminales → escalamiento a N2
TERMINAL = ("⚠️ La grabación `{rid}` tiene un error *terminal* ({reason}) y no se puede reprocesar "
            "automáticamente.\nLa escalé a *soporte N2* (ticket #{ticket}).")
RETRY_CAP = ("⚠️ La grabación `{rid}` ya se reintentó {max} veces sin éxito. "
             "La escalé a *soporte N2* para análisis de causa raíz (ticket #{ticket}).")

# Reset
MENU_RESET = "Listo, volvamos al inicio. Pasame el *ID de la grabación* (`rec_...`)."
