"""Deterministically merge per-section analyst results and assign within-version keys (D-14)."""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from collections.abc import Callable
from typing import Any

from devteam_core.contracts._base import ProjectId, RunId
from devteam_core.contracts.agents import BrdAnalystOutput, ChecklistItem, ChecklistStatus
from devteam_core.contracts.base import SourceRef
from devteam_core.contracts.records import (
    AcceptanceCriterion,
    BusinessRule,
    EntityAttribute,
    EntityRelationship,
    GapCategory,
    Permission,
    Requirement,
    Role,
)

_SPACE = re.compile(r"\s+")
_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def _key(value: str) -> str:
    return _SPACE.sub(" ", value).strip().casefold()


def _stable_id(prefix: str, value: str, version_scope: str) -> str:
    identity = f"{version_scope}:{value}"
    number = int.from_bytes(hashlib.sha256(identity.encode("utf-8")).digest()[:16], "big")
    chars = []
    for _ in range(26):
        chars.append(_CROCKFORD[number & 31])
        number >>= 5
    return f"{prefix}_{''.join(reversed(chars))}"


def _refs(*groups: tuple[SourceRef, ...]) -> tuple[SourceRef, ...]:
    return tuple(
        sorted({ref for group in groups for ref in group}, key=lambda r: (r.document_id, r.chunk_id))
    )


def reduce_analyses(  # noqa: PLR0912, PLR0915 - explicit per-record merge preserves typed links
    project_id: ProjectId, run_id: RunId, outputs: tuple[BrdAnalystOutput, ...]
) -> BrdAnalystOutput:
    """Merge only validated map outputs. Identifier ordering depends on content, not task order."""
    if not outputs:
        raise ValueError("at least one mapped analysis is required")
    version_scope = f"{project_id}:{run_id}"

    req_groups: dict[tuple[str, str], list[Requirement]] = defaultdict(list)
    for output in outputs:
        for item in output.requirements:
            req_groups[(item.type.value, _key(item.description))].append(item)
    ordered_req_keys = sorted(req_groups)
    req_ids: dict[tuple[str, str], str] = {}
    req_counters = {"functional": 0, "non_functional": 0}
    requirements: list[Requirement] = []
    for kind, normalized in ordered_req_keys:
        req_counters[kind] += 1
        prefix = "FR" if kind == "functional" else "NFR"
        stable_id = f"{prefix}-{req_counters[kind]:03d}"
        req_ids[(kind, normalized)] = stable_id
        records = req_groups[(kind, normalized)]
        first_requirement = records[0]
        requirements.append(
            first_requirement.model_copy(
                update={"requirement_id": stable_id, "source_refs": _refs(*(r.source_refs for r in records))}
            )
        )
    local_req_ids: dict[tuple[int, str], str] = {}
    for index, output in enumerate(outputs):
        for requirement in output.requirements:
            local_req_ids[(index, requirement.requirement_id)] = req_ids[
                (requirement.type.value, _key(requirement.description))
            ]

    rules_by_key: dict[str, list[tuple[int, BusinessRule]]] = defaultdict(list)
    for index, output in enumerate(outputs):
        for rule in output.business_rules:
            rules_by_key[_key(rule.description)].append((index, rule))
    business_rules: list[BusinessRule] = []
    for number, normalized in enumerate(sorted(rules_by_key), start=1):
        values = rules_by_key[normalized]
        first_rule = values[0][1]
        linked_rule_ids = {
            local_req_ids[(index, key)]
            for index, item in values
            for key in item.requirement_ids
            if (index, key) in local_req_ids
        }
        business_rules.append(
            first_rule.model_copy(
                update={
                    "rule_id": f"BR-{number:03d}",
                    "requirement_ids": tuple(sorted(linked_rule_ids)),
                    "source_refs": _refs(*(item.source_refs for _, item in values)),
                }
            )
        )

    # Keep non-key records deterministic and merge duplicates by their semantic display fields.
    role_values: dict[str, list[tuple[int, Role]]] = defaultdict(list)
    for index, output in enumerate(outputs):
        for role in output.roles:
            role_values[_key(role.name)].append((index, role))
    roles: list[Role] = []
    role_ids: dict[tuple[int, str], str] = {}
    for name in sorted(role_values):
        role_group = role_values[name]
        first_role = role_group[0][1]
        role_id = _stable_id("rol", name, version_scope)
        responsibilities = tuple(
            dict.fromkeys(value for _, role in role_group for value in role.responsibilities)
        )
        roles.append(
            first_role.model_copy(
                update={
                    "role_id": role_id,
                    "responsibilities": responsibilities,
                    "source_refs": _refs(*(role.source_refs for _, role in role_group)),
                }
            )
        )
        for index, role in role_group:
            role_ids[(index, role.role_id)] = role_id
    permission_map: dict[tuple[str, str, str], list[Permission]] = defaultdict(list)
    for index, output in enumerate(outputs):
        for permission in output.permissions:
            mapped_role_id = role_ids.get((index, permission.role_id))
            if mapped_role_id:
                permission_map[(mapped_role_id, _key(permission.action), _key(permission.resource))].append(
                    permission
                )
    permissions: list[Permission] = []
    for key in sorted(permission_map):
        permission_group = permission_map[key]
        permissions.append(
            permission_group[0].model_copy(
                update={
                    "permission_id": _stable_id("prm", "|".join(key), version_scope),
                    "role_id": key[0],
                    "source_refs": _refs(*(permission.source_refs for permission in permission_group)),
                }
            )
        )

    entities = _merge_named(
        outputs,
        "entities",
        lambda item: _key(item.name),
        "entity_id",
        "ent",
        version_scope,
        field_updates=_merge_entity_fields,
    )
    workflows = _merge_named(
        outputs,
        "workflows",
        lambda item: _key(item.name) + ":" + _key(item.description),
        "workflow_id",
        "wfl",
        version_scope,
        field_updates=_merge_workflow_fields,
    )
    integrations = _merge_named(
        outputs,
        "integrations",
        lambda item: _key(item.name) + ":" + _key(item.description),
        "integration_id",
        "itg",
        version_scope,
        local_req_ids=local_req_ids,
    )
    technologies = _merge_named(
        outputs,
        "technology_needs",
        lambda item: f"{item.layer.value}:{_key(item.name)}:{item.version_spec or ''}",
        "tech_id",
        "tec",
        version_scope,
        local_req_ids=local_req_ids,
    )
    constraints = _merge_named(
        outputs,
        "constraints",
        lambda item: f"{item.category.value}:{_key(item.description)}",
        "constraint_id",
        "con",
        version_scope,
    )
    gaps = _merge_named(
        outputs,
        "gaps",
        lambda item: f"{item.category.value}:{item.kind.value}:{_key(item.description)}",
        "gap_id",
        "gap",
        version_scope,
    )

    criteria_map: dict[tuple[str, tuple[str, ...]], list[AcceptanceCriterion]] = defaultdict(list)
    for index, output in enumerate(outputs):
        for criterion in output.acceptance_criteria:
            linked_requirement_ids = tuple(
                sorted(
                    {
                        local_req_ids[(index, key)]
                        for key in criterion.requirement_ids
                        if (index, key) in local_req_ids
                    }
                )
            )
            if linked_requirement_ids:
                criteria_map[(_key(criterion.description), linked_requirement_ids)].append(criterion)
    criteria: list[AcceptanceCriterion] = []
    for (description_key, linked_requirement_ids), criterion_group in sorted(criteria_map.items()):
        criteria.append(
            criterion_group[0].model_copy(
                update={
                    "criterion_id": _stable_id(
                        "acc", "|".join((description_key, *linked_requirement_ids)), version_scope
                    ),
                    "requirement_ids": linked_requirement_ids,
                    "source_refs": _refs(*(item.source_refs for item in criterion_group)),
                }
            )
        )

    checklist: list[ChecklistItem] = []
    for category in GapCategory:
        found_items = [
            item
            for output in outputs
            for item in output.checklist
            if item.category is category and item.status is ChecklistStatus.FOUND
        ]
        refs = _refs(*(item.source_refs for item in found_items))
        checklist.append(
            ChecklistItem(
                category=category,
                status=ChecklistStatus.FOUND if refs else ChecklistStatus.MISSING_OR_UNCLEAR,
                source_refs=refs,
            )
        )
    reduced = BrdAnalystOutput(
        project_id=project_id,
        run_id=run_id,
        requirements=tuple(requirements),
        business_rules=tuple(business_rules),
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
    # Records were re-keyed with ``model_copy``, which does not validate: check the whole result against the
    # contract now, so an invalid analysis fails here and is never stored (KI-063: ``int_`` integration IDs).
    return BrdAnalystOutput.model_validate(reduced.model_dump(mode="json"))


def _merge_named(  # noqa: PLR0917 - dynamic record-family merge needs these explicit fields
    outputs: tuple[BrdAnalystOutput, ...],
    field: str,
    key_for: Callable[[Any], str],
    id_field: str,
    prefix: str,
    version_scope: str,
    *,
    field_updates: Callable[[list[tuple[int, Any]]], dict[str, Any]] | None = None,
    local_req_ids: dict[tuple[int, str], str] | None = None,
) -> tuple[Any, ...]:
    groups: dict[str, list[tuple[int, Any]]] = defaultdict(list)
    for index, output in enumerate(outputs):
        for item in getattr(output, field):
            groups[key_for(item)].append((index, item))
    merged = []
    for key in sorted(groups):
        group = groups[key]
        records = [item for _, item in group]
        record_id = _stable_id(prefix, key, version_scope)  # the contract's ID prefix, e.g. itg
        update: dict[str, Any] = {
            "source_refs": _refs(*(item.source_refs for item in records)),
            id_field: record_id,
        }
        if field_updates:
            update.update(field_updates(group))
        if local_req_ids is not None:
            update["requirement_ids"] = tuple(
                sorted(
                    {
                        local_req_ids[(index, requirement_id)]
                        for index, item in group
                        for requirement_id in item.requirement_ids
                        if (index, requirement_id) in local_req_ids
                    }
                )
            )
        merged.append(records[0].model_copy(update=update))
    return tuple(merged)


def _merge_entity_fields(group: list[tuple[int, Any]]) -> dict[str, Any]:
    attributes: dict[str, EntityAttribute] = {}
    relationships: dict[tuple[str, str, str], EntityRelationship] = {}
    for _, entity in group:
        for attribute in entity.attributes:
            attributes.setdefault(_key(attribute.name), attribute)
        for relationship in entity.relationships:
            key = (
                _key(relationship.target_entity),
                relationship.kind.value,
                _key(relationship.description or ""),
            )
            relationships.setdefault(key, relationship)
    return {
        "attributes": tuple(attributes[key] for key in sorted(attributes)),
        "relationships": tuple(relationships[key] for key in sorted(relationships)),
    }


def _merge_workflow_fields(group: list[tuple[int, Any]]) -> dict[str, Any]:
    steps = tuple(dict.fromkeys(step for _, workflow in group for step in workflow.steps))
    return {"steps": steps}
