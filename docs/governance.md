# Governance and maintenance

## Principles

1. Evidence and reproducibility take priority over novelty or popularity.
2. Public contribution does not require direct write access to the canonical repository.
3. `main` changes through pull requests, successful CI, and maintainer review.
4. Experimental protocol changes require explicit discussion and documentation.
5. Access is granted at the minimum level needed and can be reduced when no longer needed.

## Roles

- **Contributor:** opens issues and pull requests from a fork. No repository role is required.
- **Triage:** helps reproduce issues, label discussions, and manage PR metadata. Triage does not bypass protected branches.
- **Maintainer (Write):** reviews and merges approved changes subject to branch protection. Maintainers must not disable checks to force a change through.
- **Owner/Admin:** manages credentials, rulesets, releases, and access. Routine contributors do not need Admin.

## Decisions

- Small fixes with unchanged semantics can merge after CI and owner review.
- New experiment conditions, metrics, execution boundaries, dependencies, or data formats require an issue/RFC first.
- Conflicting interpretations should be resolved with raw evidence and the published methodology, not popularity.
- When multiple trusted maintainers are active, require at least one approving review and Code Owner review. Self-approval is not a substitute for independent review.

## Becoming a maintainer

A path to maintainership is sustained, competent contribution: careful reviews, reproducible tests, honest reporting, and respect for safety boundaries. Start with Triage where useful. Write access is earned over time; there is no automatic promotion based on PR count.

## Reverting and incidents

A harmful or invalid merged change is fixed with a normal revert PR, preserving history. Force push is not an incident response mechanism. Credential exposure requires immediate revocation/rotation. Ruleset bypass, if ever added for emergencies, must be time-limited and documented.

## Community posts and benchmark claims

Community communication must link the actual repository and distinguish controlled fixtures from real model experiments. Do not buy engagement, solicit coordinated votes, spam multiple communities, or post against community automation/generated-content rules.
