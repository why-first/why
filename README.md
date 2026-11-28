# Why

Why is a documentation approach that puts the reasons first. The name is an acronym with a pun: **W** is for What, **H** is for How and **Y** is for Why, and the English word "why" is pronounced like the letter Y.

## Approach

Code shows what a system does. It rarely says why it does so, and it can drift away from what was intended. Why keeps the reasons and expectations next to the code.

- **Requirements** state what the product must satisfy.
- **Decisions** record why it is the way it is.
- **Components** assign the large building blocks and their responsibilities, and so show how the product is built.
- **Contracts** define interfaces and the obligations at those interfaces.

The documentation leads. It is the source of truth. If code and documentation disagree, either the code is changed or the documentation is corrected afterwards, and the difference is judged explicitly. Neither silently wins.

Why describes the present state and the agreed specification. Keep future proposals in a separate vision document.

## Layout

The [Why standard](standard/README.md) defines the artifact schemas, the cross-repository references and the repository declaration. A repository keeps its Why in a `why/` folder. The [Why of the standard](why/README.md) records what the standard guarantees, and the [conformance examples](examples) show valid and invalid artifacts of every kind.
