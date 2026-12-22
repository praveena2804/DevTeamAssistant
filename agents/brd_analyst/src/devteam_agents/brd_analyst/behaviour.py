"""Map a bounded set of extracted BRD chunks into cited records.

The graph owns batching, deterministic reduction, stable IDs, persistence and report rendering. This
agent only reads the chunks named in its input, asks the configured model for structured candidates,
and drops any citation that cannot be checked against the supplied source text.
"""

from __future__ import annotations

import re
from typing import Any

from devteam_core.contracts.agents import (
    BrdAnalystInput,
    BrdAnalystOutput,
    ChecklistItem,
    ChecklistStatus,
)
from devteam_core.contracts.base import Provenance, SourceRef
from devteam_core.contracts.drafts import NOT_TECHNOLOGY_KINDS, AnalysisDraft, NameKindDraft
from devteam_core.contracts.records import (
    AcceptanceCriterion,
    BusinessRule,
    Constraint,
    Criticality,
    EntityAttribute,
    EntityDefinition,
    EntityRelationship,
    Gap,
    GapCategory,
    GapKind,
    GapStatus,
    Integration,
    Permission,
    Requirement,
    RequirementPriority,
    RequirementType,
    Role,
    TechnologyNeed,
    Workflow,
)
from devteam_core.ids import new_id
from devteam_harness.agent_sdk import AgentContext, DataItem

MAX_PIECES = 12
MAX_PIECE_CHARS = 3_500
PAGE = 20
_SPACE = re.compile(r"\s+")


def _normalise(value: str) -> str:
    return _SPACE.sub(" ", value).strip().casefold()


def _read_pieces(ctx: AgentContext, given: BrdAnalystInput) -> list[tuple[str, str, str]]:
    wanted = set(given.chunk_ids)
    pieces: list[tuple[str, str, str]] = []
    for document_id in given.document_ids:
        offset = 0
        while len(pieces) < MAX_PIECES:
            answer = ctx.tools.call(
                "read_extracted_document", document_id=document_id, offset=offset, limit=PAGE
            )
            value = answer.value if answer.ok and isinstance(answer.value, dict) else {}
            chunks = value.get("chunks") or []
            for chunk in chunks:
                chunk_id = chunk.get("chunk_id")
                if chunk_id in wanted and len(pieces) < MAX_PIECES:
                    text = _SPACE.sub(" ", str(chunk.get("text", ""))).strip()[:MAX_PIECE_CHARS]
                    if text:
                        pieces.append((document_id, str(chunk_id), text))
            offset += len(chunks)
            if not chunks or offset >= int(value.get("total", 0)):
                break
    return pieces


def _citation(
    number: int,
    quote: str | None,
    pieces: list[tuple[str, str, str]],
) -> SourceRef | None:
    if not 1 <= number <= len(pieces):
        return None
    document_id, chunk_id, text = pieces[number - 1]
    clean_quote = _SPACE.sub(" ", quote or "").strip()
    if clean_quote and _normalise(clean_quote) not in _normalise(text):
        return None
    return SourceRef(
        document_id=document_id,
        chunk_id=chunk_id,
        quote=clean_quote[:1_000] if clean_quote else None,
    )


def _citations(
    numbers: tuple[int, ...], quotes: tuple[str, ...], pieces: list[tuple[str, str, str]]
) -> tuple[SourceRef, ...]:
    refs: list[SourceRef] = []
    for index, number in enumerate(numbers):
        quote = quotes[index] if index < len(quotes) else None
        ref = _citation(number, quote, pieces)
        if ref is None:
            return ()
        if ref not in refs:
            refs.append(ref)
    return tuple(refs)


_TRAILING_VERSION = re.compile(r"\s+v?[0-9]+(\.[0-9x*]+)*$")


def _named_in(name: str, number: int, pieces: list[tuple[str, str, str]]) -> bool:
    """A technology need or an integration is a thing the BRD *names*: its name (or the name without a
    trailing version, "React 18" -> "react") must occur as words in the excerpt it cites. A name the excerpt
    does not contain is not a BRD fact (KI-064: names copied from instructions, or invented systems) and the
    record is dropped like a record with an invented quote."""
    if not 1 <= number <= len(pieces):
        return False
    text = _normalise(pieces[number - 1][2])
    full = _normalise(name)
    for candidate in {full, _TRAILING_VERSION.sub("", full).strip()}:
        if candidate and re.search(rf"(?<!\w){re.escape(candidate)}(?!\w)", text):
            return True
    return False


def _data_key(name: str) -> str:
    """Comparison key for "is this the solution's own data?": case, spacing and a plural "s" ignored."""
    key = _normalise(name)
    return key[:-1] if key.endswith("s") and len(key) > 3 else key


_CHECK_EXCERPT_CHARS = 600
# At most this many name checks per attempt. With up to 3 attempts per task this fits the analyst's
# 15-call budget (config/budgets.yaml: 3 x (1 analysis + 4 checks)); names beyond it are kept unchecked.
MAX_NAME_CHECKS = 4
_KIND_WORDS = {
    "business_rule": "a business rule",
    "business_data": "the solution's own data",
    "person_or_role": "a person or role",
}


def _check_material(name: str, excerpt: str) -> str:
    """The material for one ``verify_names`` call: the name and its excerpt (data only)."""
    return f"name: {name}\nexcerpt: {excerpt[:_CHECK_EXCERPT_CHARS]}"


def _name_kind(ctx: AgentContext, name: str, excerpt: str) -> str | None:
    """The kind the model reads for one name, or ``None`` when the answer is unusable."""
    answer = ctx.llm.generate("verify_names", DataItem("candidate_name", _check_material(name, excerpt)))
    if not answer.valid or answer.parsed is None:
        return None
    try:
        return NameKindDraft.model_validate(dict(answer.parsed)).kind
    except ValueError:  # not a check answer (a validation error): change nothing (fail closed)
        return None


def _second_check(
    ctx: AgentContext,
    technologies: list[TechnologyNeed],
    integrations: list[Integration],
    pieces: list[tuple[str, str, str]],
    project_id: str,
) -> tuple[list[TechnologyNeed], list[Integration], list[Gap]]:
    """KI-066: a narrow model check of each extracted technology need and integration.

    A technology need or integration feeds the Feasibility Gate, where an unknown, unlinked one blocks every
    requirement (D-60). The extraction call alone sometimes labels a named rule or the solution's own data
    as one. This check asks, one name per call (a batched check showed a position bias), what kind of thing
    the excerpt says the name is. Only a kind in ``NOT_TECHNOLOGY_KINDS`` acts: the record becomes an open
    clarification gap, so a person confirms it, and nothing is silently dropped. "software",
    "external_system", "other", an invalid answer or an unchecked name keeps the record (fail closed).
    """
    text_of = {chunk_id: text for _, chunk_id, text in pieces}
    records: list[TechnologyNeed | Integration] = [*technologies, *integrations]
    gaps: list[Gap] = []
    rejected: set[int] = set()
    for n, record in enumerate(records[:MAX_NAME_CHECKS]):
        kind = _name_kind(ctx, record.name, text_of.get(record.source_refs[0].chunk_id, ""))
        if kind not in NOT_TECHNOLOGY_KINDS:
            continue
        rejected.add(n)
        read_as = (
            f"a technology need ({record.layer.value} layer)"
            if isinstance(record, TechnologyNeed)
            else "an integration with an external system"
        )
        gaps.append(
            Gap(
                gap_id=new_id("gap"),
                project_id=project_id,
                category=(
                    GapCategory.TECHNOLOGY if isinstance(record, TechnologyNeed) else GapCategory.INTEGRATIONS
                ),
                kind=GapKind.UNCLEAR,
                criticality=Criticality.MINOR,  # re-evaluated by the deterministic Part I policy engine
                description=(
                    f"'{record.name[:120]}' was read as {read_as}, but the text seems to describe "
                    f"{_KIND_WORDS.get(str(kind), 'something else')}. Does the solution need it?"
                ),
                source_refs=record.source_refs,
                status=GapStatus.OPEN,
            )
        )
    kept_tech = [t for n, t in enumerate(technologies) if n not in rejected]
    offset = len(technologies)
    kept_int = [i for n, i in enumerate(integrations, start=offset) if n not in rejected]
    return kept_tech, kept_int, gaps


class Behaviour:
    def run(self, ctx: AgentContext, given: Any) -> dict[str, Any] | str:  # noqa: PLR0912, PLR0915
        assert isinstance(given, BrdAnalystInput)  # noqa: S101 - the executor checked the contract
        pieces = _read_pieces(ctx, given)
        if not pieces:
            return "no readable material was found for the given chunks"
        material = "\n\n".join(f"[{n}] {text}" for n, (_, _, text) in enumerate(pieces, start=1))
        answer = ctx.llm.generate("analyse_section", DataItem("brd_material", material))
        if not answer.valid or answer.parsed is None:
            return answer.text
        draft = AnalysisDraft.model_validate(dict(answer.parsed))

        def one(number: int, quote: str | None = None) -> SourceRef | None:
            return _citation(number, quote, pieces)

        reqs: list[Requirement] = []
        req_index: dict[int, str] = {}
        for draft_index, requirement_draft in enumerate(draft.requirements, start=1):
            ref = one(requirement_draft.evidence, requirement_draft.quote)
            if ref is not None:
                reqs.append(
                    Requirement(
                        requirement_id=(
                            f"{'FR' if requirement_draft.kind == 'functional' else 'NFR'}-"
                            f"{sum(r.type.value == requirement_draft.kind for r in reqs) + 1:03d}"
                        ),
                        project_id=given.project_id,
                        type=RequirementType(requirement_draft.kind),
                        description=requirement_draft.description,
                        priority=RequirementPriority.UNSPECIFIED,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
                req_index[draft_index] = reqs[-1].requirement_id

        rules: list[BusinessRule] = []
        for rule_draft in draft.business_rules:
            ref = one(rule_draft.evidence, rule_draft.quote)
            if ref is not None:
                rules.append(
                    BusinessRule(
                        rule_id=f"BR-{len(rules) + 1:03d}",
                        project_id=given.project_id,
                        description=rule_draft.description,
                        requirement_ids=tuple(
                            req_index[index] for index in rule_draft.requirement_indexes if index in req_index
                        ),
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )

        roles: list[Role] = []
        for role_draft in draft.roles:
            ref = one(role_draft.evidence, role_draft.quote)
            if ref is not None:
                roles.append(
                    Role(
                        role_id=new_id("rol"),
                        project_id=given.project_id,
                        name=role_draft.name,
                        responsibilities=role_draft.responsibilities,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        role_index = {i + 1: role for i, role in enumerate(roles)}
        permissions: list[Permission] = []
        for permission_draft in draft.permissions:
            ref = one(permission_draft.evidence, permission_draft.quote)
            role = role_index.get(permission_draft.role_index)
            if ref is not None and role is not None:
                permissions.append(
                    Permission(
                        permission_id=new_id("prm"),
                        project_id=given.project_id,
                        role_id=role.role_id,
                        action=permission_draft.action,
                        resource=permission_draft.resource,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )

        entities: list[EntityDefinition] = []
        for entity_draft in draft.entities:
            ref = one(entity_draft.evidence, entity_draft.quote)
            if ref is not None:
                entities.append(
                    EntityDefinition(
                        entity_id=new_id("ent"),
                        project_id=given.project_id,
                        name=entity_draft.name,
                        attributes=tuple(EntityAttribute(**a.model_dump()) for a in entity_draft.attributes),
                        relationships=tuple(
                            EntityRelationship(**rel.model_dump()) for rel in entity_draft.relationships
                        ),
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        workflows: list[Workflow] = []
        for workflow_draft in draft.workflows:
            ref = one(workflow_draft.evidence, workflow_draft.quote)
            if ref is not None:
                workflows.append(
                    Workflow(
                        workflow_id=new_id("wfl"),
                        project_id=given.project_id,
                        name=workflow_draft.name,
                        description=workflow_draft.description,
                        steps=workflow_draft.steps,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        # The solution's own data is never an external system or a technology (KI-064: "loan", "catalogue")
        own_data = {_data_key(entity.name) for entity in entities}
        integrations: list[Integration] = []
        for integration_draft in draft.integrations:
            ref = one(integration_draft.evidence, integration_draft.quote)
            if (
                ref is not None
                and _named_in(integration_draft.name, integration_draft.evidence, pieces)
                and _data_key(integration_draft.name) not in own_data
            ):
                integrations.append(
                    Integration(
                        integration_id=new_id("itg"),
                        project_id=given.project_id,
                        name=integration_draft.name,
                        description=integration_draft.description,
                        catalog_key=integration_draft.catalog_key,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        technologies: list[TechnologyNeed] = []
        for technology_draft in draft.technology_needs:
            ref = one(technology_draft.evidence, technology_draft.quote)
            if (
                ref is not None
                and _named_in(technology_draft.name, technology_draft.evidence, pieces)
                and _data_key(technology_draft.name) not in own_data
            ):
                technologies.append(
                    TechnologyNeed(
                        tech_id=new_id("tec"),
                        project_id=given.project_id,
                        layer=technology_draft.layer,
                        name=technology_draft.name,
                        version_spec=technology_draft.version_spec,
                        catalog_key=technology_draft.catalog_key,
                        requirement_ids=tuple(
                            req_index[index]
                            for index in technology_draft.requirement_indexes
                            if index in req_index
                        ),
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        criteria: list[AcceptanceCriterion] = []
        for criterion_draft in draft.acceptance_criteria:
            ref = one(criterion_draft.evidence, criterion_draft.quote)
            mapped = tuple(
                req_index[index] for index in criterion_draft.requirement_indexes if index in req_index
            )
            if ref is not None and mapped:
                criteria.append(
                    AcceptanceCriterion(
                        criterion_id=new_id("acc"),
                        project_id=given.project_id,
                        requirement_ids=mapped,
                        description=criterion_draft.description,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        constraints: list[Constraint] = []
        for constraint_draft in draft.constraints:
            ref = one(constraint_draft.evidence, constraint_draft.quote)
            if ref is not None:
                constraints.append(
                    Constraint(
                        constraint_id=new_id("con"),
                        project_id=given.project_id,
                        category=constraint_draft.category,
                        description=constraint_draft.description,
                        provenance=Provenance.BRD_FACT,
                        source_refs=(ref,),
                    )
                )
        gaps: list[Gap] = []
        for gap_draft in draft.gaps:
            refs = _citations(gap_draft.evidence, gap_draft.quotes, pieces)
            if refs and (gap_draft.kind.value not in {"conflicting", "duplicate"} or len(refs) >= 2):
                # Criticality is re-evaluated by the deterministic Part I policy engine.
                gaps.append(
                    Gap(
                        gap_id=new_id("gap"),
                        project_id=given.project_id,
                        category=gap_draft.category,
                        kind=gap_draft.kind,
                        criticality=Criticality.MINOR,
                        description=gap_draft.description,
                        source_refs=refs,
                        status=GapStatus.OPEN,
                    )
                )

        technologies, integrations, unconfirmed = _second_check(
            ctx, technologies, integrations, pieces, given.project_id
        )
        gaps.extend(unconfirmed)

        checklist = []
        findings = (
            (GapCategory.GOAL, draft.checklist.goal),
            (GapCategory.ACTORS, draft.checklist.actors),
            (GapCategory.FEATURES, draft.checklist.features),
            (GapCategory.WORKFLOWS, draft.checklist.workflows),
            (GapCategory.DATA, draft.checklist.data),
            (GapCategory.RULES, draft.checklist.rules),
            (GapCategory.PERMISSIONS, draft.checklist.permissions),
            (GapCategory.LOGIN, draft.checklist.login),
            (GapCategory.TECHNOLOGY, draft.checklist.technology),
            (GapCategory.INTEGRATIONS, draft.checklist.integrations),
            (GapCategory.DEPLOYMENT, draft.checklist.deployment),
            (GapCategory.ACCEPTANCE_CRITERIA, draft.checklist.acceptance_criteria),
            (GapCategory.NON_FUNCTIONAL, draft.checklist.non_functional),
        )
        for category, finding in findings:
            refs = tuple(dict.fromkeys(filter(None, (one(n) for n in finding.evidence))))
            found = bool(finding.found and refs)
            checklist.append(
                ChecklistItem(
                    category=category,
                    status=ChecklistStatus.FOUND if found else ChecklistStatus.MISSING_OR_UNCLEAR,
                    source_refs=refs if found else (),
                )
            )
        output = BrdAnalystOutput(
            project_id=given.project_id,
            run_id=given.run_id,
            requirements=tuple(reqs),
            business_rules=tuple(rules),
            roles=tuple(roles),
            permissions=tuple(permissions),
            entities=tuple(entities),
            workflows=tuple(workflows),
            integrations=tuple(integrations),
            technology_needs=tuple(technologies),
            acceptance_criteria=tuple(criteria),
            constraints=tuple(constraints),
            gaps=tuple(gaps),
            checklist=tuple(checklist),
        )
        return output.model_dump(mode="json")


BEHAVIOUR = Behaviour()
