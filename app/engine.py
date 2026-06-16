"""Núcleo del bot: máquina de estados conversacional + compuertas de negocio G1–G5.

Es agnóstico del canal: recibe (sesión, texto) y devuelve una lista de respuestas
de texto. Los adaptadores (consola / webhook WhatsApp) sólo se encargan de transportar
los mensajes; toda la lógica vive acá.

Mapa de compuertas (coherente 1:1 con el diagrama BPMN):
  G1  ¿usuario existe, activo y autorizado?           -> si no, bloquea (no escribe nada).
  G2  ¿la grabación existe y es del usuario?           -> si no, "no encontrada" / "no es tuya".
  G3  ¿la grabación está en error (requiere acción)?   -> done/en curso/reprocessing: informa.
  G4  ¿el error es reprocesable (no terminal)?         -> terminal: escala a N2.
  G5  ¿quedan reintentos (attempts < MAX_ATTEMPTS)?    -> sin cupo: escala a N2.
  -> verde G1..G5 = camino feliz: confirma y reencola (escribe la transacción).

Estados de la sesión:
  S0 (sin identificar) -> MENU -> [CONFIRM] -> MENU ;  BLOCKED es absorbente.
"""
import logging
import re

from . import config, db
from . import messages as M

log = logging.getLogger("vera_bot")

# Un ID de grabación válido es 'rec_' + alfanuméricos/guion bajo (rec_demo_*, rec_<hex>).
ID_RE = re.compile(r"^rec_[A-Za-z0-9_]+$")

YES = {"si", "sí", "s", "dale", "ok", "okey", "confirmo", "yes", "y"}
NO = {"no", "n", "nop", "cancelar", "cancela"}
RESET = {"salir", "menu", "menú", "inicio", "reset", "volver"}


def new_session(phone):
    """Crea el estado conversacional para un teléfono (clave de identidad del bot)."""
    return {"phone": phone, "state": "S0", "user": None, "recording": None}


def handle(session, text):
    """Procesa un mensaje entrante y devuelve la lista de respuestas del bot."""
    t = (text or "").strip()
    low = t.lower()

    # --- G1: identificación perezosa en el primer mensaje -----------------------
    if session["user"] is None:
        user = db.get_user_by_phone(session["phone"])
        if user is None:
            log.info("G1 bloqueo: teléfono no registrado %s", session["phone"])
            return [M.NOT_REGISTERED]
        if user["status"] != "active" or not user["is_authorized"]:
            log.info("G1 bloqueo: usuario %s status=%s auth=%s",
                     user["id"], user["status"], user["is_authorized"])
            session["state"] = "BLOCKED"
            return [M.BLOCKED]
        session["user"] = user
        session["state"] = "MENU"
        return [M.WELCOME.format(name=user["full_name"].split()[0]), M.ASK_ID]

    if session["state"] == "BLOCKED":
        return [M.BLOCKED]

    if low in RESET:
        session["state"] = "MENU"
        session["recording"] = None
        return [M.MENU_RESET]

    if session["state"] == "CONFIRM":
        return _confirm(session, low)

    # Estado MENU: esperamos un ID de grabación.
    return _diagnose_id(session, t)


def _diagnose_id(session, rid):
    if not ID_RE.match(rid):
        return [M.INVALID_ID.format(rid=rid)]

    rec = db.get_recording(rid)
    if rec is None:                                              # G2 — existencia
        return [M.NOT_FOUND.format(rid=rid)]

    user = session["user"]
    if user["role"] == "seller" and rec["seller_id"] != user["id"]:   # G2 — alcance
        return [M.NOT_YOURS.format(rid=rid)]

    session["recording"] = rec
    return _diagnose(session)


def _diagnose(session):
    rec = session["recording"]
    user = session["user"]
    cat = db.get_catalog(rec["subestado"]) or {}
    rid = rec["recording_id"]
    label = cat.get("label", rec["subestado"])

    # --- G3: ¿requiere acción? --------------------------------------------------
    if rec["estado"] != "error":
        session["state"] = "MENU"
        if rec["subestado"] == "done":
            db.create_question_ticket(
                rec, user,
                "Consulta sobre grabación ya procesada (done).",
                "Verificado: la grabación está procesada. Sin acción requerida.")
            return [M.ALREADY_DONE.format(rid=rid)]
        if rec["subestado"] == "reprocessing":
            return [M.ALREADY_REPROCESSING.format(rid=rid)]
        return [M.IN_PROGRESS.format(rid=rid, label=label)]

    # estado == 'error'
    # --- G4: ¿reprocesable o terminal? -----------------------------------------
    needs_audio = cat.get("stage") == "transcription"
    reprocessable = (
        not cat.get("is_terminal")
        and cat.get("is_reprocessable")
        and (not needs_audio or rec["audio_available"] == 1)
    )
    if not reprocessable:
        reason = _terminal_reason(rec, cat)
        ticket = db.create_escalated_ticket(
            rec, user,
            f"Estado terminal '{rec['subestado']}': {reason}.",
            "Escalado a soporte N2 para resolución manual.")
        session["state"] = "MENU"
        return [M.TERMINAL.format(rid=rid, reason=reason, ticket=ticket)]

    # --- G5: ¿quedan reintentos? -----------------------------------------------
    if rec["attempts"] >= config.MAX_ATTEMPTS:
        ticket = db.create_escalated_ticket(
            rec, user,
            f"Superó el tope de reintentos ({config.MAX_ATTEMPTS}).",
            "Escalado a soporte N2: requiere análisis de causa raíz.")
        session["state"] = "MENU"
        return [M.RETRY_CAP.format(rid=rid, max=config.MAX_ATTEMPTS, ticket=ticket)]

    # --- Camino feliz: pedir confirmación --------------------------------------
    session["state"] = "CONFIRM"
    return [
        M.DIAGNOSIS.format(rid=rid, label=label, next=rec["attempts"] + 1,
                           max=config.MAX_ATTEMPTS, topic=cat.get("reprocess_topic")),
        M.CONFIRM,
    ]


def _confirm(session, low):
    if low in YES:
        rec = session["recording"]
        user = session["user"]
        res = db.create_reprocess_transaction(rec, user)
        log.info("Reproceso encolado rec=%s topic=%s intento=%s ticket=%s",
                 rec["recording_id"], res["topic"], res["attempt_number"], res["ticket_id"])
        session["state"] = "MENU"
        session["recording"] = None
        return [M.REPROCESS_OK.format(rid=rec["recording_id"], topic=res["topic"],
                                      n=res["attempt_number"], max=res["max_attempts"],
                                      ticket=res["ticket_id"])]
    if low in NO:
        session["state"] = "MENU"
        session["recording"] = None
        return [M.CANCELLED]
    return [M.CONFIRM_RETRY]


def _terminal_reason(rec, cat):
    if rec["subestado"] == "audio_too_long":
        return "el audio supera el máximo permitido y requiere recorte manual"
    if rec["subestado"] == "audio_purged":
        return "el audio fuente ya no está disponible"
    if cat.get("stage") == "transcription" and not rec["audio_available"]:
        return "el audio fuente ya no está disponible para re-transcribir"
    return "no es reprocesable automáticamente"
