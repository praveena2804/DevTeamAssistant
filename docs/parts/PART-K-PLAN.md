# Part K Plan: Database Developer (Agent 5) and Backend Developer (Agent 6)

**Status:** revision 1, **draft for owner review. Not approved; no Part K code has been written.**
**Date:** 2026-12-22. **Branch (proposed):** `part/k-db-backend`, created from the H–J branch once G-K work is authorised.
**Sources:** Roadmap §13 Part K (AC-K-01…04), Working Plan §20 Part K, Spec §6 (agents 5 and 6), ADR-0002/0003, D-16, D-23.

Every item marked **(proposed)** waits for the owner. Nothing in this plan is treated as approved until it is
recorded in tracker §3.

---

## 0. Preconditions (Working Plan §20 Part K, "Before starting")

| Precondition | State |
|---|---|
| G-J approved | **Met.** AP-031 (2026-12-14) |
| D-23 confirmed (database test ownership) | **Open.** Proposal in §8.1 |
| D-16 flag decision (PostgreSQL) | **Ruled "deferred to Part K"** (AP-021). The flag decision itself is open. Proposal in §8.2 |
| KI-066 (E2E-2 real-model canary) | Fixed in this session (see tracker). Part K starts only after that fix is verified and recorded |

---

## 1. Where things stand (facts from the repository, 2026-12-22)

- **Both agents are Part D stubs.**
  - Each makes one `generate_code` call and writes one Markdown design note (`generated/database/DESIGN.md`, `generated/backend/DESIGN.md`).
  - Neither reads the frozen contract or calls a sandbox tool.
  - Both prompts are v1, with `eval_required: false`.
- **The frozen contract exists** (Part J).
  - It is `generated/contracts/openapi.json` (OpenAPI 3.1, CRUD baseline from the approved entities, `x-requirement-ids`), frozen in `frozen_artifacts`.
  - It is re-hashed before every later task (`contract.tampered`).
- **The template kits exist, but nothing in the graph materialises them.**
  - The kits are `templates/target_apps/{react,html}_fastapi_sqlite`, plus `_common/backend`.
  - `integration_builder.materialise()` has no production caller.
- **Writable slots** are `backend/app/models/**`, `backend/app/api/**`, `backend/app/services/**` and `backend/alembic/versions/**`. Protected files include `backend/app/{main,db,config,errors}.py` and `alembic/env.py`.
- **Write ceilings do not match the kit.**
  - The Database Developer may write `generated/database/` and `generated/backend/models/`.
  - The kit's model slot is `generated/backend/app/models/`, and migrations go in `generated/backend/alembic/versions/`.
- **Sandbox recipes exist:**
  - `alembic_upgrade`, which does a round trip: upgrade, downgrade to base (no tables left), upgrade;
  - `alembic_autogenerate`, which produces exactly one revision and flags an empty one;
  - `pytest_api`, `pytest_db`, `ruff_check` and `bandit_scan`.
- **Recipes and checks that are missing:**
  - an app start + `/health` + CRUD smoke recipe;
  - a destructive-operation detector;
  - an OpenAPI conformance diff;
  - a persistence heuristic;
  - a secret scan of written files (`secret_findings` exists, but only the guardrails use it).
- **PostgreSQL is refused in three places** (D-16): `MigrationRunner` (`deny.d16`), `MigrationArgs.engine`, and `contracts/sandbox.py`.
- **`datamodel-code-generator` is not installed anywhere.**

---

## 2. Template slots and materialisation

1. **Kit materialisation (proposed).** A new deterministic build step, `materialise_template`, runs once per run after the contract freeze and before the first Database Developer task.
   - It calls `integration_builder.materialise()` for the template the Architect chose. Its record goes to `runs/template_materialisation.json`.
   - It is a graph service node, **not an agent**. It is idempotent through the attempt ledger, and it is skipped if `generated/backend/` already holds the kit with the same checksum.
2. **Write ceilings realigned (proposed; a guardrail change, so it needs owner approval).**
   - `database_developer` writes `generated/backend/app/models/` and `generated/database/` (design facts).
   - It **never** writes `alembic/versions/`: only the harness writes migrations (§3).
   - `backend_developer` writes `generated/backend/app/api/`, `generated/backend/app/services/`, `generated/backend/app/schemas/` (generated, §4) and `generated/config/`.
   - Protected kit files stay protected (`protected_changes`). The intersection rule is unchanged: AgentSpec ∩ policy ∩ task scope ∩ stage.
   - These ceilings are narrower than today's `generated/backend/` for the Backend Developer.
3. **One file per model call.**
   - The agent asks the model for one file per call (new `FileDraft` contract: `path`, `content`, `requirement_ids`). It writes the file through `write_project_file`.
   - The agent's code decides which files to ask for, derived from the frozen contract and the entities. The model never chooses paths outside that list.

## 3. Migrations: harness-generated, never agent-written

- **Flow (proposed):**
  1. The Database Developer writes the model files.
  2. The graph's `migration_check` service calls the existing `alembic_autogenerate` recipe in the sandbox (`network=none`, disposable SQLite).
  3. The proposed revision is validated, in order:
     - (a) exactly one non-empty revision;
     - (b) the destructive-operation detector (below);
     - (c) the `alembic_upgrade` round trip on a fresh database (AC-K-01);
     - (d) schema inspection: every approved entity has a table and its attributes have columns; extra tables are reported.
  4. Only then does the harness write the revision into `generated/backend/alembic/versions/`, as the Migration Runner principal.
- **Agent permissions:** the agent can only call `request_migration_check`. It cannot apply a migration (CLAUDE.md §4).
- **Destructive-operation rules (proposed).** These are checked on the revision's AST, not with a regex.
  - Refused in an `upgrade()`: `op.drop_table`, `op.drop_column`, `op.drop_index` on a non-new table, `op.alter_column` that narrows a type or sets `nullable=False` without a `server_default`, `op.execute` of raw SQL, and `op.rename_table`/column.
  - On a first build there is nothing to drop, so any of these is a model-file error, fed back to the agent (one retry).
  - In a change request (Part P) they need `change_approval`; that is out of scope here.
  - `downgrade()` may drop only what `upgrade()` created.
- **Seed data:** none by default. Labelled seed data only when an approved requirement asks for it (e.g. reference lists). It is generated in a separate, clearly labelled revision, and never contains secrets or personal data.

## 4. Backend schemas from OpenAPI

- **Proposed: deterministic generation, no model call.** `datamodel-code-generator` runs inside the sandbox on the frozen `openapi.json` and produces `backend/app/schemas/generated.py` (Pydantic v2).
- **New dependency (proposed):** `datamodel-code-generator` (MIT), installed in the `python_api` sandbox image only (lock re-generated and audited as in Part E). It is not a platform dependency.
  - **Alternative if not approved:** a small in-house generator for the CRUD-baseline subset that Part J produces (objects, strings, integers, booleans, arrays, `$ref`, `required`).
- **Who writes what:** the Backend Developer then writes routers (`app/api/<entity>.py`) and services (`app/services/<entity>.py`) one file at a time, importing only the generated schemas, the kit's `db`, and its own models. Routers are registered through the kit's existing extension point. If `main.py` has none, Part K adds one to the kit; that is a template change, re-verified by the Part E template verification.

## 5. Contract conformance (AC-K-03)

- **How:** a sandbox recipe `app_smoke` (new) starts the generated app with uvicorn on loopback inside the container (`network=none`), fetches `/openapi.json`, and compares it with the frozen contract.
- **Diff rules (proposed):**
  - the same set of (path, method);
  - the same parameters and required flags;
  - the same request and response schema shapes after resolving `$ref`s (names may differ, structure may not);
  - the same status codes.
- **Ignored in the diff:**
  - `info`, descriptions, examples and `x-` extensions;
  - FastAPI's automatic `422` validation responses;
  - platform endpoints marked `x-platform-endpoint`, which must exist but whose schemas come from the kit.
- **Pass condition:** an empty diff. Anything else is a failed check with the diff as evidence, and goes back to the Backend Developer (one retry), then to the Debugger in Part M.

## 6. Other checks (recipes and services)

| Check | How | Gate |
|---|---|---|
| Lint, security lint | existing `ruff_check`, `bandit_scan` (high-severity findings fail) | required |
| Types | optional `mypy` recipe (Roadmap: optional) | reported, not gated (proposed) |
| Start + `/health` | `app_smoke` (new): start, poll `/api/health`, stop | AC-K-02 |
| CRUD smoke | `app_smoke` drives create/read/update/delete for each entity with `httpx` against the running app; then **restarts** the app and reads again | AC-K-02 (persists across restart) |
| Core rules | smoke requests that each approved business rule should refuse (e.g. the sixth loan) | AC-K-02; requirement-mapped tests remain the Tester's (D-23) |
| In-memory persistence heuristic | AST scan of `app/api`, `app/services`: module-level mutable containers written by handlers, or no use of the kit's session → finding; confirmed by the restart step | required |
| Secret scan of generated code | new: every `write_project_file` content passes `secret_findings` before it is written (refused + audited); plus a final scan of `generated/` | AC-K-04 |

## 7. Evaluation (HC-09, D-56)

- **Per-operation prompts:** these use the KI-066 mechanism (an operation may pin its own prompt): `database_developer.model_file` and `backend_developer.router_file` / `service_file`.
  - Each becomes `eval_required: true`, with an eight-case dataset built from the frozen contracts of the Part H sample BRDs.
- **Scoring:** deterministic scorers, namely parses as Python, imports only allowed modules, the expected classes and routes are present, and no secrets.
- **Thresholds:** proposed by the agent before the first run and recorded as a DV for owner review (as with DV-045 and DV-050).
- **Models:** the coder slot (`qwen2.5-coder:3b`, falling back to 1.5B within the 1,933 MB safeguard). Case cap 150 s, CPU-only.

## 8. Decisions needed from the owner

### 8.1 D-23: database test ownership (proposed: the Roadmap's suggested ruling)

- The **Database Developer** owns only migration and schema smoke checks: the §3 validation, and the `pytest_db` kit tests (`tests/backend/test_db.py` already exists in the kit).
- The **Testing & Validation Agent** owns **all requirement-mapped tests** (Part M).
- The Database Developer writes no files under `tests/`.

### 8.2 D-16: PostgreSQL flag (proposed: keep it off in Part K)

- `database.engine` stays `sqlite` for every generated app in Part K. The three refusal points stay as they are (`deny.d16`).
- The flag (`sandbox.postgresql_enabled`, default `false`) is added to configuration but **cannot be enabled** until a measured spike shows that a disposable PostgreSQL container plus the model stays above the 1,933 MB free-RAM safeguard on this machine.
- The spike would be a separate, owner-authorised task. This keeps Part K inside the current memory limits.
- **Alternative:** implement the PostgreSQL path behind the flag in Part K, tested only in the `docker` suite.

### 8.3 Other proposals that need approval

1. Write-ceiling realignment (§2.2): a guardrail policy change.
2. The `materialise_template` graph step (§2.1).
3. The new dependency `datamodel-code-generator` in the sandbox image (§4), or the in-house alternative.
4. The new recipe `app_smoke` and the destructive-operation detector (§3, §5, §6).
5. The new contract `FileDraft`, and the per-operation prompts and evaluations (§7).
6. A `database_developer` / `backend_developer` budget profile (output tokens for one file; model calls = files × attempts), set in `config/budgets.yaml` and justified in the plan revision.

## 9. Tests (Working Plan §20 [TEST])

- **Unit:**
  - destructive-operation detector, with a negative control for each refused operation;
  - contract diff (identical, renamed `$ref`, missing route, changed type, extra route);
  - persistence heuristic (positive and negative);
  - write outside scope refused;
  - secret in written content refused (security marker, negative control);
  - schema generation from the CRUD baseline.
- **Integration (`docker`):** library sample spec → models → harness migration (clean on a fresh database) → backend starts → CRUD persists across restart → empty contract diff.
- **E2E-7** (`docker`, fake model and real model variants): approved sample spec → backend through the graph.
- **Regression:** fast suite, `docker`/`slow`/`acceptance`, all `llm` tests, web suite, eval gate. Parts A–J must stay green.

## 10. Acceptance criteria and gate

- AC-K-01: the migration applies cleanly to a fresh database.
- AC-K-02: FastAPI starts, and the required endpoints and core rules work.
- AC-K-03: the contract diff is empty.
- AC-K-04: there are no secrets in generated code.

**G-K demo:** the generated library backend running in the sandbox, the empty contract diff, and the clean migration.

## 11. Order of work (after approval)

1. Contracts (`FileDraft`), guardrail realignment, and secret scan on write, all test-first (HC-06/HC-14 are safety-critical).
2. Destructive-operation detector and migration flow.
3. Template materialisation step.
4. Schema generation.
5. Database Developer.
6. Backend Developer.
7. `app_smoke` recipe and conformance diff.
8. Persistence heuristic.
9. Evaluations.
10. E2E-7.
11. Regression.
12. Completion report.

After that, **stop for G-K.**
