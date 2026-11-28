"""Offline tests for the conformance check."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).with_name("check.py").resolve()
STANDARD = CHECK.parents[3] / "standard"
REQUIREMENT = "id: REQ-0001\nname: Name\ndescription: A condition.\nrationale: A reason.\n"


class ConformanceTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        shutil.copytree(STANDARD, self.root / "standard")

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_check(self):
        return subprocess.run([sys.executable, "-B", str(CHECK)], cwd=self.root, capture_output=True, text=True, check=False)

    def with_requirement(self, extra=""):
        self.write("why/requirements/REQ-0001.yaml", REQUIREMENT + extra)

    def test_passes_valid_and_invalid_examples_with_cited_requirement(self):
        self.with_requirement()
        self.write("examples/valid/requirement/ok.yaml", "# verifies: REQ-0001\n" + REQUIREMENT)
        self.write("examples/invalid/requirement/bad.yaml", "# verifies: REQ-0001\n# expect: missing rationale\nid: REQ-0001\nname: N\ndescription: D\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejected_valid_example_fails(self):
        self.write("examples/valid/requirement/bad.yaml", "id: REQ-0001\nname: N\n")
        self.assertEqual(self.run_check().returncode, 1)

    def test_accepted_invalid_example_fails(self):
        self.write("examples/invalid/requirement/ok.yaml", "# expect: missing\n" + REQUIREMENT)
        self.assertIn("is accepted", self.run_check().stderr)

    def test_invalid_example_failing_for_another_reason_fails(self):
        self.write("examples/invalid/requirement/bad.yaml", "# expect: unknown properties\nid: REQ-0001\nname: N\n")
        self.assertIn("expected 'unknown properties'", self.run_check().stderr)

    def test_invalid_example_without_expect_comment_fails(self):
        self.write("examples/invalid/requirement/bad.yaml", "id: REQ-0001\n")
        self.assertIn("lacks an expect comment", self.run_check().stderr)

    def test_requirement_without_citation_or_exemption_fails(self):
        self.with_requirement()
        self.assertIn("neither cited", self.run_check().stderr)

    def test_exempted_requirement_passes(self):
        self.with_requirement("test_exemption: Checked elsewhere.\n")
        self.assertEqual(self.run_check().returncode, 0)

    def test_citation_of_unknown_requirement_fails(self):
        self.write("examples/valid/requirement/ok.yaml", "# verifies: REQ-0009\n" + REQUIREMENT)
        self.assertIn("unknown requirement REQ-0009", self.run_check().stderr)

    def test_unparsable_yaml_is_an_error(self):
        self.write("examples/valid/requirement/bad.yaml", "id: [\n")
        self.assertEqual(self.run_check().returncode, 2)

    def test_unsupported_schema_keyword_is_an_error(self):
        schema = self.root / "standard" / "requirement.schema.json"
        schema.write_text(schema.read_text(encoding="utf-8").replace('"minLength": 1', '"maxLength": 5', 1), encoding="utf-8")
        self.write("examples/valid/requirement/ok.yaml", REQUIREMENT)
        self.assertEqual(self.run_check().returncode, 2)


if __name__ == "__main__":
    unittest.main()
