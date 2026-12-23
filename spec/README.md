# Why specification

A repository keeps its Why in `why/`. The artifacts record agreed requirements, decisions, implementation responsibilities and interfaces. Each schema uses JSON Schema Draft 2020-12 and applies to the data parsed from the corresponding YAML file. Keep the schema files together so their relative references resolve.

## Artifacts

| Artifact | Location | Purpose |
|---|---|---|
| [Requirement](requirement.schema.json) | `why/requirements/REQ-NNNN.yaml` | State one binding, verifiable condition and explain why it matters. Cite the decisions that shaped it, and use `obsolete: true` to retain a historical requirement. A repository may define its own `area` categories. Use `test_exemption` to explain why no automated test cites the requirement, see [test citations](#test-citations). |
| [Decision](decision.schema.json) | `why/decisions/DEC-NNNN.yaml` | Record a deliberate choice with its context and rationale. List earlier decisions that it replaces in `supersedes` and retain them for traceability, see [keeping artifacts current](#keeping-artifacts-current). |
| [Component](component.schema.json) | `why/components/COMP-NNNN.yaml` | Record one implementation responsibility, its boundaries, its files and its dependencies. Use paths relative to the repository root and assign each file matched by the `code` patterns of the repository file to exactly one component. Cite the requirements the component implements. |
| [Contract index](contract-index.schema.json) | `why/contracts/<interface>/api.yaml` | Record an interface and its compatibility version. Each contract entry has its own ID, a document and the requirements it specifies. An entry may also point to a structural schema, or name in `forwards` the contract whose payload it passes on, and list further files that belong to the contract, such as normative test vectors, as resources. Document, schema and resource paths are relative to the index. |

Assign permanent IDs within each repository and never reuse them. Requirement, decision and component filenames match their IDs. An API index has an `API-NNNN` ID, and each of its contract entries has a repository-wide unique `CON-NNNN` ID. In all five prefixes, `NNNN` is four decimal digits.

## Keeping artifacts current

Artifacts are read for years. Five rules keep them current and short.

1. **Supersession is complete.** A decision listed in `supersedes` is replaced in full and no longer binds. When only a part of it changes, the new decision, or several new decisions together, restate everything of the old one that still holds. The replaced decision stays unchanged for traceability. Do not write that a decision "amends" another or "supersedes only" a part of it: a reader would need both to know what holds.
2. **What binds cites what binds.** Active requirements, components and contract documents do not cite a replaced decision. Decisions may, because their context tells the history. Obsolete requirements are excluded.
3. **An artifact describes one thing.** Each kind that binds has an upper limit of words, counted as parts separated by whitespace:

   | Artifact | Counted fields | Limit |
   |---|---|---|
   | Active requirement | `description` | 300 |
   | Decision that is not replaced | `context`, `decision` and `rationale` together | 600 |
   | Component | `purpose`, `scope`, `out_of_scope` and `must_not` together | 300 |

   Obsolete requirements and replaced decisions do not count. A limit is a reason to check and not a goal. Do not rephrase an artifact that exceeds it to get below it. Check honestly whether it holds more than one requirement, decision or responsibility, and then split it. If it is one thing, check whether details belong in a contract or a test or can be dropped. Exact wording, layout and example values belong in tests, fixtures or contract documents. Contracts have no size limit: completeness comes before brevity, and a contract is never split because of its length.
4. **A forwarded contract names its owner.** When a component passes the payload of a contract on unchanged, its contract entry names that contract in `forwards`, which means that the referenced contract defines the payload. The contract document then describes only what differs, such as address, access and errors. An entry has either `forwards` or `schema`: an interface that changes the payload defines its own schema.
5. **Artifacts state what holds now.** Artifacts and contract documents contain no references to issues or pull requests, no open questions and no announcements. Those belong in the issue tracker, and plans live outside `why/` and end when they are carried out. A date or state that is itself part of the subject, such as a deadline in a policy, is not meant.

## Artifact references

An unqualified ID such as `DEC-0001` refers to the repository containing the reference. Use `alias:ID` to refer to an artifact in a linked repository. The prefix must be an alias in the `linked` list of the repository file. An artifact's own `id` is always unqualified.

For example, a reference to decision DEC-0001 in a repository linked under the alias `shared` is written as follows.

```yaml
shared:DEC-0001
```

The [reference schema](reference.schema.json) defines the syntax and the typed references used by artifact fields. A reference must resolve to an existing artifact of the kind the field expects.

## Repository file

Use `why/repository.yaml` and the [repository file schema](repository.schema.json). The `repository` entry identifies the current repository. The `linked` list declares the other repositories it references and can be empty. The optional `code`, `tests` and `docs` lists say where the product code, the tests and the documentation live, and the optional `hub_degree` where hubs begin.

```yaml
repository:
  alias: handbook
  source: github:example-org/example-repo
linked:
  - alias: shared
    source: github:example-org/shared-material
code:
  - src/main/**
tests:
  - src/test/**
docs:
  - README.md
  - docs/**
```

An alias starts with a lowercase ASCII letter and may contain lowercase ASCII letters, digits and hyphens. Each alias is unique across `repository` and `linked` in one file, and it denotes the same repository in every repository file in the group. This lets a group retain an alias when it updates a source after a repository rename.

A source has the form `<ecosystem>:<owner>/<name>`. The defined ecosystem is `github`, whose repository URL is `https://github.com/<owner>/<name>`. A Markdown link into a linked repository uses that URL as its base. For example, a file link for the `shared` entry above can use `https://github.com/example-org/shared-material/blob/main/why/decisions/DEC-0001.yaml` when the intended revision is `main`.

### Code, test and documentation locations

`code`, `tests` and `docs` are lists of glob patterns relative to the repository root, written with forward slashes. `**` matches any number of directories, `*` matches any characters within one path segment and `?` matches one character within one segment. A pattern is neither absolute nor contains a `..` segment. Each list has at least one pattern when present.

When a list is present it is authoritative: a tool that needs to know where the code or the tests are uses these patterns and nothing else. When it is absent, a tool may fall back to conventions, such as a test directory or a test file name, and says that it did. Conventions do not carry over between languages, so set `code` and `tests` in every repository that has components or tests.

`docs` lists the Markdown files that explain the product to readers, such as guides, architecture descriptions and principles. Tools may index exactly these files for search, so list what helps a reader or an agent do the work and leave out generated, vendored or historical files. A repository without `docs` has none: tools do not guess.

### Hubs

A component that realizes many requirements, or a contract that many requirements specify, relates to so many artifacts that listing them all buries what matters for one change. `hub_degree` is the number of relations beyond which a tool treats an artifact as such a hub and lists its relations in a summary instead of in full. It is a positive integer. A repository with many mid-sized components sets it lower so that a tool still narrows down; when it is absent, each tool uses its own default.

```yaml
hub_degree: 15
```

## Test citations

A test cites the requirement it verifies with the marker `@verifies` followed by one or more requirement IDs separated by commas or spaces, on one line of a test file.

```text
// @verifies REQ-0012, REQ-0013
```

The marker may stand anywhere on the line, so the comment syntax of the language does not matter. The IDs are unqualified and belong to the repository that contains the test. A citation records representative coverage, not proof of every clause. Cite a requirement only after confirming that the assertions exercise it.

Every active requirement is cited by at least one test or carries a `test_exemption`, never both. Obsolete requirements are excluded. The exemption names the concrete reason: the requirement has no observable behavior to assert, or a named mechanism, such as a rule or a workflow, verifies it. Difficulty alone is not a reason. Test files are the files matched by `tests` in the repository file.

## Identifying a checkout

Read a candidate checkout's `origin` remote and compare its normalized host, owner and repository name with the declared source. For a `github` source the expected host is `github.com`. Extract the owner and name from the remote path, accepting HTTPS, SSH URLs and SSH remotes of the form `git@github.com:owner/name.git`. Ignore the transport and SSH user, remove a trailing `.git` from the remote repository name, and compare the three parts case-insensitively. For example, `git@github.com:Example-Org/Shared-Material.git` and `https://github.com/example-org/shared-material` identify the same repository.

Use these coordinates regardless of the checkout's folder name. A mismatch indicates a stale repository file or the wrong checkout. This comparison uses the local environment. Snapshot validation covers the repository file and artifact data, while checkout identification reads local remote configuration.

Schema validation checks data shape and reference syntax. Alias uniqueness by key, agreement between repository files, reference targets and file ownership depend on other entries or artifacts and must also follow the rules above.
