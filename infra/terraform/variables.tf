variable "project_id" {
  type        = string
  description = "ID del proyecto GCP dedicado (NO la default). Debe existir y tener billing."
}

variable "region" {
  type        = string
  default     = "us-central1"
  description = "Región de Cloud Run."
}

variable "deployer_roles" {
  type        = list(string)
  description = "Roles de la SA de deploy (build + artifact registry + run + actAs + secretos)."
  default = [
    "roles/run.admin",
    "roles/cloudbuild.builds.editor",
    "roles/artifactregistry.admin",
    "roles/iam.serviceAccountUser",
    "roles/secretmanager.admin",
  ]
}
