"""Model answer contracts (Part D, D-44): what a local model is asked to return for each operation.

They are deliberately small and flat so a small local model can fill them reliably. The LLM Gateway
sends the JSON Schema to Ollama as the required answer format and validates the answer against the
contract; the agent then maps a valid answer onto its full v1 output contract (``agents``), where the
remaining rules apply (citations only to given material, write scope, no claims).

A model never sees or returns record IDs it could invent: material is numbered (``[1]``, ``[2]`` ...)
and the agent maps the numbers back to the real chunk IDs. A number outside the given material is
dropped, never guessed.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from devteam_core.contracts._base import Contract, TraceKey
from devteam_core.contracts.records import (
    ConstraintCategory,
    GapCategory,
    GapKind,
    RelationshipKind,
    TechnologyLayer,
)
from devteam_core.contracts.statuses import AgentRole

DraftText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4_000)]
DraftLine = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]
MaterialNumber = Annotated[int, Field(ge=1, le=500)]


class ChecklistFinding(Contract):
    found: bool
    evidence: tuple[MaterialNumber, ...] = Field(max_length=5)  # numbers of the cited pieces


class ChecklistDraft(Contract):
    """Fixed-key checklist shape: schema-required keys prevent omissions and duplicate categories."""

    goal: ChecklistFinding
    actors: ChecklistFinding
    features: ChecklistFinding
    workflows: ChecklistFinding
    data: ChecklistFinding
    rules: ChecklistFinding
    permissions: ChecklistFinding
    login: ChecklistFinding
    technology: ChecklistFinding
    integrations: ChecklistFinding
    deployment: ChecklistFinding
    acceptance_criteria: ChecklistFinding
    non_functional: ChecklistFinding


class RequirementDraft(Contract):
    kind: Literal["functional", "non_functional"]
    description: DraftLine
    evidence: MaterialNumber
    quote: DraftLine | None = None


class RuleDraft(Contract):
    description: DraftLine
    evidence: MaterialNumber
    quote: DraftLine | None = None
    requirement_indexes: tuple[Annotated[int, Field(ge=1, le=500)], ...] = Field(default=(), max_length=50)


class RoleDraft(Contract):
    name: DraftLine
    responsibilities: tuple[DraftLine, ...] = Field(default=(), max_length=30)
    evidence: MaterialNumber
    quote: DraftLine | None = None


class PermissionDraft(Contract):
    role_index: Annotated[int, Field(ge=1, le=500)]
    action: DraftLine
    resource: DraftLine
    evidence: MaterialNumber
    quote: DraftLine | None = None


class AttributeDraft(Contract):
    name: DraftLine
    data_type: DraftLine | None = None
    required: bool | None = None
    unique: bool | None = None
    description: DraftLine | None = None


class RelationshipDraft(Contract):
    target_entity: DraftLine
    kind: RelationshipKind
    description: DraftLine | None = None


class EntityDraft(Contract):
    name: DraftLine
    attributes: tuple[AttributeDraft, ...] = Field(default=(), max_length=100)
    relationships: tuple[RelationshipDraft, ...] = Field(default=(), max_length=100)
    evidence: MaterialNumber
    quote: DraftLine | None = None


class WorkflowDraft(Contract):
    name: DraftLine
    description: DraftLine
    steps: tuple[DraftLine, ...] = Field(min_length=1, max_length=50)
    evidence: MaterialNumber
    quote: DraftLine | None = None


class IntegrationDraft(Contract):
    name: DraftLine
    description: DraftLine
    catalog_key: DraftLine | None = None
    evidence: MaterialNumber
    quote: DraftLine | None = None


class TechnologyDraft(Contract):
    layer: TechnologyLayer
    name: DraftLine
    version_spec: DraftLine | None = None
    catalog_key: DraftLine | None = None
    requirement_indexes: tuple[Annotated[int, Field(ge=1, le=500)], ...] = Field(default=(), max_length=50)
    evidence: MaterialNumber
    quote: DraftLine | None = None


class AcceptanceDraft(Contract):
    description: DraftLine
    requirement_indexes: tuple[Annotated[int, Field(ge=1, le=500)], ...] = Field(min_length=1, max_length=50)
    evidence: MaterialNumber
    quote: DraftLine | None = None


class ConstraintDraft(Contract):
    category: ConstraintCategory
    description: DraftLine
    evidence: MaterialNumber
    quote: DraftLine | None = None


class GapDraft(Contract):
    category: GapCategory
    kind: GapKind
    description: DraftLine
    evidence: tuple[MaterialNumber, ...] = Field(min_length=1, max_length=5)
    quotes: tuple[DraftLine, ...] = Field(default=(), max_length=5)


class AnalysisDraft(Contract):
    """BRD Analyst map result: typed records cite numbered source pieces; IDs are assigned by code."""

    schema_version: Literal[2] = 2  # type: ignore[assignment]  # v2 draft schema
    checklist: ChecklistDraft
    requirements: tuple[RequirementDraft, ...] = Field(max_length=10)
    business_rules: tuple[RuleDraft, ...] = Field(max_length=30)
    roles: tuple[RoleDraft, ...] = Field(max_length=30)
    permissions: tuple[PermissionDraft, ...] = Field(max_length=100)
    entities: tuple[EntityDraft, ...] = Field(max_length=50)
    workflows: tuple[WorkflowDraft, ...] = Field(max_length=50)
    integrations: tuple[IntegrationDraft, ...] = Field(max_length=50)
    technology_needs: tuple[TechnologyDraft, ...] = Field(max_length=50)
    acceptance_criteria: tuple[AcceptanceDraft, ...] = Field(max_length=100)
    constraints: tuple[ConstraintDraft, ...] = Field(max_length=100)
    gaps: tuple[GapDraft, ...] = Field(max_length=100)


class ScopeDraft(Contract):
    """Requirements Finalizer ``consolidate``: requirement keys to leave out of scope, with reasons."""

    excluded: tuple[TraceKey, ...] = Field(default=(), max_length=100)
    note: DraftLine


class QuestionsDraft(Contract):
    """Requirements Finalizer ``draft_questions``: one question per critical gap, in the given order."""

    questions: tuple[DraftLine, ...] = Field(default=(), max_length=20)


class PlanStepDraft(Contract):
    """One step of a model-proposed build plan (Part J): an agent, its requirement keys, earlier steps."""

    agent: AgentRole
    requirement_ids: tuple[TraceKey, ...] = Field(default=(), max_length=200)
    after: tuple[Annotated[int, Field(ge=0, le=49)], ...] = Field(default=(), max_length=20)
    objective: DraftLine | None = None


class PlanDraft(Contract):
    """Head Agent ``plan_tasks`` (Part J): ordered build steps; checked by code, then by the validator."""

    summary: DraftLine
    steps: tuple[PlanStepDraft, ...] = Field(min_length=1, max_length=50)


class SummaryDraft(Contract):
    """Head Agent ``plan`` / ``classify_failure``: a short progress summary of facts it was given."""

    summary: DraftLine


# What the BRD Analyst's name check (KI-066) may answer about one extracted name.
NameKind = Literal["software", "external_system", "business_rule", "business_data", "person_or_role", "other"]
# The kinds that are certainly not a technology need or an integration. Only these act (the record becomes an
# open clarification gap); "software", "external_system" and "other" keep it (fail closed).
NOT_TECHNOLOGY_KINDS: frozenset[str] = frozenset({"business_rule", "business_data", "person_or_role"})


class NameKindDraft(Contract):
    """BRD Analyst ``verify_names`` (KI-066): what one extracted technology need or integration name is,
    read from its excerpt. Code decides what the kind means (``NOT_TECHNOLOGY_KINDS``)."""

    kind: NameKind


class DocumentDraft(Contract):
    """Build agents, Debugger and Documenter: one Markdown document written by the model."""

    title: DraftLine
    content: DraftText


class RepairDraft(Contract):
    """Debugger & Code Reviewer ``repair``: suspected root cause and repair notes."""

    root_cause: DraftLine
    content: DraftText


DRAFT_MODELS: tuple[type[Contract], ...] = (
    ChecklistFinding,
    ChecklistDraft,
    RequirementDraft,
    RuleDraft,
    RoleDraft,
    PermissionDraft,
    AttributeDraft,
    RelationshipDraft,
    EntityDraft,
    WorkflowDraft,
    IntegrationDraft,
    TechnologyDraft,
    AcceptanceDraft,
    ConstraintDraft,
    GapDraft,
    AnalysisDraft,
    ScopeDraft,
    QuestionsDraft,
    PlanStepDraft,
    PlanDraft,
    SummaryDraft,
    NameKindDraft,
    DocumentDraft,
    RepairDraft,
)
