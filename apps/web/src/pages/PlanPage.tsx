import { Link, useParams } from "react-router-dom";

import { type BuildPlan, getBuildPlan } from "../api/client";
import { useLoad } from "../api/useLoad";
import { ErrorNotice } from "../components/ErrorNotice";

function describe(details: Record<string, unknown>): string {
  if (Array.isArray(details.problems)) return (details.problems as unknown[]).map(String).join("; ");
  if (typeof details.path === "string") return `changed on disk: ${details.path}`;
  if (typeof details.endpoints === "number") return `${details.endpoints} endpoints frozen`;
  return "";
}

/** Part J: the accepted build plan (task DAG + requirement coverage) and the frozen API contract. Read-only. */
export function PlanPage() {
  const { projectId = "", runId = "" } = useParams();
  const [plan] = useLoad((signal) => getBuildPlan(projectId, runId, signal), [projectId, runId]);
  if (plan.kind === "loading") return <p role="status">Loading the build plan…</p>;
  if (plan.kind === "error") return <ErrorNotice error={plan.error} />;
  const data: BuildPlan = plan.data;
  const order = new Map(data.tasks.map((t, i) => [t.task_id, i + 1]));

  return (
    <section aria-labelledby="plan-title">
      <h1 id="plan-title">Build plan and architecture</h1>
      <p>
        <Link to={`/projects/${projectId}/runs/${runId}`}>Back to the run</Link>
      </p>
      <p data-testid="plan-source" className={data.fallback ? "notice" : "muted"} role={data.fallback ? "note" : undefined}>
        {data.fallback
          ? `The Head Agent's plan was not usable, so the deterministic template plan is used. Reason: ${data.fallback_reason ?? "not recorded"}`
          : data.source === "model"
            ? "Planned by the Head Agent and checked by the plan validator (code)."
            : "Deterministic template plan, checked by the plan validator (code)."}
      </p>
      <h2>Tasks (dependency order)</h2>
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Agent</th>
            <th>Objective</th>
            <th>Requirements</th>
            <th>Waits for</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {data.tasks.map((t) => (
            <tr key={t.task_id}>
              <td>{order.get(t.task_id)}</td>
              <td>{t.agent_type.replaceAll("_", " ")}</td>
              <td>{t.objective}</td>
              <td>{t.requirement_ids.join(", ")}</td>
              <td>{t.depends_on.map((d) => `#${order.get(d) ?? "?"}`).join(", ") || "–"}</td>
              <td>{t.status.replaceAll("_", " ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2>Requirement coverage</h2>
      {data.uncovered.length > 0 ? (
        <p className="notice" role="alert" data-testid="uncovered">
          Not covered by any task: {data.uncovered.join(", ")}
        </p>
      ) : (
        <p data-testid="coverage-ok">Every in-scope requirement is covered by at least one task.</p>
      )}
      <ul>
        {Object.entries(data.coverage).map(([key, tasks]) => (
          <li key={key}>
            <strong>{key}</strong>: {tasks.map((id) => `#${order.get(id) ?? "?"}`).join(", ") || "none"}
          </li>
        ))}
      </ul>
      <h2>Frozen contract</h2>
      {data.frozen.length === 0 ? (
        <p className="muted" data-testid="not-frozen">The API contract has not been frozen yet.</p>
      ) : (
        <ul data-testid="frozen-files">
          {data.frozen.map((f) => (
            <li key={f.path}>
              <code>{f.path}</code> ({f.kind.replaceAll("_", " ")}), SHA-256 {f.sha256.slice(0, 16)}…, read-only
            </li>
          ))}
        </ul>
      )}
      {data.contract_events.length > 0 && (
        <>
          <h2>Contract checks</h2>
          <ul data-testid="contract-events">
            {data.contract_events.map((e, i) => (
              <li key={`${e.action}-${i}`}>
                <strong>{e.action.replace("contract.", "")}</strong> {describe(e.details ?? {})}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
