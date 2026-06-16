"""Smoke test end-to-end del engine: recorre el camino feliz y cada camino infeliz.

Trabaja sobre una COPIA temporal de la muestra (no muta data/muestra.sqlite) y
verifica tanto las respuestas del bot como las escrituras en la base.

Uso:  python tests/test_engine.py     (sale con código !=0 si algo falla)
"""
import os
import shutil
import sqlite3
import sys
import tempfile

# Permitir importar el paquete `app` desde la raíz del proyecto.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app import config  # noqa: E402

# Apuntar la config a una copia temporal de la muestra ANTES de usar la db.
_SRC_DB = os.path.join(ROOT, "data", "muestra.sqlite")
_TMP_DB = os.path.join(tempfile.gettempdir(), "vera_test_muestra.sqlite")
shutil.copyfile(_SRC_DB, _TMP_DB)
config.DB_PATH = _TMP_DB

from app import engine  # noqa: E402

_fails = []


def check(name, cond, detail=""):
    flag = "PASS" if cond else "FAIL"
    print(f"  [{flag}] {name}{(' — ' + detail) if detail and not cond else ''}")
    if not cond:
        _fails.append(name)


def convo(phone, inputs):
    """Devuelve (session, [respuestas_por_mensaje]) con el texto unido por mensaje."""
    s = engine.new_session(phone)
    outs = []
    for msg in inputs:
        outs.append(" \n ".join(engine.handle(s, msg)).lower())
    return s, outs


def db_row(sql, params=()):
    con = sqlite3.connect(_TMP_DB)
    con.row_factory = sqlite3.Row
    try:
        r = con.execute(sql, params).fetchone()
        return dict(r) if r else None
    finally:
        con.close()


print("== Smoke test Bot Vera ==")

# --- G1: teléfono no registrado ---
_, o = convo("+5490000000000", ["hola"])
check("G1_no_registrado", "no te tengo registrado" in o[0])

# --- G1: usuario suspendido / no autorizado ---
_, o = convo("+5491100000002", ["hola"])
check("G1_suspendido", "suspendido" in o[0] or "no habilitado" in o[0])

# --- Identificación OK (saludo por nombre) ---
_, o = convo("+5491100000001", ["hola"])
check("identifica_y_saluda", "hola juan" in o[0] and "id de la grab" in o[0])

# --- G2: ID con formato inválido ---
_, o = convo("+5491100000001", ["hola", "pepe"])
check("G2_id_invalido", "no parece un id" in o[1])

# --- G2: ID inexistente ---
_, o = convo("+5491100000001", ["hola", "rec_no_existe"])
check("G2_no_encontrado", "no encontré" in o[1] or "no encontre" in o[1])

# --- G3: ya procesada (done) ---
_, o = convo("+5491100000001", ["hola", "rec_demo_ok"])
check("G3_ya_procesada", "ya está" in o[1] or "procesada" in o[1])

# --- G3: en curso ---
_, o = convo("+5491100000001", ["hola", "rec_demo_processing"])
check("G3_en_curso", "en curso" in o[1])

# --- G4: terminal (audio demasiado largo) → escala ---
_, o = convo("+5491100000001", ["hola", "rec_demo_audio_too_long"])
check("G4_terminal_too_long", "terminal" in o[1] and ("n2" in o[1] or "escal" in o[1]))

# --- G4: terminal (audio purgado) → escala ---
_, o = convo("+5491100000001", ["hola", "rec_demo_audio_purged"])
check("G4_terminal_purged", "terminal" in o[1] and "escal" in o[1])

# --- G5: tope de reintentos → escala ---
_, o = convo("+5491100000001", ["hola", "rec_demo_retry_capped"])
check("G5_tope_reintentos", "reintent" in o[1] and "escal" in o[1])

# --- Camino feliz: analyzer_error → confirma → reprocesa (verifica escritura) ---
s, o = convo("+5491100000001", ["hola", "rec_demo_analyzer_err", "sí"])
check("feliz_diagnostico", "reprocesable" in o[1] and "confirm" in o[1])
check("feliz_ok", "reencol" in o[2] and "ticket" in o[2])
rec = db_row("SELECT * FROM recordings WHERE recording_id='rec_demo_analyzer_err'")
check("feliz_recording_reprocessing", rec and rec["subestado"] == "reprocessing" and rec["attempts"] == 1,
      f"subestado={rec and rec['subestado']} attempts={rec and rec['attempts']}")
rr = db_row("SELECT * FROM reprocess_requests WHERE recording_id='rec_demo_analyzer_err' ORDER BY id DESC")
check("feliz_reprocess_request", rr and rr["target_topic"] == "conversation-analyzer" and rr["status"] == "queued",
      f"rr={rr}")
tk = db_row("SELECT * FROM support_tickets WHERE recording_id='rec_demo_analyzer_err' ORDER BY id DESC")
check("feliz_ticket_reprocess_queued", tk and tk["status"] == "reprocess_queued" and tk["channel"] == "whatsapp")

# --- Confirmación negativa → no escribe ---
s, o = convo("+5491100000001", ["hola", "rec_demo_insights_err", "no"])
check("cancela", "no hice nada" in o[2])
rec2 = db_row("SELECT * FROM recordings WHERE recording_id='rec_demo_insights_err'")
check("cancela_no_escribe", rec2 and rec2["subestado"] == "insights_error",
      f"subestado={rec2 and rec2['subestado']}")

# --- G2 alcance: grabación de OTRO vendedor ---
otra = db_row("SELECT recording_id FROM recordings WHERE seller_id <> 1 LIMIT 1")
_, o = convo("+5491100000001", ["hola", otra["recording_id"]])
check("G2_no_es_tuya", "no figura a tu nombre" in o[1])

print()
if _fails:
    print(f"RESULTADO: FAIL ({len(_fails)} checks) -> {_fails}")
    sys.exit(1)
print("RESULTADO: PASS (todos los caminos OK)")
