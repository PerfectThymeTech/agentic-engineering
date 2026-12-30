# The app layer. Runs with each file in infra/stages.
mock_provider "azurerm" {
  source          = "./tests/mocks"
  override_during = plan
}

variables {
  image_digest = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
}

run "the_app_uses_the_shared_parts" {
  command = plan

  assert {
    condition = (
      azurerm_container_app.app.container_app_environment_id == local.environment_ids["app"] &&
      azurerm_container_app.app.resource_group_name == var.resource_groups.app &&
      azurerm_container_app.app.identity[0].identity_ids == toset([local.identity_ids["app"]])
    )
    error_message = "The app runs in its own resource group and uses the environment and the identity of the base layer."
  }

  assert {
    condition     = azurerm_container_app.app.template[0].container[0].image == "${local.registry_name}.azurecr.io/app@${var.image_digest}"
    error_message = "The image comes from the registry of the stage and is named by its digest."
  }

  assert {
    condition     = azurerm_container_app.app.registry[0].identity == local.identity_ids["app"]
    error_message = "The app signs in to the registry with its identity, not with a password."
  }

  assert {
    condition     = azurerm_container_app.app.template[0].min_replicas == 0
    error_message = "An app that nobody uses must not cost anything."
  }
}

run "the_check_runs_next_to_the_app" {
  command = plan

  assert {
    condition = (
      azurerm_container_app_job.check.container_app_environment_id == azurerm_container_app.app.container_app_environment_id &&
      azurerm_container_app_job.check.template[0].container[0].image == azurerm_container_app.app.template[0].container[0].image &&
      azurerm_container_app_job.check.replica_retry_limit == 0
    )
    error_message = "The check uses the same image in the same environment and doesn't hide a failure behind a retry."
  }
}

run "storage_is_closed_and_has_no_password" {
  command = plan

  variables {
    network = {
      vnet_id = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
    previews = []
  }

  assert {
    condition     = azurerm_storage_account.app.public_network_access == "Disabled" && !azurerm_storage_account.app.shared_access_key_enabled
    error_message = "Storage is only reachable through its private endpoint and only with an identity."
  }

  assert {
    condition = (
      azurerm_private_endpoint.storage[0].subnet_id == "${var.network.vnet_id}/subnets/snet-${local.prefix}-private-endpoints" &&
      length(azurerm_private_endpoint.storage[0].private_dns_zone_group) == 0
    )
    error_message = "The private endpoint is in the subnet of the base layer. Without a zone, the platform team registers its address."
  }
}

run "one_subnet_leaves_the_sign_in" {
  command = plan

  variables {
    stage    = "int"
    previews = []
    network = {
      vnet_id = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27" }
    }
  }

  assert {
    condition = (
      length(azurerm_private_endpoint.storage) == 0 &&
      azurerm_storage_account.app.public_network_access == "Enabled" &&
      !azurerm_storage_account.app.shared_access_key_enabled &&
      !azurerm_storage_account.app.allow_nested_items_to_be_public
    )
    error_message = "Without a private endpoint, storage is reachable from outside, but never without a sign-in."
  }
}

run "create_uses_the_new_dns_zone" {
  command = plan

  variables {
    previews = []
    network = {
      mode          = "create"
      address_space = "10.0.0.0/24"
      subnets       = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  assert {
    condition     = azurerm_private_endpoint.storage[0].private_dns_zone_group[0].private_dns_zone_ids == tolist([local.blob_dns_zone_id])
    error_message = "With create, the address is registered in the zone of the base layer."
  }
}

run "given_subnets_are_used" {
  command = plan

  variables {
    previews = []
    network = {
      mode = "existing-subnets"
      subnets = {
        containers        = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/containers"
        private_endpoints = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/endpoints"
      }
    }
  }

  assert {
    condition     = azurerm_private_endpoint.storage[0].subnet_id == var.network.subnets.private_endpoints
    error_message = "The private endpoint must use the given subnet."
  }
}

run "rejects_an_image_tag" {
  command = plan

  variables {
    image_digest = "latest"
  }

  expect_failures = [var.image_digest]
}

run "rejects_an_unknown_copy" {
  command = plan

  variables {
    copy = "preview-9"
  }

  expect_failures = [var.copy]
}
