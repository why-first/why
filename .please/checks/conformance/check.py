"""Run the specification's schemas against the conformance examples and check requirement citations."""

import json
import re
import subprocess
import sys
from pathlib import Path

KINDS = ("requirement", "decision", "component", "contract-index", "repository")
JSON_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}
SCHEMA_KEYWORDS = frozenset(
    ["$schema", "$defs", "$ref", "title", "description", "examples", "type", "required", "properties",
     "additionalProperties", "items", "minItems", "uniqueItems", "minLength", "pattern", "const", "minimum"]
)
VERIFIES = re.compile(r"@verifies\s+((?:REQ-[0-9]{4}[,\s]*)+)")
EXPECT = re.compile(r"^# expect: (.+)$", re.MULTILINE)


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate mapping key")
    return result


def load_yaml(path):
    result = subprocess.run(["yq", "-o=json", "-I=0", ".", "-"], input=path.read_bytes(), capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(f"{path}: yq could not parse YAML")
    try:
        return json.loads(result.stdout, object_pairs_hook=unique_keys)
    except ValueError:
        raise ValueError(f"{path}: expected a single YAML document with unique mapping keys") from None


class Schemas:
    def __init__(self, directory):
        self.directory = directory
        self.cache = {}

    def get(self, name):
        if name not in self.cache:
            self.cache[name] = json.loads((self.directory / f"{name}.schema.json").read_text(encoding="utf-8"))
        return self.cache[name]

    def resolve(self, reference, root):
        filename, fragment = reference.split("#/$defs/", 1)
        document = self.get(filename.removesuffix(".schema.json")) if filename else root
        return document, document["$defs"][fragment]

    def validate(self, schema, value, location, errors, root):
        unsupported = schema.keys() - SCHEMA_KEYWORDS
        if unsupported:
            raise ValueError(f"unsupported schema keywords: {', '.join(sorted(unsupported))}")
        if "$ref" in schema:
            document, target = self.resolve(schema["$ref"], root)
            self.validate(target, value, location, errors, document)
            return
        kind = schema.get("type")
        if kind is None:
            return
        matches = (type(value) is int or (type(value) is float and value.is_integer())) if kind == "integer" \
            else isinstance(value, JSON_TYPES[kind])
        if not matches:
            errors.append(f"{location}: expected {kind}")
            return
        if kind == "object":
            properties = schema.get("properties", {})
            for key in sorted(set(schema.get("required", ())) - value.keys()):
                errors.append(f"{location}: missing {key}")
            if schema.get("additionalProperties") is False and value.keys() - properties.keys():
                errors.append(f"{location}: contains unknown properties")
            for key, property_schema in properties.items():
                if key in value:
                    self.validate(property_schema, value[key], f"{location}.{key}", errors, root)
        elif kind == "array":
            if len(value) < schema.get("minItems", 0):
                errors.append(f"{location}: requires at least {schema['minItems']} entries")
            if schema.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
                errors.append(f"{location}: entries must be unique")
            for index, item in enumerate(value):
                self.validate(schema["items"], item, f"{location}[{index}]", errors, root)
        elif kind == "string":
            if len(value) < schema.get("minLength", 0):
                errors.append(f"{location}: must not be empty")
            if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
                errors.append(f"{location}: does not match {schema['pattern']}")
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{location}: must be at least {schema['minimum']}")
        if "const" in schema and value != schema["const"]:
            errors.append(f"{location}: must equal {schema['const']!r}")


def comments(path):
    text = path.read_text(encoding="utf-8")
    return {"verifies": VERIFIES.findall(text), "expect": [line.strip() for line in EXPECT.findall(text)]}


def check_examples(root, schemas, errors, cited):
    count = 0
    for expectation in ("valid", "invalid"):
        for kind in KINDS:
            for path in sorted((root / "examples" / expectation / kind).glob("*.yaml")):
                count += 1
                found = comments(path)
                for line in found["verifies"]:
                    cited.update(re.findall(r"REQ-[0-9]{4}", line))
                violations = []
                schema = schemas.get(kind)
                schemas.validate(schema, load_yaml(path), path.stem, violations, schema)
                if expectation == "valid" and violations:
                    errors.append(f"{path}: valid example is rejected: {violations[0]}")
                if expectation == "invalid":
                    if not violations:
                        errors.append(f"{path}: invalid example is accepted")
                    elif not found["expect"]:
                        errors.append(f"{path}: invalid example lacks an expect comment")
                    elif not any(found["expect"][0] in v for v in violations):
                        errors.append(f"{path}: expected {found['expect'][0]!r}, got {violations}")
    return count


def check_citations(root, cited, errors):
    known = set()
    for path in sorted((root / "why" / "requirements").glob("REQ-*.yaml")):
        requirement = load_yaml(path)
        known.add(requirement["id"])
        if requirement["id"] not in cited and not requirement.get("test_exemption") and not requirement.get("obsolete"):
            errors.append(f"{path}: requirement is neither cited by an example nor exempted")
    for unknown in sorted(cited - known):
        errors.append(f"examples cite unknown requirement {unknown}")
    return len(known)


def main():
    root = Path(".")
    errors, cited = [], set()
    try:
        examples = check_examples(root, Schemas(root / "spec"), errors, cited)
        requirements = check_citations(root, cited, errors)
    except FileNotFoundError as error:
        print(f"ERROR: missing file or tool: {error.filename}", file=sys.stderr)
        return 2
    except (RuntimeError, ValueError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {examples} examples, {requirements} requirements")
    return 0


if __name__ == "__main__":
    sys.exit(main())
