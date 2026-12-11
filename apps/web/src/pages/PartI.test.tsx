import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "../App";

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const P = "prj_01JD3X5Q0000000000000000AA";
const R = "run_01JD3X5Q0000000000000000AA";
const BASE = `/api/projects/${P}/runs/${R}`;

function run(pending: string | null) {
  return {
    id: R, project_id: P, status: pending ? "waiting_for_human" : "running", current_node: pending,
    pending_gate: pending, label: "Run", created_at: "2026-12-11T09:00:00Z",
  };
}

const QUESTION = {
  question_id: "q01", item_keys: ["gap:roles"], category: "roles", kind: "missing", prompt: "Who uses the app?",
  reason: "Roles decide who may see and change data.", options: ["Admin", "Staff"], allow_other: true,
  allow_not_needed: true, impact_rank: 1, evidence: ["Overview: staff manage stock"],
};

function review(extra: Record<string, unknown>) {
  return {
    review_id: "rqr_1", needs_form: true, submitted: false, items: [], questions: [QUESTION], overflow: [],
    spec_version_id: null, spec_checksum: null, unresolved: [], merged: [], summary: {}, ...extra,
  };
}

function mount(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

afterEach(() => vi.restoreAllMocks());

describe("Requirements review (Part I)", () => {
  it("submits the single clarification form once, with selected options and own words", async () => {
    const posts: unknown[] = [];
    let submitted = false;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url === `${BASE}/requirements`) return json(review({ submitted }));
      if (url === BASE) return json(run(submitted ? null : "clarification_form"));
      if (url === `${BASE}/clarification` && init?.method === "POST") {
        posts.push(JSON.parse(String(init.body)));
        submitted = true;
        return json({ run_id: R, submission_id: "cls_1" }, 201);
      }
      return json({ detail: { message: "not part of this test" } }, 404);
    });
    mount(`/projects/${P}/runs/${R}/requirements`);
    const question = await screen.findByTestId("question-q01", {}, { timeout: 5000 });
    expect(question.textContent).toContain("Roles decide who may see and change data.");
    expect(question.textContent).toContain("Overview: staff manage stock");
    fireEvent.click(screen.getByLabelText("Admin"));
    fireEvent.change(screen.getByLabelText(/Other \/ your own words/), { target: { value: "Auditors read only" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit answers (once)" }));
    await waitFor(() => expect(posts).toHaveLength(1));
    expect(posts[0]).toEqual({
      answers: [{ question_id: "q01", selected_options: ["Admin"], text: "Auditors read only", not_needed: false }],
    });
    await waitFor(async () =>
      expect((await screen.findByTestId("form-status")).textContent).toContain("answers were submitted"),
    );
    expect(screen.queryByRole("button", { name: "Submit answers (once)" })).toBeNull();
  });

  it("shows source tags, blocks approval while an item is unresolved, and resolves it inline", async () => {
    let unresolved = ["gap:login"];
    const calls: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      calls.push(`${init?.method ?? "GET"} ${url}`);
      if (url === `${BASE}/requirements`)
        return json(
          review({
            submitted: true, spec_version_id: "spv_2", spec_checksum: "c".repeat(64), unresolved,
            summary: {
              build: [{ text: "Track stock levels", source: "brd", source_ref: "chk_1 (Scope)", key: "REQ-1" }],
              answers: [{ text: "Roles: Admin", source: "user_answer", key: "gap:roles" }],
              unresolved: unresolved.map((k) => ({ text: "How do users sign in?", source: "user_answer", key: k })),
            },
          }),
        );
      if (url === BASE) return json(run("project_approval"));
      if (url === `${BASE}/requirements/items/gap%3Alogin/resolution` && init?.method === "POST") {
        unresolved = [];
        return json({ run_id: R, spec_version_id: "spv_3", unresolved });
      }
      return json({ detail: { message: "not part of this test" } }, 404);
    });
    mount(`/projects/${P}/runs/${R}/requirements`);
    expect(await screen.findByTestId("approval-blocked", {}, { timeout: 5000 })).toBeInTheDocument();
    const tags = screen.getAllByTestId("source-tag").map((t) => t.textContent);
    expect(tags).toEqual(["From the BRD", "Your answer", "Your answer"]);
    const approve = screen.getByRole("button", { name: "Approve and freeze the specification" });
    expect(approve).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Decision for gap:login"), { target: { value: "Local accounts" } });
    fireEvent.click(screen.getByRole("button", { name: "Decide" }));
    await waitFor(async () =>
      expect(await screen.findByRole("button", { name: "Approve and freeze the specification" })).toBeEnabled(),
    );
    expect(screen.queryByTestId("approval-blocked")).toBeNull();
    expect(calls).toContain(`POST ${BASE}/requirements/items/gap%3Alogin/resolution`);
  });

  it("says no form is needed for a complete BRD", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url === `${BASE}/requirements`) return json(review({ needs_form: false, questions: [] }));
      if (url === BASE) return json(run(null));
      return json({ detail: { message: "not part of this test" } }, 404);
    });
    mount(`/projects/${P}/runs/${R}/requirements`);
    const status = await screen.findByTestId("form-status", {}, { timeout: 5000 });
    expect(status.textContent).toContain("no clarification form is needed");
    expect(screen.queryByRole("button", { name: "Submit answers (once)" })).toBeNull();
  });
});
