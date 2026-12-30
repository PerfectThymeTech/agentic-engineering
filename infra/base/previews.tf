# Preview places: here, code from pull requests runs before anybody has read it.
# It may change everything in its place and nothing outside it. The borders are
# the network rules and the permissions in this file.

locals {
  # Company networks use these ranges. The tag VirtualNetwork would be shorter, but
  # with a route to a central firewall it could mean the whole internet.
  private_ranges = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10"]

  # Container Apps reserves these addresses for the inside of an environment.
  environment_range = "100.100.0.0/16"

  # With existing-subnets, the platform team sets these rules (docs/azure.md).
  preview_rules = var.network.mode == "existing-subnets" ? {} : {
    for copy, settings in local.copies : copy => concat(
      [
        { name = "to-own-subnet", direction = "Outbound", priority = 100, access = "Allow", from = ["*"], to = [settings.subnet], port = "*" },
        { name = "to-own-environment", direction = "Outbound", priority = 110, access = "Allow", from = ["*"], to = [local.environment_range], port = "*" },
        { name = "to-private-endpoints", direction = "Outbound", priority = 120, access = "Allow", from = ["*"], to = [var.network.subnets.private_endpoints], port = "443" },
      ],
      length(var.network.dns_servers) == 0 ? [] : [
        { name = "to-dns-servers", direction = "Outbound", priority = 130, access = "Allow", from = ["*"], to = var.network.dns_servers, port = "53" },
      ],
      [
        { name = "to-company-network", direction = "Outbound", priority = 200, access = "Deny", from = ["*"], to = local.private_ranges, port = "*" },
        { name = "from-own-subnet", direction = "Inbound", priority = 100, access = "Allow", from = [settings.subnet], to = ["*"], port = "*" },
        { name = "from-own-environment", direction = "Inbound", priority = 110, access = "Allow", from = [local.environment_range], to = ["*"], port = "*" },
        { name = "from-load-balancer", direction = "Inbound", priority = 120, access = "Allow", from = ["AzureLoadBalancer"], to = ["*"], port = "*" },
        { name = "from-anywhere", direction = "Inbound", priority = 200, access = "Deny", from = ["*"], to = ["*"], port = "*" },
      ],
    ) if copy != "app"
  }
}
