<#
  deploy.ps1 — Deploy del webhook a Cloud Run desde el código fuente.
  Corré desde la carpeta del bot (la que tiene Dockerfile / server.py).

  Uso:
    ../infra/deploy.ps1 -ProjectId "chatbotutn-12345" -PhoneNumberId "1234567890"
#>
param(
  [Parameter(Mandatory = $true)][string]$ProjectId,
  [Parameter(Mandatory = $true)][string]$PhoneNumberId,
  [string]$Region = "us-central1",
  [string]$Config = "tpi-oe",
  [string]$Service = "vera-bot",
  [string]$VerifyToken = "vera-tpi-verify"
)

$runtime = "vera-bot-run@$ProjectId.iam.gserviceaccount.com"

# IMPORTANTE: --set-env-vars en UNA línea y ENTRE COMILLAS (si no, PowerShell parte por las comas).
$envVars = "WHATSAPP_PHONE_NUMBER_ID=$PhoneNumberId,WHATSAPP_VERIFY_TOKEN=$VerifyToken,GRAPH_API_VERSION=v21.0,MAX_ATTEMPTS=3"

gcloud --configuration=$Config run deploy $Service --source . --region=$Region --service-account=$runtime --set-env-vars="$envVars" --set-secrets="WHATSAPP_TOKEN=whatsapp-token:latest" --allow-unauthenticated --min-instances=0 --max-instances=1 --memory=512Mi --cpu=1 --timeout=60 --quiet

Write-Host "`nURL del servicio:" -ForegroundColor Green
gcloud --configuration=$Config run services describe $Service --region=$Region --format="value(status.url)"
Write-Host "Configurá el webhook en Meta con esa URL + /webhook y verify token '$VerifyToken'."
