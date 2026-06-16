# Bot Vera — Soporte y reproceso de grabaciones (WhatsApp)

Bot de WhatsApp que automatiza un proceso administrativo de **mesa de ayuda N1**: un
vendedor reporta que su grabación "no se procesó", el bot la **diagnostica** consultando la
base, aplica **reglas de negocio en compuertas** y, en el camino feliz, **reencola** la
grabación al pipeline correspondiente dejando trazabilidad (ticket + solicitud de reproceso).

Trabajo Práctico Integrador de **Organización Empresarial** (Tecnicatura UTN). El proceso se
modela sobre *Vera AI* (plataforma de análisis de conversaciones de venta); los **datos de la
muestra son 100 % sintéticos** (generados con Faker, sin ninguna PII real).

## Arquitectura — núcleo + adaptadores

El mismo motor corre en dos canales; toda la lógica vive en `app/engine.py`.

```
                ┌─────────────────────────── app/ (núcleo, agnóstico de canal) ──────────┐
 consola  ──▶   │  engine.py   máquina de estados + compuertas G1–G5                      │
 (console.py)   │  db.py       persistencia SQLite (lee users/recordings/catalog;         │
 webhook   ──▶  │              escribe tickets/reprocess + UPDATE recordings)             │
 (server.py)    │  messages.py textos · config.py settings                                │
                └────────────────────────────────────────────────────────────────────────┘
                                         │
                                  data/muestra.sqlite  (anonimizada)
```

- **`console.py`** — simulador por consola. Ideal para desarrollo y para la **demo del coloquio**
  sin depender de WhatsApp online.
- **`server.py`** — webhook FastAPI con dos adaptadores que comparten el mismo engine: **Meta
  WhatsApp Cloud API** (`/webhook` + envío vía `app/whatsapp.py`) y **Twilio WhatsApp**
  (`/twilio/webhook` + envío vía `app/twilio.py`). El adaptador de Twilio se sumó **sin tocar el
  núcleo** (prueba del diseño desacoplado); la demo se hizo sobre el sandbox de Twilio.

## Compuertas de negocio (coherencia 1:1 con el BPMN)

| ID | Pregunta | Si NO |
|----|----------|-------|
| **G1** | ¿usuario existe, activo y autorizado? | bloquea (no escribe) |
| **G2** | ¿la grabación existe y es del usuario? | "no encontrada" / "no es tuya" |
| **G3** | ¿está en error (requiere acción)? | done → "ya procesada"; en curso → "esperá" |
| **G4** | ¿el error es reprocesable (no terminal)? | terminal → escala a N2 |
| **G5** | ¿quedan reintentos (`attempts < MAX_ATTEMPTS`)? | sin cupo → escala a N2 |

Verde G1–G5 = **camino feliz**: confirma y escribe `support_tickets` + `reprocess_requests` +
`UPDATE recordings` (subestado → `reprocessing`).

## Correr en local

```bash
# 1) Consola (no requiere dependencias externas: solo Python 3.10+)
python console.py                 # vendedor de prueba +5491100000001
python console.py +5491100000002  # vendedor suspendido (dispara G1)

# 2) Smoke test end-to-end (camino feliz + cada camino infeliz)
python tests/test_engine.py

# 3) Webhook local (requiere requirements.txt)
pip install -r requirements.txt
uvicorn server:app --reload --port 8080
```

## Teléfonos y grabaciones de prueba (en la muestra)

| Teléfono | Rol | Para qué |
|----------|-----|----------|
| `+5491100000001` | Vendedor activo (Juan…) | camino feliz y todas las consultas |
| `+5491100000002` | Vendedor suspendido | G1 rojo (bloqueo) |
| `+5491100000010` | Soporte N1 | opera cualquier grabación |

| `recording_id` | Escenario |
|----------------|-----------|
| `rec_demo_analyzer_err` | **camino feliz** → reproceso a `conversation-analyzer` |
| `rec_demo_ok` | G3 → "ya procesada" |
| `rec_demo_processing` | G3 → "en curso" |
| `rec_demo_audio_too_long` / `rec_demo_audio_purged` | G4 terminal → escala N2 |
| `rec_demo_retry_capped` | G5 → tope de reintentos → escala N2 |
| `rec_no_existe` | G2 → "no encontrada" |

## Variables de entorno

Ver [`.env.example`](./.env.example). **Meta**: `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`,
`WHATSAPP_VERIFY_TOKEN`. **Twilio**: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`.
En producción los tokens van en **Secret Manager**, no en el `.env`.

## Despliegue

Webhook desplegado en **Google Cloud Run** (HTTPS público, requerido por WhatsApp). El token va en
**Secret Manager** y el servicio corre con una **service account de mínimo privilegio**
(`secretAccessor`). La demo se realizó sobre el **sandbox de WhatsApp de Twilio** (no requiere un
Business de Meta).

Infraestructura como código y guía paso a paso en [`infra/`](./infra/): `terraform/` (APIs, service
accounts, IAM y el secreto), `DEPLOY-GCP.md` (procedimiento detallado) y `deploy.ps1`.
