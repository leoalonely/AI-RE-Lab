# Optional Ghidra adapter

Ghidra is not required for the core pipeline. If `analyzeHeadless` is unavailable, the normal exporter uses dumpbin/string materials and marks decompilation `not_run`; it never claims completed decompilation.

An external operator may run a reviewed Ghidra headless script in their own analysis environment and create an import JSON:

```json
{
  "schema_version": "1.0",
  "tool": "Ghidra",
  "version": "record the actual version",
  "samples": [
    {
      "sample": "math",
      "functions": [
        {"function_id": "math.f1", "address": "0x140001000", "decompiled_c": "/* actual Ghidra output */"}
      ]
    }
  ]
}
```

`function_id` values must match the analysis package. `decompiled_c` must be actual tool output, possibly accompanied by analyst mapping notes; do not synthesize it. Save only sanitized project-related output.

Import and regenerate the prompt:

```powershell
py -3.11 tools/import_ghidra.py --package exports/A/analysis-package.json --input results/ghidra-input.json
py -3.11 -m ai_re_lab.cli prompt --input exports/A/analysis-package.json --output exports/A/prompt.md
```

The importer writes `ghidra/<sample>.c` below the export directory and updates `decompiler.status` to `completed` only after validating all supplied functions. This is an input adapter, not an automatically verified headless installation. Dynamic analysis and AI-generated decompilation are outside its scope.
