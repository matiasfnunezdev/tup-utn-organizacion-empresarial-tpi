# Despliegue en GCP (Cloud Run) — Bot Vera

Webhook del bot desplegado en **Cloud Run** (Meta exige un endpoint **HTTPS público**).
Esta guía replica el patrón de aislamiento de proyectos: **config nombrada propia, nunca la
`default`**, y **service accounts dedicadas**.

> ⚠️ **Regla de oro (igual que en otros proyectos):** la configuración `default` de `gcloud`
> pertenece a OTRA cuenta/organización. **Nunca** corras `gcloud config configurations activate`
> ni cambies la default. Trabajá **siempre** con `gcloud --configuration=tpi-oe ...`. Así no se
> pisa nada del entorno principal.

---

## 1. Parámetros

| Variable | Valor sugerido | Notas |
|----------|----------------|-------|
| Config gcloud | `tpi-oe` | configuración nombrada, aislada (no la default) |
| `PROJECT_ID` | `chatbotutn-NNNNN` | **único global**; nombre clave neutro (no delata el producto) + sufijo numérico |
| `REGION` | `us-central1` | misma región del resto de tus proyectos |
| Servicio Cloud Run | `vera-bot` | |
| SA de deploy | `deployer@PROJECT_ID.iam.gserviceaccount.com` | despliega (build + run) |
| SA de runtime | `vera-bot-run@PROJECT_ID.iam.gserviceaccount.com` | identidad del servicio; lee el secreto |
| Secreto | `whatsapp-token` | token de WhatsApp en Secret Manager |

Hay un script que automatiza los pasos 2–4: [`setup-gcp.ps1`](./setup-gcp.ps1). Esta guía explica
qué hace cada comando para que lo entiendas (y para el coloquio).

---

## 2. Crear el proyecto + config nombrada (NO la default)

```powershell
# Crear la config SIN activarla (no toca la default):
gcloud config configurations create tpi-oe --no-activate

# Fijar cuenta y proyecto SOBRE esa config (el flag --configuration evita cambiar la activa):
gcloud config set account TU_CUENTA_DE_PRUEBAS@gmail.com --configuration=tpi-oe
gcloud config set core/project PROJECT_ID --configuration=tpi-oe
gcloud config set run/region us-central1 --configuration=tpi-oe

# Crear el proyecto (si no existe) y enlazar billing:
gcloud projects create PROJECT_ID --name="Chatbot UTN" --configuration=tpi-oe
gcloud billing projects link PROJECT_ID --billing-account=XXXXXX-XXXXXX-XXXXXX --configuration=tpi-oe
```

> Si tu cuenta de pruebas es distinta de la habitual, primero `gcloud auth login` (agrega la
> credencial sin borrar las otras) y luego asignala a la config con `gcloud config set account ... --configuration=tpi-oe`.

---

## 3. Habilitar APIs

```powershell
gcloud services enable `
  run.googleapis.com `
  cloudbuild.googleapis.com `
  artifactregistry.googleapis.com `
  secretmanager.googleapis.com `
  --configuration=tpi-oe
```

(`run` para el servicio; `cloudbuild` + `artifactregistry` porque `run deploy --source` buildea
la imagen; `secretmanager` para el token de WhatsApp.)

---

## 4. Service accounts + permisos IAM

Dos SAs: una **despliega** (build/push/deploy) y otra es la **identidad del servicio** en runtime
(principio de mínimo privilegio: el contenedor solo necesita leer el secreto).

```powershell
# --- SA de deploy ---
gcloud iam service-accounts create deployer --display-name="Deployer TPI OE" --configuration=tpi-oe

# Roles de deploy (build + artifact registry + cloud run + actuar como la SA de runtime):
foreach ($role in @(
  "roles/run.admin",
  "roles/cloudbuild.builds.editor",
  "roles/artifactregistry.admin",
  "roles/iam.serviceAccountUser",
  "roles/secretmanager.admin"
)) {
  gcloud projects add-iam-policy-binding PROJECT_ID `
    --member="serviceAccount:deployer@PROJECT_ID.iam.gserviceaccount.com" `
    --role=$role --configuration=tpi-oe --quiet
}

# --- SA de runtime (identidad del servicio Cloud Run) ---
gcloud iam service-accounts create vera-bot-run --display-name="Bot Vera runtime" --configuration=tpi-oe

# Solo necesita leer el secreto:
gcloud projects add-iam-policy-binding PROJECT_ID `
  --member="serviceAccount:vera-bot-run@PROJECT_ID.iam.gserviceaccount.com" `
  --role="roles/secretmanager.secretAccessor" --configuration=tpi-oe --quiet
```

> Atajo pragmático: en vez de la lista fina de roles del deployer podés usar `roles/editor`
> (es lo que se usó en proyectos previos). Para el TPI conviene mostrar **mínimo privilegio**.

### (Opcional) Autenticar gcloud COMO la SA de deploy

Para que todos los deploys salgan con la SA (y no con tu usuario), generá una key y activala
**solo en esta config**:

```powershell
gcloud iam service-accounts keys create .gcp/deployer-key.json `
  --iam-account=deployer@PROJECT_ID.iam.gserviceaccount.com --configuration=tpi-oe
gcloud auth activate-service-account --key-file=.gcp/deployer-key.json --configuration=tpi-oe
```

`.gcp/` está en `.gitignore` — **la key nunca se commitea**.

---

## 5. Secreto del token de WhatsApp

```powershell
# Crear el secreto y cargar la primera versión (pegás el token cuando lo pida):
gcloud secrets create whatsapp-token --replication-policy=automatic --configuration=tpi-oe
# En PowerShell, cargar el valor sin dejarlo en el historial:
$tok = Read-Host "Pegá el WHATSAPP_TOKEN" -AsSecureString
[System.Runtime.InteropServices.Marshal]::PtrToStringAuto(
  [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($tok)) |
  gcloud secrets versions add whatsapp-token --data-file=- --configuration=tpi-oe
```

---

## 6. Deploy a Cloud Run (desde el código, sin escribir Dockerfile a mano)

Corré esto **desde la carpeta del bot** (`trabajo-practico-integrador/bot/`):

```powershell
gcloud --configuration=tpi-oe run deploy vera-bot --source . --region=us-central1 --service-account=vera-bot-run@PROJECT_ID.iam.gserviceaccount.com --set-env-vars="WHATSAPP_PHONE_NUMBER_ID=TU_PHONE_NUMBER_ID,WHATSAPP_VERIFY_TOKEN=vera-tpi-verify,GRAPH_API_VERSION=v21.0,MAX_ATTEMPTS=3" --set-secrets="WHATSAPP_TOKEN=whatsapp-token:latest" --allow-unauthenticated --min-instances=0 --max-instances=1 --memory=512Mi --cpu=1 --timeout=60 --quiet
```

- ⚠️ **PowerShell:** las comillas en `--set-env-vars="..."` son **obligatorias**. Sin ellas,
  PowerShell parte por las comas y gcloud guarda todo como UNA sola variable. Y todo en **una
  línea** (sin backticks) para `--set-env-vars`/`--set-secrets`.
- `--allow-unauthenticated`: el webhook es público (lo llama Meta).
- `--max-instances=1`: las sesiones conversacionales viven en memoria del proceso (igual criterio
  que el server MCP). `--min-instances=0`: escala a cero → gratis en reposo.

---

## 7. Verificar y obtener la URL

```powershell
gcloud --configuration=tpi-oe run services describe vera-bot --region=us-central1 --format="value(status.url)"
# Health check:
curl https://vera-bot-XXXX.a.run.app/
# -> {"service":"vera-bot","status":"ok","whatsapp_configured":true}
```

---

## 8. Conectar el webhook en el panel de Meta

1. **developers.facebook.com** → creá una **App** tipo *Business* → agregá el producto **WhatsApp**.
2. En *WhatsApp → API Setup*: copiá el **Phone number ID** (va en `WHATSAPP_PHONE_NUMBER_ID`) y el
   **token temporal** (o generá uno permanente con un *System User*). Agregá **tu número** como
   *recipient* de prueba.
3. En *Configuration → Webhook*: **Callback URL** = `https://vera-bot-XXXX.a.run.app/webhook`,
   **Verify token** = `vera-tpi-verify` (el mismo de `WHATSAPP_VERIFY_TOKEN`). Meta hace un GET
   de verificación → el server responde el `hub.challenge`.
4. **Subscribe** al campo **messages**.
5. Mandale un WhatsApp al número de prueba desde tu teléfono → el bot responde.

---

## 9. Operación

```powershell
# Logs:
gcloud --configuration=tpi-oe run services logs read vera-bot --region=us-central1 --limit=50
# Cambiar solo env vars (sin rebuild):
gcloud --configuration=tpi-oe run services update vera-bot --region=us-central1 --set-env-vars="MAX_ATTEMPTS=3"
# Redeploy tras cambios de código: repetir el paso 6.
```

---

## 10. ¿Conviene usar Terraform?

**Recomendación: híbrido.** Para *este* alcance (un servicio Cloud Run) el **deploy de la app**
conviene dejarlo en `gcloud run deploy --source` — buildea la imagen en un paso y es lo más simple.
Meter el servicio + la imagen en Terraform agrega fricción (hay que buildear/pushear la imagen
aparte y el estado "churnea" en cada revisión).

En cambio, **la capa de provisioning** (habilitar APIs, crear SAs, bindings IAM, el secreto) es
**ideal para Terraform**: es infra declarativa que se define una vez, se versiona y queda como
artefacto de *Infraestructura como Código* — un plus concreto para la rúbrica y el coloquio.

| | gcloud (script) | Terraform |
|---|---|---|
| Provisioning (APIs, SA, IAM, secreto) | [`setup-gcp.ps1`](./setup-gcp.ps1) | [`terraform/`](./terraform/) ✅ recomendado |
| Build + deploy del servicio | `run deploy --source` ✅ | posible pero con fricción |
| Estado / reproducibilidad | imperativo | declarativo, idempotente |
| Curva / tooling extra | ninguna | instalar Terraform + provider |

**Veredicto:** usá [`terraform/`](./terraform/) para provisionar (queda lindo como IaC) y `gcloud`
para deployar. Si no querés sumar tooling, [`setup-gcp.ps1`](./setup-gcp.ps1) hace lo mismo con
puro `gcloud`. Cualquiera de los dos respeta la config nombrada y las SAs dedicadas.

> Estado de Terraform: para el TPI alcanza el **estado local** (`terraform.tfstate`, gitignored).
> En equipo se usaría un backend GCS.

---

## 11. Checklist (rúbrica GitHub + PAT + infra)

- [ ] Repo público dedicado con README y commits trazables (`feat(scope): ...`).
- [ ] Push autenticado con **PAT fine-grained** (Contents: Read/Write, scope al repo).
- [ ] `.gcp/` y `.env` en `.gitignore` (sin credenciales en el historial).
- [ ] Servicio Cloud Run desplegado bajo **config nombrada** + **SA de runtime dedicada**.
- [ ] Secreto de WhatsApp en **Secret Manager** (no en env plano ni en el código).
