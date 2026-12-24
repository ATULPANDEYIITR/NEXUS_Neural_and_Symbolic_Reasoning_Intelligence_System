import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from nexus.models import ValidationError
from nexus.storage import load_knowledge_base


ROOT = Path(__file__).resolve().parents[1]


class StorageAndCliTests(unittest.TestCase):
    def test_default_knowledge_base_loads(self):
        self.assertEqual(load_knowledge_base().name, "NEXUS research capability demonstration")

    def test_invalid_json_has_clear_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "Invalid JSON"):
                load_knowledge_base(path)

    def test_missing_file_has_clear_error(self):
        with self.assertRaisesRegex(ValidationError, "not found"):
            load_knowledge_base(ROOT / "does-not-exist.json")

    def run_cli(self, *args):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        return subprocess.run([sys.executable, "-m", "nexus", *args], cwd=ROOT,
                              env=env, text=True, capture_output=True, check=False)

    def test_demo_cli(self):
        result = self.run_cli("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("NEXUS //", result.stdout)
        self.assertIn("explainable_neuro_symbolic_ai", result.stdout)

    def test_json_output_is_parseable(self):
        result = self.run_cli("infer", "--json", "--predicate", "matches_track")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)[0]["kind"], "derived")

    def test_explain_missing_fact_returns_nonzero(self):
        result = self.run_cli("explain", "--subject", "nobody", "--predicate", "knows", "--object", "nobody")
        self.assertEqual(result.returncode, 2)
        self.assertIn("No matching fact", result.stderr)

    def test_validate_command(self):
        result = self.run_cli("validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("valid", result.stdout)

    def test_goal_directed_prove_command(self):
        result = self.run_cli("prove", "--subject", "researcher_01", "--predicate", "matches_track", "--object", "explainable_neuro_symbolic_ai")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["search"]["mode"], "backward-chaining")
        self.assertEqual(payload["evidence"]["rule_id"], "R-003")

    def test_analyze_command_json(self):
        result = self.run_cli("analyze", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["summary"]["unreachable_rules"], 0)


if __name__ == "__main__":
    unittest.main()
