"""Tests for a step of the Spec Kit sync workflow (.github/workflows/speckit-sync.yml)."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[2]


class FinalHashesTest(unittest.TestCase):
    def test_only_the_hash_of_a_changed_file_is_replaced(self):
        workflow = (ROOT / ".github/workflows/speckit-sync.yml").read_text(encoding="utf-8")
        step = workflow.split("      - name: Record the final hashes\n", 1)[1]
        script = dedent(step.split("<<'PY'\n", 1)[1].split("          PY\n", 1)[0])
        files = {"b.md": b"new\n", "a.md": b"same\n"}
        right = {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}

        def text(hashes):
            return json.dumps({"version": "1", "files": hashes, "ownership_modes": {}}, indent=2) + "\n"

        with tempfile.TemporaryDirectory() as tmp:
            for name, content in files.items():
                (Path(tmp) / name).write_bytes(content)
            manifest = Path(tmp) / ".specify/integrations/copilot.manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(text({**right, "b.md": hashlib.sha256(b"old\n").hexdigest()}), encoding="utf-8")
            subprocess.run([sys.executable, "-c", script], cwd=tmp, check=True)
            self.assertEqual(manifest.read_text(encoding="utf-8"), text(right))


if __name__ == "__main__":
    unittest.main()
