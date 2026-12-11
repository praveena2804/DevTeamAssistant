# Part I — Completion Report (and Milestone M2 report)

Requirements Finalizer, Clarification, Approval & Spec Freeze · Gate **G-I** · Date: 2026-12-11

| Field | Value |
|---|---|
| Status | **Implemented and validated; G-I acceptance criteria met. G-I owner approval is pending** (not inferred). Part J proceeds under the owner's AP-030 instruction ("proceed directly with Part I and then Part J") |
| Branch | `part/h-i-j-requirements-architecture` (no merge, tag or release) |
| Plan | Detailed Working Plan §20 Part I (consolidated H–J plan, DV-039/AP-028) |
| Requirements | FR-004, FR-005, FR-013…FR-017; Spec §5.4, §21; HC-01, HC-13, HC-20, HC-21 |

## 1. What Part I delivers

| Component | Location | Notes |
|---|---|---|
| **Requirements Policy Engine** (deterministic service, no model, no I/O) | `packages/services/src/devteam_services/requirements_policy/` | Criticality by code: Spec §5.4.1 never-assume categories, required-present categories, a material-impact rule (security, privacy, compliance, money, access, retention, integrity…), conflicts always critical; everything else a disclosed minor assumption |
| **Question builder** | same | One question per critical item; duplicates merged (category + kind); sorted by impact; capped at 12; overflow listed as unresolved on the approval screen; catalog-approved options; "Other" text; "Not needed — leave this out" (except goal/actors) |
| **Answer merge** | same | Unanswered → excluded (assumption-tagged); "not needed" → excluded; unsure answers ("not sure", "maybe", "?", "TBD"…) → *needs resolution*, which blocks approval |
| **Summary drafting** | `packages/services/src/devteam_services/spec_freeze/` | Spec §5.4.3 sections from structured records via templates; every item carries a source tag (`brd` with chunk reference, `user_answer`, `assumption`, `feasibility`); `untagged_items()` guard |
| **Records** | migration `0012_requirements_review`; `devteam_state.repositories.requirements` | `requirements_reviews` (one per run), `clarification_submissions` (**unique per review**), `requirement_resolutions` (unique per item), all append-only by trigger |
| **Graph integration** | `devteam_orchestration/graph.py`, `requirements.py` | The Finalizer node runs the policy review, routes to the `clarification_form` gate only when needed, re-reads the single submission by ID at resume, composes the payload before the draft; project approval binds to the **latest** draft and refuses unresolved items; freeze writes `generated/spec/REQUIREMENTS_CONFIRMED.md` |
| **Commands / API** | `commands.py`; `apps/api/.../routers/requirements.py` | `GET …/requirements`, `POST …/clarification` (once), `POST …/requirements/items/{key}/resolution` (inline edit → new draft version, deterministic re-check); approval refused server-side while anything is unresolved |
| **UI** | `apps/web/src/pages/RequirementsPage.tsx`; run page links | Clarification form (checkboxes, "Other", "Not needed", why-it-matters, BRD evidence); source-tagged project understanding; inline decide/leave out; approve/reject (disabled while blocked; the server is the authority) |

## 2. Acceptance criteria

| AC | Result | Evidence |
|---|---|---|
| AC-I-01 A complete BRD skips the form; an incomplete BRD shows exactly one form | **Pass** | `tests/integration/test_requirements_flow.py::test_complete_brd_skips_the_form`, `::test_incomplete_brd_shows_exactly_one_form_and_accepts_one_submission`, `::test_second_submission_is_refused_by_the_database`; API: `tests/integration/test_requirements_api.py::test_one_submission_is_accepted_and_a_second_is_refused_and_audited`; E2E-5 scenarios #4, #6 |
| AC-I-02 Neither path can start build before approval | **Pass** | E2E-5 #7 (a forced transition to the build is blocked: "the specification was not frozen"; no Head task); `test_unsure_answer_blocks_approval_until_resolved_then_freezes`, `test_approval_recorded_around_the_command_is_refused_at_the_gate`; Part D guard tests (`packages/orchestration/tests/test_graph.py::test_the_guard_refuses_every_tampering`) |
| AC-I-03 Frozen spec has version, checksum, timestamp and approver | **Pass** | E2E-5 #8 (`SpecVersion` frozen, checksum verified, `approved_by`, `frozen_at`, `approval_id`, run bound to the spec; `REQUIREMENTS_CONFIRMED.md` carries all four); post-approval tamper → `spec_problem` refuses |
| AC-I-04 Every summary item has a source tag | **Pass** | `untagged_items(summary) == []` asserted in the flow tests and E2E-5 (fake and real model); the UI shows the tag on every line (`apps/web/src/pages/PartI.test.tsx`) |
| AC-I-05 Spec scenarios #1–#8 pass (real model locally; fake model in CI) | **Pass** | See §3 |

## 3. Spec §23 scenarios #1–#8

| # | Scenario | CI (fake model) | Local real model |
|---|---|---|---|
| 1 | Complete supported BRD; extraction preserves source references | Part B extraction tests | `tests/e2e/test_e2e_1_intake.py` (Part B) |
| 2 | Analyst extracts requirements, roles, rules, entities, technology, acceptance criteria with stable IDs | `tests/agents/test_brd_analyst.py`, `packages/services/tests/test_analysis_records.py` | Part H v12 evaluation, 8/8 valid (`docs/evals/brd_analyst-v12.md`) |
| 3 | Power Apps deployment → unsupported, affected requirements identified | `tests/e2e/test_e2e_5_requirements.py::test_scenario_3_…` | Part H `power-apps-deployment` case; Part G E2E |
| 4 | Supported stack, missing critical role/rule → exactly one consolidated form | E2E-5 `test_scenarios_4_5_7_8_…` | `tests/e2e/test_e2e_5_requirements_llm.py` |
| 5 | Choices + free text → source-tagged Project Understanding | E2E-5 (real Finalizer step through the gateway, fake model reply) | E2E-5 LLM: `qwen2.5:3b`, valid output |
| 6 | Complete BRD → form skipped, approval still mandatory | E2E-5 `test_scenario_6_…` | — (same code path; no model difference) |
| 7 | Start architecture without approval → rejected | E2E-5 #7 | E2E-5 LLM (`spec_problem` before approval) |
| 8 | Approve → checksum/version/approval record saved | E2E-5 `test_scenario_8_…` | E2E-5 LLM (frozen, checksum verified) |

**Real-model run (2026-12-11, CPU-only Ollama on 127.0.0.1:11435):** three attempts, all recorded:

1. Functional failure in the test itself: the pause flag was set too early, so the freeze step never ran. The test was corrected.
2. Functional pass, but free RAM fell to **1,499.9 MB**, below the 1,933 MB safeguard, and the test failed on that. Root cause (KI-061): the gateway admits a model when free RAM ≥ peak (2,144 MB for 3B) + `ram_margin_mb` (512 MB), and the real 3B footprint was about 2,330 MB.
3. The test sets the gateway's admission margin to the safeguard, so the platform itself refuses to load below the floor. Result: **pass**. Finalizer `qwen2.5:3b`, 10.8 s, valid output; minimum free RAM **2,627.3 MB**; spec frozen with checksum `7c50cfb1…`.

## 4. Decisions, deviations and limitations

- **DV-041:** clarification questions are phrased by deterministic templates (category + kind + why-it-matters text). The roadmap allows the LLM only to phrase questions; using no LLM keeps phrasing verifiable and removes one model call. `requirements_finalizer.draft_questions` remains declared but unused.
- **Inline edit (D-03):** a resolution re-runs only the deterministic answer check and summary composition and creates a new draft version. Approval binds to the latest draft, and the superseded draft cannot be approved.
- **Bug found and fixed while testing (CH-0166):** the refusal audit of a second submission was written in the transaction that was then rolled back. It is now written in its own transaction (`requirements.refused`).
- **KI-061 (open, owner decision):** the platform-wide `ram_margin_mb: 512` does not guarantee the 1,933 MB floor during a 3B call on this machine. The proposal is to raise `ram_margin_mb` to 1,933, or to make admission use measured footprints. That change affects every agent's routing (more fall-backs to the 1.5B model or resource waits), so it is not changed without the owner.

## 5. Tests

See tracker TR-0197…TR-0203 for exact commands and counts. Summary:

- **Unit:** `packages/services/tests/test_requirements_policy.py` covers the criticality table, merge, sort, cap, answer merge, resolution and JSON round trips.
- **Integration:**
  - `tests/integration/test_requirements_flow.py` (10 tests): both paths, single submission, forged submission, options, unsure → blocked → resolved → frozen, forced approval refused, unanswered excluded, cancel at form, cancel at approval.
  - `tests/integration/test_requirements_api.py` (5 tests).
- **E2E-5:** `tests/e2e/test_e2e_5_requirements.py`, 4 tests in CI; `tests/e2e/test_e2e_5_requirements_llm.py`, 1 real-model test (marked `llm`, `slow`).
- **Web:** `apps/web/src/pages/PartI.test.tsx` (3 tests).

## 6. Milestone M2 (Parts G, H, I)

With Part I, the intake-to-approval pipeline is complete:

1. BRD upload and extraction (B).
2. Source-grounded analysis on the approved CPU route (H, G-H passed).
3. Deterministic feasibility against the catalog (G).
4. Code-decided criticality with a single clarification form.
5. Source-tagged project understanding with inline resolution.
6. Server-enforced approval and checksum-bound freeze (I).
7. The build-entry guard bound to the frozen record.

Gate demo items:

- Both paths: E2E-5 #4 and #6.
- Approval blocked, then unblocked: `test_unsure_answer_blocks_approval_until_resolved_then_freezes`, and the UI test.
- Tamper rejection: E2E-5 #8 and the Part D guard tests.

## 7. Not done / out of scope

No Part K work, merge, tag or release. G-I awaits the owner's explicit approval.
