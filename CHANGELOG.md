# Changelog

One section per approved part (roadmap §8). Entries are added at gate approval; work awaiting approval is listed under *Unreleased*.

**Versioning:** SemVer, pre-1.0. Each approved part bumps the minor version (Part A = 0.1.0, B = 0.2.0, …, R = 0.18.0); fixes to an approved part bump the patch version. The accepted MVP is `1.0.0-mvp`. Git tags: `vX.Y.Z` plus `part-<letter>-approved` (roadmap §16.2).

## Unreleased — KI-066 fix (2026-12-22, AP-033; untagged)

### Fixed

- A named rule, policy, record or role in a BRD could be read by the BRD Analyst as a technology need or an external system. The Feasibility Gate then correctly blocked every requirement (D-60), and nothing ever checked the label (KI-066). The analyst now checks each extracted technology need and integration with a second, narrow model call that names what the excerpt says the thing is. If the answer is a rule, the solution's own data or a role, the record becomes an open clarification question for the owner. Every other answer, an invalid answer or an unchecked name keeps the record, so D-60 still sees every real need. The check has its own prompt (`brd_analyst.verify` v2) and its own evaluation gate: 40 names, including 18 held out, with every real technology kept.
- The settings page's evaluation status and the eval gate now find each prompt's own report. A second prompt of the same agent was being matched to the agent's main report of the same version.

### Changed

- An agent operation may pin its own prompt, inside the agent's own prompt namespace, checked at start-up.
- Evaluation reports for a prompt other than `<agent>.system` are named `<prompt_id>-vN`.
- The BRD Analyst task budget is 15 model calls (3 attempts × 1 analysis + up to 4 name checks).

## Unreleased — Parts H–J completion fixes (2026-12-14/15, AP-031 and AP-032; untagged)

### Fixed

- A task that names no budget profile now runs under the profile its agent declares; the BRD Analyst had been capped at 1,024 output tokens in graph runs, which cut off its JSON (KI-063)
- The analysis reducer used the wrong integration ID prefix (`int_` instead of `itg_`) and stored the result without validation; it now uses the contract's prefixes, re-validates, and the repository refuses any invalid analysis (KI-063)
- Whole runs no longer stop at the Feasibility Gate because the analyst reported the application itself, its own data, invented connections or a named clause as technologies or integrations (KI-064). The BRD Analyst prompt is now v15 (eight-case gate passed); the analyst keeps a technology or integration only if its cited excerpt names it and it is not one of the analysis's own entities
- Database wording that names no engine is handled by the "SQL" rule (SQLite offered) when the model labels it as backend, too (KI-064)
- The whole-run real-model tests now handle the Part I clarification form and the Part J plan task

### Changed

- RAM admission margin raised from 512 MB to the 1,933 MB safeguard; before refusing a model, the gateway unloads an idle resident model and measures free RAM again (KI-061)
- `head.system` now requires an evaluation report: eight-case Head plan dataset, per-agent gate thresholds, and the `head-v3` report (KI-062)

## Unreleased — Part J: Head Agent Planner & Architecture Agent (G-J approved 2026-12-14, AP-031; untagged)

### Added

- Head Agent model planner: the model drafts steps (agent, requirement keys, dependencies); code checks coverage, unknown keys, cycles, self-references, missing build agents and the architecture-first order; Part D's validator then checks the plan
- Repeated invalid model plans fall back to the deterministic template plan, and the fallback and its reason are disclosed (audit, plan view)
- Architecture & Contract service: deterministic OpenAPI 3.1 CRUD baseline with `x-requirement-ids`, one error format, `ARCHITECTURE.md` (stack, folders, data flow, endpoint→requirement table, security checklist); validators for OpenAPI validity, mapping, error format, stack drift and folders
- Contract freeze: checksummed records bound to the spec version; later writes to frozen files are refused by the policy engine; changes on disk are detected
- Build plan and architecture page (task DAG, coverage, fallback disclosure, frozen files, contract checks) and `GET …/plan`
- E2E-6: approved spec → real-model plan → frozen contract (local model); integration tests with a loopback model double in CI

### Fixed

- The template fallback first stored an invalid plan source value; it now stores `template` and discloses the fallback in the audit trail

## Unreleased — Part I: Requirements Finalizer, Clarification, Approval & Spec Freeze (G-I approved 2026-12-14, AP-031; untagged)

### Added

- Requirements Policy Engine: criticality decided by code (Spec §5.4.1/§5.4.2, material-impact rule, conflicts always critical); one consolidated question set, sorted by impact and capped at 12
- Single clarification form (database, API and graph enforce one submission); "Other" and "Not needed" answers; unanswered items are left out; unsure answers are highlighted and block approval
- Source-tagged Project Understanding summary; inline resolution creates a new draft version; approval is refused server-side while anything is unresolved and binds to the latest draft
- Spec freeze writes `generated/spec/REQUIREMENTS_CONFIRMED.md` (version, checksum, approver, time)
- Requirements review page (form, summary, inline decisions, approve/reject) and three API routes
- E2E-5: Spec scenarios #1–#8 (fake model in CI; real local model run recorded)

### Fixed

- The refusal audit of a repeated clarification submission was lost with the rolled-back transaction; it is now kept

## Unreleased — Part H: BRD Analyst (G-H approved 2026-12-11, AP-030; untagged)

### Added

- Typed, source-grounded BRD analysis for requirements, business rules, roles and permissions, entities,
  workflows, technology needs, integrations, acceptance criteria, constraints and gaps, with a completeness
  checklist; deterministic IDs are scoped to one analysis version (D-14)
- Deterministic reduction and merge of extracted records, append-only analysis storage/checksums, and a
  deterministic `generated/docs/BRD_ANALYSIS.md` renderer from authoritative stored records (D-25)
- Read-only, project-scoped analysis/report API and Analysis page; prompt v2–v4 and a complete eight-case
  evaluation dataset/report under `docs/evals/` (D-12)

### Validation status

- **G-H passed (2026-12-11, VR-031).** Prompt v12 on the exact Qwen2.5:1.5b digest, CPU only, 10 threads: 8/8 valid; schema, citations, no-forbidden-terms and term recall 1.00; checklist recall 0.75 (owner-retained minimum 0.70, now enforced by `scripts/check_eval_gate.py`); runtimes 40.0–104.3 s (≤150 s); minimum free RAM 3,883.8 MB (≥1,933 MB). See `docs/evals/brd_analyst-v12.md` and `docs/parts/PART-H-COMPLETION-REPORT.md`.
- Fixed: greedy-decoding repetition loop (new optional `ModelParams.frequency_penalty`, 0.3 for `brd_analyst`); circuit breaker opening on valid long CPU calls (`slow_after_s` 75 → 135); agent executor now passes the budget profile's `num_threads` and `frequency_penalty` to real model calls; agent spec now pins prompt v12.
- AP-029 (2026-12-03) supersedes only the D-12 runtime ceiling: <=150 seconds per BRD for local CPU-only inference. Schema validity >=1.00, citation validity >=1.00, no forbidden terms >=1.00, term recall >=0.95, the Qwen model digest and the 1,933 MB RAM safeguard remain unchanged. Checklist recall >=0.70 remains provisional.
- The full eight-case CPU-only v9 baseline completed on the exact Qwen digest: 7/8 valid; all runtimes 39.469-135.172s against the 150s cap; minimum free RAM 4,948.1 MB. Schema validity 0.875 fails the approved 1.00 threshold because one response hit the 2,048-token cap and was malformed JSON. Citation validity, term recall and no-forbidden-terms are each 1.00. Gate fails; G-H remains pending.
- The v10 concise-output prompt still produced two malformed responses at the 2,048-token ceiling (schema validity 0.75). The owner-authorized v11 minified-JSON prompt reduced this to one, but `complete-well-structured` again reached 2,048 tokens and failed JSON parsing; schema validity is 0.875. All eight CPU runtimes were 32.843-130.313 seconds, other approved quality totals passed, and minimum free RAM was 2,679.5 MB. The gate fails; G-H remains pending. See `docs/evals/brd_analyst-v11.md`.
- The provider already sends the JSON Schema. v11's one-line formatting instruction did not prevent the long case from reaching the unchanged `num_predict=2048` limit. A bounded output/context increase is proposed in tracker item KI-058 but requires owner approval and actual RAM qualification before implementation or rerun.
- The v8 investigation fixes omitted checklist/analysis arrays and adds checklist precision. Its checked-in scorecard records 5/8 valid cases, two malformed JSON responses and one model-budget exhaustion; it fails the 35s cap. The earlier v9 run under the former 35s cap failed: 6/8 valid, two malformed JSON responses, and every case exceeded 35s (one took 2073.5s). It is preserved at `docs/evals/archive/brd_analyst-v9-pre-150s.md`; the current AP-029 CPU run is at `docs/evals/brd_analyst-v9.md`. The v8 report is at `docs/evals/brd_analyst-v8.md`.
- The v4 eight-case baseline is complete. Aggregate: schema validity 1.0000, citation validity 1.0000,
  forbidden terms 1.0000, term recall 0.9688, checklist recall 0.0000; runtimes 13.0–32.9 seconds
  (mean 19.5 s). Thresholds have not been approved, so G-H is not passed. See `docs/evals/brd_analyst-v4.md`.
- Parts I and J remain unstarted pending the G-H owner threshold gate.
- A read-only alternative-runtime investigation identified the existing Intel Iris Xe Vulkan route and documented a process-only proposal. Its prior qualification stopped at the unchanged RAM guard before producing performance results; no implementation or evaluation is claimed. See `docs/evals/brd_analyst-local-runtime-proposal.md`.

## Unreleased — Part G: Capability Catalog & Feasibility Gate (G-G approved 2026-12-01)

### Added

- Capability Catalog: `capability_catalog/capabilities.yaml` (every Spec §13.1 field, 32 entries), generated
  JSON Schema, closed `CatalogKey` enum; validated at start-up of the worker and the API (fail closed)
- Effective catalog status: an entry is available only with an installed starter kit, registered recipes and a
  passing, current template verification; otherwise demoted with the reason (audited once per change)
- Feasibility Gate service (`service:feasibility_gate`, no model): deterministic mapping, status rules,
  dependency propagation (D-60), coverage (D-02) with a 50% threshold (`feasibility.min_coverage_pct`, D-63),
  the "SQL" rule (D-64), substitution offers that apply only with an item-bound approval (AC-G-04)
- Migration `0010_feasibility`: append-only feasibility reports, items and requirement effects;
  `approvals.subject_ref`
- The graph's `feasibility` node is real (replaces the Part D stand-in); the feasibility decision accepts
  `acknowledge_low_coverage` and `reason` (`cancel` | `revise`); blocked requirements leave the scope
- API `GET …/runs/{run_id}/feasibility`, `…/feasibility/report.md`, `GET /api/settings/catalog`; Feasibility
  page and a Capability Catalog section in Settings
- `scripts/evaluate_feasibility_fixture.py` (labelled fixture evaluation, D-65); docs
  `docs/architecture/feasibility.md`, `docs/runbooks/capability-catalog.md`

### Changed

- Contracts: `FeasibilityItem` v2 (D-61), `TechnologyNeed` and `Integration` v2 (optional `requirement_ids`;
  model-proposed `catalog_key` validated); v1 needs and integrations are read unchanged

### Fixed

- Capability Catalog: limitation texts containing a comma were split in two by YAML, cutting the reason shown
  in the feasibility report short (found during the G-G demonstration)
- Web tests: `npm --prefix apps/web test` failed when started from a working directory spelled with a lower-case
  drive letter on Windows; Vitest is now started through `apps/web/scripts/vitest.mjs` (KI-048)
- Test reliability: audit events in tests are read in hash-chain order (KI-046); two orchestration fixtures no
  longer depend on the host's free memory (KI-047)

## Unreleased — Part F: LLM Gateway, Model Routing, Context & Memory, and RAG (awaiting G-F)

### Added (checkpoints F.1–F.2)

- `config/models.yaml`: approved local models (Q1), slots, fallback ladders, per-agent (D-06) and per-operation
  (D-37) overrides, validated at start-up (MODEL_ROUTING rules 1–9); the old `ollama.models` setting is gone
- Router (operation > agent > slot > global) with the rule recorded; recovery ladder after resource failures
  only (reduced context, then a smaller model; never after invalid output), cancel-before-step, per-model
  free-RAM check, circuit breaker, unload-before-switch; exhaustion → waiting for resources and a checkpoint
  (Spec scenario #22)
- `ModelCall` records (migration 0008, append-only, content-free) with model digest, route rule and recovery
  step; per-role and per-service rate limits (`config/rate_limits.yaml`); response cache (D-28, off by
  default, re-validated, project-scoped); embedding cache; `gateway.embed()` for platform services
- `ollama.keep_alive: 0s` on `low_memory` (D-59); dev dependency `respx`

### Added (checkpoint F.3)

- File-backed prompt and skill registry: `prompts/<agent>/<id>.v<N>.md`, `config/prompts.yaml` (active version,
  released hashes); the ten Part D prompts moved verbatim with unchanged hashes (D-58)

### Added (checkpoint F.4)

- Evaluation framework (`devteam_harness.evaluation`, `scripts/run_evals.py`), smoke dataset and scorecard for
  the BRD Analyst prompt; CI eval gate `scripts/check_eval_gate.py` (D-56)

### Added (checkpoints F.5–F.6)

- Retrieval over project knowledge: local `nomic-embed-text` embeddings (D-53, benchmarked), in-process ChromaDB
  (D-54; four server-side advisories accepted as unreachable, AP-024 / KI-045), per-project collections,
  per-document freshness, rebuild on model or chunker change (migration 0009); `search_project_knowledge` v2;
  Context Manager; read-only project memory
- Worker index jobs and model inventory; API `/api/settings/*` (read-only, D-55), project search-index status
  and rebuild, run model calls; UI **Settings** page, search-index panel, model calls on the trace page

## 0.5.0 — Part E: Secure Docker Sandbox and Starter Kits (G-E approved 2026-11-24)

### Added (checkpoint E.1)

- Docker Engine inside WSL2 (Ubuntu 24.04, Ubuntu `docker.io`, free and open source), set up by
  `scripts/setup_wsl_docker.py`; never Docker Desktop, never a host fallback (ADR-0008)
- Mutual TLS on `127.0.0.1:2376` with a private CA (deleted after issuance); the client key is stored only
  encrypted and its passphrase only in Windows Credential Manager (D-50, spike S-1 passed)
- `devteam_harness.sandbox.engine`, the only module that may import the Docker SDK (import-linter contract)
- SQLite resource lease shared by model calls and sandbox runs (D-46); migration `0007_sandbox`
  (`template_verifications`, `sandbox_executions`, `resource_lock`); nine sandbox contracts
- `scripts/doctor.py` sandbox check (engine identity, certificates, lease)

### Added (checkpoint E.2)

- Disposable containers: `network=none`, read-only root, user 10001, all capabilities dropped,
  `no-new-privileges`, memory/CPU/PID/time limits from the profile, a per-run volume, no host bind mounts,
  archive copy-in/copy-out (D-48); every created container is re-inspected before start
- Resource Guard: takes the lease, unloads Ollama models and requires free memory before a run
- Locked images `python_api` and `node_web` (base images pinned by digest, hash-pinned Python wheels,
  `npm ci --ignore-scripts`), built by `scripts/build_sandbox_images.py`, the only step with network;
  licence policy check and `pip-audit`/`npm audit` on every build (spikes S-2 and S-3 passed)

### Added (checkpoint E.3)

- Ten fixed recipes (no arbitrary shell): `pytest_api`, `pytest_db`, `alembic_upgrade`,
  `alembic_autogenerate`, `ruff_check`, `bandit_scan`, `static_validation`, `tsc_check`, `vitest_run`,
  `npm_build`; results come only from parsed reports, and unexecuted tests are never reported as passed
- Execute tools `request_build`, `request_test_run`, `request_migration_check` with per-role ceilings
  (no agent declares them yet, D-47); Migration Runner, Test Runner and Integration Builder services

### Added (checkpoint E.4)

- Starter kits `react_fastapi_sqlite` and `html_fastapi_sqlite` with manifests, protected files, locked
  dependencies and their own self-tests; template verification records (passed / failed / stale)

### Added (checkpoint E.5)

- The worker runs queued template verifications and keeps a sandbox status file; model calls hold the
  shared lease
- API: `GET /api/sandbox/status`, `GET /api/sandbox/templates`, `POST /api/sandbox/verifications`,
  `GET /api/sandbox/verifications/{id}`; web page **Sandbox**

### Fixed

- `tests/security/test_audit_chain.py`: one tamper case did nothing when the hash already began with `f`
  (failed about 1 run in 16); it now always changes the hash

## 0.4.0 — Part D: LangGraph Orchestration, Ten Agents & Head Agent Deterministic Core (G-D approved 2026-11-23)

### Added (checkpoint D.1)

- New workspace packages `devteam-orchestration` (LangGraph; local-only tracing guard) and
  `devteam-worker` (skeleton; the worker is built in D.4). Dependencies `langgraph` 1.2.x and
  `langgraph-checkpoint-sqlite` 3.1.x (orchestration only)
- Orchestration contracts: closed `NodeName` list with kinds and subgraphs, exactly one agent node per
  role, the static allowed-transition table, `GateResume` (IDs only), `DispatchRecord`,
  `PlanValidationReport`, `RunMode` (stub runs, D-38); progress events (node started/finished, gate
  opened, run progress, metric sample); 81 exported JSON Schemas
- Migration `0005_orchestration`: run-control columns on `runs`; `spec_versions` (draft → frozen, guarded
  by triggers, D-39), `task_plans`, `run_jobs`, `worker_lease` (single row), `run_events`, `node_effects`
  (two-phase idempotency); repositories for each
- Settings section `orchestration` (recursion limit, worker polling, heartbeat, lease, crash-resume cap
  D-40, resource wait)
- Four new import-linter contracts (11 in total) and Ruff bans keeping LangGraph and orchestration out of
  agents and lower layers, each with a planted-violation test

### Added (checkpoint D.2)

- Head Agent deterministic core (no model): plan validator reporting every problem with a code,
  template planner, sequential scheduler, dispatcher with attempt-ledger keys, failure router rules table
  (F-10c refusals never retried, F-10d re-attempt bound, crash rule D-40)
- Service steps: honest stand-ins that can only report "not run / not evaluated / not built / not
  published" (`ServiceOutcome` contract), and the real Spec Freeze service (re-verifies the approval,
  freezes the spec version, audited, safe to repeat)
- Import contract: orchestration, the worker, the API and agents can never use the fake model provider
  (revised D-38: real AI providers only)
- `docs/THIRD_PARTY_LICENSES.md`: runtime licence inventory with MPL-2.0 obligations (`orjson`, `certifi`),
  checked by a test

### Added (D.2 completion; D-44)

- Direct local Ollama provider in the LLM Gateway: loopback only, proxies ignored, no redirects, answers
  constrained by JSON Schema, honest failures (unreachable or missing model = waiting for resources). No
  LiteLLM. Models per slot in `config/defaults.yaml` (`qwen2.5:3b`, `qwen2.5-coder:3b`, `qwen2.5:1.5b`)
- The ten agents' behaviours: each runs a genuine local model call through the executor and the gateway
  (minimal behaviour; real behaviour arrives in Parts H–O); model answer contracts (`contracts.drafts`)
- Migration `0006_agent_outputs` (validated outputs by task, append-only); certifi licence ruling recorded

### Added (checkpoint D.3)

- The `project_run` LangGraph graph: 37 nodes, edges generated from the transition table, three layers
  keeping Build behind approval (topology, build-entry guard, spec re-check in every Build/Delivery
  node), gates with `interrupt()`, SQLite checkpoints without pickle, effects ledger, diagram document

### Added (checkpoint D.4)

- `python -m devteam_worker`: single-worker lease, heartbeat with metrics, recovery after a crash (D-40),
  pause/resume/cancel at node boundaries, waiting for resources; started by `scripts/dev.ps1`
- Run-control API: start, list, read, pause, resume, cancel, gate view and decision (through the Approval
  Service), tasks, events (JSON and server-sent events), trace, history, metrics

### Added (checkpoint D.5)

- UI: runs on the project page, live Build Progress page with gate decisions, trace viewer, run history
- End-to-end test through the API and a real worker process in a loopback-only network jail

### Changed (checkpoint D.1)

- `RunState` contract v1 → **v2** (`run_mode`, `clarification_round_used`); schema files are now named
  by each model's own version (`RunState.v2.json`)

## 0.3.0 — Part C: Shared Contracts & Harness Core (G-C approved 2026-11-23)

### Added (checkpoint C.1)

- Shared contracts v1 (`devteam_core.contracts`): 22 domain records, `AgentTask`/`TaskPlan`, input/output
  contracts for all ten agents, tool, model-call, event and run-state contracts; 71 exported JSON Schemas
  with a snapshot check (`scripts/export_contract_schemas.py --check`).
- Contract-level enforcement: safe workspace paths, never-assume provenance, bound handoffs, no agent
  field for test results, verification or approval, human-only approvals, trust-labelled model messages.

### Added (checkpoint C.2)

- Deny-by-default policy engine (role x tool x path x stage) with audited denials and code-level ceilings that
  configuration cannot exceed; agent and service identities; input guardrails (data delimiting, secret
  refusal, injection flags) and output guardrails (forbidden claims, secret detection).
- Secrets in Windows Credential Manager only (`keyring`), no plaintext fallback; the sign-in key moved there
  under four checks (D-18a) and the old `data/api_token` file removed.

### Changed (checkpoint C.2)

- The API refuses to start if the credential store is unavailable or a plaintext key file still exists.
- Logs are redacted at the source as well as in the platform's own formatters.

### Added (checkpoint C.3)

- Controlled tool layer with five typed tools (no shell): registry, identity binding, policy, approval and
  budget checks, time limits, and an audit record for every call; Controlled File Service with Windows-aware
  path safety (junctions, symlinks, short names, hard links) and atomic writes with checksums and diffs.
- Tamper-evident audit log (hash chain, migration `0003_harness_core`); Part B entries covered without being
  changed. "Log intact" check on the Activity page, `GET /api/audit/verify`, `scripts/verify_audit.py`.
- Run and task state machines with an attempt ledger; illegal status changes are refused and recorded.

### Added (checkpoint C.4)

- Budget Manager with persisted usage counters for every F-9 limit (`config/budgets.yaml`), checked before
  each action; retry policy for F-10 (policy denials and exhausted budgets are never retried).
- Approval Service (`config/approvals.yaml`): human roles only, bound to run and spec version + checksum;
  forged, mismatched, stale, duplicate and out-of-band approvals are refused and audited.
- Centralised LLM Gateway (no LiteLLM) with a scripted fake provider: secret and delimiting checks before
  any call, one model call at a time, transient retries, structured-output validation, metadata-only audit.
- Prompt and skill registry interfaces (skills grant no permission); local-only OpenTelemetry tracing to
  SQLite with an attribute allowlist.
- Agent SDK (`AgentSpec`, ten-agent `AgentRegistry`, restricted `AgentContext`) and the Agent Executor
  lifecycle; the ten agent packages under `agents/` (declarations only).
- Agent isolation enforced by import-linter, Ruff banned-API and AST rules; `check_agent_count.py` strict by
  default. Migration `0004_execution`; `scripts/demo_part_c.py`.

## 0.2.0 — Part B: Project Intake, Document Extraction, Human IAM & Audit Foundation (G-B approved 2026-11-19)

### Added

- Projects (create, list, read, rename); per-project workspaces. No deletion yet (D-31, DV-006).
- BRD upload of PDF, DOCX, TXT and MD (D-22 (b)): filename, type, size, signature, zip-bomb, encryption and
  duplicate checks; a clear per-file result, so good files continue when others fail.
- Extraction (pdfplumber/pypdf, python-docx, charset-normalizer) into deterministic, referenced chunks
  (file · page · section · paragraph).
- Local sign-in key with an HttpOnly session cookie, loopback origins only, API rate limits, and an
  append-only activity log of every change and refused request (HC-15, HC-18, HC-20, HC-21 foundations).
- UI: sign-in, projects dashboard, project/upload, extraction review, activity.
- Alembic migration `0002_intake_iam_audit`; new packages `devteam_harness` and `devteam_services`.

## 0.1.0 — Part A: Foundation, Repository Conventions & Environment Benchmark (G-A approved 2026-11-19)

### Added

- uv workspace with three packages:
  - `devteam_core`: layered validated configuration; structured JSON logging with correlation fields and secret redaction; W3C trace context; IDs; clock; paths.
  - `devteam_state`: SQLite engine with WAL and foreign keys; Alembic baseline; online backup.
  - `devteam_api`: `/health`, `/version`, request-ID/trace middleware, OpenAPI export.
- React + TypeScript + Vite UI shell with a system status page and a typed client generated from OpenAPI.
- Scripts: `doctor`, `benchmark_models`, `check_agent_count` (skeleton), `backup_state`, `export_openapi`, `setup.ps1`, `dev.ps1`.
- Repository conventions: `CLAUDE.md`, `README.md`, `.gitignore`, `.gitattributes`, `.dockerignore`, `.env.example`, `.pre-commit-config.yaml`.
- CI workflow definitions: `ci.yml` and `security.yml`. These are not yet run on GitHub; no push has been authorised.
- ADR-0001…ADR-0007, the Part A plan, and the baseline model benchmark.
