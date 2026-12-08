# Dataset provenance

HumanEvalPack: https://huggingface.co/datasets/bigcode/humanevalpack
Revision: 9a41762f73a8cb23bb5811b73d5aab164efcf378
JavaScript test split, downloaded December 1, 2026. Dataset card declares MIT.
Original selected rows and all-row fixture validation/selection records are included. The pinned source is:
https://huggingface.co/datasets/bigcode/humanevalpack/resolve/9a41762f73a8cb23bb5811b73d5aab164efcf378/js/test-00000-of-00001.parquet
The original Parquet file is included for provenance; Python dependencies are not needed to run this bundle because cases.json is already prepared.

Select two examples from each bug_type after the documented exclusions. Sort eligible task IDs by SHA256 of the UTF-8 text 479-published-v1|task_id. Source cases and executable tests are retained, with a CommonJS export and test binding adapter. Selection does not use model output.

BugsJS: https://bugsjs.github.io/
Express fork: https://github.com/BugsJS/express
Bug-5, Bug-22, Bug-26 and their Bug-N-full revisions. Per-example commit IDs and changes are recorded in cases.json. The original production files and full bug-fix/test patches are included in each express-N folder. The archive includes the upstream Express license. Our direct assertions include adapted upstream test inputs and additional checks. Function extraction and new requirements are study materials, not new official BugsJS benchmark tasks.

The extra BugsJS examples cover Windows path recognition, IPv6 host parsing, and URL prefix classification. All three come from Express and do not represent the entire benchmark. Their categories differ from HumanEvalPack's taxonomy; do not merge these labels into a claimed common taxonomy.

Suggested paper citation sources:
HumanEvalPack / OctoPack: https://arxiv.org/abs/2308.07124
BugsJS: Gyimesi et al., BugsJS: A Benchmark of JavaScript Bugs, ICST 2019. See https://bugsjs.github.io/ for the paper and authors.

Keep upstream license notices and dataset citations when publishing the repository.
