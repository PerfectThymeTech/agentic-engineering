"""Compares the settings of a stage with Azure and says what is missing. It only reads.

Run it after `az login`, or in Azure Cloud Shell:
    python3 infra/check_stage.py int --identity <object ID of the identity of the stage>
"""

import argparse
import ipaddress
import json
import shutil
import subprocess
import sys
from pathlib import Path

SERVICES = ("Microsoft.App", "Microsoft.ContainerRegistry", "Microsoft.ManagedIdentity", "Microsoft.Network",
            "Microsoft.OperationalInsights", "Microsoft.Storage")
ADMINISTRATOR = "Role Based Access Control Administrator"
NOT_VISIBLE = """
This check can't see:
- rules of your company (Azure Policy) that refuse a resource or register names in DNS
- whether the network lets the outgoing traffic of the containers through
- whether GitHub reaches the storage for the state, and may sign in as the identity"""


def az(*command: str):
    """The answer of the Azure CLI, or None if it isn't there or this person can't see it."""
    done = subprocess.run([shutil.which("az") or "az", *command, "--output", "json"], capture_output=True, text=True)
    return json.loads(done.stdout or "null") if done.returncode == 0 else None


def check_basics(settings: dict, group_ids: dict):
    for name in group_ids:
        yield az("group", "show", "--name", name), f"Resource group {name}"

    registered = az("provider", "list", "--query", "[?registrationState=='Registered'].namespace") or []
    for service in SERVICES:
        yield service in registered, f"Service {service} registered in the subscription (resource provider)"

    account = az("storage", "account", "show", "--name", settings["state_account"],
                 "--resource-group", settings["resource_groups"]["base"])
    yield account, f"Storage account {settings['state_account']} for the state, in the group for shared parts"
    if account:
        yield account.get("allowSharedKeyAccess") is False, "Its storage account key access is disabled"
        yield account.get("publicNetworkAccess") != "Disabled", "GitHub's machines can reach it (public network access)"


def check_network(settings: dict):
    network = settings["network"]
    subnets = network["subnets"]
    places = [place["subnet"] for place in settings.get("previews", [])]
    mode = network.get("mode", "existing-vnet")

    if mode == "existing-vnet":
        found = az("network", "vnet", "show", "--ids", network["vnet_id"])
        yield found, f"Network {network['vnet_id']}"
        if found:
            yield found["location"] == settings["location"], f"The network is in the region {settings['location']}"
            space = [ipaddress.ip_network(prefix) for prefix in found["addressSpace"]["addressPrefixes"]]
            # Subnets with our own names are from an earlier deployment.
            others = {
                ipaddress.ip_network(prefix): subnet["name"] for subnet in found["subnets"]
                for prefix in subnet.get("addressPrefixes") or [subnet["addressPrefix"]]
                if not subnet["name"].startswith(f"snet-{settings['name']}-{settings['stage']}-")
            }
            for text in filter(None, [subnets["containers"], subnets.get("private_endpoints"), *places]):
                wanted = ipaddress.ip_network(text)
                inside = any(wanted.version == part.version and wanted.subnet_of(part) for part in space)
                yield inside, f"Address range {text} is inside the network"
                used = [name for other, name in others.items() if wanted.overlaps(other)]
                yield not used, f"Address range {text} is free" + (f" (used by {', '.join(used)})" if used else "")
    elif mode == "existing-subnets":
        for subnet_id in filter(None, [subnets["containers"], subnets.get("private_endpoints"), *places]):
            found = az("network", "vnet", "subnet", "show", "--ids", subnet_id)
            yield found, f"Subnet {subnet_id}"
            if not found or subnet_id == subnets.get("private_endpoints"):
                continue
            prefix = (found.get("addressPrefixes") or [found.get("addressPrefix")])[0]
            yield ipaddress.ip_network(prefix).prefixlen <= 27, "It has at least the size /27"
            delegated = [item["serviceName"] for item in found.get("delegations", [])]
            yield delegated == ["Microsoft.App/environments"], "It is delegated to Microsoft.App/environments"
            if subnet_id in places:
                yield found.get("networkSecurityGroup"), "It has a network security group; compare its rules with the guide"

    for key in ("route_table_id", "blob_dns_zone_id", "registry_dns_zone_id"):
        if network.get(key):
            yield az("resource", "show", "--ids", network[key]), f"network.{key}: {network[key]}"


def check_roles(settings: dict, group_ids: dict, identity: str):
    network = settings["network"]
    base = group_ids[settings["resource_groups"]["base"]]

    def roles(scope: str) -> dict:
        found = az("role", "assignment", "list", "--assignee", identity, "--scope", scope, "--include-inherited") or []
        return {item["roleDefinitionName"]: item.get("condition") for item in found}

    administered = list(group_ids.values())
    if settings.get("previews"):
        role = network["preview_role_id"].rsplit("/", 1)[-1]
        yield az("role", "definition", "list", "--name", role, "--scope", base), "The narrow role for previews (custom role)"
        given = network["subnets"]["private_endpoints"] if network.get("mode") == "existing-subnets" else network.get("vnet_id")
        administered += filter(None, [given, network.get("blob_dns_zone_id")])

    for scope in administered:
        found = roles(scope)
        if scope in group_ids.values():
            yield "Contributor" in found, f"Contributor for the identity on {scope}"
        yield found.get(ADMINISTRATOR), f"{ADMINISTRATOR} with a condition for the identity on {scope}"
    state = f"{base}/providers/Microsoft.Storage/storageAccounts/{settings['state_account']}"
    yield "Storage Blob Data Contributor" in roles(state), "Storage Blob Data Contributor for the identity on the storage for the state"


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Says what is missing in Azure for a stage. It only reads.")
    parser.add_argument("stage", choices=("int", "dev", "tst", "prd"))
    parser.add_argument("--identity", help="object ID of the identity of the stage; without it, its roles aren't checked")
    options = parser.parse_args(arguments)
    settings = json.loads((Path(__file__).parent / "stages" / f"{options.stage}.tfvars.json").read_text(encoding="utf-8"))

    account = az("account", "show")
    if not account:
        print("Sign in first: az login", file=sys.stderr)
        return 2
    print(f"Stage {options.stage}, subscription {account['name']}\n")
    names = [*settings["resource_groups"].values(), *(place["resource_group"] for place in settings.get("previews", []))]
    group_ids = {name: f"/subscriptions/{account['id']}/resourceGroups/{name}" for name in names}

    points = [*check_basics(settings, group_ids), *check_network(settings)]
    if options.identity:
        points += check_roles(settings, group_ids, options.identity)
    for good, text in points:
        print(f"{'ok     ' if good else 'MISSING'}  {text}")
    missing = sum(not good for good, _ in points)
    print(f"\n{missing} of {len(points)} points are missing, or you can't see them." if missing else "\nNothing is missing.")
    print(NOT_VISIBLE if options.identity else f"{NOT_VISIBLE}\n- the roles of the identity: add --identity")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
