import { Link, useParams } from "react-router-dom";

import { brdAnalysisReportUrl, getBrdAnalysis } from "../api/client";
import { useLoad } from "../api/useLoad";
import { ErrorNotice } from "../components/ErrorNotice";

/** Part H: source-linked view of the stored BRD analysis. */
export function AnalysisPage() {
  const { projectId = "", runId = "" } = useParams();
  const [analysis] = useLoad((signal) => getBrdAnalysis(projectId, runId, signal), [projectId, runId]);

  if (analysis.kind === "loading") return <p role="status">Loading BRD analysis…</p>;
  if (analysis.kind === "error") return <ErrorNotice error={analysis.error} />;
  const value = analysis.data;
  const groups = [
    ["Requirements", value.requirements],
    ["Business rules", value.business_rules],
    ["Roles", value.roles],
    ["Permissions", value.permissions],
    ["Data entities", value.entities],
    ["Workflows", value.workflows],
    ["Technology needs", value.technology_needs],
    ["Integrations", value.integrations],
    ["Acceptance criteria", value.acceptance_criteria],
    ["Constraints", value.constraints],
    ["Gaps", value.gaps],
  ] as const;
  return (
    <section aria-labelledby="analysis-title">
      <h1 id="analysis-title">BRD analysis</h1>
      <p>
        <Link to={`/projects/${projectId}/runs/${runId}`}>Back to the run</Link> ·{" "}
        <a href={brdAnalysisReportUrl(projectId, runId)}>Download BRD_ANALYSIS.md</a>
      </p>
      <p className="muted">Rendered from stored records. Findings show source chunks and checked quotes.</p>
      <h2>Completeness checklist</h2>
      <ul>
        {value.checklist.map((item) => (
          <li key={item.category}>
            {item.category.replaceAll("_", " ")}: {item.status.replaceAll("_", " ")} —{" "}
            {item.source_refs.map((ref) => `${ref.document_id}/${ref.chunk_id}`).join(", ") || "No source recorded"}
          </li>
        ))}
      </ul>
      {groups.map(([title, records]) => (
        <section key={title}>
          <h2>{title}</h2>
          {records.length === 0 ? <p>No records extracted.</p> : (
            <ul>
              {records.map((record) => {
                const value = record as Record<string, unknown>;
                const label = String(value.description ?? value.name ?? value.action ?? value.requirement_id ?? "Record");
                const refs = (value.source_refs ?? []) as { document_id: string; chunk_id: string; quote?: string | null }[];
                return (
                  <li key={`${title}:${label}`}>
                    {label} — {refs.map((ref) => `${ref.document_id}/${ref.chunk_id}${ref.quote ? `: “${ref.quote}”` : ""}`).join("; ") || "Source not recorded"}
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      ))}
    </section>
  );
}
