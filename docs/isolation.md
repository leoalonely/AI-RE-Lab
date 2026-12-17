# Isolated execution for real rewrite code

The host scorer must not compile or execute untrusted AI-generated rewrite source. Inline source in a model response is treated only as text. Without an imported result, functional restoration remains `not_run`.

A future real-code evaluation should use a disposable Windows VM or strongly isolated container with:

1. A fresh snapshot containing only the compiler, test runner, specific rewrite, and required test suite; no personal files or repository credentials.
2. No host filesystem shares, clipboard, drag-and-drop, or writable shared folders.
3. No network by default. If dependencies are unavoidable, use an allowlist and fetch them before introducing model code.
4. A non-administrator user, resource/time limits, and no access to cloud instance metadata or host management interfaces.
5. Read-only export of only behavior JSON and logs after review. Do not export generated executables as release artifacts.
6. Revert/destroy the environment after each untrusted run.

The runner should produce JSON matching `schemas/isolated-functional-results.schema.json`, including a human-readable isolation description and every expected/actual case. Import it with:

```powershell
py -3.11 -m ai_re_lab.cli score --input results/response.json --assessments results/assessments.json --functional-results results/isolated-functional.json --output results/score.json
```

The score records the isolation result digest. Importing a JSON file does not independently prove isolation; retain external runner logs for audit. Controlled fixtures are original reviewed code and are the only direct host execution exception in v0.1.
