# Why

[![build](https://github.com/why-first/why/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/why-first/why/actions/workflows/ci.yml) [![license](https://img.shields.io/badge/license-Apache%202.0-3949ab.svg)](https://opensource.org/licenses/Apache-2.0)

**What and how are in the code. Y is not.**

Why keeps the reasons next to the code: requirements, decisions and components as structured files in the repository, for people and coding agents alike.

The name is an acronym with a pun: **W** is for What, **H** is for How and **Y** is for Why, and the English word "why" is pronounced like the letter Y.

## Approach

Code shows what a system does. It rarely says why it does so, and it can drift away from what was intended. Why keeps the reasons and expectations next to the code.

- **Requirements** state what the product must satisfy.
- **Decisions** record why it is the way it is.
- **Components** assign the large building blocks and their responsibilities, and so show how the product is built.
- **Contracts** define interfaces and the obligations at those interfaces.

The documentation leads. It is the source of truth. If code and documentation disagree, either the code is changed or the documentation is corrected afterwards, and the difference is judged explicitly. Neither silently wins.

Why describes the present state and the agreed specification. Keep future proposals in a separate vision document.

## Layout

The [Why specification](spec/README.md) defines the artifact schemas, the cross-repository references, the repository file with the locations of code and tests, and the test citations. A repository keeps its Why in a `why/` folder. The [Why of the specification](why/README.md) records what the specification guarantees, and the [conformance examples](examples) show valid and invalid artifacts of every kind.
