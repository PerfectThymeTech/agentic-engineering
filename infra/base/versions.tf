terraform {
  required_version = "= 1.17.3"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "= 5.16.0"
    }
    # Only for subnets: they need their security group in the same request.
    azapi = {
      source  = "Azure/azapi"
      version = "= 2.14.0"
    }
  }

  # The storage account and the container come from the command line.
  backend "azurerm" {
    use_azuread_auth = true
  }
}

# The sign-in and the subscription come from the environment (ARM_* variables).
provider "azurerm" {
  features {}

  resource_provider_registrations = "none"
  storage_use_azuread             = true
}

provider "azapi" {}
