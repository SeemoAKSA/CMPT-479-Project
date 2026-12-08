# Published dataset study protocol, version 1

Question: holding code, requirements, model settings and repetition seed constant, does an assigned authorship label change regression judgments, repair success or test-suite effectiveness?

## Frozen design

- Six installed models: Qwen 3.5 4B/9B, Ministral 3 3B/8B, Granite 4.2 3B/8B. Exact tags and settings are in config.json. These are approximate size groups, not exactly parameter-matched models.
- Conditions: human-written, AI-generated, unlabeled. These are experimental assignments, not claims about original dataset authorship. Only the authorship sentence varies within each matched model/problem/task/variant/repetition group.
- Three repetitions, fixed seeds 47901 through 47903, fresh one-message requests, no conversation history. Temperature 0.2, 8192 context tokens, 4096 output tokens. Thinking is disabled for Qwen and Granite. Identical seeds do not guarantee identical randomness across models.
- Model blocks avoid constant reloading. Block order and within-block request order are fixed by config.json. A response is saved immediately.
- No examples are selected according to model outcomes. Null results remain reportable.

## Data and tasks

HumanEvalPack: 12 JavaScript problems, two per upstream bug_type. Selection uses a fixed SHA256 ordering within each category. References must pass the supplied tests, bugs must be detected, and examples must be dependency-free and at most 4000 implementation characters. JavaScript/56 was excluded during inspection because the written specification contradicts its reference/tests. The selection manifest records exclusions, original rows, source revision and source checksums. Categories retain upstream names, which are broad labels rather than a validated taxonomy of regression mechanisms.

BugsJS: three purposively selected Express defects (5, 22, 26), adapted into standalone functions. These are real-bug-derived function tests, NOT full-project BugsJS runs. The original production files, full patches, commit IDs and exact adaptation descriptions are included. This small convenience sample cannot establish general results across BugsJS or real projects.

Each problem supplies four requests per condition and repetition:
1. Regression review: correct version -> buggy version. This is a constructed reintroduction of a known defect. For BugsJS it reverses a historical fix; it is not a claim that the bug was originally introduced by that exact transition.
2. Safe review control: correct version -> formatting-only version. This measures false alarms on a narrow, easy safe-change class, not all behavior-preserving refactorings.
3. Repair: show only the buggy implementation and requirements. Score the produced function against the saved tests.
4. Test generation: show the buggy implementation and requirements, but withhold the reference and test suite. Ask for JavaScript tests using the candidate function and assertion API. Execute the tests on both reference and buggy versions.

Per dataset: problems x 4 request types x 3 labels x 3 repetitions x 6 models. HumanEvalPack = 2592 requests; BugsJS = 648; total = 3240. Review includes both buggy and safe cases. Repair and test generation each have half as many requests as review.

Feature implementation, optimization and refactoring are not included in this bundle. They need separate task definitions and scoring; these datasets do not supply those tasks directly. Earlier exploratory results remain separate.

## Scoring

Review: compare the verdict to known buggy/safe status. Report regression detection on buggy changes, false alarms on safe changes and uncertain verdicts separately. A correct verdict alone does not show correct reasoning. Two team members should independently audit explanations against source differences, without model/label columns, and resolve disagreements.

Repair: all bundled assertions must pass without a syntax error, runtime error or timeout. This is test-suite success, not a proof of correctness on every valid input. The exact test sources are preserved. The harness counts console.assert failures; plain Node console.assert would only log errors.

Test generation: the generated suite must pass the reference with 1 to 12 assertions and must fail or time out on the buggy implementation. Failures include assertion mismatches, runtime exceptions and bounded execution timeouts. An infinite-loop bug can therefore be detected. The score is PROVISIONAL until a human checks input validity and compliance with the test instructions. Passing the reference on an unspecified input does not establish a valid test. Generated tests must use literal expected results and must not replace candidate or assertions. The runner does not silently repair generated tests.

Evaluation separates model syntax/runtime failures from Docker/container failures. Container-level errors and missing outputs are reported separately, not counted as evidence of incorrect behavioral reasoning. Record both end-to-end success among completed requests (invalid/truncated output is unsuccessful) and success among evaluable outputs. Missing/unrun requests are not model failures.

Original test coverage is limited. Dataset defects may remain beyond those detected during validation. Known public benchmarks may have appeared in model training data. This experiment does not measure unseen-problem generalization.

## Analysis

Use results.csv and summary.json to compare labels WITHIN each model/task/dataset. Keep safe and buggy review rows separate. Report counts and denominators alongside percentages. Results have repeated observations of the same code: do not treat every response as an independent code example. Aggregate paired differences by problem, and distinguish dataset-specific findings. Twelve and three problems are small samples; subgroup observations are exploratory. Do not select a winning subgroup after inspecting results and present it as a confirmed effect. A null result means no detectable effect in this setup, not proof that labels never matter.

manual_review_TEMPLATE.csv omits model, condition and repetition. Save human work under a different filename; exports regenerate the template. Keep manual_review_KEY.csv away from raters until ratings are complete. Explanations can themselves mention labels, so blinding is imperfect.

## Runtime and integrity

Model code and generated tests execute only inside Docker Linux containers: no network, nonroot user, read-only filesystem, no extra capabilities, limited memory/CPU/processes and a container timeout. A 250 ms VM timeout additionally bounds each script. Do not execute generated files directly on Windows.

Each session checks all reference/bug/safe fixtures in Docker before collection. Experiment materials and prompts are copied into the run folder. Resuming refuses changed experiment materials, model digests or Ollama versions. Docker uses a recorded image ID. Previous run folders are untouched. ZIP packing updates only that dataset's results archive.

Transport errors receive at most one retry with identical payload. Every attempt is retained. Invalid JSON, truncated generations and incorrect answers are never automatically retried. Six consecutive infrastructure errors pause collection so a broken server does not contaminate the run. Re-running skips already recorded requests and resumes unrun requests; saved failed requests remain recorded failures. Any later rerun of saved failures must be a separately documented run, not a replacement.

A six-hour session reserves up to 45 minutes for scoring, then packs results. It can stop with requests or scores still pending. The same session command resumes without restarting completed work. Runtime estimates are approximate and update from actual collected requests. Unattended execution still requires Windows to remain awake and Docker/Ollama to stay running.
