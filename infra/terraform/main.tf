# Capa de provisioning del Bot Vera (Infraestructura como Código).
# Provisiona: APIs habilitadas, service accounts (deploy + runtime), bindings IAM y el
# secreto del token. El DEPLOY del servicio Cloud Run se hace con `gcloud run deploy --source`
# (ver ../DEPLOY-GCP.md §10 para el porqué del híbrido).

terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

# El provider usa las credenciales/Proyecto de tu config nombrada si exportás
# CLOUDSDK_ACTIVE_CONFIG_NAME=tpi-oe, o una key de SA via GOOGLE_APPLICATION_CREDENTIALS.
provider "google" {
  project = var.project_id
  region  = var.region
}

# --- APIs ---------------------------------------------------------------------
resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "cloudbuild.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
  ])
  service            = each.value
  disable_on_destroy = false
}

# --- Service accounts ---------------------------------------------------------
resource "google_service_account" "deployer" {
  account_id   = "deployer"
  display_name = "Deployer TPI OE"
}

resource "google_service_account" "runtime" {
  account_id   = "vera-bot-run"
  display_name = "Bot Vera runtime"
}

# --- IAM: la SA de deploy puede buildear, publicar y desplegar ----------------
resource "google_project_iam_member" "deployer_roles" {
  for_each = toset(var.deployer_roles)
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.deployer.email}"
}

# --- IAM: la SA de runtime solo lee el secreto --------------------------------
resource "google_project_iam_member" "runtime_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.runtime.email}"
}

# --- Secretos de los tokens (la VERSIÓN/valor se carga con gcloud) -------------
resource "google_secret_manager_secret" "whatsapp_token" {
  secret_id = "whatsapp-token"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "twilio_auth_token" {
  secret_id = "twilio-auth-token"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}
