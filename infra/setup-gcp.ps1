<#
  setup-gcp.ps1 — Provisiona la infra del Bot Vera en GCP con puro gcloud.
  Replica el patrón de aislamiento: config NOMBRADA (nunca la default) + SAs dedicadas.

  Uso (PowerShell, desde infra/):
    ./setup-gcp.ps1 -ProjectId "chatbotutn-12345" -Account "tu-cuenta@gmail.com" `
                    -BillingAccount "XXXXXX-XXXXXX-XXXXXX"

  NO activa la config (no toca tu entorno principal). Todos los comandos usan --configuration.
  Re-ejecutable: los "already exists" son inofensivos.
#>
param(
  [Parameter(Mandatory = $true)][string]$ProjectId,
  [Parameter(Mandatory = $true)][string]$Account,
  [string]$BillingAccount = "",
  [string]$Region = "us-central1",
  [string]$Config = "tpi-oe"
)

$ErrorActionPreference = "Continue"
$deployer = "deployer@$ProjectId.iam.gserviceaccount.com"
$runtime  = "vera-bot-run@$ProjectId.iam.gserviceaccount.com"

function gc { gcloud @args --configuration=$Config }

Write-Host "==> 1) Config nombrada '$Config' (sin activar, no toca la default)" -ForegroundColor Cyan
gcloud config configurations create $Config --no-activate 2>$null
gc config set account $Account
gc config set core/project $ProjectId
gc config set run/region $Region

Write-Host "==> 2) Proyecto + billing" -ForegroundColor Cyan
gcloud projects create $ProjectId --name="Chatbot UTN" --configuration=$Config 2>$null
if ($BillingAccount -ne "") {
  gc billing projects link $ProjectId --billing-account=$BillingAccount
} else {
  Write-Host "   (sin -BillingAccount: enlazá el billing manualmente antes de habilitar APIs)" -ForegroundColor Yellow
}

Write-Host "==> 3) Habilitar APIs" -ForegroundColor Cyan
gc services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com

Write-Host "==> 4) Service accounts" -ForegroundColor Cyan
gc iam service-accounts create deployer --display-name="Deployer TPI OE" 2>$null
gc iam service-accounts create vera-bot-run --display-name="Bot Vera runtime" 2>$null

Write-Host "==> 5) Roles IAM (deployer: build/deploy; runtime: leer secreto)" -ForegroundColor Cyan
$deployerRoles = @(
  "roles/run.admin",
  "roles/cloudbuild.builds.editor",
  "roles/artifactregistry.admin",
  "roles/iam.serviceAccountUser",
  "roles/secretmanager.admin"
)
foreach ($role in $deployerRoles) {
  gc projects add-iam-policy-binding $ProjectId --member="serviceAccount:$deployer" --role=$role --quiet | Out-Null
}
gc projects add-iam-policy-binding $ProjectId --member="serviceAccount:$runtime" --role="roles/secretmanager.secretAccessor" --quiet | Out-Null

Write-Host "==> 6) Secretos whatsapp-token + twilio-auth-token (creá las versiones con los tokens después)" -ForegroundColor Cyan
gc secrets create whatsapp-token   --replication-policy=automatic 2>$null
gc secrets create twilio-auth-token --replication-policy=automatic 2>$null
Write-Host "   Cargá cada token con (ejemplo whatsapp-token; idem twilio-auth-token):" -ForegroundColor Yellow
Write-Host '   $tok = Read-Host "token" ; $tok | gcloud secrets versions add whatsapp-token --data-file=- --configuration=tpi-oe'

Write-Host "`n==> LISTO. Próximo paso: deploy (ver deploy.ps1 o el paso 6 de DEPLOY-GCP.md)" -ForegroundColor Green
Write-Host "   deployer SA: $deployer"
Write-Host "   runtime  SA: $runtime"
