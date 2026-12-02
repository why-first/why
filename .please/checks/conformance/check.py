"""Run the specification's schemas against the conformance examples and check requirement citations."""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import cast, final

type Json = dict[str, Json] | list[Json] | str | int | float | bool | None

KINDS = ("requirement", "decision", "component", "contract-index", "repository")
JSON_TYPES: dict[str, type] = {"object": dict, "array": list, "string": str, "boolean": bool}
SCHEMA_KEYWORDS = frozenset(
    [
        "$schema",
        "$defs",
        "$ref",
        "title",
        "description",
        "examples",
        "type",
        "required",
        "properties",
        "additionalProperties",
        "items",
        "minItems",
        "uniqueItems",
        "minLength",
        "pattern",
        "const",
        "minimum",
    ]
)
VERIFIES = re.compile(r"@verifies\s+((?:REQ-[0-9]{4}[,\s]*)+)")
EXPECT = re.compile(r"^# expect: (.+)$", re.MULTILINE)


def unique_keys(pairs: list[tuple[str, Json]]) -> dict[str, Json]:
    result = dict(pairs)
    if len(result) != len(pairs):
        message = "duplicate mapping key"
        raise ValueError(message)
    return result


def load_yaml(path: Path) -> Json:
    result = subprocess.run(["yq", "-o=json", "-I=0", ".", "-"], input=path.read_bytes(), capture_output=True, check=False)
    if result.returncode:
        message = f"{path}: yq could not parse YAML"
        raise RuntimeError(message)
    try:
        return cast("Json", json.loads(result.stdout, object_pairs_hook=unique_keys))
    except ValueError:
        message = f"{path}: expected a single YAML document with unique mapping keys"
        raise ValueError(message) from None


def as_object(value: Json) -> dict[str, Json]:
    if not isinstance(value, dict):
        message = f"expected a JSON object, got {value!r}"
        raise TypeError(message)
    return value


def as_list(value: Json) -> list[Json]:
    return value if isinstance(value, list) else []


def as_number(value: Json, default: int = 0) -> int | float:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else default


@final
class Schemas:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.cache: dict[str, dict[str, Json]] = {}

    def get(self, name: str) -> dict[str, Json]:
        if name not in self.cache:
            self.cache[name] = as_object(cast("Json", json.loads((self.directory / f"{name}.schema.json").read_text(encoding="utf-8"))))
        return self.cache[name]

    def resolve(self, reference: str, root: dict[str, Json]) -> tuple[dict[str, Json], dict[str, Json]]:
        filename, fragment = reference.split("#/$defs/", 1)
        document = self.get(filename.removesuffix(".schema.json")) if filename else root
        return document, as_object(as_object(document["$defs"])[fragment])

    def validate(self, schema: dict[str, Json], value: Json, location: str, errors: list[str], root: dict[str, Json]) -> None:
        unsupported = schema.keys() - SCHEMA_KEYWORDS
        if unsupported:
            message = f"unsupported schema keywords: {', '.join(sorted(unsupported))}"
            raise ValueError(message)
        reference = schema.get("$ref")
        if isinstance(reference, str):
            document, target = self.resolve(reference, root)
            self.validate(target, value, location, errors, document)
            return
        kind = schema.get("type")
        if not isinstance(kind, str):
            return
        if not matches_type(kind, value):
            errors.append(f"{location}: expected {kind}")
            return
        if isinstance(value, dict):
            self.validate_object(schema, value, location, errors, root)
        elif isinstance(value, list):
            self.validate_array(schema, value, location, errors, root)
        elif isinstance(value, str):
            validate_string(schema, value, location, errors)
        minimum = schema.get("minimum")
        if minimum is not None and as_number(value) < as_number(minimum):
            errors.append(f"{location}: must be at least {minimum}")
        if "const" in schema and value != schema["const"]:
            errors.append(f"{location}: must equal {schema['const']!r}")

    def validate_object(
        self, schema: dict[str, Json], value: dict[str, Json], location: str, errors: list[str], root: dict[str, Json]
    ) -> None:
        properties = as_object(schema.get("properties", {}))
        required = {key for key in as_list(schema.get("required", [])) if isinstance(key, str)}
        errors.extend(f"{location}: missing {key}" for key in sorted(required - value.keys()))
        if schema.get("additionalProperties") is False and value.keys() - properties.keys():
            errors.append(f"{location}: contains unknown properties")
        for key, property_schema in properties.items():
            if key in value:
                self.validate(as_object(property_schema), value[key], f"{location}.{key}", errors, root)

    def validate_array(self, schema: dict[str, Json], value: list[Json], location: str, errors: list[str], root: dict[str, Json]) -> None:
        minimum = as_number(schema.get("minItems", 0))
        if len(value) < minimum:
            errors.append(f"{location}: requires at least {minimum} entries")
        if schema.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
            errors.append(f"{location}: entries must be unique")
        for index, item in enumerate(value):
            self.validate(as_object(schema["items"]), item, f"{location}[{index}]", errors, root)


def matches_type(kind: str, value: Json) -> bool:
    if kind == "integer":
        return type(value) is int or (type(value) is float and value.is_integer())
    return isinstance(value, JSON_TYPES[kind])


def validate_string(schema: dict[str, Json], value: str, location: str, errors: list[str]) -> None:
    if len(value) < as_number(schema.get("minLength", 0)):
        errors.append(f"{location}: must not be empty")
    pattern = schema.get("pattern")
    if isinstance(pattern, str) and not re.fullmatch(pattern, value):
        errors.append(f"{location}: does not match {pattern}")


def comments(path: Path) -> dict[str, list[str]]:
    text = path.read_text(encoding="utf-8")
    verifies = cast("list[str]", VERIFIES.findall(text))
    expect = [line.strip() for line in cast("list[str]", EXPECT.findall(text))]
    return {"verifies": verifies, "expect": expect}


def check_examples(root: Path, schemas: Schemas, errors: list[str], cited: set[str]) -> int:
    count = 0
    for expectation in ("valid", "invalid"):
        for kind in KINDS:
            for path in sorted((root / "examples" / expectation / kind).glob("*.yaml")):
                count += 1
                found = comments(path)
                for line in found["verifies"]:
                    cited.update(re.findall(r"REQ-[0-9]{4}", line))
                violations: list[str] = []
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


def check_citations(root: Path, cited: set[str], errors: list[str]) -> int:
    known: set[str] = set()
    for path in sorted((root / "why" / "requirements").glob("REQ-*.yaml")):
        requirement = as_object(load_yaml(path))
        identifier = str(requirement["id"])
        known.add(identifier)
        if identifier not in cited and not requirement.get("test_exemption") and not requirement.get("obsolete"):
            errors.append(f"{path}: requirement is neither cited by an example nor exempted")
    errors.extend(f"examples cite unknown requirement {unknown}" for unknown in sorted(cited - known))
    return len(known)


def main() -> int:
    root = Path()
    errors: list[str] = []
    cited: set[str] = set()
    try:
        examples = check_examples(root, Schemas(root / "spec"), errors, cited)
        requirements = check_citations(root, cited, errors)
    except FileNotFoundError as error:
        print(f"ERROR: missing file or tool: {cast('str', error.filename)}", file=sys.stderr)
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
