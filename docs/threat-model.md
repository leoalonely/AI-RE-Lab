# Threat model and capability boundaries

## Defensive objective

Help software maintainers quantify how ordinary release practices affect static information exposure and the effort needed for AI-assisted program understanding. The intended output is reproducible evidence and engineering trade-offs, not a protection guarantee.

## Attacker/analyst capabilities considered

- Access to public release binaries and, in condition A, their PDB files.
- Static strings, PE metadata, disassembly, symbols, and optionally actual decompiler output.
- AI models with varying reasoning and context limits, plus human review.
- Repeated queries and additional context in a real investigation.

Dynamic analysis is acknowledged as a stronger/different capability but is not implemented in v0.1. Encoded strings may be recovered at runtime.

## Non-goals

This project does not implement or evaluate software cracking, license bypass, malware, anti-debugging, kernel drivers, packers, virtual-machine protectors, or cryptographically secure string encryption. It does not provide a mechanism to prevent all reverse engineering.

Prompt injection and “AI bait” are not treated as security boundaries. Instructions inside analyzed bytes are untrusted data. A refusal or poor answer is a measurement outcome, not a protection mechanism.

## Assets and trust boundaries

- Original source and function ground truth are public standard answers for these synthetic samples, but must not be inserted into model prompts.
- Private holdout cases stay outside the public repository and are accessed only through an explicit local path/environment variable.
- Model responses and rewrite source are untrusted input. Host scoring validates their structure and never compiles or executes rewrite source.
- Only original controlled fixtures execute directly for scorer validation.
- The exporter reads built project artifacts and compiler tools. It does not inventory user documents, browser data, credentials, or unrelated directories.
- API keys, if a future caller uses the reserved adapter, come from environment variables and are not included in reports or reproduction records.

## Interpretation boundary

Reduced string/name counts may raise initial static analysis effort but do not establish resistance to a determined analyst. No claim of absolute anti-AI or anti-reverse-engineering protection is valid. Results apply only to the recorded samples, tools, model, prompts, and conditions.
