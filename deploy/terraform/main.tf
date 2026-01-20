# Terraform Configuration for PaddleOCR Hybrid System
# GCP Cloud Run + Supporting Infrastructure

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.0"
    }
  }

  backend "gcs" {
    bucket = "paddle-ocr-terraform-state"
    prefix = "terraform/state"
  }
}

# =============================================================================
# VARIABLES
# =============================================================================

variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
  default     = "asia-southeast1"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "gpu_min_instances" {
  description = "Minimum GPU worker instances"
  type        = number
  default     = 1
}

variable "gpu_max_instances" {
  description = "Maximum GPU worker instances"
  type        = number
  default     = 10
}

# =============================================================================
# PROVIDER CONFIGURATION
# =============================================================================

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

# =============================================================================
# NETWORKING
# =============================================================================

# VPC Network
resource "google_compute_network" "ocr_network" {
  name                    = "ocr-network-${var.environment}"
  auto_create_subnetworks = false
}

# Subnet for Cloud Run
resource "google_compute_subnetwork" "ocr_subnet" {
  name          = "ocr-subnet-${var.environment}"
  ip_cidr_range = "10.0.0.0/24"
  region        = var.region
  network       = google_compute_network.ocr_network.id

  private_ip_google_access = true
}

# VPC Connector for Cloud Run
resource "google_vpc_access_connector" "connector" {
  name          = "ocr-vpc-connector-${var.environment}"
  region        = var.region
  ip_cidr_range = "10.8.0.0/28"
  network       = google_compute_network.ocr_network.name
}

# =============================================================================
# CLOUD STORAGE
# =============================================================================

# Bucket for images
resource "google_storage_bucket" "ocr_images" {
  name     = "${var.project_id}-ocr-images-${var.environment}"
  location = var.region

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition {
      age = 7  # Delete after 7 days
    }
    action {
      type = "Delete"
    }
  }

  cors {
    origin          = ["*"]
    method          = ["GET", "PUT", "POST"]
    response_header = ["*"]
    max_age_seconds = 3600
  }
}

# Bucket for results
resource "google_storage_bucket" "ocr_results" {
  name     = "${var.project_id}-ocr-results-${var.environment}"
  location = var.region

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition {
      age = 30  # Delete after 30 days
    }
    action {
      type = "Delete"
    }
  }
}

# Bucket for models (multi-regional for performance)
resource "google_storage_bucket" "ocr_models" {
  name     = "${var.project_id}-ocr-models"
  location = "ASIA"

  uniform_bucket_level_access = true
}

# =============================================================================
# PUB/SUB
# =============================================================================

# Topic for GPU jobs
resource "google_pubsub_topic" "ocr_jobs_gpu" {
  name = "ocr-jobs-gpu-${var.environment}"

  message_retention_duration = "86400s"  # 24 hours
}

# Topic for CPU jobs
resource "google_pubsub_topic" "ocr_jobs_cpu" {
  name = "ocr-jobs-cpu-${var.environment}"

  message_retention_duration = "86400s"
}

# Topic for results
resource "google_pubsub_topic" "ocr_results" {
  name = "ocr-results-${var.environment}"

  message_retention_duration = "86400s"
}

# Dead letter topic
resource "google_pubsub_topic" "ocr_dead_letter" {
  name = "ocr-dead-letter-${var.environment}"
}

# Subscription for GPU workers
resource "google_pubsub_subscription" "gpu_worker_sub" {
  name  = "ocr-jobs-gpu-sub-${var.environment}"
  topic = google_pubsub_topic.ocr_jobs_gpu.name

  ack_deadline_seconds = 300

  push_config {
    push_endpoint = google_cloud_run_service.gpu_worker.status[0].url
  }

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.ocr_dead_letter.id
    max_delivery_attempts = 5
  }

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }
}

# =============================================================================
# MEMORYSTORE (REDIS)
# =============================================================================

resource "google_redis_instance" "cache" {
  name           = "ocr-redis-${var.environment}"
  tier           = "STANDARD_HA"
  memory_size_gb = 5
  region         = var.region

  authorized_network = google_compute_network.ocr_network.id

  redis_version = "REDIS_7_0"
  display_name  = "OCR Redis Cache"

  persistence_config {
    persistence_mode    = "RDB"
    rdb_snapshot_period = "ONE_HOUR"
  }
}

# =============================================================================
# CLOUD SQL (POSTGRESQL)
# =============================================================================

resource "google_sql_database_instance" "main" {
  name             = "ocr-postgres-${var.environment}"
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier = "db-custom-2-8192"  # 2 vCPU, 8GB RAM

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.ocr_network.id
    }

    backup_configuration {
      enabled                        = true
      start_time                     = "02:00"
      point_in_time_recovery_enabled = true
    }

    database_flags {
      name  = "max_connections"
      value = "200"
    }
  }

  deletion_protection = var.environment == "prod"
}

resource "google_sql_database" "ocr_db" {
  name     = "ocr_db"
  instance = google_sql_database_instance.main.name
}

# =============================================================================
# FIRESTORE
# =============================================================================

resource "google_firestore_database" "results" {
  project     = var.project_id
  name        = "(default)"
  location_id = var.region
  type        = "FIRESTORE_NATIVE"
}

# =============================================================================
# SERVICE ACCOUNTS
# =============================================================================

# Service account for Job Hub
resource "google_service_account" "job_hub" {
  account_id   = "ocr-job-hub-${var.environment}"
  display_name = "OCR Job Hub Service Account"
}

# Service account for GPU workers
resource "google_service_account" "gpu_worker" {
  account_id   = "ocr-gpu-worker-${var.environment}"
  display_name = "OCR GPU Worker Service Account"
}

# IAM bindings for Job Hub
resource "google_project_iam_member" "job_hub_pubsub" {
  project = var.project_id
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.job_hub.email}"
}

resource "google_project_iam_member" "job_hub_storage" {
  project = var.project_id
  role    = "roles/storage.admin"
  member  = "serviceAccount:${google_service_account.job_hub.email}"
}

resource "google_project_iam_member" "job_hub_firestore" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.job_hub.email}"
}

# IAM bindings for GPU workers
resource "google_project_iam_member" "gpu_worker_storage" {
  project = var.project_id
  role    = "roles/storage.objectViewer"
  member  = "serviceAccount:${google_service_account.gpu_worker.email}"
}

resource "google_project_iam_member" "gpu_worker_pubsub" {
  project = var.project_id
  role    = "roles/pubsub.subscriber"
  member  = "serviceAccount:${google_service_account.gpu_worker.email}"
}

# =============================================================================
# ARTIFACT REGISTRY
# =============================================================================

resource "google_artifact_registry_repository" "ocr_images" {
  location      = var.region
  repository_id = "ocr-images"
  description   = "Docker images for OCR services"
  format        = "DOCKER"
}

# =============================================================================
# CLOUD RUN - JOB HUB
# =============================================================================

resource "google_cloud_run_service" "job_hub" {
  name     = "ocr-job-hub-${var.environment}"
  location = var.region

  template {
    spec {
      service_account_name = google_service_account.job_hub.email

      containers {
        image = "${var.region}-docker.pkg.dev/${var.project_id}/ocr-images/job-hub:latest"

        resources {
          limits = {
            cpu    = "4"
            memory = "8Gi"
          }
        }

        env {
          name  = "APP_ENV"
          value = var.environment
        }

        env {
          name  = "REDIS_URL"
          value = "redis://${google_redis_instance.cache.host}:6379"
        }

        env {
          name  = "DATABASE_URL"
          value = "postgresql://postgres:${random_password.db_password.result}@${google_sql_database_instance.main.private_ip_address}:5432/ocr_db"
        }

        env {
          name  = "PUBSUB_PROJECT"
          value = var.project_id
        }

        ports {
          container_port = 8080
        }

        startup_probe {
          http_get {
            path = "/health"
          }
          initial_delay_seconds = 10
          timeout_seconds       = 5
          period_seconds        = 10
          failure_threshold     = 3
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale"        = "2"
        "autoscaling.knative.dev/maxScale"        = "10"
        "run.googleapis.com/vpc-access-connector" = google_vpc_access_connector.connector.id
        "run.googleapis.com/vpc-access-egress"    = "private-ranges-only"
        "run.googleapis.com/startup-cpu-boost"    = "true"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  autogenerate_revision_name = true
}

# =============================================================================
# CLOUD RUN - GPU WORKER
# =============================================================================

resource "google_cloud_run_service" "gpu_worker" {
  provider = google-beta
  name     = "ocr-gpu-worker-${var.environment}"
  location = var.region

  template {
    spec {
      service_account_name = google_service_account.gpu_worker.email

      containers {
        image = "${var.region}-docker.pkg.dev/${var.project_id}/ocr-images/gpu-worker:latest"

        resources {
          limits = {
            cpu                        = "8"
            memory                     = "32Gi"
            "nvidia.com/gpu" = "1"
          }
        }

        env {
          name  = "WORKER_TYPE"
          value = "cloud_gpu"
        }

        env {
          name  = "OCR_USE_GPU"
          value = "true"
        }

        env {
          name  = "HUB_URL"
          value = google_cloud_run_service.job_hub.status[0].url
        }

        env {
          name  = "REDIS_URL"
          value = "redis://${google_redis_instance.cache.host}:6379"
        }

        ports {
          container_port = 8080
        }

        startup_probe {
          http_get {
            path = "/health"
          }
          initial_delay_seconds = 30
          timeout_seconds       = 10
          period_seconds        = 10
          failure_threshold     = 6
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale"        = tostring(var.gpu_min_instances)
        "autoscaling.knative.dev/maxScale"        = tostring(var.gpu_max_instances)
        "run.googleapis.com/vpc-access-connector" = google_vpc_access_connector.connector.id
        "run.googleapis.com/vpc-access-egress"    = "private-ranges-only"
        "run.googleapis.com/startup-cpu-boost"    = "true"
        "run.googleapis.com/gpu-type"             = "nvidia-l4"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  autogenerate_revision_name = true
}

# =============================================================================
# LOAD BALANCER
# =============================================================================

resource "google_compute_global_address" "default" {
  name = "ocr-lb-ip-${var.environment}"
}

resource "google_compute_region_network_endpoint_group" "job_hub_neg" {
  name                  = "ocr-job-hub-neg-${var.environment}"
  network_endpoint_type = "SERVERLESS"
  region                = var.region

  cloud_run {
    service = google_cloud_run_service.job_hub.name
  }
}

resource "google_compute_backend_service" "default" {
  name = "ocr-backend-${var.environment}"

  backend {
    group = google_compute_region_network_endpoint_group.job_hub_neg.id
  }
}

# =============================================================================
# SECRETS
# =============================================================================

resource "random_password" "db_password" {
  length  = 32
  special = false
}

resource "google_secret_manager_secret" "db_password" {
  secret_id = "ocr-db-password-${var.environment}"

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = random_password.db_password.result
}

# =============================================================================
# MONITORING
# =============================================================================

# Alert policy for high error rate
resource "google_monitoring_alert_policy" "high_error_rate" {
  display_name = "OCR High Error Rate"
  combiner     = "OR"

  conditions {
    display_name = "Error rate > 5%"

    condition_threshold {
      filter          = "resource.type = \"cloud_run_revision\" AND metric.type = \"run.googleapis.com/request_count\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.05
      duration        = "300s"

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
      }
    }
  }

  notification_channels = []  # Add notification channels

  alert_strategy {
    auto_close = "86400s"
  }
}

# =============================================================================
# OUTPUTS
# =============================================================================

output "job_hub_url" {
  description = "URL of the Job Hub Gateway"
  value       = google_cloud_run_service.job_hub.status[0].url
}

output "gpu_worker_url" {
  description = "URL of the GPU Worker"
  value       = google_cloud_run_service.gpu_worker.status[0].url
}

output "redis_host" {
  description = "Redis instance host"
  value       = google_redis_instance.cache.host
  sensitive   = true
}

output "db_connection_name" {
  description = "Cloud SQL connection name"
  value       = google_sql_database_instance.main.connection_name
}

output "load_balancer_ip" {
  description = "Load balancer IP address"
  value       = google_compute_global_address.default.address
}
