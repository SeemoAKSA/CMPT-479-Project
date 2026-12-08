# Effects of Authorship Labels on LLM Code Review, Repair, and Test Generation

Anjun Zhu, Oliver Ng-Young-Lim, and Ahmed Alabdellat, Simon Fraser University, CMPT 479.

We compare identical JavaScript tasks under human-written, AI-generated, and unlabeled prompts. These labels are experimental assignments, not claims about actual authorship.

## Study and archived results

- 12 HumanEvalPack problems, two per upstream bug category, plus 3 adapted Express defects from BugsJS.
- Six local models, three labels, and three repetitions.
- Four request types: buggy review, safe review, repair, and test generation.
- 3,240 requests: 3,187 complete, 47 incomplete, and 6 errors. Complete does not mean correct.
- BugsJS examples are extracted functions, not full-project evaluations.

## Files

| Path | Contents |
| --- | --- |
| experiment/ | Runner, evaluator, frozen configuration, prompts, cases, protocol, validation tool, and upstream source records |
| runs/humanevalpack/ | Final HumanEvalPack prompts, responses, attempts, scores, metadata, and results.csv |
| runs/bugsjs/ | Final BugsJS prompts, responses, attempts, scores, metadata, and results.csv |
| analysis/ | Reproducible matched-label analysis and detailed CSV outputs |
| paper/ | Four-page report, LaTeX source, IEEE class, and vector figures |

## Reproduce the report tables without running models

Install Python 3.12 (the experiment used Python 3.12). No third-party Python packages, Ollama, GPU, or Docker are needed for this analysis. From the repository root in PowerShell:

```powershell
py analysis/reproduce_tables.py
```

On systems using `python3`, substitute that command for `py`. The script reads both archived results.csv files and rewrites the five analysis CSV tables and analysis_status.json. It does not modify raw results. It also accepts two explicit CSV files, run directories, or results ZIPs.

Groups match dataset, model, task, case, variant, and repetition. A group is included only when all three labels have complete responses with binary scores. Valid behavioral failures remain failures. Missing or incomplete outputs exclude the entire three-label group. Primary denominators per label are 269 buggy reviews, 270 safe reviews, 258 repairs, and 241 generated suites. Review success on safe cases means no false alarm; false-alarm counts are denominator minus successes.

The paper uses these matched tables, not the runner's original summary.json aggregates. The final test-generation denominator is consistently 241 per label, correcting the mixed 242/243 denominators on earlier slides without changing success counts. Category denominators also use the matched rule. Repetitions are not independent problems. No confirmatory significance or equivalence test is claimed. Manual explanation and generated-test validity audits remain unfinished; manual_review_TEMPLATE.csv is an unfilled template, not completed ratings.

## Run a new experiment (optional)

Install Python, Ollama, and Docker Desktop with its Linux-container engine running. The recorded Ollama version was 0.40.17; the model metadata and Docker image ID are archived with each run. Model tags and `node:22-alpine` may change over time, so new downloads may not reproduce the exact archived environment. Read experiment/PROTOCOL.md and sources/README.md under experiment before running.

```powershell
docker pull node:22-alpine
ollama pull qwen3.5:4b
ollama pull qwen3.5:9b
ollama pull ministral-3:3b
ollama pull ministral-3:8b
ollama pull granite4.2:3b
ollama pull granite4.2:8b
py experiment/runner.py check --dataset humanevalpack
py experiment/runner.py check --dataset bugsjs
py experiment/runner.py session --dataset humanevalpack --out new_runs/humanevalpack --hours 6
py experiment/runner.py session --dataset bugsjs --out new_runs/bugsjs --hours 6
```

Keep Ollama and Docker running. Use the same session command to resume missing work. These commands use separate new_runs folders; do not direct collection or export commands at the archived runs folders. The session command collects, evaluates, and packages results. Runtime depends on hardware and output length and may require multiple sessions. Analysis of saved results is much faster.

## Sources, licenses, and report

See THIRD_PARTY_NOTICES.md and experiment/sources/README.md. Upstream license notices are retained. IEEEtran.cls carries its own license. No new blanket license is asserted over third-party datasets or generated outputs.

The report's repository URL is still a placeholder. Replace it with the public GitHub URL after publication and rebuild the PDF using `tectonic paper/report.tex`. No model weights or Docker images are distributed.

INTEGRITY_SHA256.json records the packaged files (excluding itself). The original experiment checksums and frozen run materials remain unchanged; their paths are relative to their original material folders, not the repository root.
