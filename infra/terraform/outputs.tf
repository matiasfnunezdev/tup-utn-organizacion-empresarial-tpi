output "deployer_sa" {
  value       = google_service_account.deployer.email
  description = "Email de la SA de deploy."
}

output "runtime_sa" {
  value       = google_service_account.runtime.email
  description = "Email de la SA de runtime (pasar a --service-account en el deploy)."
}

output "secret_ids" {
  value = [
    google_secret_manager_secret.whatsapp_token.secret_id,
    google_secret_manager_secret.twilio_auth_token.secret_id,
  ]
  description = "Secret Manager: cargar las versiones con los tokens (Meta y Twilio) vía gcloud."
}
