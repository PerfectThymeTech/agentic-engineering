# One copy of the app: the app itself, its check and its data. It creates no
# identity and no permission; those are in the base layer. So this layer can run
# with the few rights of a preview place.

variable "copy" {
  description = "Which copy this is: app, or preview-1, preview-2 and so on."
  type        = string
  default     = "app"

  validation {
    condition     = contains(keys(local.copies), var.copy)
    error_message = "copy: use app, or preview-1 for the first entry in previews, preview-2 for the second and so on."
  }
}

variable "image_digest" {
  description = "Digest of the image app in the registry of the stage. A digest always names the same image, a tag doesn't."
  type        = string

  validation {
    condition     = can(regex("^sha256:[0-9a-f]{64}$", var.image_digest))
    error_message = "image_digest: use the digest of the image, sha256: and 64 characters."
  }
}

locals {
  resource_group  = local.copies[var.copy].resource_group
  registry_server = "${local.registry_name}.azurecr.io"
  image           = "${local.registry_server}/app@${var.image_digest}"

  # At most 24 characters, and unique in the whole of Azure.
  storage_name = join("", [
    "st", var.name, var.stage, replace(replace(var.copy, "preview-", "p"), "app", ""), substr(sha1(lower("${local.base_group_id}/${var.copy}")), 0, 6)
  ])
}

resource "azurerm_container_app" "app" {
  name                         = "ca-${local.prefix}-${var.copy}"
  resource_group_name          = local.resource_group
  container_app_environment_id = local.environment_ids[var.copy]
  workload_profile_name        = "Consumption"
  revision_mode                = "Single" # a new version gets traffic only when it's healthy
  tags                         = var.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [local.identity_ids[var.copy]]
  }

  registry {
    server   = local.registry_server
    identity = local.identity_ids[var.copy]
  }

  ingress {
    # "External" ends at the border of the container environment. That one is
    # internal unless public = true, so it means: reachable from the network.
    external_enabled = var.copy == "app"
    target_port      = 8080

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 0
    max_replicas = 2

    container {
      name   = "app"
      image  = local.image
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "STORAGE_URL"
        value = "${azurerm_storage_account.app.primary_blob_endpoint}${azurerm_storage_container.data.name}"
      }

      env {
        name  = "AZURE_CLIENT_ID"
        value = data.azurerm_user_assigned_identity.app.client_id
      }

      startup_probe {
        transport = "HTTP"
        port      = 8080
        path      = "/healthz"
      }

      readiness_probe {
        transport = "HTTP"
        port      = 8080
        path      = "/healthz"
      }
    }
  }
}

data "azurerm_user_assigned_identity" "app" {
  name                = "id-${local.prefix}-${var.copy}"
  resource_group_name = var.resource_groups.base
}

# Checks the running app from inside its container environment. It starts by hand
# or from a workflow and ends with success or failure.
resource "azurerm_container_app_job" "check" {
  name                         = "caj-${local.prefix}-${var.copy}"
  resource_group_name          = local.resource_group
  location                     = var.location
  container_app_environment_id = local.environment_ids[var.copy]
  workload_profile_name        = "Consumption"
  replica_timeout_in_seconds   = 300
  replica_retry_limit          = 0
  tags                         = var.tags

  manual_trigger_config {
    parallelism              = 1
    replica_completion_count = 1
  }

  identity {
    type         = "UserAssigned"
    identity_ids = [local.identity_ids[var.copy]]
  }

  registry {
    server   = local.registry_server
    identity = local.identity_ids[var.copy]
  }

  template {
    container {
      name    = "check"
      image   = local.image
      command = ["python", "check.py"]
      cpu     = 0.25
      memory  = "0.5Gi"

      env {
        name  = "APP_URL"
        value = "https://${azurerm_container_app.app.ingress[0].fqdn}"
      }
    }
  }
}

# The data of this copy. Only identities can use it: there is no key.
resource "azurerm_storage_account" "app" {
  name                     = local.storage_name
  resource_group_name      = local.resource_group
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  tags                     = var.tags

  shared_access_key_enabled       = false
  allow_nested_items_to_be_public = false
  min_tls_version                 = "TLS1_2"
  public_network_access           = local.private_endpoints_subnet_id == null ? "Enabled" : "Disabled"
}

resource "azurerm_storage_container" "data" {
  name               = "data"
  storage_account_id = azurerm_storage_account.app.id
}

resource "azurerm_private_endpoint" "storage" {
  count = local.private_endpoints_subnet_id == null ? 0 : 1

  name                = "pep-${local.storage_name}"
  resource_group_name = local.resource_group
  location            = var.location
  subnet_id           = local.private_endpoints_subnet_id
  tags                = var.tags

  private_service_connection {
    name                           = "storage"
    private_connection_resource_id = azurerm_storage_account.app.id
    subresource_names              = ["blob"]
    is_manual_connection           = false
  }

  # Without a zone in the settings, the platform team registers the address.
  dynamic "private_dns_zone_group" {
    for_each = local.blob_dns_zone_id == null ? [] : [1]

    content {
      name                 = "storage"
      private_dns_zone_ids = [local.blob_dns_zone_id]
    }
  }
}

output "app_url" {
  value = "https://${azurerm_container_app.app.ingress[0].fqdn}"
}

output "check_job" {
  value = azurerm_container_app_job.check.name
}

output "registry" {
  description = "deploy.sh reads it from the plan, to import the image before it is used."
  value       = local.registry_name
}
