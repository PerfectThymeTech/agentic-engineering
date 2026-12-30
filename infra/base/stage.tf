# The settings of a stage, their rules, and the names that follow from them.
# This file is identical in base/ and app/; CI compares the two.
# The guide explains every setting: docs/azure.md

variable "name" {
  description = "Short name of the project. Part of all names in Azure."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{2,9}$", var.name))
    error_message = "name: use 3 to 10 lowercase letters or digits, and start with a letter."
  }
}

variable "stage" {
  description = "int, dev, tst or prd."
  type        = string

  validation {
    condition     = contains(["int", "dev", "tst", "prd"], var.stage)
    error_message = "stage: use int, dev, tst or prd."
  }
}

variable "location" {
  description = "Azure region of the stage. The same as the region of the network."
  type        = string
}

variable "github_subject" {
  description = "How GitHub names this repository when it signs in to Azure. Only for preview places."
  type        = string
  default     = null

  validation {
    condition     = length(var.previews) == 0 || can(regex("^repo:[^/:]+/[^/:]+$", var.github_subject))
    error_message = "github_subject: preview places need it, in the form repo:<owner>/<repository>."
  }
}

variable "state_account" {
  description = "Storage account for Terraform's state, in the base resource group."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.state_account))
    error_message = "state_account: use the name of a storage account, 3 to 24 lowercase letters or digits."
  }
}

variable "public" {
  description = "Whether the app is reachable from the internet."
  type        = bool
  default     = false

  validation {
    condition     = !var.public || length(var.previews) == 0
    error_message = "public, previews: int can't be public while it has preview places, because they could reach it over the internet."
  }
}

variable "registry_tier" {
  description = "Basic, or Premium for a registry without public access."
  type        = string
  default     = "Basic"

  validation {
    condition     = contains(["Basic", "Premium"], var.registry_tier)
    error_message = "registry_tier: use Basic or Premium."
  }
}

variable "resource_groups" {
  description = "Existing resource groups for the shared part and for the app."
  type = object({
    base = string
    app  = string
  })

  validation {
    condition = length(distinct([
      for group in concat(values(var.resource_groups), var.previews[*].resource_group) : lower(group)
    ])) == length(var.previews) + 2
    error_message = "resource_groups: base, app and every preview place need different resource groups."
  }
}

variable "previews" {
  description = "One entry per preview place."
  type = list(object({
    resource_group = string
    subnet         = string
  }))
  default = []

  validation {
    condition     = length(var.previews) == 0 || var.stage == "int"
    error_message = "previews: only int can have preview places."
  }
}

variable "network" {
  description = "Who provides the network, and which parts of it the stage uses."
  type = object({
    mode          = optional(string, "existing-vnet")
    vnet_id       = optional(string)
    address_space = optional(string)
    subnets = object({
      containers        = string
      private_endpoints = optional(string)
    })
    route_table_id       = optional(string)
    dns_servers          = optional(list(string), [])
    blob_dns_zone_id     = optional(string)
    registry_dns_zone_id = optional(string)
    preview_role_id      = optional(string)
  })

  validation {
    condition     = contains(["existing-vnet", "existing-subnets", "create"], var.network.mode)
    error_message = "network.mode: use existing-vnet, existing-subnets or create."
  }

  validation {
    condition     = (var.network.mode == "existing-vnet") == can(regex("/virtualNetworks/[^/]+$", var.network.vnet_id))
    error_message = "network.vnet_id: existing-vnet needs the ID of the network. The other modes don't use it."
  }

  validation {
    condition     = (var.network.mode == "create") == can(cidrhost(var.network.address_space, 0))
    error_message = "network.address_space: create needs the address range of the new network. The other modes don't use it."
  }

  validation {
    condition = var.network.mode == "existing-subnets" ? (
      can(regex("/subnets/[^/]+$", var.network.subnets.containers))
      ) : (
      can(cidrhost(var.network.subnets.containers, 0)) && try(tonumber(split("/", var.network.subnets.containers)[1]) <= 27, false)
    )
    error_message = "network.subnets.containers: use an address range of at least /27, or with existing-subnets the ID of the subnet."
  }

  validation {
    condition = var.network.subnets.private_endpoints == null || (var.network.mode == "existing-subnets" ? (
      can(regex("/subnets/[^/]+$", var.network.subnets.private_endpoints))
      ) : (
      can(cidrhost(var.network.subnets.private_endpoints, 0)) && try(tonumber(split("/", var.network.subnets.private_endpoints)[1]) <= 28, false)
    ))
    error_message = "network.subnets.private_endpoints: use an address range of at least /28, or with existing-subnets the ID of the subnet."
  }

  validation {
    condition     = var.network.subnets.private_endpoints != null || (var.stage != "prd" && length(var.previews) == 0 && var.registry_tier == "Basic")
    error_message = "network.subnets.private_endpoints: prd, preview places and a Premium registry need this subnet."
  }

  validation {
    condition     = var.network.route_table_id == null || var.network.mode != "existing-subnets"
    error_message = "network.route_table_id: with existing-subnets, the platform team sets the route table."
  }

  validation {
    condition     = alltrue([for server in var.network.dns_servers : can(cidrhost("${server}/32", 0))])
    error_message = "network.dns_servers: use IPv4 addresses."
  }

  validation {
    condition     = var.network.mode != "create" || (var.network.blob_dns_zone_id == null && var.network.registry_dns_zone_id == null)
    error_message = "network.blob_dns_zone_id, network.registry_dns_zone_id: create makes its own zones, so leave them out."
  }

  validation {
    condition     = var.network.registry_dns_zone_id == null || var.registry_tier == "Premium"
    error_message = "network.registry_dns_zone_id: only a Premium registry uses it."
  }

  validation {
    condition     = length(var.previews) == 0 || can(regex("(?i)^/subscriptions/[^/]+/providers/Microsoft.Authorization/roleDefinitions/[0-9a-f-]{36}$", var.network.preview_role_id))
    error_message = "network.preview_role_id: preview places need the ID of this role. The guide shows how to create it."
  }

  validation {
    condition = var.network.mode != "create" || alltrue([
      for range in compact(concat(values(var.network.subnets), var.previews[*].subnet)) : try(
        tonumber(split("/", range)[1]) >= tonumber(split("/", var.network.address_space)[1]) &&
        cidrhost("${split("/", range)[0]}/${split("/", var.network.address_space)[1]}", 0) == cidrhost(var.network.address_space, 0),
        true
      )
    ])
    error_message = "network.address_space: with create, all subnets, also those of the previews, must be inside this address range."
  }

  # Two ranges overlap if one contains the other: then the smaller one, cut to the
  # size of the larger one, starts at the same address.
  validation {
    condition = alltrue(flatten([
      for i, one in compact(concat(values(var.network.subnets), var.previews[*].subnet)) : [
        for j, other in compact(concat(values(var.network.subnets), var.previews[*].subnet)) : i == j || (
          var.network.mode == "existing-subnets"
          ? lower(one) != lower(other)
          : try(cidrhost("${split("/", other)[0]}/${split("/", one)[1]}", 0) != cidrhost(one, 0), true)
        )
      ]
    ]))
    error_message = "network.subnets, previews: every subnet must be a different one, and address ranges can't overlap."
  }

  validation {
    condition = var.network.mode == "existing-subnets" ? alltrue([
      for preview in var.previews : can(regex("/subnets/[^/]+$", preview.subnet))
      ]) : alltrue([
      for preview in var.previews : can(cidrhost(preview.subnet, 0)) && try(tonumber(split("/", preview.subnet)[1]) <= 27, false)
    ])
    error_message = "previews: each subnet is an address range of at least /27, or with existing-subnets its ID."
  }
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
}

data "azurerm_client_config" "current" {}

locals {
  prefix        = "${var.name}-${var.stage}"
  base_group_id = "/subscriptions/${data.azurerm_client_config.current.subscription_id}/resourceGroups/${var.resource_groups.base}"

  # A copy is one instance of the app: "app", "preview-1", "preview-2" and so on.
  copies = merge(
    { app = { resource_group = var.resource_groups.app, subnet = var.network.subnets.containers } },
    { for index, preview in var.previews : "preview-${index + 1}" => preview },
  )

  # The base layer creates these parts; the app layer only needs their IDs.
  environment_ids = { for copy in keys(local.copies) : copy => "${local.base_group_id}/providers/Microsoft.App/managedEnvironments/cae-${local.prefix}-${copy}" }
  identity_ids    = { for copy in keys(local.copies) : copy => "${local.base_group_id}/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-${local.prefix}-${copy}" }
  registry_name   = "cr${var.name}${var.stage}${substr(sha1(lower(local.base_group_id)), 0, 6)}"

  vnet_id = var.network.mode == "create" ? "${local.base_group_id}/providers/Microsoft.Network/virtualNetworks/vnet-${local.prefix}" : var.network.vnet_id
  private_endpoints_subnet_id = (
    var.network.subnets.private_endpoints == null || var.network.mode == "existing-subnets"
    ? var.network.subnets.private_endpoints
    : "${local.vnet_id}/subnets/snet-${local.prefix}-private-endpoints"
  )
  blob_dns_zone_id = var.network.mode == "create" ? "${local.base_group_id}/providers/Microsoft.Network/privateDnsZones/privatelink.blob.core.windows.net" : var.network.blob_dns_zone_id
}
