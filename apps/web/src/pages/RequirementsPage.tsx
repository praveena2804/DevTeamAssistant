import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import {
  type ClarificationAnswer,
  type RequirementQuestion,
  type Requirements,
  decideGate,
  getRequirements,
  getRun,
  resolveRequirementItem,
  submitClarification,
} from "../api/client";
import { useLoad } from "../api/useLoad";
import { ErrorNotice } from "../components/ErrorNotice";

const SECTION_TITLES: Record<string, string> = {
  goal: "Goal / application purpose",
  build: "What will be built",
  rules: "Business rules and validations",
  roles: "Roles and permissions",
  data: "Data entities and important fields",
  technology: "Technology choices",
  feasibility: "Feasibility substitutions and limitations",
  excluded: "Items not built / explicitly excluded",
  assumptions: "Minor assumptions proposed by the system",
  answers: "Decisions from your answers",
  unresolved: "Unresolved items (approval is blocked until each is resolved or excluded)",
  blockers: "External inputs or credentials",
};
const SOURCE_LABELS: Record<string, string> = {
  brd: "From the BRD",
  user_answer: "Your answer",
  assumption: "Assumption",
  feasibility: "Feasibility",
};

type Draft = { selected: string[]; text: string; notNeeded: boolean };
const EMPTY: Draft = { selected: [], text: "", notNeeded: false };

function toAnswer(question: RequirementQuestion, draft: Draft): ClarificationAnswer | null {
  if (draft.notNeeded) return { question_id: question.question_id, selected_options: [], not_needed: true };
  const text = draft.text.trim();
  if (draft.selected.length === 0 && !text) return null; // unanswered: the item is left out (Spec §5.4)
  return { question_id: question.question_id, selected_options: draft.selected, text: text || null, not_needed: false };
}

/** Part I: the single clarification form (Spec §5.4). It can be submitted once; the server enforces it too. */
function ClarificationForm({ data, onSubmitted }: { data: Requirements; onSubmitted: () => void }) {
  const { projectId = "", runId = "" } = useParams();
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const draftOf = (id: string) => drafts[id] ?? EMPTY;
  const update = (id: string, change: Partial<Draft>) =>
    setDrafts((d) => ({ ...d, [id]: { ...(d[id] ?? EMPTY), ...change } }));

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      const answers = data.questions.flatMap((q) => {
        const a = toAnswer(q, draftOf(q.question_id));
        return a ? [a] : [];
      });
      await submitClarification(projectId, runId, answers);
      onSubmitted();
    } catch (err) {
      setError(err instanceof Error ? err : new Error("The answers were not recorded."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      aria-labelledby="form-title"
      onSubmit={(e) => {
        e.preventDefault();
        void submit();
      }}
    >
      <h2 id="form-title">Clarification questions</h2>
      <p className="notice" role="note">
        You can submit this form <strong>once</strong>. A question you leave unanswered leaves its item out of the
        build; “Not sure” keeps it highlighted so you must decide before approval.
      </p>
      {data.questions.map((q) => {
        const d = draftOf(q.question_id);
        return (
          <fieldset key={q.question_id} data-testid={`question-${q.question_id}`}>
            <legend>{q.prompt}</legend>
            <p className="muted">Why this matters: {q.reason}</p>
            {q.evidence.length > 0 && (
              <ul className="muted" aria-label="Evidence from the BRD">
                {q.evidence.map((e) => (
                  <li key={e}>{e}</li>
                ))}
              </ul>
            )}
            {q.options.map((option) => (
              <label key={option}>
                <input
                  type="checkbox"
                  checked={d.selected.includes(option)}
                  disabled={d.notNeeded}
                  onChange={(e) =>
                    update(q.question_id, {
                      selected: e.target.checked ? [...d.selected, option] : d.selected.filter((s) => s !== option),
                    })
                  }
                />{" "}
                {option}
              </label>
            ))}
            {q.allow_other && (
              <label>
                Other / your own words{" "}
                <input
                  type="text"
                  maxLength={1000}
                  value={d.text}
                  disabled={d.notNeeded}
                  onChange={(e) => update(q.question_id, { text: e.target.value })}
                />
              </label>
            )}
            {q.allow_not_needed && (
              <label>
                <input
                  type="checkbox"
                  checked={d.notNeeded}
                  onChange={(e) => update(q.question_id, { notNeeded: e.target.checked })}
                />{" "}
                Not needed — leave this out
              </label>
            )}
          </fieldset>
        );
      })}
      {data.overflow.length > 0 && (
        <p className="muted" data-testid="overflow">
          {data.overflow.length} more item(s) could not be asked here (question limit) and will be shown as unresolved
          on the approval summary: {data.overflow.join(", ")}.
        </p>
      )}
      <button type="submit" disabled={busy}>
        Submit answers (once)
      </button>
      {error && <ErrorNotice error={error} />}
    </form>
  );
}

/** Part I: inline decision for one unresolved item; creates a new draft version (the approval binds to it). */
function ResolveItem({ itemKey, onResolved }: { itemKey: string; onResolved: () => void }) {
  const { projectId = "", runId = "" } = useParams();
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  async function resolve(exclude: boolean) {
    setBusy(true);
    setError(null);
    try {
      await resolveRequirementItem(projectId, runId, itemKey, exclude ? { exclude: true } : { text });
      onResolved();
    } catch (err) {
      setError(err instanceof Error ? err : new Error("The decision was not recorded."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <span data-testid={`resolve-${itemKey}`}>
      {" "}
      <input
        aria-label={`Decision for ${itemKey}`}
        type="text"
        maxLength={1000}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />{" "}
      <button type="button" disabled={busy || !text.trim()} onClick={() => void resolve(false)}>
        Decide
      </button>{" "}
      <button type="button" disabled={busy} onClick={() => void resolve(true)}>
        Leave out
      </button>
      {error && <ErrorNotice error={error} />}
    </span>
  );
}

/**
 * Part I: requirements review of a run. Before the single submission it shows the clarification form; after the
 * Requirements Finalizer drafts the specification it shows the source-tagged project understanding, lets the user
 * decide highlighted items inline, and approves or rejects. Approval is refused server-side while anything is
 * unresolved; the disabled button here is only a convenience.
 */
export function RequirementsPage() {
  const { projectId = "", runId = "" } = useParams();
  const [tick, setTick] = useState(0);
  const [req] = useLoad((signal) => getRequirements(projectId, runId, signal), [projectId, runId, tick]);
  const [run] = useLoad((signal) => getRun(projectId, runId, signal), [projectId, runId, tick]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const refresh = () => setTick((t) => t + 1);

  if (req.kind === "loading") return <p role="status">Loading the requirements review…</p>;
  if (req.kind === "error") return <ErrorNotice error={req.error} />;
  const data = req.data;
  const pending = run.kind === "loaded" ? run.data.pending_gate : null;
  const formOpen = data.needs_form && !data.submitted && pending === "clarification_form";
  const approvalOpen = pending === "project_approval";
  const unresolved = new Set(data.unresolved ?? []);
  const summary = data.summary ?? {};

  async function decide(decision: "approved" | "rejected") {
    setBusy(true);
    setError(null);
    try {
      await decideGate(projectId, runId, "project_approval", decision);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err : new Error("The decision was not recorded."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="requirements-title">
      <h1 id="requirements-title">Requirements review</h1>
      <p>
        <Link to={`/projects/${projectId}/runs/${runId}`}>Back to the run</Link> ·{" "}
        <Link to={`/projects/${projectId}/runs/${runId}/analysis`}>BRD analysis</Link>
      </p>
      <p className="muted" data-testid="form-status">
        Which items are critical is decided by the Requirements Policy Engine (code, no AI model).{" "}
        {data.needs_form
          ? data.submitted
            ? "Your clarification answers were submitted."
            : "Some critical information is missing from the BRD."
          : "The BRD answered every critical question: no clarification form is needed."}
      </p>
      {formOpen && <ClarificationForm data={data} onSubmitted={refresh} />}
      {data.spec_version_id && (
        <>
          <h2>Project understanding</h2>
          {Object.entries(summary).map(([section, items]) =>
            items.length === 0 ? null : (
              <section key={section} aria-label={SECTION_TITLES[section] ?? section} data-testid={`section-${section}`}>
                <h3>{SECTION_TITLES[section] ?? section}</h3>
                <ul>
                  {items.map((item, index) => (
                    <li key={`${item.key ?? ""}-${index}`}>
                      <span className="tag" data-testid="source-tag">
                        {SOURCE_LABELS[item.source] ?? item.source}
                      </span>{" "}
                      {item.text}
                      {item.source_ref && <span className="muted"> ({item.source_ref})</span>}
                      {approvalOpen && section === "unresolved" && item.key && unresolved.has(item.key) && (
                        <ResolveItem itemKey={item.key} onResolved={refresh} />
                      )}
                    </li>
                  ))}
                </ul>
              </section>
            ),
          )}
          <p className="muted">Specification fingerprint: {data.spec_checksum?.slice(0, 16)}…</p>
          {approvalOpen && (
            <>
              {unresolved.size > 0 && (
                <p className="notice" data-testid="approval-blocked">
                  Approval is blocked: {unresolved.size} item(s) still need a decision.
                </p>
              )}
              <button type="button" disabled={busy || unresolved.size > 0} onClick={() => void decide("approved")}>
                Approve and freeze the specification
              </button>{" "}
              <button type="button" disabled={busy} onClick={() => void decide("rejected")}>
                Reject
              </button>
            </>
          )}
        </>
      )}
      {error && <ErrorNotice error={error} />}
    </section>
  );
}
