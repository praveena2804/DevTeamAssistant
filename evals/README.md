# Prompt evaluations (HC-09)

Every active prompt version is evaluated against a dataset before it may be used once its agent part makes
it `eval_required` (D-56). The framework arrived in Part F; the real datasets arrive with each agent part
(Part H brings the 8 sample BRDs of Spec §9.6).

| Folder | Content |
|---|---|
| `datasets/<agent>/<dataset>/<case_id>.json` | One case: `operation_id`, `slot`, `output_schema`, `data_label`, and `data` (the exact DATA text the agent sends, e.g. numbered BRD pieces) |
| `expected/<agent>/<dataset>/<case_id>.json` | What to check: `max_citation`, `required_terms`, `forbidden_terms`, `expect_found`, `scope_keys` (Head planner) |
| `reports/<agent>-v<N>.json` | The scorecard: prompt hash, model tag and digest, dataset hash, per-case scores and totals (with `docs/evals/<agent>-v<N>.md`) |

**Run** (owner, real local model; never in CI):

```powershell
uv run python scripts/run_evals.py --agent brd_analyst --dataset smoke
```

**Gate** (CI, offline): `uv run python scripts/check_eval_gate.py`. It fails when a prompt marked
`eval_required: true` in `config/prompts.yaml` has no report with its exact hash, and lists the other
prompts as "not evaluated". Pass thresholds are set per agent part (D-12).

The `smoke` dataset (3 cases from the Library Lending fixture) only proves the runner, the report and the
gate end to end. It is not a quality benchmark.

## Head planner (`head/plan`, Part J, KI-062)

Eight cases, each exactly the brief the Head Agent sends (`plan_brief`; a test pins this), with the in-scope
keys in `scope_keys`. `scripts/run_evals.py` scores each **first** answer with the production code checks
(`draft_problems`): `plan_accepted`, `key_coverage`, `agent_coverage`. Production also retries with feedback
and then falls back to the disclosed template plan; the evaluation measures the model alone.

```powershell
uv run python scripts/run_evals.py --agent head --dataset plan
```

Gate rules (`scripts/check_eval_gate.py` `HEAD_RULES`): schema valid 1.00, `plan_accepted` ≥ 0.75, 8 cases,
≤ 180 s per case, model `qwen2.5:3b` or its `qwen2.5:1.5b` fallback.

## BRD Analyst name check (`brd_analyst/verify`, KI-066)

The analyst's second, narrow model call (`brd_analyst.verify_names`, its own prompt `brd_analyst.verify`)
asks of every extracted technology need and integration: does the excerpt use this name for a software
technology or a connected external system? Only an explicit "no" acts, and it turns the record into an open
clarification gap; "yes", a missing verdict or an invalid answer keeps the record (fail closed), so the
Feasibility Gate's D-60 check still sees every real need.

Eight cases built by `scripts/build_verify_dataset.py` with the analyst's own `_check_material` (a test pins
this), expected answers in `verdicts`. The names are unlike any test fixture's sentence. Scores:
`technology_kept` (share of real technologies and systems not answered "no") and `non_technology_flagged`
(share of other names answered "no").

```powershell
uv run python scripts/run_evals.py --agent brd_analyst --prompt-id brd_analyst.verify --dataset verify
```

Reports for a prompt other than `<agent>.system` are named by prompt ID: `reports/brd_analyst.verify-v1.json`.
Gate rules (`BRD_ANALYST_VERIFY_RULES`): schema valid 1.00, `technology_kept` 1.00, `non_technology_flagged`
≥ 0.75, 8 cases, ≤ 60 s per case, exact Qwen2.5:1.5b digest.
