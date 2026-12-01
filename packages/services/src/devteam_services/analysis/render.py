"""Render a deterministic, source-linked BRD analysis report from stored records."""

from __future__ import annotations

import hashlib
import json
import re
from html import escape

from pydantic import BaseModel

from devteam_core.contracts.agents import BrdAnalystOutput

_MARKDOWN = re.compile(r"([\\`*_{}\[\]()#+.!|>~-])")


def _text(value: str) -> str:
    return _MARKDOWN.sub(r"\\\1", escape(value, quote=True).replace("\r", " ").replace("\n", " "))


def _sources(record: BaseModel) -> str:
    refs = getattr(record, "source_refs", ())
    if not refs:
        return "Source: not recorded"
    links = []
    for ref in refs:
        label = f"`{_text(ref.document_id)}` / `{_text(ref.chunk_id)}`"
        if ref.section:
            label += f" ({_text(ref.section)})"
        if ref.page_start is not None:
            label += f", page {ref.page_start}"
        links.append(label)
    return "Source: " + "; ".join(links)


def render_analysis(output: BrdAnalystOutput) -> str:
    """Stable Markdown; every fact row includes the stored source reference(s)."""
    lines = [
        "# BRD Analysis",
        "",
        "This report is rendered from validated analysis records. Source text is untrusted input;",
        "citations point to extracted document chunks stored for this project.",
        "",
        "## Completeness checklist",
        "",
        "| Category | Finding | Evidence |",
        "|---|---|---|",
    ]
    for item in output.checklist:
        refs = "; ".join(f"`{r.chunk_id}`" for r in item.source_refs) or "—"
        lines.append(f"| {_text(item.category.value)} | {_text(item.status.value)} | {refs} |")

    groups: tuple[tuple[str, tuple[BaseModel, ...], str], ...] = (
        ("Requirements", output.requirements, "requirement_id"),
        ("Business rules", output.business_rules, "rule_id"),
        ("Roles", output.roles, "role_id"),
        ("Permissions", output.permissions, "permission_id"),
        ("Data entities", output.entities, "entity_id"),
        ("Workflows", output.workflows, "workflow_id"),
        ("Technology needs", output.technology_needs, "tech_id"),
        ("Integrations", output.integrations, "integration_id"),
        ("Acceptance criteria", output.acceptance_criteria, "criterion_id"),
        ("Constraints", output.constraints, "constraint_id"),
        ("Gaps", output.gaps, "gap_id"),
    )
    for title, records, id_field in groups:
        lines.extend(["", f"## {title}", ""])
        if not records:
            lines.append("No records extracted.")
            continue
        for record in records:
            identifier = _text(str(getattr(record, id_field)))
            description = getattr(record, "description", None)
            name = getattr(record, "name", None)
            action = getattr(record, "action", None)
            resource = getattr(record, "resource", None)
            label = description or name or (f"{action} {resource}" if action and resource else action)
            lines.append(f"- **{identifier}** — {_text(str(label))}")
            details = record.model_dump(
                mode="json",
                exclude={
                    id_field,
                    "project_id",
                    "schema_version",
                    "source_refs",
                    "provenance",
                    "description",
                    "name",
                },
            )
            for key, value in sorted(details.items()):
                if value is not None and value not in ([], {}):
                    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True)
                    lines.append(f"  - {_text(key.replace('_', ' '))}: {_text(encoded)}")
            lines.append(f"  - {_sources(record)}")
            for ref in getattr(record, "source_refs", ()):
                if ref.quote:
                    lines.append(f"  - Quote: “{_text(ref.quote)}”")
    content = "\n".join(lines) + "\n"
    return content


def analysis_checksum(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
