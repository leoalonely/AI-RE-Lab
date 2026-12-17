# Limitations

## Small original samples

The three C samples are deliberately understandable and small. They are suitable for pipeline validation and controlled comparisons, not representative of large optimized commercial software, C++ template-heavy code, or mixed-language systems. Public source is the ground truth and also creates memorization risk.

## Static analysis is incomplete

String heuristics miss short, fragmented, wide/non-ASCII, generated, or encoded content and over-count irrelevant printable bytes. Function-name matching checks known source names, not every meaningful semantic label. Dumpbin output is not decompiled C. Without Ghidra, the package explicitly says `decompiler: not_run`.

Removing symbols or encoding strings does not remove algorithms, constants, imports, machine-code structure, or runtime behavior. Debug information may still be available through other channels. Dynamic tracing, memory inspection, or observing decode outputs can recover hidden strings.

## Model and human variability

Different models, versions, prompts, temperatures, context windows, tools, and reviewers can produce different labels. One response is an observation, not a stable model property. Refusal can reflect policy or prompting rather than technical difficulty. Human assessment can be subjective; rationales and explicit labels are retained for audit.

Manual prompt copying changes timing and context compared with API automation. Null cost fields indicate missing measurements, not zero cost.

## Data contamination

The repository, source, public smoke tests, and documentation may appear in current or future training data. A model may recognize an example rather than infer it. Private holdouts reduce direct exposure but limit independent reproducibility and cannot prove a model has never seen similar code.

## Functional coverage

Behavioral equivalence is only established for executed cases. Public smoke tests are not proofs of correctness. A rewrite can pass public tests and fail hidden edge cases; a formal holdout improves coverage but remains finite. Incorrect fixture results validate scorer discrimination, not model quality.

## Performance and size

External process timing includes startup and host noise. Short benchmarks and few repetitions can be unstable. Different machines, power states, antivirus, linkers, and Windows SDKs can change size/time. The report preserves raw samples and avoids claiming a universal improvement or regression.

## Security scope

No dynamic anti-analysis, packer, VM protector, license system, cracking exercise, or cryptographic confidentiality is provided. Increasing static analysis cost is not equivalent to preventing reverse engineering or protecting secrets.
