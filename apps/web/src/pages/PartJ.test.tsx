import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "../App";

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const P = "prj_01JD3X5Q0000000000000000AA";
const R = "run_01JD3X5Q0000000000000000AA";
const BASE = `/api/projects/${P}/runs/${R}`;

const TASKS = [
  { task_id: "tsk_a", agent_type: "architect", operation_id: "architect.design", objective: "Design the system",
    requirement_ids: ["FR-001", "FR-002"], depends_on: [], status: "completed" },
  { task_id: "tsk_b", agent_type: "backend_developer", operation_id: "backend_developer.implement",
    objective: "Build the API", requirement_ids: ["FR-001"], depends_on: ["tsk_a"], status: "pending" },
];

function plan(extra: Record<string, unknown>) {
  return {
    plan_id: "pln_1", source: "model", fallback: false, fallback_reason: null, spec_version_id: "spv_1",
    tasks: TASKS, coverage: { "FR-001": ["tsk_a", "tsk_b"], "FR-002": ["tsk_a"] }, uncovered: [],
    frozen: [], contract_events: [], ...extra,
  };
}

function mount(body: unknown) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) =>
    String(input) === `${BASE}/plan` ? json(body) : json({ detail: { message: "not part of this test" } }, 404),
  );
  render(
    <MemoryRouter initialEntries={[`/projects/${P}/runs/${R}/plan`]}>
      <App />
    </MemoryRouter>,
  );
}

afterEach(() => vi.restoreAllMocks());

describe("Build plan and contract (Part J)", () => {
  it("shows the task DAG, full coverage and the frozen contract", async () => {
    mount(plan({
      frozen: [{ path: "generated/contracts/openapi.json", kind: "api_contract", sha256: "a".repeat(64),
                 frozen_at: "2026-12-11T09:00:00Z" }],
      contract_events: [{ action: "contract.frozen", at: "2026-12-11T09:00:00Z", details: { endpoints: 6 } }],
    }));
    expect((await screen.findByTestId("plan-source", {}, { timeout: 5000 })).textContent).toContain("Head Agent");
    expect(screen.getByTestId("coverage-ok")).toBeTruthy();
    expect(screen.getByText("Build the API").closest("tr")?.textContent).toContain("#1");
    expect(screen.getByTestId("frozen-files").textContent).toContain("generated/contracts/openapi.json");
    expect(screen.getByTestId("contract-events").textContent).toContain("6 endpoints frozen");
  });

  it("discloses the template fallback, uncovered keys and a rejected stack drift", async () => {
    mount(plan({
      source: "template", fallback: true, fallback_reason: "the model plan failed validation: cycle",
      uncovered: ["FR-003"], coverage: { "FR-001": ["tsk_a"], "FR-003": [] },
      contract_events: [{ action: "contract.rejected", at: "2026-12-11T09:00:00Z",
                          details: { problems: ["stack: 'django' is not in the approved specification"] } }],
    }));
    const source = await screen.findByTestId("plan-source", {}, { timeout: 5000 });
    expect(source.textContent).toContain("deterministic template plan is used");
    expect(source.textContent).toContain("cycle");
    expect(screen.getByTestId("uncovered").textContent).toContain("FR-003");
    expect(screen.getByTestId("not-frozen")).toBeTruthy();
    expect(screen.getByTestId("contract-events").textContent).toContain("django");
  });
});
