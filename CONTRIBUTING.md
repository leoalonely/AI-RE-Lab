# Contributing to AI-RE-Lab

Thank you for improving a defensive, reproducible measurement project. Public contributions use **Fork + Pull Request**; direct writes to the canonical repository are not required.

## Before a change

- Open an issue for a new experiment condition, scoring semantic, dependency, or safety-boundary change.
- Keep the project defensive. Do not submit cracking, license bypass, malicious anti-debugging, packers, VM protectors, or “AI-proof” claims.
- Never fabricate model outputs, benchmark rates, timings, tokens, or decompiler results.
- Do not commit credentials, EXE/PDB/build outputs, private holdouts, local absolute paths, or unreviewed real-model results.

## Set up and test

From a Windows repository checkout with MSVC, CMake, and Python 3.11+:

```powershell
py -3.11 -m ai_re_lab.cli configure --variant all
py -3.11 -m ai_re_lab.cli build --variant all --config Release
py -3.11 -m ai_re_lab.cli test --config Release
```

For export/scoring changes, also run the controlled fixture pipeline in `README.md`. Positive and negative fixtures must both be checked. These fixtures are original controlled code, not AI evidence.

## Pull request workflow

1. Fork the repository and create a focused branch from the latest `main`.
2. Keep one independent concern per PR. Avoid unrelated formatting or generated artifacts.
3. Add or update tests for behavior changes and documentation for protocol changes.
4. Run the commands above. Report actual failures or unrun checks rather than writing “tested” without evidence.
5. Complete the PR template, link relevant issues, and explain any experimental validity impact.
6. Resolve review conversations through new commits. Do not force-push the canonical `main` branch.

CI must pass before merge. Reviewers may request additional behavior, contamination, security, or reproducibility checks even when CI is green.

## Review criteria

- **Single-variable experiments:** A/B/C meanings must not silently change.
- **Behavior over similarity:** restoration claims require observable test evidence.
- **Traceability:** prompts, responses, assessments, and raw case outputs remain auditable.
- **Null is honest:** unavailable model cost data stays `null`.
- **Safe execution:** model rewrite source is untrusted and never executed by the host scorer.
- **No hidden ground truth:** model prompts must not contain reviewer purposes or private holdouts.
- **No sensitive artifacts:** check the final diff before requesting review.

## Becoming a maintainer

Consistent, high-quality contributions are more important than volume. A contributor may first receive Triage access for issues/PRs; Write access requires sustained trust and remains subject to branch protection. Administrator access is not granted for routine contributions. See `docs/governance.md`.
