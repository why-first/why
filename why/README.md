# Why of the Why specification

This directory holds the requirements of the Why specification itself: what the schemas and the reference rules must guarantee. The [specification](../spec/README.md) is the document they apply to, and the [conformance examples](../examples) show valid and invalid artifacts for every kind.

A requirement is verified by an example that cites it in a `verifies` comment, or it carries a `test_exemption` that names the rule which checks it in each repository. The `conformance` rule in `.please/rules/checks` runs the schemas against the examples and checks the citations.

The [repository declaration](repository.yaml) gives this repository its alias in the group of repositories that follow Why.
