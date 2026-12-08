# Published dataset testing

## Start on Windows

1. Extract this ZIP into E:\published_dataset_batch. runner.py should be directly inside that folder.
2. Open Docker Desktop and wait until its engine is running. Leave Ollama running too.
3. Open PowerShell and run:

    cd E:\published_dataset_batch
    docker pull node:22-alpine
    py runner.py overnight --hours 6

If Docker is not recognized in this PowerShell window, use:

    $env:Path = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin;$env:ProgramFiles\Docker\Docker\resources\bin;$env:Path"
    docker pull node:22-alpine
    py runner.py overnight --hours 6

If you already have node:22-alpine, the pull is optional. The run records an image ID and resumes with that same image.

The overnight command automatically checks the models and fixtures, collects HumanEvalPack then BugsJS, evaluates generated outputs, and packages results. It runs the full queue, not a smoke sample. It reserves up to 45 minutes of the six-hour window for evaluation. Windows automatic sleep is temporarily prevented while the Python process is running; closing the terminal or manually sleeping the PC interrupts it.

If it stops at the session limit, run exactly the same command next time:

    py runner.py overnight --hours 6

Completed responses and scores are kept. Missing work resumes. No files in your previous repair_review_fixed or next_tasks_batch folders are touched.

## What this tests

- HumanEvalPack: 12 published JavaScript problems, two per original bug category.
- BugsJS: 3 real-bug-derived Express function examples, with original source and patch records. These are extracted/adapted functions, not full-project tests.
- Regression review, bug repair, test generation.
- Six models, three labels, three repetitions.
- 2592 HumanEvalPack requests + 648 BugsJS requests = 3240.

Each problem has a real buggy version and a reference version. Review additionally uses a formatting-only safe-change control. A passing smoke test is not a scientific finding; no model results are bundled here.

## Time estimate

Based on earlier local runs, budget about 7 to 15 seconds per request for planning, with longer code generations and occasional retries possible:

| Work | Requests | Approximate collection time |
| --- | ---: | ---: |
| HumanEvalPack regression review | 1296 | 2.5 to 5.5 hours |
| HumanEvalPack bug repair | 648 | 1.25 to 2.75 hours |
| HumanEvalPack test generation | 648 | 1.25 to 2.75 hours |
| BugsJS regression review | 324 | 40 to 80 minutes |
| BugsJS bug repair | 162 | 20 to 40 minutes |
| BugsJS test generation | 162 | 20 to 40 minutes |
| Total collection | 3240 | about 6 to 14 hours |

Allow roughly 15 to 60 extra minutes for Docker evaluation and startup, depending on container startup speed and failures. These are estimates, not measured timings for this new batch. Plan two or three sessions of at most six hours. The runner prints a live collection estimate after every 12 new requests. Early estimates only reflect models already run.

## Results

Each dataset gets its own run folder:

    runs\humanevalpack
    runs\bugsjs

Each folder contains every prompt, raw response, attempt history, executable score, model metadata, frozen materials, results.csv and summary.json.

The automatic output ZIP files are:

    humanevalpack_results.zip
    bugsjs_results.zip

Both are created even if a session only partially finished. The status summary shows missing/incomplete/error responses. "Complete" means a valid response was received, not that the answer was correct. "Generated outputs awaiting scoring: 0" means no currently evaluable responses remain unscored. Unrun requests may still be missing. Final completion requires no missing requests and no pending evaluable outputs; inspect recorded errors separately.

Send both ZIP files for analysis when collection and scoring finish. Keep the run folders until your final submission is complete.

## Individual commands, if needed

    py runner.py check --dataset humanevalpack
    py runner.py session --dataset humanevalpack --hours 6
    py runner.py session --dataset bugsjs --hours 6
    py runner.py evaluate --dataset humanevalpack --hours 6
    py runner.py evaluate --dataset bugsjs --hours 6
    py runner.py export --dataset humanevalpack
    py runner.py pack --dataset humanevalpack

The session command also collects, evaluates and packages, but only for the chosen dataset. Do not run two collection sessions simultaneously.

## Interpretation

Read PROTOCOL.md before writing claims. Regression verdict accuracy is scored separately from whether explanations are correct. Repair results mean passing the bundled tests. Test-generation scores need an input-domain and test-rule audit before they are treated as final. The safe controls only cover formatting changes. Do not claim these findings cover every regression category or all real projects.

Review templates omit model and label columns. Save completed ratings as a NEW filename, not manual_review_TEMPLATE.csv, because export recreates templates. Keep the key away from raters until scoring is finished.

## Validation completed before packaging

All 15 reference and safe versions passed. All 15 buggy versions failed or timed out as expected. Known correct repairs, known incorrect repairs, distinguishing test suites, invalid outputs, label matching, transport retries and resume were checked. See VALIDATION.json. Actual Ollama inference and Windows Docker execution must run on your machine; the overnight preflight checks the latter before collection.
