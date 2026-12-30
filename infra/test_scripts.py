"""Tests check_stage.py and deploy.sh with stand-ins: nothing here reaches Azure.
Run it with: python3 -m unittest discover -s infra -p test_scripts.py"""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import check_stage

INFRA = Path(__file__).parent
SETTINGS = json.loads((INFRA / "stages" / "int.tfvars.json").read_text(encoding="utf-8"))
SUBNETS = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.Network/virtualNetworks/vnet/subnets"


class CheckStageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = json.loads(json.dumps(SETTINGS))
        roles = [{"roleDefinitionName": name, "condition": condition} for name, condition in (
            ("Contributor", None), ("Storage Blob Data Contributor", None), (check_stage.ADMINISTRATOR, "only these roles"))]
        delegated = {"addressPrefix": "10.0.0.0/27", "delegations": [{"serviceName": "Microsoft.App/environments"}],
                     "networkSecurityGroup": {"id": "nsg"}}
        self.azure = {
            "account show": {"name": "Demo", "id": "s"},
            "group show": {"name": "rg"},
            "provider list": list(check_stage.SERVICES),
            "storage account show": {"allowSharedKeyAccess": False, "publicNetworkAccess": "Enabled"},
            "network vnet show": {
                "location": self.settings["location"], "addressSpace": {"addressPrefixes": ["10.10.0.0/16"]},
                "subnets": [{"name": "other", "addressPrefix": "10.10.9.0/24"},
                            {"name": "snet-demo-int-app", "addressPrefix": "10.10.0.0/27"}]},
            "network vnet subnet show": delegated,
            "resource show": {"id": "x"},
            "role definition list": [{"roleName": "narrow"}],
            "role assignment list": roles,
        }

    def az(self, *command: str):
        words = [word for word in command[: next((i for i, word in enumerate(command) if word.startswith("--")), None)]]
        self.assertIn(words[-1], ("show", "list"), "the check may only read")
        return self.azure[" ".join(words)]

    def check(self, *arguments: str) -> tuple[int, str]:
        output = StringIO()
        with (patch.object(check_stage, "az", self.az), patch.object(check_stage.json, "loads", return_value=self.settings),
              redirect_stdout(output)):
            code = check_stage.main(["int", *(arguments or ("--identity", "me"))])
        return code, output.getvalue()

    def test_nothing_is_missing(self) -> None:
        code, output = self.check()
        self.assertEqual((code, output.count("MISSING")), (0, 0), output)
        self.assertIn("This check can't see", output)

    def test_each_gap_has_one_sentence(self) -> None:
        network = self.azure["network vnet show"]
        full, reader = self.azure["role assignment list"], [{"roleDefinitionName": "Reader"}]
        for question, answer, sentence in (
            ("group show", None, "Resource group rg-demo-int-base"),
            ("provider list", ["Microsoft.App"], "Microsoft.Storage registered"),
            ("storage account show", None, "Storage account stdemointstate"),
            ("storage account show", {"publicNetworkAccess": "Enabled"}, "key access is disabled"),
            ("storage account show", {"allowSharedKeyAccess": False, "publicNetworkAccess": "Disabled"}, "public network access"),
            ("network vnet show", None, "Network /subscriptions/"),
            ("network vnet show", {**network, "location": "other"}, "in the region westeurope"),
            ("network vnet show", {**network, "addressSpace": {"addressPrefixes": ["10.11.0.0/16"]}}, "10.10.0.0/27 is inside"),
            ("network vnet show", {**network, "subnets": [{"name": "old", "addressPrefix": "10.10.0.0/24"}]}, "is free (used by old)"),
            ("role definition list", [], "narrow role"),
            ("role assignment list", reader, "Contributor for the identity on"),
            ("role assignment list", full[:2] + [{**full[2], "condition": None}], "with a condition"),
            ("role assignment list", full[:1] + full[2:], "Storage Blob Data Contributor"),
        ):
            with self.subTest(sentence=sentence), patch.dict(self.azure, {question: answer}):
                code, output = self.check()
                self.assertEqual(code, 1)
                self.assertTrue(any(line.startswith("MISSING") and sentence in line for line in output.splitlines()), output)

    def test_given_subnets(self) -> None:
        self.settings["network"].update(mode="existing-subnets", blob_dns_zone_id="zone", vnet_id=None, subnets={
            "containers": f"{SUBNETS}/a", "private_endpoints": f"{SUBNETS}/b"})
        self.settings["previews"][0]["subnet"] = f"{SUBNETS}/c"
        self.assertEqual(self.check()[0], 0)
        self.azure["network vnet subnet show"] = {"addressPrefixes": ["10.0.0.0/28"], "delegations": []}
        self.azure["resource show"] = None
        output = self.check()[1]
        for sentence, times in (("size /27", 2), ("delegated to", 2), ("network security group", 1), ("blob_dns_zone_id", 1)):
            self.assertEqual(sum(line.startswith("MISSING") and sentence in line for line in output.splitlines()), times, output)

    def test_without_a_sign_in_or_identity(self) -> None:
        self.assertIn("add --identity", self.check("--identity", "")[1])
        self.azure["account show"] = None
        with patch("sys.stderr", StringIO()):
            self.assertEqual(self.check()[0], 2)


if __name__ == "__main__":
    unittest.main()
