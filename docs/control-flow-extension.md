# Control-flow extension (reserved, not implemented)

v0.1 deliberately stops at A/B/C so string hiding is the only C-versus-B independent variable. Control-flow obfuscation is not enabled and no efficacy claim is made.

A future extension should add a separately named condition (for example D), a CMake target-level interface, explicit pass ordering, and documented semantics-preservation tests. It must not silently change B or C. Evaluate one control-flow transformation at a time with the same compiler, optimization, samples, suites, export depth, prompts, and performance protocol.

Minimum extension interface:

- CMake cache option selecting an explicit transformation plugin, default `none`.
- A target compile/link options interface consumed only by the new variant.
- A manifest recording transformation name/version, seed, affected functions, and unsupported constructs.
- Pre/post behavior comparison on public and private holdout suites.
- Separate exposure, restoration, binary-size, runtime, and build-cost results.

Do not use this placeholder to introduce packers, VM protection, anti-debugging, malware techniques, or claims of irreversibility.
