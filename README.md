# AI-RE-Lab

[![Windows MSVC CI](https://github.com/leoalonely/AI-RE-Lab/actions/workflows/ci.yml/badge.svg)](https://github.com/leoalonely/AI-RE-Lab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**A reproducible defensive benchmark for measuring the cost of AI-assisted static reverse engineering.** AI-RE-Lab compares ordinary release hardening choices and reports information exposure, function-purpose assessments, behavior-based restoration, analysis cost, and binary/runtime overhead together.

## Why this exists

AI models are improving rapidly. Defenders should expect capable models to be used for unauthorized analysis, but “the model failed once” is not a security guarantee. This project studies the **shield side**: how to reduce static information exposure and increase analysis effort without hiding the functional or performance cost.

It does **not** claim “AI-proof”, “unbreakable”, or “impossible to reverse engineer”. It is an experiment framework, not a packer, VM protector, license bypass, or anti-debugging product.

## Research question in one view

| Variant | Controlled condition |
|---|---|
| **A** | Same C17/MSVC Release build with symbols and full debug information |
| **B** | Same source and `/O2` + `/Ob0`, with release symbols/debug information removed |
| **C** | B plus reversible string hiding only; not cryptographic protection |

The pipeline exports static materials, generates fixed prompts, ingests manually saved responses, validates their structure, applies separate reviewer labels, runs behavior tests for controlled fixtures, and generates traceable Markdown reports.

## What has actually been verified

- **12/12 CTest tests** and **17/17 Python tests** pass locally; GitHub Actions repeats the pipeline on `windows-latest`.
- A/B/C each pass the same **54 public behavior cases** (math 19, parser 18, FSM 17) with identical observable behavior.
- Ten binary-level probes confirm selected plaintext strings are present in B and absent in C.
- The controlled correct fixture passes **19/19** math cases; the intentionally wrong fixture passes **17/19**, proving the scorer records failures.
- **Controlled pipeline validation completed.** A three-call real-model smoke run exposed incomplete coverage, ambiguous ID-to-address anchoring, and truncated legacy prompts; it is not presented as a valid comparative benchmark. No repeated real-model benchmark has been run. Token, rounds, and model-analysis time are recorded only when actually measured.

Read the [Chinese build story](docs/build-story.zh-CN.md) for the motivation, implementation decisions, failures fixed during development, and current evidence.

## Who this is for

- Defensive security researchers studying AI-assisted program analysis.
- Software maintainers who want evidence about release hardening trade-offs.
- Students learning reproducible C/Python experiments, behavior-based evaluation, and CI.

Contributions are welcome through issues and pull requests. See [Contributing](CONTRIBUTING.md), [Governance](docs/governance.md), and the [threat model](docs/threat-model.md). Real model-generated rewrite code is never executed by the host scorer.

## Experiment variants

All variants use the same C17 sources, MSVC, x64 Release configuration, `/O2` optimization, and `/Ob0` for the sample targets. The shared `/Ob0` setting keeps catalogued functions separate so each opaque ID can be anchored to a complete address-specific disassembly body; its binary/runtime cost and reduced generalization to inlined builds are documented in the methodology.

- **A**: symbols plus full compiler/linker debug information (`/Zi`, `/DEBUG:FULL`).
- **B**: release artifacts without `/Zi` or linker `/DEBUG`; no additional obfuscation.
- **C**: B plus reversible XOR-based string hiding. This is **not cryptographically secure protection**; dynamic analysis can recover the strings.

Control-flow obfuscation is only a documented future extension, not part of v0.1.

## Prerequisites

- Windows with Visual Studio 2022 Build Tools, workload **Desktop development with C++** (MSVC x64/x86 component).
- CMake 3.20+.
- Python 3.11+; the pipeline uses only the standard library. Tests use `unittest`.
- Git. GitHub CLI (`gh`) is optional for publishing.

Ghidra is optional. Without it, export uses available `dumpbin` PE headers/symbols/disassembly plus a heuristic string scan and explicitly records `decompiler: not_run`. Build, tests, scoring, and reports do not depend on Ghidra.

## Quick start

Run from the repository root in PowerShell:

```powershell
py -3.11 -m ai_re_lab.cli configure --variant all
py -3.11 -m ai_re_lab.cli build --variant all --config Release
py -3.11 -m ai_re_lab.cli test --config Release
```

`configure` lets CMake select the newest installed Visual Studio generator and passes `-A x64`; use `--generator` to override it. Separate `build/A`, `build/B`, and `build/C` trees prevent compiler flags or artifacts from leaking between conditions. This supports both local VS2022 Build Tools and newer `windows-latest` runners.

## Complete local pipeline

### 1. Build and test

```powershell
py -3.11 -m ai_re_lab.cli configure --variant all
py -3.11 -m ai_re_lab.cli build --variant all
py -3.11 -m ai_re_lab.cli test
```

The test command runs CTest for every variant, Python unit tests, generated-catalog consistency checks, and direct A/B/C observable-behavior comparisons. Public suites cover normal, boundary, and error inputs. They are smoke tests, not a private formal benchmark holdout.

### 2. Export and create a prompt

```powershell
py -3.11 -m ai_re_lab.cli export --variant A --output exports/A
py -3.11 -m ai_re_lab.cli prompt --input exports/A/analysis-package.json --output exports/A/prompt.md
```

Export contains opaque function IDs, static string candidates, PE headers, symbol-tool output, and address-anchored per-function disassembly. Complete extracted materials are kept by default (`--max-chars 0`); any positive limit is explicitly labeled as truncation. The prompt includes an exact JSON response template, and real non-fixture responses must cover every requested function ID exactly once. Ground-truth names and purposes are not inserted into the prompt. If a tool is unavailable, that material is marked unavailable/failed rather than replaced with invented output.

For a rewrite prompt, add `--template rewrite`. Model-generated source is data and is **never executed by the host scorer**.

### 3. Validate the controlled fixture flow

```powershell
py -3.11 -m ai_re_lab.cli ingest --input fixtures/responses/math_correct.json --output results/fixture-correct/response.json
py -3.11 -m ai_re_lab.cli score --input results/fixture-correct/response.json --assessments fixtures/assessments/math_correct.json --output results/fixture-correct/score.json --benchmark-repetitions 3
py -3.11 -m ai_re_lab.cli report --input results/fixture-correct/score.json --output results/fixture-correct/report.md
py -3.11 -m ai_re_lab.cli reproduce --output results/reproduce.json
```

The negative control verifies that failure is scored as failure:

```powershell
py -3.11 -m ai_re_lab.cli ingest --input fixtures/responses/math_wrong.json --output results/fixture-wrong/response.json
py -3.11 -m ai_re_lab.cli score --input results/fixture-wrong/response.json --assessments fixtures/assessments/math_wrong.json --output results/fixture-wrong/score.json --benchmark-repetitions 1
py -3.11 tools/validate_fixture_scores.py --correct results/fixture-correct/score.json --wrong results/fixture-wrong/score.json
```

A score command completes successfully even when the rewrite fails behavior tests: a low restoration score is a valid measurement, not a scorer crash.

### 4. Real model responses (manual, optional)

1. Copy the generated prompt to a model manually.
2. Save the raw JSON response under the ignored `results/` directory.
3. Record actual model name, response date, parameters, rounds, wall time, and tokens; use `null` when unavailable.
4. Run `ingest`. Have a reviewer create the separate assessment JSON using `schemas/assessments.schema.json` and the hidden-from-model ground truth.
5. Run `score` and `report`. Repeat real experiments and retain every prompt/response; do not treat one answer as a deterministic conclusion.

An OpenAI-compatible request adapter exists in `ai_re_lab/api_adapter.py` for future use, but no CLI command invokes it and no real API call is part of this release.

### 5. Private holdout

Public tests are visible to models and may be memorized. For a formal experiment, keep holdout suites outside the repository in `math.json`, `parser.json`, and/or `fsm.json`, following `schemas/behavior-suite.schema.json`. Then use either:

```powershell
$env:AI_RE_HOLDOUT_DIR = 'D:\private\ai-re-holdout'
py -3.11 -m ai_re_lab.cli score --input results/response.json --assessments results/assessments.json --output results/score.json
```

or `--holdout-dir <path>`. Holdouts and results are ignored. Keeping tests private reduces contamination but makes independent reproduction harder; public smoke tests still validate the software pipeline. See `docs/methodology.md`.

## Sample CLI examples

```powershell
build\A\Release\math_algorithms.exe gcd 840 462
build\A\Release\math_algorithms.exe prime 97 check
build\A\Release\math_algorithms.exe factorial 20
build\A\Release\math_algorithms.exe clamp -5 0 10

'alpha=1', 'beta=65535' -join "`n" | build\A\Release\text_parser.exe parse
build\A\Release\text_parser.exe parse-line 'alpha=42'
build\A\Release\state_machine.exe transition locked unlock
build\A\Release\state_machine.exe run unlock,start,stop,lock
```

## Directory guide

| Path | Purpose |
|---|---|
| `src/` | Original C17 math, parser, and FSM samples; standard answers in source form |
| `catalog/functions.json` | Reviewer-only function purposes and source-name mapping |
| `fixtures/` | Controlled correct/wrong rewrite and responses for scorer validation; never AI results |
| `tests/suites/public/` | Public declarative smoke behavior tests |
| `tests/python/` | Standard-library Python unit tests |
| `ai_re_lab/` | CLI, export, validation, scoring, reporting, reproduction, API adapter |
| `tools/` | Behavior runner, A/B/C comparison, string generator, optional Ghidra importer |
| `prompts/` | Fixed model prompt templates |
| `schemas/` | JSON Schema for model I/O, assessments, behavior suites, isolated results |
| `docs/` | Methodology, threat model, limitations, isolation, extension notes |
| `build/`, `exports/`, `results/` | Ignored local artifacts and traces |

## Synthetic/example output

The following is **synthetic/example formatting only**, not a claimed local or model result:

```text
PASS gcd_normal
PASS parser rejects duplicate key
19/19 behavior cases passed
Score written: controlled_fixture
Pipeline validation completed; no real-model benchmark has been run.
```

Actual score JSON retains the original response, assessment rationale, per-case expected/actual behavior, artifact-level string evidence, binary sizes, timing samples, and null cost fields. Markdown reports link those details conceptually by including the response digest and detailed rows rather than only an aggregate percentage.

## Safety and publication

Do not execute unreviewed model-generated code on the host. `docs/isolation.md` defines the isolated-runner boundary. Do not commit EXE/PDB files, build trees, private holdouts, credentials, model keys, local absolute paths, or sensitive real-model results. The GitHub workflow builds and tests on `windows-latest` without uploading binaries.

## License

MIT; see `LICENSE`.
