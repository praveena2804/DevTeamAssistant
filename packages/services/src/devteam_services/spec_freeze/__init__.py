"""Project Understanding summary and frozen-spec rendering (Part I; Spec §5.4.3, §6.3).

Deterministic: the summary is built from structured records only (BRD analysis records, the feasibility
report, the merged clarification answers). The model never writes it. Every item carries a source tag
(Spec §5.4.3): ``brd`` (with the document/chunk/section it came from), ``user_answer`` or ``assumption``.

The summary becomes part of the draft spec version payload, so the spec checksum (canonical JSON, see
``devteam_state.repositories.spec_versions.spec_checksum``) covers it, and ``REQUIREMENTS_CONFIRMED.md``
is rendered from the frozen payload by :func:`render_confirmed`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

SECTIONS: tuple[tuple[str, str], ...] = (
    ("goal", "Goal / application purpose"),
    ("build", "What will be built"),
    ("rules", "Business rules and validations"),
    ("roles", "Roles and permissions"),
    ("data", "Data entities and important fields"),
    ("technology", "Technology choices"),
    ("feasibility", "Feasibility substitutions and limitations"),
    ("excluded", "Items not built / explicitly excluded"),
    ("assumptions", "Minor assumptions proposed by the system"),
    ("answers", "Decisions from your answers"),
    ("unresolved", "Unresolved items (approval is blocked until each is resolved or excluded)"),
    ("blockers", "External inputs or credentials"),
)
SOURCE_TAGS = frozenset({"brd", "user_answer", "assumption", "feasibility"})


def _ref_label(refs: Sequence[Mapping[str, Any]]) -> str:
    labels = []
    for ref in refs[:3]:
        label = str(ref.get("chunk_id", "?"))
        if ref.get("section"):
            label += f" ({ref['section']})"
        if ref.get("page_start"):
            label += f", p.{ref['page_start']}"
        labels.append(label)
    return "; ".join(labels)


def _item(
    text: str, source: str, refs: Sequence[Mapping[str, Any]] = (), key: str | None = None
) -> dict[str, Any]:
    if source not in SOURCE_TAGS:
        raise ValueError(f"unknown source tag {source}")
    item: dict[str, Any] = {"text": text[:500], "source": source}
    if refs:
        item["source_ref"] = _ref_label(refs)
    if key:
        item["key"] = key
    return item


def build_summary(  # noqa: PLR0912 - one branch per summary section (Spec §5.4.3)
    analysis: Mapping[str, Any],
    *,
    in_scope: Sequence[str],
    excluded: Sequence[str],
    blocked_by_feasibility: Sequence[str],
    feasibility_items: Sequence[Mapping[str, Any]] = (),
    merged: Iterable[Mapping[str, Any]] = (),
) -> dict[str, list[dict[str, Any]]]:
    """Spec §5.4.3 sections; each list item is ``{text, source, source_ref?, key?}``."""
    summary: dict[str, list[dict[str, Any]]] = {name: [] for name, _ in SECTIONS}
    scope = set(in_scope)
    requirements = {r["requirement_id"]: r for r in analysis.get("requirements", [])}
    for entry in analysis.get("checklist", []):
        if entry.get("category") == "goal" and entry.get("status") == "found":
            refs = entry.get("source_refs", [])
            quote = next((r.get("quote") for r in refs if r.get("quote")), None)
            summary["goal"].append(_item(quote or "Stated in the BRD (see source).", "brd", refs))
    for key in in_scope:
        req = requirements.get(key)
        if req is not None:
            summary["build"].append(
                _item(f"{key}: {req['description']}", "brd", req.get("source_refs", []), key)
            )
    for rule in analysis.get("business_rules", []):
        summary["rules"].append(
            _item(rule["description"], "brd", rule.get("source_refs", []), rule.get("rule_id"))
        )
    roles = {r["role_id"]: r["name"] for r in analysis.get("roles", [])}
    for role in analysis.get("roles", []):
        summary["roles"].append(
            _item(f"Role: {role['name']}", "brd", role.get("source_refs", []), role["role_id"])
        )
    for perm in analysis.get("permissions", []):
        who = roles.get(perm.get("role_id", ""), "?")
        text = f"{who} may {perm.get('action', '?')} {perm.get('resource', '')}".strip()
        summary["roles"].append(_item(text, "brd", perm.get("source_refs", []), perm.get("permission_id")))
    for entity in analysis.get("entities", []):
        fields = ", ".join(a["name"] for a in entity.get("attributes", [])[:12])
        text = entity["name"] + (f" ({fields})" if fields else "")
        summary["data"].append(_item(text, "brd", entity.get("source_refs", []), entity.get("entity_id")))
    for tech in analysis.get("technology_needs", []):
        summary["technology"].append(
            _item(
                f"{tech.get('layer', '?')}: {tech['name']}",
                "brd",
                tech.get("source_refs", []),
                tech.get("tech_id"),
            )
        )
    for integ in analysis.get("integrations", []):
        summary["technology"].append(
            _item(
                f"integration: {integ['name']}",
                "brd",
                integ.get("source_refs", []),
                integ.get("integration_id"),
            )
        )
    for fitem in feasibility_items:
        if fitem.get("status") != "supported":
            text = f"{fitem.get('subject_name')}: {fitem.get('status')}"
            if fitem.get("alternative"):
                text += f" (alternative: {fitem['alternative']}, substitution {fitem.get('substitution')})"
            if fitem.get("reason"):
                text += f" — {fitem['reason']}"
            summary["feasibility"].append(_item(text, "feasibility", fitem.get("source_refs", [])))
            if fitem.get("subject_kind") == "integration" and fitem.get("status") != "supported":
                summary["blockers"].append(
                    _item(f"{fitem.get('subject_name')} cannot be connected", "feasibility")
                )
    for key in blocked_by_feasibility:
        req = requirements.get(key, {})
        summary["excluded"].append(
            _item(
                f"{key}: {req.get('description', '')} — not supported (feasibility)", "feasibility", key=key
            )
        )
    for key in excluded:
        if key not in scope:
            req = requirements.get(key, {})
            summary["excluded"].append(_item(f"{key}: {req.get('description', '')}", "user_answer", key=key))
    for m in merged:
        refs = m.get("source_refs", [])
        text = f"{m['category']}: {m['description']} → {m.get('decision') or ''}".strip()
        outcome = m["outcome"]
        if outcome == "assumed":
            summary["assumptions"].append(_item(text, "assumption", refs, m["key"]))
        elif outcome == "resolved":
            summary["answers"].append(_item(text, "user_answer", refs, m["key"]))
        elif outcome == "excluded":
            source = "user_answer" if m.get("source") == "user_answer" else "assumption"
            summary["excluded"].append(_item(text, source, refs, m["key"]))
        else:
            summary["unresolved"].append(_item(text, m.get("source", "assumption"), refs, m["key"]))
    return summary


def untagged_items(summary: Mapping[str, Sequence[Mapping[str, Any]]]) -> list[str]:
    """AC-I-04 check: every summary item has a known source tag."""
    return [
        f"{section}[{i}]"
        for section, items in summary.items()
        for i, item in enumerate(items)
        if item.get("source") not in SOURCE_TAGS
    ]


_MD = re.compile(r"([\\`*_{}\[\]#|>])")


def _md(text: str) -> str:
    return _MD.sub(r"\\\1", text.replace("\r", " ").replace("\n", " "))


_TAG = {"brd": "BRD", "user_answer": "User answer", "assumption": "Assumption", "feasibility": "Feasibility"}


def render_confirmed(
    payload: Mapping[str, Any], *, version: int, checksum: str, approved_by: str, frozen_at: str
) -> str:
    """``REQUIREMENTS_CONFIRMED.md`` from a frozen spec payload (deterministic for the same input)."""
    lines = [
        "# Requirements confirmed",
        "",
        f"- Specification version: {version}",
        f"- Checksum (SHA-256 of the canonical JSON): `{checksum}`",
        f"- Approved by: {_md(approved_by)}",
        f"- Frozen at: {frozen_at}",
        "",
        "Written by the Spec Freeze service from the approved specification. Every item carries its source:",
        "the BRD (with its extracted chunk), your answer, a feasibility finding, or a disclosed assumption.",
    ]
    summary: Mapping[str, Sequence[Mapping[str, Any]]] = payload.get("summary", {})
    for name, title in SECTIONS:
        items = summary.get(name, [])
        lines.extend(["", f"## {title}", ""])
        if not items:
            lines.append("- None.")
            continue
        for item in items:
            ref = f" — {_md(str(item['source_ref']))}" if item.get("source_ref") else ""
            lines.append(f"- {_md(str(item['text']))} *[{_TAG[item['source']]}{ref}]*")
    lines.extend(["", "## In-scope requirement keys", ""])
    lines.extend(f"- {k}" for k in payload.get("in_scope", [])) if payload.get("in_scope") else lines.append(
        "- None."
    )
    return "\n".join(lines) + "\n"
