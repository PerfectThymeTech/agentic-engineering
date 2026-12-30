# Run with each file in infra/stages: the first test checks that file, the others
# check one wrong setting each and use their own values.
mock_provider "azurerm" {
  source          = "./tests/mocks"
  override_during = plan
}
mock_provider "azapi" {
  source          = "./tests/mocks"
  override_during = plan
}

run "stage_file_is_valid" {
  command = plan

  assert {
    condition     = alltrue([for copy in keys(local.copies) : length("ca-${local.prefix}-${copy}") <= 32])
    error_message = "A container app name can have 32 characters."
  }

  assert {
    condition     = length(local.registry_name) <= 50 && can(regex("^[a-z0-9]+$", local.registry_name))
    error_message = "A registry name has only lowercase letters and digits."
  }
}

run "rejects_unknown_mode" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "other"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_existing_vnet_without_its_id" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_create_without_an_address_range" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "create"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_create_with_a_given_network" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode          = "create"
      vnet_id       = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets       = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      address_space = "10.0.0.0/24"
    }
  }

  expect_failures = [var.network]
}

run "rejects_container_subnet_too_small" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/28", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_private_endpoint_subnet_too_small" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/29" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_address_range_instead_of_a_subnet_id" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-subnets"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_one_subnet_for_both" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-subnets"
      subnets = { containers = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/a", private_endpoints = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/a" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_prd_without_private_endpoints" {
  command = plan

  variables {
    name            = "demo"
    stage           = "prd"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_premium_without_private_endpoints" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Premium"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_previews_without_private_endpoints" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_previews_without_the_role" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.network]
}

run "rejects_route_table_for_given_subnets" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode           = "existing-subnets"
      subnets        = { containers = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/a", private_endpoints = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/b" }
      route_table_id = "table"
    }
  }

  expect_failures = [var.network]
}

run "rejects_dns_server_by_name" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode        = "existing-vnet"
      vnet_id     = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets     = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      dns_servers = ["dns.example.org"]
    }
  }

  expect_failures = [var.network]
}

run "rejects_create_with_a_given_dns_zone" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode             = "create"
      subnets          = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      address_space    = "10.0.0.0/24"
      blob_dns_zone_id = "zone"
    }
  }

  expect_failures = [var.network]
}

run "rejects_registry_dns_zone_with_basic" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode                 = "existing-vnet"
      vnet_id              = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets              = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      registry_dns_zone_id = "zone"
    }
  }

  expect_failures = [var.network]
}

run "rejects_previews_outside_int" {
  command = plan

  variables {
    name            = "demo"
    stage           = "dev"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.previews]
}

run "rejects_two_places_in_one_subnet" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-1", subnet = "10.0.0.64/27" }, { resource_group = "rg-2", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_place_too_small" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/28" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_place_in_the_group_of_the_app" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "RG-app", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.resource_groups]
}

run "rejects_previews_without_the_github_subject" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = null
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.github_subject]
}

run "rejects_unknown_registry_tier" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Standard"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.registry_tier]
}

run "rejects_unknown_stage" {
  command = plan

  variables {
    name            = "demo"
    stage           = "test"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.stage]
}

run "rejects_name_too_long" {
  command = plan

  variables {
    name            = "eleven-long"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.name]
}

run "rejects_state_account_with_a_dash" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "st-state"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  expect_failures = [var.state_account]
}

run "rejects_public_int_with_previews" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    public          = true
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.public]
}

run "rejects_place_in_the_private_endpoint_subnet" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/ENDPOINTS" }]
    network = {
      mode            = "existing-subnets"
      subnets         = { containers = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/containers", private_endpoints = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/endpoints" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_place_around_another_range" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.0/26" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.128/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_place_inside_another_range" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.32/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/26", private_endpoints = "10.0.0.64/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_a_role_name" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "existing-vnet"
      vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "Network Contributor"
    }
  }

  expect_failures = [var.network]
}

run "rejects_containers_outside_the_new_network" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "create"
      address_space   = "10.0.0.0/24"
      subnets         = { containers = "10.1.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_private_endpoints_outside_the_new_network" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.0.0.64/27" }]
    network = {
      mode            = "create"
      address_space   = "10.0.0.0/24"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.1.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_place_outside_the_new_network" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = [{ resource_group = "rg-place", subnet = "10.1.0.64/27" }]
    network = {
      mode            = "create"
      address_space   = "10.0.0.0/24"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
    }
  }

  expect_failures = [var.network]
}

run "rejects_containers_larger_than_the_new_network" {
  command = plan

  variables {
    name            = "demo"
    stage           = "int"
    github_subject  = "repo:octo/demo"
    state_account   = "ststate"
    registry_tier   = "Basic"
    resource_groups = { base = "rg-base", app = "rg-app" }
    previews        = []
    network = {
      mode          = "create"
      address_space = "10.0.0.0/27"
      subnets       = { containers = "10.0.0.0/26" }

    }
  }

  expect_failures = [var.network]
}
