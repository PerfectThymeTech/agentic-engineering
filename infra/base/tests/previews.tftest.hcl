# The borders of a preview place. The lists here are complete on purpose: they are
# the ones in specs/476-azure-baseline/data-model.md, and a new entry must fail.
mock_provider "azurerm" {
  source          = "./tests/mocks"
  override_during = plan
}
mock_provider "azapi" {
  source          = "./tests/mocks"
  override_during = plan
}

variables {
  stage          = "int"
  github_subject = "repo:octo/demo"
  registry_tier  = "Basic"
  previews = [
    { resource_group = "rg-place-1", subnet = "10.0.0.64/27" },
    { resource_group = "rg-place-2", subnet = "10.0.0.96/27" },
  ]
  network = {
    vnet_id         = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
    subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    dns_servers     = ["10.1.0.4", "10.1.0.5"]
    preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
  }
}

run "each_place_has_its_own_environment_and_subnet" {
  command = plan

  assert {
    condition = (
      toset(keys(azurerm_container_app_environment.stage)) == toset(["app", "preview-1", "preview-2"]) &&
      toset(keys(azapi_resource.subnet)) == toset(["app", "private-endpoints", "preview-1", "preview-2"])
    )
    error_message = "Two places need two environments and two subnets next to those of int."
  }

  assert {
    condition     = azapi_resource.subnet["preview-2"].body.properties.addressPrefix == "10.0.0.96/27" && length(azapi_resource.subnet["preview-2"].body.properties.delegations) == 1
    error_message = "The subnet of a place has its own range and is delegated to Container Apps."
  }
}

run "a_place_is_never_public" {
  command = plan

  assert {
    condition     = azurerm_container_app_environment.stage["preview-1"].internal_load_balancer_enabled && azurerm_container_app_environment.stage["preview-1"].public_network_access == "Disabled"
    error_message = "Unread code must not be reachable from the internet."
  }
}

run "outgoing_rules_are_exactly_these" {
  command = plan

  assert {
    condition = [
      for rule in local.preview_rules["preview-1"] : "${rule.priority} ${rule.access} ${join(",", rule.to)} ${rule.port}" if rule.direction == "Outbound"
      ] == [
      "100 Allow 10.0.0.64/27 *",
      "110 Allow 100.100.0.0/17,100.100.128.0/19,100.100.160.0/19,100.100.192.0/19 *",
      "120 Allow 10.0.0.32/28 443",
      "130 Allow 10.1.0.4,10.1.0.5 53",
      "200 Deny 10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,100.64.0.0/10 *",
    ]
    error_message = "A place may reach its own addresses, the private endpoints, the DNS servers and the internet. Everything else in the company network is blocked."
  }

  assert {
    condition = [
      for rule in local.preview_rules["preview-1"] : "${rule.priority} ${rule.access} ${join(",", rule.from)} ${rule.port}" if rule.direction == "Inbound"
      ] == [
      "100 Allow 10.0.0.64/27 *",
      "110 Allow 100.100.0.0/17,100.100.128.0/19,100.100.160.0/19,100.100.192.0/19 *",
      "120 Allow AzureLoadBalancer *",
      "200 Deny * *",
    ]
    error_message = "Nothing outside a place may open a connection to it."
  }

  # What Azure gets must be the same as the lists above, on both sides of each rule.
  assert {
    condition = alltrue([
      for copy in ["preview-1", "preview-2"] : toset([
        for rule in azurerm_network_security_group.stage[copy].security_rule : join(" ", concat(
          [rule.name, rule.direction, rule.priority, rule.access, rule.destination_port_range, "from"],
          rule.source_address_prefix == null ? sort(rule.source_address_prefixes) : [rule.source_address_prefix], ["to"],
          rule.destination_address_prefix == null ? sort(rule.destination_address_prefixes) : [rule.destination_address_prefix],
        ))
        ]) == toset([
        for rule in local.preview_rules[copy] : join(" ", concat(
          [rule.name, rule.direction, rule.priority, rule.access, rule.port, "from"], sort(rule.from), ["to"], sort(rule.to),
        ))
      ])
    ]) && length(azurerm_network_security_group.stage["app"].security_rule) == 0
    error_message = "The security group of a place must contain exactly these rules."
  }
}

run "without_dns_servers_there_is_no_rule_for_them" {
  command = plan

  variables {
    network = {
      vnet_id         = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  assert {
    condition     = [for rule in local.preview_rules["preview-1"] : rule if rule.port == "53"] == []
    error_message = "An empty rule would be refused by Azure."
  }
}

run "given_subnets_get_no_rules_from_here" {
  command = plan

  variables {
    previews = [{
      resource_group = "rg-place-1"
      subnet         = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/preview"
    }]
    network = {
      mode = "existing-subnets"
      subnets = {
        containers        = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/containers"
        private_endpoints = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/endpoints"
      }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  assert {
    condition     = length(azurerm_network_security_group.stage) == 0 && local.subnet_ids["preview-1"] == var.previews[0].subnet
    error_message = "With given subnets, the platform team sets the rules; the guide lists them."
  }
}

run "the_permissions_of_a_place_are_exactly_these" {
  command = plan

  # The end of each line is the place where the permission applies.
  assert {
    condition = toset([
      for key, permission in azurerm_role_assignment.stage :
      "${trimprefix(key, "preview-1: ")} | ${startswith(local.permissions[key].role, "/") ? "own role" : local.permissions[key].role} | ${regex("[^/]+/[^/]+$", permission.scope)}"
      if startswith(key, "preview-1: ")
      ]) == toset([
      "app reads images | AcrPull | registries/crmock",
      "app uses its data | Storage Blob Data Contributor | resourceGroups/rg-place-1",
      "deploy lists its place | Reader | resourceGroups/rg-place-1",
      "deploy manages apps | Container Apps Contributor | resourceGroups/rg-place-1",
      "deploy starts apps in its environment | Container Apps Contributor | managedEnvironments/cae-mock",
      "deploy manages jobs | Container Apps Jobs Contributor | resourceGroups/rg-place-1",
      "deploy starts jobs in its environment | Container Apps Jobs Contributor | managedEnvironments/cae-mock",
      "deploy manages storage | Storage Account Contributor | resourceGroups/rg-place-1",
      "deploy creates private endpoints | own role | resourceGroups/rg-place-1",
      "deploy joins the private endpoints | own role | subnets/snet-mock",
      "deploy gives the app its identity | Managed Identity Operator | userAssignedIdentities/id-mock",
      "deploy copies images | Container Registry Data Importer and Data Reader | registries/crmock",
      "deploy reads logs | Log Analytics Reader | workspaces/log-mock",
      "deploy uses its Terraform state | Storage Blob Data Contributor | containers/state-mock",
    ])
    error_message = "A place got another permission. Read data-model.md of #476 before you change this list."
  }

  assert {
    condition     = length(azurerm_role_assignment.stage) == 2 + 2 * 14
    error_message = "Every permission belongs to the app or to one of the two places."
  }

  assert {
    condition = alltrue([
      for key, permission in azurerm_role_assignment.stage :
      startswith(local.permissions[key].role, "/") ? permission.role_definition_id == var.network.preview_role_id : permission.role_definition_name == local.permissions[key].role
    ])
    error_message = "The only role of our own is the narrow one from the settings."
  }
}

run "a_given_dns_zone_can_be_joined" {
  command = plan

  variables {
    network = {
      vnet_id          = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets          = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      blob_dns_zone_id = "/subscriptions/s/resourceGroups/rg-dns/providers/Microsoft.Network/privateDnsZones/privatelink.blob.core.windows.net"
      preview_role_id  = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  assert {
    condition = (
      azurerm_role_assignment.stage["preview-1: deploy joins the DNS zone"].scope == var.network.blob_dns_zone_id &&
      azurerm_role_assignment.stage["preview-1: deploy joins the DNS zone"].role_definition_id == var.network.preview_role_id
    )
    error_message = "A place may register the address of its private endpoint, but not change the zone."
  }
}

run "only_the_environment_of_a_place_can_sign_in" {
  command = plan

  assert {
    condition = { for copy, credential in azurerm_federated_identity_credential.deploy : copy => credential.subject } == {
      preview-1 = "repo:octo/demo:environment:preview-1"
      preview-2 = "repo:octo/demo:environment:preview-2"
    }
    error_message = "Each place has its own sign-in, bound to its GitHub environment."
  }

  assert {
    condition = (
      { for copy, container in azurerm_storage_container.state : copy => container.name } == { preview-1 = "preview-1", preview-2 = "preview-2" } &&
      endswith(azurerm_storage_container.state["preview-1"].storage_account_id, "/storageAccounts/${var.state_account}")
    )
    error_message = "Each place has its own Terraform state."
  }
}

run "a_stage_without_previews_has_none_of_this" {
  command = plan

  variables {
    previews = []
  }

  assert {
    condition = (
      keys(azurerm_container_app_environment.stage) == ["app"] && length(local.preview_rules) == 0 &&
      length(azurerm_user_assigned_identity.deploy) == 0 && length(azurerm_role_assignment.stage) == 2
    )
    error_message = "Without previews, there is only the app."
  }
}

run "rejects_a_role_that_may_do_more" {
  command = plan

  override_data {
    target = data.azurerm_role_definition.preview[0]
    values = {
      permissions = [{ actions = ["Microsoft.Network/*"], not_actions = [], data_actions = [], not_data_actions = [] }]
    }
  }

  expect_failures = [data.azurerm_role_definition.preview]
}

run "rejects_a_role_that_may_read_data" {
  command = plan

  override_data {
    target = data.azurerm_role_definition.preview[0]
    values = {
      permissions = [{ actions = ["Microsoft.Network/privateEndpoints/*"], not_actions = [], data_actions = ["*"], not_data_actions = [] }]
    }
  }

  expect_failures = [data.azurerm_role_definition.preview]
}
