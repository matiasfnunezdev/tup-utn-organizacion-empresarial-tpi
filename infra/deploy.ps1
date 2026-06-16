<#
  deploy.ps1 — Deploy del webhook a Cloud Run desde el código fuente.
  Corré desde la carpeta del bot (la que tiene Dockerfile / server.py).

  Uso (Twilio o Meta; podés pasar uno u ambos):
    ../infra/deploy.ps1 -ProjectId "chatbotutn-12345" -AccountSid "ACxxxx"      # Twilio (lo usado)
    ../infra/deploy.ps1 -ProjectId "chatbotutn-12345" -PhoneNumberId "1234567890"  # Meta
#>
param(
  [Parameter(Mandatory = $true)][string]$ProjectId,
  [string]$PhoneNumberId = "",                      # Meta (opcional)
  [string]$AccountSid = "",                         # Twilio (opcional)
  [string]$TwilioFrom = "whatsapp:+14155238886",    # número del sandbox de Twilio
  [string]$Region = "us-central1",
  [string]$Config = "tpi-oe",
  [string]$Service = "vera-bot",
  [string]$VerifyToken = "vera-tpi-verify"
)

$runtime = "vera-bot-run@$ProjectId.iam.gserviceaccount.com"

# IMPORTANTE: --set-env-vars en UNA línea y ENTRE COMILLAS (si no, PowerShell parte por las comas).
# Se setean ambos proveedores; el bot usa el adaptador del canal por el que llega cada mensaje.
$envVars = "WHATSAPP_PHONE_NUMBER_ID=$PhoneNumberId,WHATSAPP_VERIFY_TOKEN=$VerifyToken,GRAPH_API_VERSION=v21.0,TWILIO_ACCOUNT_SID=$AccountSid,TWILIO_WHATSAPP_FROM=$TwilioFrom,MAX_ATTEMPTS=3"

gcloud --configuration=$Config run deploy $Service --source . --region=$Region --service-account=$runtime --set-env-vars="$envVars" --set-secrets="WHATSAPP_TOKEN=whatsapp-token:latest,TWILIO_AUTH_TOKEN=twilio-auth-token:latest" --allow-unauthenticated --min-instances=0 --max-instances=1 --memory=512Mi --cpu=1 --timeout=60 --quiet

Write-Host "`nURL del servicio:" -ForegroundColor Green
gcloud --configuration=$Config run services describe $Service --region=$Region --format="value(status.url)"
Write-Host "Webhook -> Twilio sandbox: esa URL + /twilio/webhook (POST). Meta (alternativa): + /webhook con verify token '$VerifyToken'."
