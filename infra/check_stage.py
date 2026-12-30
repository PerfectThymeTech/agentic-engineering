"""Compares the settings of a stage with Azure and says what is missing. It only reads.

Run it after `az login`, or in Azure Cloud Shell:
    python3 infra/check_stage.py int --identity <object ID of the identity of the stage>
"""

import argparse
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
- whether the identity may use the network, its DNS zones and its route table (docs/azure.md, "The right to use the network")
- whether the condition for passing on permissions is the one in the guide
- whether the address ranges are free, and the size and the rules of given subnets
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
        access = account.get("publicNetworkAccess")
        rule = (account.get("networkRuleSet") or {}).get("defaultAction") if access == "Enabled" else access
        status = {"Allow": "allowed by default", "Deny": "restricted", "SecuredByPerimeter": "restricted", "Disabled": "disabled"}.get(rule, "unknown")
        yield status == "allowed by default", f"Storage public network access: {status}"


def check_network(settings: dict):
    network = settings["network"]
    ids = [network.get(key) for key in ("vnet_id", "route_table_id", "blob_dns_zone_id", "registry_dns_zone_id")]
    for resource in filter(None, ids):
        yield az("resource", "show", "--ids", resource), f"In the network: {resource}"
    if network.get("mode") == "existing-subnets":
        endpoints = network["subnets"].get("private_endpoints")
        for subnet in filter(None, [*network["subnets"].values(), *(place["subnet"] for place in settings.get("previews", []))]):
            found = az("network", "vnet", "subnet", "show", "--ids", subnet)
            yield found, f"In the network: {subnet}"
            if found and subnet != endpoints:
                delegated = [item["serviceName"] for item in found["delegations"]]
                yield delegated == ["Microsoft.App/environments"], "It is delegated to Microsoft.App/environments"


def check_roles(settings: dict, group_ids: dict, identity: str):
    network = settings["network"]
    base = group_ids[settings["resource_groups"]["base"]]

    def conditions(role: str, scope: str) -> list:  # one entry for each time that it has this role: the condition, or None
        found = az("role", "assignment", "list", "--assignee", identity, "--role", role, "--scope", scope, "--include-inherited")
        return [item.get("condition") for item in found or []]

    administered = list(group_ids.values())
    if settings.get("previews"):
        role = network["preview_role_id"].rsplit("/", 1)[-1]
        yield az("role", "definition", "list", "--name", role, "--scope", base), "The narrow role for previews (custom role)"
        given = network["subnets"]["private_endpoints"] if network.get("mode") == "existing-subnets" else network.get("vnet_id")
        administered += filter(None, [given, network.get("blob_dns_zone_id")])

    for scope in administered:
        if scope in group_ids.values():
            yield conditions("Contributor", scope), f"Contributor for the identity on {scope}"
        found = conditions(ADMINISTRATOR, scope)
        limited = bool(found) and all(found)
        yield limited, f"{ADMINISTRATOR} for the identity on {scope}: " + ("compare its condition with the guide" if limited else "always with a condition")
    state = f"{base}/providers/Microsoft.Storage/storageAccounts/{settings['state_account']}"
    yield conditions("Storage Blob Data Contributor", state), "Storage Blob Data Contributor for the identity on the storage for the state"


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
