# Working on Why

- Write documentation in English. Keep the governance configuration compatible with the published Please Behave governor pinned in `mise.toml`.
- [`spec/`](spec/README.md) is the Why specification: the artifact schemas and the reference rules, the repository file and the test citations. [`why/`](why/README.md) holds the requirements and decisions of the specification itself, and `examples/` the conformance examples that verify them.
- A change to a schema or a rule updates the specification text, the requirements and the examples together.

## Validation

- Run `mise install`, then `mise exec -- please sync --yes` to install the Git hooks. Keep the hooks enabled for commits and pushes.
- Run `mise run verify` for the deterministic CI checks. Commit-message and CI reviews use Gemini.
- Check local Markdown links and anchors and declare any linked repositories in `why/repositories.yaml`.
