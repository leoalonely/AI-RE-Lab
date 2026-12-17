# Security Policy

## Supported version

Security fixes are applied to the latest `main` branch. No older release line is currently maintained.

## Reporting a vulnerability

Prefer a private GitHub Security Advisory:

<https://github.com/leoalonely/AI-RE-Lab/security/advisories/new>

Include the affected commit, reproduction conditions, impact, and minimal evidence. Do not include credentials, private holdout data, unrelated personal files, or real-world targets. Public issues are appropriate only for non-sensitive hardening suggestions.

## Scope

This repository contains small original samples and a measurement pipeline. It is not a protection product and does not claim irreversibility. Relevant reports include:

- accidental exposure of secrets, private holdouts, ground truth, or local paths;
- unsafe execution of untrusted model-generated source;
- CI workflow credential or permission escalation;
- scoring/report behavior that fabricates or conceals evidence;
- dependency or archive extraction vulnerabilities.

“An AI reversed a sample”, “strings were recovered dynamically”, or “the obfuscation is not cryptographic” are documented limitations rather than newly discovered vulnerabilities by themselves.

## Execution boundary

The host scorer must never compile or execute real model rewrite source. Controlled fixtures are the only direct host-execution exception in v0.1. Security research involving untrusted code must use a disposable VM or equivalent isolation, without credentials or host file shares.
