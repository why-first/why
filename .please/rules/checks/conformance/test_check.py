"""Offline tests for the conformance check."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import final, override

CHECK = Path(__file__).with_name("check.py").resolve()
STANDARD = CHECK.parents[4] / "spec"
REQUIREMENT = "id: REQ-0001\nname: Name\ndescription: A condition.\nrationale: A reason.\n"


@final
class ConformanceTest(unittest.TestCase):
    root: Path = Path()

    @override
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        _ = shutil.copytree(STANDARD, self.root / "spec")

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        _ = path.write_text(text, encoding="utf-8")

    def run_check(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, "-B", str(CHECK)], cwd=self.root, capture_output=True, text=True, check=False)

    def with_requirement(self, extra: str = "") -> None:
        self.write("why/requirements/REQ-0001.yaml", REQUIREMENT + extra)

    def test_passes_valid_and_invalid_examples_with_cited_requirement(self) -> None:
        self.with_requirement()
        self.write("examples/valid/requirement/ok.yaml", "# @verifies REQ-0001\n" + REQUIREMENT)
        self.write(
            "examples/invalid/requirement/bad.yaml",
            "# @verifies REQ-0001\n# expect: missing rationale\nid: REQ-0001\nname: N\ndescription: D\n",
        )
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejected_valid_example_fails(self) -> None:
        self.write("examples/valid/requirement/bad.yaml", "id: REQ-0001\nname: N\n")
        self.assertEqual(self.run_check().returncode, 1)

    def test_accepted_invalid_example_fails(self) -> None:
        self.write("examples/invalid/requirement/ok.yaml", "# expect: missing\n" + REQUIREMENT)
        self.assertIn("is accepted", self.run_check().stderr)

    def test_invalid_example_failing_for_another_reason_fails(self) -> None:
        self.write("examples/invalid/requirement/bad.yaml", "# expect: unknown properties\nid: REQ-0001\nname: N\n")
        self.assertIn("expected 'unknown properties'", self.run_check().stderr)

    def test_invalid_example_without_expect_comment_fails(self) -> None:
        self.write("examples/invalid/requirement/bad.yaml", "id: REQ-0001\n")
        self.assertIn("lacks an expect comment", self.run_check().stderr)

    def test_requirement_without_citation_or_exemption_fails(self) -> None:
        self.with_requirement()
        self.assertIn("neither cited", self.run_check().stderr)

    def test_exempted_requirement_passes(self) -> None:
        self.with_requirement("test_exemption: Checked elsewhere.\n")
        self.assertEqual(self.run_check().returncode, 0)

    def test_citation_of_unknown_requirement_fails(self) -> None:
        self.write("examples/valid/requirement/ok.yaml", "# @verifies REQ-0009\n" + REQUIREMENT)
        self.assertIn("unknown requirement REQ-0009", self.run_check().stderr)

    def test_unparsable_yaml_is_an_error(self) -> None:
        self.write("examples/valid/requirement/bad.yaml", "id: [\n")
        self.assertEqual(self.run_check().returncode, 2)

    def test_unparsable_yaml_among_valid_files_names_the_file(self) -> None:
        self.write("examples/valid/requirement/ok.yaml", REQUIREMENT)
        self.write("examples/valid/requirement/bad.yaml", "id: [\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("bad.yaml: yq could not parse YAML", result.stderr)

    def test_duplicate_key_among_valid_files_names_the_file(self) -> None:
        self.write("examples/valid/requirement/ok.yaml", REQUIREMENT)
        self.write("examples/valid/requirement/dup.yaml", REQUIREMENT + "name: Again\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("dup.yaml: expected a single YAML document with unique mapping keys", result.stderr)

    def test_unsupported_schema_keyword_is_an_error(self) -> None:
        schema = self.root / "spec" / "requirement.schema.json"
        _ = schema.write_text(schema.read_text(encoding="utf-8").replace('"minLength": 1', '"maxLength": 5', 1), encoding="utf-8")
        self.write("examples/valid/requirement/ok.yaml", REQUIREMENT)
        self.assertEqual(self.run_check().returncode, 2)

    def test_excluded_properties_cannot_be_combined(self) -> None:
        self.write(
            "examples/valid/contract-index/both.yaml",
            """id: API-0001
name: N
version: 1
contracts:
- id: CON-0001
  name: N
  document: d.md
  schema: s.json
  forwards: CON-0002
  requirements:
  - REQ-0001
""",
        )
        self.assertIn("cannot combine forwards and schema", self.run_check().stderr)


if __name__ == "__main__":
    _ = unittest.main()
