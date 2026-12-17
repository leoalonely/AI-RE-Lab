## Summary

<!-- What does this change, and why? Link the relevant issue or experiment discussion. -->

## Evidence

<!-- List commands actually run and their results. Use "not run" with a reason when applicable. -->

- [ ] `configure`, `build`, and `test` completed on Windows/MSVC, or an explanation is provided.
- [ ] Controlled positive and negative fixture behavior is preserved.
- [ ] Documentation matches the implementation and actual evidence.

## Experimental validity

- [ ] A/B/C remain single-variable, semantically equivalent conditions.
- [ ] No real-model result, token count, timing, or decompilation is fabricated.
- [ ] No private holdout or ground truth is exposed to model prompts.
- [ ] No untrusted model-generated code is executed on the host.

## Files and safety

- [ ] No secrets, local absolute paths, EXE/PDB/build outputs, or sensitive results are committed.
- [ ] The change stays within the defensive threat model.
- [ ] New dependencies or CI behavior are explicitly justified below.

## Reviewer notes

<!-- Screenshots, raw result paths, limitations, or areas needing special review. -->
