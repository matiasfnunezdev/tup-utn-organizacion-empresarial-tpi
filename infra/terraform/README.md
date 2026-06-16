# Terraform — capa de provisioning (opcional, IaC)

Provisiona APIs, service accounts, IAM y el secreto. El **deploy** del servicio sigue siendo
`gcloud run deploy --source` (ver [`../DEPLOY-GCP.md`](../DEPLOY-GCP.md) §10).

## Uso

```bash
# El proyecto ya debe existir y tener billing (créalo con gcloud, paso 2 de la guía).
# Autenticación: exportá la config nombrada o una key de SA.
$env:CLOUDSDK_ACTIVE_CONFIG_NAME = "tpi-oe"   # PowerShell
# o:  $env:GOOGLE_APPLICATION_CREDENTIALS = "../.gcp/deployer-key.json"

cp terraform.tfvars.example terraform.tfvars   # completá project_id
terraform init
terraform plan
terraform apply
```

Luego cargá los tokens en los secretos y deployá:

```powershell
$tok = Read-Host "WHATSAPP_TOKEN"    ; $tok | gcloud secrets versions add whatsapp-token    --data-file=- --configuration=tpi-oe
$tw  = Read-Host "TWILIO_AUTH_TOKEN" ; $tw  | gcloud secrets versions add twilio-auth-token --data-file=- --configuration=tpi-oe
../deploy.ps1 -ProjectId "<project_id>" -AccountSid "<twilio_account_sid>"
```

## .gitignore (Terraform)

No commitear: `.terraform/`, `*.tfstate`, `*.tfstate.*`, `terraform.tfvars`, `.gcp/`.
