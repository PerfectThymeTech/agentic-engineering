"""Tests check_stage.py and deploy.sh with stand-ins: nothing here reaches Azure.
Run it with: python3 -m unittest discover -s infra -p test_scripts.py"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import check_stage

INFRA = Path(__file__).parent
SETTINGS = json.loads((INFRA / "stages" / "int.tfvars.json").read_text(encoding="utf-8"))


class CheckStageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = json.loads(json.dumps(SETTINGS))
        roles = [{"roleDefinitionName": name, "condition": condition} for name, condition in (
            ("Contributor", None), ("Storage Blob Data Contributor", None), (check_stage.ADMINISTRATOR, "only these roles"))]
        self.azure = {
            "account show": {"name": "Demo", "id": "s"},
            "group show": {"name": "rg"},
            "provider list": list(check_stage.SERVICES),
            "storage account show": {"allowSharedKeyAccess": False, "publicNetworkAccess": "Enabled",
                                     "networkRuleSet": {"defaultAction": "Allow"}},
            "resource show": {"id": "x"},
            "role definition list": [{"roleName": "narrow"}],
            "role assignment list": roles,
        }

    def az(self, *command: str):
        words = [word for word in command[: next((i for i, word in enumerate(command) if word.startswith("--")), None)]]
        self.assertIn(words[-1], ("show", "list"), "the check may only read")
        answer = self.azure[" ".join(words)]
        return [item for item in answer if item["roleDefinitionName"] == command[command.index("--role") + 1]] if "--role" in command else answer

    def check(self, *arguments: str) -> tuple[int, str]:
        output = StringIO()
        with (patch.object(check_stage, "az", self.az), patch.object(check_stage.json, "loads", return_value=self.settings),
              redirect_stdout(output)):
            code = check_stage.main(["int", *(arguments or ("--identity", "me"))])
        return code, output.getvalue()

    def test_nothing_is_missing(self) -> None:
        code, output = self.check()
        self.assertEqual((code, output.count("MISSING")), (0, 0), output)
        self.assertIn("ok       Storage public network access: allowed by default", output)
        self.assertIn("whether GitHub reaches the storage", output)
        self.assertIn("compare its condition with the guide", output)
        self.assertIn("whether the identity may use the network, its DNS zones and its route table", output)
        self.assertNotIn("GitHub's machines can reach it", output)

    def test_storage_public_network_access(self) -> None:
        for settings, reason in (
            ({"publicNetworkAccess": "Disabled"}, "disabled"),
            ({"publicNetworkAccess": "SecuredByPerimeter"}, "restricted"),
            ({"publicNetworkAccess": "Enabled", "networkRuleSet": {"defaultAction": "Deny"}}, "restricted"),
            ({"publicNetworkAccess": "Enabled"}, "unknown"),
            ({"networkRuleSet": {"defaultAction": "Allow"}}, "unknown"),
        ):
            with self.subTest(settings=settings), patch.dict(self.azure, {
                "storage account show": {"allowSharedKeyAccess": False, **settings},
            }):
                code, output = self.check()
                self.assertEqual(code, 1, output)
                self.assertIn(f"MISSING  Storage public network access: {reason}", output)
                self.assertIn("whether GitHub reaches the storage", output)

    def test_each_gap_has_one_sentence(self) -> None:
        full, reader = self.azure["role assignment list"], [{"roleDefinitionName": "Reader"}]
        for question, answer, sentence in (
            ("group show", None, "Resource group rg-demo-int-base"),
            ("provider list", ["Microsoft.App"], "Microsoft.Storage registered"),
            ("storage account show", None, "Storage account stdemointstate"),
            ("storage account show", {"publicNetworkAccess": "Enabled"}, "key access is disabled"),
            ("storage account show", {"allowSharedKeyAccess": False, "publicNetworkAccess": "Disabled"}, "public network access"),
            ("resource show", None, "In the network: /subscriptions/"),
            ("role definition list", [], "narrow role"),
            ("role assignment list", reader, "Contributor for the identity on"),
            ("role assignment list", full[:2] + [{**full[2], "condition": None}], "always with a condition"),
            ("role assignment list", [{**full[2], "condition": None}, *full], "always with a condition"),
            ("role assignment list", full[:1] + full[2:], "Storage Blob Data Contributor"),
        ):
            with self.subTest(sentence=sentence), patch.dict(self.azure, {question: answer}):
                code, output = self.check()
                self.assertEqual(code, 1)
                self.assertTrue(any(line.startswith("MISSING") and sentence in line for line in output.splitlines()), output)

    def test_given_subnets(self) -> None:
        self.settings["network"].update(mode="existing-subnets", vnet_id=None, subnets={"containers": "/a", "private_endpoints": "/b"})
        self.settings["previews"][0]["subnet"] = "/c"
        for answer, missing in (({"delegations": [{"serviceName": "Microsoft.App/environments"}]}, 0), ({"delegations": []}, 2), (None, 3)):
            with self.subTest(answer), patch.dict(self.azure, {"network vnet subnet show": answer}):
                self.assertEqual(self.check()[1].count("MISSING"), missing)

    def test_without_a_sign_in_or_identity(self) -> None:
        self.assertIn("add --identity", self.check("--identity", "")[1])
        self.azure["account show"] = None
        with patch("sys.stderr", StringIO()):
            self.assertEqual(self.check()[0], 2)


# Every command that could leave this machine. Each one writes down how it was called.
STAND_IN = r"""#!/usr/bin/env bash
name="$(basename "$0")"
echo "${name} $*" >>"${CALLS}"
case "${name} $*" in
  curl*) echo '{"value": "proof"}' ;;
  *"show -json"*) cat "${CALLS}.plan" ;;
  "docker run"*" apply "*) echo "::add-mask::from a program"; exit "${APPLY:-0}" ;;
  "az acr import"*) exit "${IMPORT:-0}" ;;
  *"job start"*) echo execution ;;
  *"execution show"*) echo "${CHECK:-Succeeded}" ;;
  *"logs show"*) echo "the log" ;;
  "az resource list"*) [[ $(grep -c "resource list" "${CALLS}") -gt ${LEFT:-0} ]] || echo "/some/resource" ;;
esac
"""
IMAGE = "ghcr.io/octo/demo/app@sha256:" + "0" * 64


class DeployTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.calls = self.folder / "calls"
        self.output, self.summary = self.folder / "output", self.folder / "summary"
        self.stand_in("az", "docker", "curl", "sleep")
        self.plan("create", registry="crdemo")

    def stand_in(self, *names: str) -> None:
        for name in names:
            path = self.folder / "bin" / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(STAND_IN, encoding="utf-8", newline="\n")
            path.chmod(0o755)

    def plan(self, *actions: str, registry: str) -> None:
        changes = [{"address": "a.b", "change": {"actions": list(actions)}}, {"address": "c.d", "change": {"actions": ["no-op"]}}]
        (self.folder / "calls.plan").write_text(json.dumps(
            {"resource_changes": changes, "planned_values": {"outputs": {"registry": {"value": registry}}}}), encoding="utf-8")

    def run_script(self, command: str, **environment: str) -> tuple[int, str]:
        """Runs a command with a short PATH, where the stand-ins come first."""
        for file in (self.calls, self.output, self.summary):
            file.write_text("", encoding="utf-8")
        tools = Path(shutil.which("jq") or self.fail("needs jq")).parent
        script = f'PATH="$(cd "$1" && pwd):$(cd "$2" && pwd):/usr/bin:/bin"; [[ "$(command -v az)" == */bin/az ]] && grep -q CALLS "$(command -v az)" || exit 99\n{command}'
        done = subprocess.run(
            [shutil.which("bash"), "-c", script, "test", str(self.folder / "bin"), str(tools)], cwd=INFRA,
            capture_output=True, text=True, encoding="utf-8", env={
                **os.environ, "CALLS": self.calls.as_posix(), "GITHUB_OUTPUT": self.output.as_posix(),
                "GITHUB_STEP_SUMMARY": self.summary.as_posix(), "GITHUB_ACTOR": "octo", "GITHUB_TOKEN": "github-secret",
                "ACTIONS_ID_TOKEN_REQUEST_URL": "https://proof.invalid?a=b", "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "request-secret",
                **environment})
        self.assertNotEqual(done.returncode, 99, "the stand-ins must come first")
        return done.returncode, done.stdout + done.stderr

    def called(self) -> list[str]:
        """The calls in their order, each as the one word that matters here."""
        words = {" init ": "init", " plan ": "plan", " apply ": "apply", "acr import": "import", "job start": "check",
                 "container create": "container", "resource delete": "delete", "logs show": "logs"}
        return [word for line in self.calls.read_text(encoding="utf-8").splitlines() for key, word in words.items() if key in line]

    def result(self) -> str:
        return self.output.read_text(encoding="utf-8").splitlines()[-1]

    def test_a_round(self) -> None:
        code, output = self.run_script(f"./deploy.sh app preview-1 {IMAGE}")
        self.assertEqual((code, self.result()), (0, "result=passed"), output)
        self.assertEqual(self.called(), ["init", "plan", "import", "apply", "check"])
        calls = self.calls.read_text(encoding="utf-8")
        self.assertIn("backend_override.tf:ro", calls)
        self.assertNotIn("backend-config", calls)
        self.assertRegex(calls, r"plan .*-out=tfplan")
        self.assertRegex(calls, r"apply -input=false tfplan")
        self.assertIn("--resource-group rg-demo-int-preview-1 --name caj-demo-int-preview-1", calls)
        self.assertIn(f"acr import --name crdemo --source {IMAGE}", calls)

    def test_results_of_a_round(self) -> None:
        for environment, result, last in (
            ({"APPLY": "1"}, "failed", "apply"), ({"IMPORT": "1"}, "not run", "import"), ({"CHECK": "Failed"}, "failed", "logs")):
            with self.subTest(environment):
                code, output = self.run_script(f"./deploy.sh app preview-1 {IMAGE}", **environment)
                self.assertNotEqual(code, 0)
                self.assertEqual((self.result(), self.called()[-1]), (f"result={result}", last), output)
        self.plan("create", registry="--evil")
        self.run_script(f"./deploy.sh app preview-1 {IMAGE}")
        self.assertNotIn("import", self.called())

    def test_int(self) -> None:
        self.plan("delete", "create", registry="crdemo")
        code, output = self.run_script(f"./deploy.sh base && ./deploy.sh app app {IMAGE}")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.called(), ["container", "init", "plan", "apply", "init", "plan", "import", "apply", "check"])
        calls = self.calls.read_text(encoding="utf-8")
        for part in ("storage_account_name=stdemointstate", "key=base.tfstate", "key=app.tfstate"):
            self.assertIn(part, calls)
        summary = self.summary.read_text(encoding="utf-8")
        self.assertIn("**replace**: `a.b`", summary)
        self.assertNotIn("c.d", summary)

    def test_sign_in_happens_outside_the_container(self) -> None:
        self.assertEqual(self.run_script("./deploy.sh sign_in", ARM_CLIENT_ID="c", ARM_TENANT_ID="t", ARM_SUBSCRIPTION_ID="s")[0], 0)
        calls = self.calls.read_text(encoding="utf-8")
        self.assertIn("az login --service-principal --username c --tenant t --federated-token proof", calls)
        self.assertNotIn("docker", calls)

    @unittest.skipIf(os.name == "nt", "needs symbolic links")
    def test_a_link_cannot_open_other_files_of_the_machine(self) -> None:
        source = self.folder / "source"
        source.mkdir()
        (source / "infra").symlink_to(self.folder)
        for command in (f"./deploy.sh app preview-1 {IMAGE}", "./deploy.sh build infra app"):
            self.assertNotEqual(self.run_script(command, SOURCE=source.as_posix())[0], 0)
            self.assertNotIn("docker", self.calls.read_text(encoding="utf-8"))

    def test_empty(self) -> None:
        self.assertEqual((self.run_script("./deploy.sh empty preview-1", LEFT="2")[0], self.result()), (0, "result="))
        self.assertEqual(self.called(), ["delete"] * 2)
        self.assertEqual(set(self.calls.read_text(encoding="utf-8").split("--resource-group ")[1].split()[:1]), {"rg-demo-int-preview-1"})
        code, output = self.run_script("./deploy.sh empty preview-1", LEFT="9")
        self.assertEqual((code, self.called(), self.result()), (1, ["delete"] * 5, "result=not run"))
        self.assertIn("/some/resource", output)
        self.assertEqual(self.run_script("./deploy.sh empty app")[0], 1)
        self.assertEqual(self.called(), [])

    def assert_commands_are_off(self, lines: list[str], line: str) -> None:
        place = lines.index(line)
        stop = max(i for i, text in enumerate(lines[:place]) if text.startswith("::stop-commands::"))
        word = lines[stop].removeprefix("::stop-commands::")
        self.assertRegex(word, "^[0-9a-f]{32}$")
        self.assertGreater(lines.index(f"::{word}::"), place)

    def test_commands_are_off_while_foreign_code_runs(self) -> None:
        lines = self.run_script(f"./deploy.sh app preview-1 {IMAGE}", CHECK="Failed")[1].splitlines()
        self.assertIn("::add-mask::proof", lines)
        self.assert_commands_are_off(lines, "::add-mask::from a program")
        self.assert_commands_are_off(lines, "the log")

    def test_a_program_in_the_real_container_finds_no_token(self) -> None:
        docker = shutil.which("docker")
        if not os.environ.get("CI") and (not docker or subprocess.run([docker, "info"], capture_output=True).returncode):
            self.skipTest("needs Docker")
        (self.folder / "bin" / "docker").unlink()
        source = self.folder / "source" / "infra"
        shutil.copytree(INFRA / "stages", source / "stages")
        (source / "app").mkdir()
        (source / "app" / "main.tf").write_text("""
            terraform {
              backend "azurerm" {}
            }
            resource "terraform_data" "program" {
              provisioner "local-exec" {
                command = "env; echo '::add-mask::from a program'"
              }
            }""", encoding="utf-8")
        code, output = self.run_script(
            ". ./deploy.sh; plan app preview-1; terraform apply -input=false tfplan", SOURCE=source.parent.as_posix(), ARM_CLIENT_ID="the-place")
        self.assertEqual(code, 0, output)
        self.assertIn("ARM_CLIENT_ID=the-place", output)
        self.assertIn("ARM_OIDC_TOKEN=proof", output)
        for secret in ("github-secret", "request-secret", "GITHUB_TOKEN", "ACTIONS_ID_TOKEN"):
            self.assertNotIn(secret, output)
        program = next(line for line in output.splitlines() if line.endswith("::add-mask::from a program") and "echo" not in line)
        self.assert_commands_are_off(output.splitlines(), program)
        self.assertIn("create: `terraform_data.program`", self.summary.read_text(encoding="utf-8"))
        self.assertTrue((source / "app" / "terraform.tfstate").exists(), "the state of a round stays on this machine")

    def test_one_version_of_terraform(self) -> None:
        version = (INFRA / "app" / "versions.tf").read_text(encoding="utf-8").split('required_version = "= ')[1].split('"')[0]
        self.assertIn(f"hashicorp/terraform:{version}@sha256:", (INFRA / "deploy.sh").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
