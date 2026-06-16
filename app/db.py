"""Capa de persistencia sobre la muestra SQLite.

Lee: users, recordings, recording_status_catalog.
Escribe (camino feliz / escalamientos): support_tickets, reprocess_requests
y el UPDATE del recording (attempts, subestado, estado, updated_at).

Cada operación abre y cierra su propia conexión: SQLite es un archivo local,
y así el adaptador web (que puede usar varios hilos) no comparte conexiones.
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from . import config


@contextmanager
def _connect():
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()


def _now():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


# ---------------------------------------------------------------- LECTURAS -----
def get_user_by_phone(phone):
    with _connect() as con:
        r = con.execute("SELECT * FROM users WHERE phone_e164 = ?", (phone,)).fetchone()
        return dict(r) if r else None


def get_recording(recording_id):
    with _connect() as con:
        r = con.execute("SELECT * FROM recordings WHERE recording_id = ?", (recording_id,)).fetchone()
        return dict(r) if r else None


def get_catalog(code):
    with _connect() as con:
        r = con.execute("SELECT * FROM recording_status_catalog WHERE code = ?", (code,)).fetchone()
        return dict(r) if r else None


def _any_support_n2():
    with _connect() as con:
        r = con.execute(
            "SELECT id FROM users WHERE role = 'support_n2' AND status = 'active' ORDER BY id LIMIT 1"
        ).fetchone()
        return r["id"] if r else None


# --------------------------------------------------------------- ESCRITURAS ----
def create_question_ticket(recording, user, diagnosis, resolution):
    """Ticket informativo (categoría 'question'), sin reproceso."""
    now = _now()
    with _connect() as con:
        cur = con.execute(
            "INSERT INTO support_tickets(recording_id, reported_by_user_id, assigned_to_user_id, "
            "channel, category, status, priority, diagnosis, resolution, created_at, updated_at, resolved_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (recording["recording_id"], user["id"], None, "whatsapp", "question", "resolved", "low",
             diagnosis, resolution, now, now, now),
        )
        return cur.lastrowid


def create_escalated_ticket(recording, user, diagnosis, resolution, priority="high"):
    """Ticket escalado a soporte N2 (errores terminales / tope de reintentos)."""
    now = _now()
    n2 = _any_support_n2()
    with _connect() as con:
        cur = con.execute(
            "INSERT INTO support_tickets(recording_id, reported_by_user_id, assigned_to_user_id, "
            "channel, category, status, priority, diagnosis, resolution, created_at, updated_at, resolved_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (recording["recording_id"], user["id"], n2, "whatsapp", "error", "escalated", priority,
             diagnosis, resolution, now, now, None),
        )
        return cur.lastrowid


def create_reprocess_transaction(recording, user):
    """Camino feliz: ticket + solicitud de reproceso + UPDATE del recording, en UNA transacción.

    Espeja la receta real del pipeline: republicar al topic correspondiente
    (de recording_status_catalog.reprocess_topic) con un nuevo número de intento.
    """
    now = _now()
    cat = get_catalog(recording["subestado"])
    topic = cat["reprocess_topic"]
    attempt_number = recording["attempts"] + 1
    with _connect() as con:
        cur = con.execute(
            "INSERT INTO support_tickets(recording_id, reported_by_user_id, assigned_to_user_id, "
            "channel, category, status, priority, diagnosis, resolution, created_at, updated_at, resolved_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (recording["recording_id"], user["id"], None, "whatsapp", "error", "reprocess_queued", "medium",
             f"Error reprocesable '{recording['subestado']}'. Reencolado a {topic}.", None, now, now, None),
        )
        ticket_id = cur.lastrowid
        con.execute(
            "INSERT INTO reprocess_requests(recording_id, ticket_id, requested_by_user_id, target_topic, "
            "attempt_number, status, created_at, completed_at) VALUES(?,?,?,?,?,?,?,?)",
            (recording["recording_id"], ticket_id, user["id"], topic, attempt_number, "queued", now, None),
        )
        con.execute(
            "UPDATE recordings SET attempts = ?, subestado = 'reprocessing', estado = 'processing', "
            "updated_at = ? WHERE recording_id = ?",
            (attempt_number, now, recording["recording_id"]),
        )
        return {
            "ticket_id": ticket_id,
            "attempt_number": attempt_number,
            "topic": topic,
            "max_attempts": config.MAX_ATTEMPTS,
        }
