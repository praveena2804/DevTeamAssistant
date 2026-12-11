"""Requirements Policy Engine (Part I; Spec §5.4, §6.3): deterministic, no model, no I/O.

Criticality is decided here by fixed code rules, never by model opinion (Spec §5.4.2, ADR-0002 boundary of
the Requirements Finalizer):

* **Never assume (Spec §5.4.1)**: business rules, features, technologies, roles and permissions, data,
  login, integrations, deployment and material security/privacy/retention needs. A gap in one of these
  categories is **critical**.
* **Material impact**: any gap whose text touches correctness, compliance, security, money, access, data
  integrity or user-visible business behaviour is **critical**, whatever its category.
* **Conflicts** are always critical (Spec §21: "never silently choose").
* **Minor (Spec §5.4.2)**: everything else becomes a disclosed, overridable assumption.

A checklist category the BRD does not cover becomes a ``missing`` gap. Absence of a category that is
required to build anything at all (``REQUIRED_PRESENT``) is critical; absence of an optional category
(workflows, integrations, acceptance criteria, non-functional) is disclosed as an assumption ("none
stated, none built") and never decided silently.

Questions: one per critical item, duplicates merged (same category and kind), grouped by topic, sorted by
impact, capped at :data:`MAX_QUESTIONS`; the remainder is listed as unresolved on the approval screen.
Answers are merged deterministically: unanswered or "not needed" items leave scope; answers that read as
unsure are highlighted and block approval until they are resolved or excluded (Spec §5.4, §21).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from devteam_core.contracts.records import Criticality, GapCategory, GapKind

MAX_QUESTIONS = 12  # Spec §5.4: "no more than approximately 12 high-priority questions"
NOT_NEEDED = "Not needed — leave this out"

#: Spec §5.4.1 "Never assume" categories.
NEVER_ASSUME: frozenset[GapCategory] = frozenset(
    {
        GapCategory.RULES,
        GapCategory.FEATURES,
        GapCategory.TECHNOLOGY,
        GapCategory.ACTORS,
        GapCategory.PERMISSIONS,
        GapCategory.DATA,
        GapCategory.LOGIN,
        GapCategory.INTEGRATIONS,
        GapCategory.DEPLOYMENT,
    }
)

#: Categories without which nothing can be built correctly: their absence is a critical gap.
REQUIRED_PRESENT: frozenset[GapCategory] = frozenset(
    {
        GapCategory.GOAL,
        GapCategory.ACTORS,
        GapCategory.FEATURES,
        GapCategory.DATA,
        GapCategory.RULES,
        GapCategory.PERMISSIONS,
        GapCategory.LOGIN,
        GapCategory.TECHNOLOGY,
        GapCategory.DEPLOYMENT,
    }
)

#: Topic order of the form and impact ranking (lower = asked first).
IMPACT_ORDER: tuple[GapCategory, ...] = (
    GapCategory.GOAL,
    GapCategory.FEATURES,
    GapCategory.ACTORS,
    GapCategory.PERMISSIONS,
    GapCategory.RULES,
    GapCategory.DATA,
    GapCategory.LOGIN,
    GapCategory.TECHNOLOGY,
    GapCategory.INTEGRATIONS,
    GapCategory.DEPLOYMENT,
    GapCategory.NON_FUNCTIONAL,
    GapCategory.WORKFLOWS,
    GapCategory.ACCEPTANCE_CRITERIA,
)
_KIND_ORDER = {GapKind.CONFLICTING: 0, GapKind.MISSING: 1, GapKind.UNCLEAR: 2, GapKind.DUPLICATE: 3}

#: Spec §5.4.2 last rule: material impact makes any detail critical.
_MATERIAL = re.compile(
    r"\b(secur\w*|privacy|personal data|gdpr|hipaa|complian\w*|regulat\w*|legal|payment\w*|pay|money|"
    r"price\w*|"
    r"fee\w*|invoice\w*|tax\w*|refund\w*|access|permission\w*|authori[sz]\w*|authenticat\w*|password\w*|"
    r"retention|delet\w*|audit\w*|integrity|encrypt\w*|consent)\b",
    re.IGNORECASE,
)
#: Answers that do not decide anything (highlighted for inline resolution).
_UNSURE = re.compile(
    r"(\?|\b(not sure|unsure|maybe|perhaps|tbd|to be decided|don'?t know|do not know|no idea|either|"
    r"whatever|later|depends)\b)",
    re.IGNORECASE,
)
_NO_FORM_FOR = frozenset({GapCategory.GOAL, GapCategory.ACTORS})  # cannot be "left out"

WHY: Mapping[GapCategory, str] = {
    GapCategory.GOAL: "Without the application's purpose nothing can be planned or checked.",
    GapCategory.ACTORS: "Who uses the system decides the screens, roles and permissions.",
    GapCategory.FEATURES: "Features are never assumed; anything not confirmed is not built.",
    GapCategory.WORKFLOWS: "The order of steps changes what users can do and when.",
    GapCategory.DATA: "Stored data and fields are never guessed; they decide the database.",
    GapCategory.RULES: "Business rules change behaviour and validation; they are never guessed.",
    GapCategory.PERMISSIONS: "Who may do what affects security and access; it is never guessed.",
    GapCategory.LOGIN: "The sign-in method affects security and is never chosen for you.",
    GapCategory.TECHNOLOGY: "Technologies must come from you or the BRD and be supported.",
    GapCategory.INTEGRATIONS: "External systems need credentials and contracts; none is assumed.",
    GapCategory.DEPLOYMENT: "Where the application runs is never chosen for you.",
    GapCategory.ACCEPTANCE_CRITERIA: "Acceptance criteria decide how the result is checked.",
    GapCategory.NON_FUNCTIONAL: "Quality needs such as speed or security change the design.",
}

_PROMPT: Mapping[GapKind, str] = {
    GapKind.MISSING: "The BRD does not state the {topic}. What should it be?",
    GapKind.UNCLEAR: "The BRD is unclear about the {topic}: {description} What is meant?",
    GapKind.CONFLICTING: "The BRD contains conflicting statements about the {topic}: {description} "
    "Which is correct?",
    GapKind.DUPLICATE: "The BRD repeats a statement about the {topic}: {description} Which wording applies?",
}
_TOPIC: Mapping[GapCategory, str] = {
    GapCategory.GOAL: "application's goal",
    GapCategory.ACTORS: "users (actors)",
    GapCategory.FEATURES: "features",
    GapCategory.WORKFLOWS: "workflows",
    GapCategory.DATA: "data to store",
    GapCategory.RULES: "business rules",
    GapCategory.PERMISSIONS: "roles and permissions",
    GapCategory.LOGIN: "sign-in method",
    GapCategory.TECHNOLOGY: "technology",
    GapCategory.INTEGRATIONS: "integrations",
    GapCategory.DEPLOYMENT: "deployment target",
    GapCategory.ACCEPTANCE_CRITERIA: "acceptance criteria",
    GapCategory.NON_FUNCTIONAL: "quality (non-functional) needs",
}


class Origin(StrEnum):
    ANALYSIS = "analysis"  # a gap the BRD Analyst recorded
    CHECKLIST = "checklist"  # a checklist category with no evidence
    FEASIBILITY = "feasibility"  # a Feasibility Gate gap or offered substitution


class Rule(StrEnum):
    """Which fixed rule decided the criticality (shown and audited; never a model opinion)."""

    CONFLICT = "conflict_always_critical"
    NEVER_ASSUME = "spec_5_4_1_never_assume"
    MATERIAL = "material_impact"
    REQUIRED_MISSING = "required_category_missing"
    FEASIBILITY = "technology_change_needs_user"
    MINOR = "spec_5_4_2_minor"
    OPTIONAL_MISSING = "optional_category_not_stated"


@dataclass(frozen=True)
class PolicyItem:
    """One classified gap. ``key`` is stable for the same input (used by questions and resolutions)."""

    key: str
    category: GapCategory
    kind: GapKind
    criticality: Criticality
    rule: Rule
    origin: Origin
    description: str
    gap_ids: tuple[str, ...] = ()
    source_refs: tuple[dict[str, Any], ...] = ()
    options: tuple[str, ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "category": self.category.value,
            "kind": self.kind.value,
            "criticality": self.criticality.value,
            "rule": self.rule.value,
            "origin": self.origin.value,
            "description": self.description,
            "gap_ids": list(self.gap_ids),
            "source_refs": list(self.source_refs),
            "options": list(self.options),
        }


@dataclass(frozen=True)
class FeasibilityGapInput:
    """The part of a Feasibility Gate item the policy needs (kept independent of the state layer)."""

    item_id: str
    category: GapCategory
    kind: GapKind
    description: str
    alternative: str | None = None
    source_refs: tuple[dict[str, Any], ...] = ()


def _key(*parts: str) -> str:
    return "gi-" + hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def classify_gap(category: GapCategory, kind: GapKind, description: str) -> tuple[Criticality, Rule]:
    """The criticality table (Spec §5.4.1/§5.4.2). Pure; unit-tested row by row."""
    if kind is GapKind.CONFLICTING:
        return Criticality.CRITICAL, Rule.CONFLICT
    if category in NEVER_ASSUME and kind is not GapKind.DUPLICATE:
        return Criticality.CRITICAL, Rule.NEVER_ASSUME
    if _MATERIAL.search(description):
        return Criticality.CRITICAL, Rule.MATERIAL
    return Criticality.MINOR, Rule.MINOR


def classify(
    analysis: Mapping[str, Any],
    feasibility_gaps: Sequence[FeasibilityGapInput] = (),
    *,
    options_by_category: Mapping[GapCategory, Sequence[str]] | None = None,
) -> tuple[PolicyItem, ...]:
    """Classify every gap of a stored BRD analysis payload (``BrdAnalystOutput`` JSON) plus feasibility gaps.

    Requirements excluded by feasibility are the Feasibility Gate's business; only its gap/substitution
    items reach this engine.
    """
    options = options_by_category or {}
    items: list[PolicyItem] = []
    covered: set[GapCategory] = set()
    for entry in analysis.get("checklist", []):
        category = GapCategory(entry["category"])
        if entry.get("status") == "found":
            covered.add(category)
    for gap in analysis.get("gaps", []):
        category, kind = GapCategory(gap["category"]), GapKind(gap["kind"])
        description = str(gap.get("description", ""))
        criticality, rule = classify_gap(category, kind, description)
        items.append(
            PolicyItem(
                key=_key("analysis", gap["gap_id"]),
                category=category,
                kind=kind,
                criticality=criticality,
                rule=rule,
                origin=Origin.ANALYSIS,
                description=description,
                gap_ids=(gap["gap_id"],),
                source_refs=tuple(gap.get("source_refs", ())),
                options=tuple(options.get(category, ())),
            )
        )
    gap_categories = {i.category for i in items if i.kind is GapKind.MISSING}
    for category in IMPACT_ORDER:
        if category in covered or category in gap_categories:
            continue
        required = category in REQUIRED_PRESENT
        items.append(
            PolicyItem(
                key=_key("checklist", category.value),
                category=category,
                kind=GapKind.MISSING,
                criticality=Criticality.CRITICAL if required else Criticality.MINOR,
                rule=Rule.REQUIRED_MISSING if required else Rule.OPTIONAL_MISSING,
                origin=Origin.CHECKLIST,
                description=f"The BRD does not state the {_TOPIC[category]}.",
                options=tuple(options.get(category, ())),
            )
        )
    for fgap in feasibility_gaps:
        offered = (fgap.alternative,) if fgap.alternative else ()
        items.append(
            PolicyItem(
                key=_key("feasibility", fgap.item_id),
                category=fgap.category,
                kind=fgap.kind,
                criticality=Criticality.CRITICAL,
                rule=Rule.FEASIBILITY,
                origin=Origin.FEASIBILITY,
                description=fgap.description,
                gap_ids=(fgap.item_id,),
                source_refs=fgap.source_refs,
                options=offered + tuple(o for o in options.get(fgap.category, ()) if o not in offered),
            )
        )
    return tuple(sorted(items, key=_impact))


def _impact(item: PolicyItem) -> tuple[int, int, int, str]:
    return (
        0 if item.criticality is Criticality.CRITICAL else 1,
        IMPACT_ORDER.index(item.category),
        _KIND_ORDER[item.kind],
        item.key,
    )


# ------------------------------------------------------------------------------------------- questions


@dataclass(frozen=True)
class Question:
    question_id: str
    item_keys: tuple[str, ...]  # merged duplicates: one answer decides all of them
    category: GapCategory
    kind: GapKind
    prompt: str
    reason: str
    options: tuple[str, ...]
    allow_other: bool
    allow_not_needed: bool
    impact_rank: int
    source_refs: tuple[dict[str, Any], ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {
            "question_id": self.question_id,
            "item_keys": list(self.item_keys),
            "category": self.category.value,
            "kind": self.kind.value,
            "prompt": self.prompt,
            "reason": self.reason,
            "options": list(self.options),
            "allow_other": self.allow_other,
            "allow_not_needed": self.allow_not_needed,
            "impact_rank": self.impact_rank,
            "source_refs": list(self.source_refs),
        }


@dataclass(frozen=True)
class QuestionSet:
    questions: tuple[Question, ...]
    overflow: tuple[str, ...]  # critical item keys beyond the cap: unresolved on the approval screen

    @property
    def needs_form(self) -> bool:
        return bool(self.questions)


def build_questions(items: Iterable[PolicyItem], *, cap: int = MAX_QUESTIONS) -> QuestionSet:
    """One question per critical topic+kind (duplicates merged), sorted by impact, capped."""
    groups: dict[tuple[GapCategory, GapKind], list[PolicyItem]] = {}
    for item in items:
        if item.criticality is Criticality.CRITICAL:
            groups.setdefault((item.category, item.kind), []).append(item)
    ordered = sorted(groups.items(), key=lambda kv: (IMPACT_ORDER.index(kv[0][0]), _KIND_ORDER[kv[0][1]]))
    questions: list[Question] = []
    overflow: list[str] = []
    for rank, ((category, kind), members) in enumerate(ordered, start=1):
        if len(questions) >= cap:
            overflow.extend(m.key for m in members)
            continue
        description = "; ".join(dict.fromkeys(m.description.rstrip(".") for m in members))[:300]
        prompt = _PROMPT[kind].format(topic=_TOPIC[category], description=description + ".")
        opts = tuple(dict.fromkeys(o for m in members for o in m.options))[:19]
        refs = tuple(r for m in members for r in m.source_refs)[:20]
        questions.append(
            Question(
                question_id="q-" + hashlib.sha256("|".join(m.key for m in members).encode()).hexdigest()[:12],
                item_keys=tuple(m.key for m in members),
                category=category,
                kind=kind,
                prompt=prompt[:500],
                reason=WHY[category],
                options=opts,
                allow_other=True,
                allow_not_needed=category not in _NO_FORM_FOR,
                impact_rank=rank,
                source_refs=refs,
            )
        )
    return QuestionSet(tuple(questions), tuple(overflow))


# --------------------------------------------------------------------------------------------- answers


class ItemOutcome(StrEnum):
    RESOLVED = "resolved"  # decided by the user's answer
    EXCLUDED = "excluded"  # unanswered or "not needed": left out of scope, never guessed
    NEEDS_RESOLUTION = "needs_resolution"  # unsure/conflicting answer or overflow: blocks approval
    ASSUMED = "assumed"  # minor: disclosed, overridable assumption (Spec §5.4.2)


@dataclass(frozen=True)
class Answer:
    question_id: str
    selected_options: tuple[str, ...] = ()
    text: str | None = None
    not_needed: bool = False


@dataclass(frozen=True)
class MergedItem:
    key: str
    outcome: ItemOutcome
    category: GapCategory
    criticality: Criticality
    description: str
    decision: str | None = None  # the user's words (for RESOLVED) or the reason (others)
    source: str = "assumption"  # "brd", "user_answer" or "assumption" (Spec §5.4.3 source tags)
    source_refs: tuple[dict[str, Any], ...] = field(default=())

    def to_json(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "outcome": self.outcome.value,
            "category": self.category.value,
            "criticality": self.criticality.value,
            "description": self.description,
            "decision": self.decision,
            "source": self.source,
            "source_refs": list(self.source_refs),
        }


class AnswerError(ValueError):
    """An answer does not fit its question (unknown question, option not offered, ...)."""


def check_answers(questions: Sequence[Question], answers: Sequence[Answer]) -> None:
    """Server-side validation of one submission (the form is submitted once, Spec §5.4)."""
    by_id = {q.question_id: q for q in questions}
    seen: set[str] = set()
    for answer in answers:
        question = by_id.get(answer.question_id)
        if question is None:
            raise AnswerError(f"unknown question {answer.question_id}")
        if answer.question_id in seen:
            raise AnswerError(f"question {answer.question_id} answered twice")
        seen.add(answer.question_id)
        if answer.not_needed and not question.allow_not_needed:
            raise AnswerError(f"question {answer.question_id} cannot be left out")
        if answer.not_needed and (answer.selected_options or answer.text):
            raise AnswerError("'not needed' cannot be combined with other answers")
        unknown = [o for o in answer.selected_options if o not in question.options]
        if unknown:
            raise AnswerError(f"option(s) not offered: {', '.join(unknown)}")
        if answer.text is not None and len(answer.text) > 1_000:
            raise AnswerError("an answer is limited to 1000 characters")


def is_unsure(text: str | None) -> bool:
    return bool(text) and bool(_UNSURE.search(text or ""))


def merge_answers(
    items: Sequence[PolicyItem], questions: QuestionSet, answers: Sequence[Answer]
) -> tuple[MergedItem, ...]:
    """Deterministic merge of the single submission into item outcomes."""
    check_answers(questions.questions, answers)
    by_question = {a.question_id: a for a in answers}
    asked = {k: q for q in questions.questions for k in q.item_keys}
    merged: list[MergedItem] = []
    for item in items:

        def out(
            outcome: ItemOutcome, decision: str, source: str = "assumption", it: PolicyItem = item
        ) -> None:
            merged.append(
                MergedItem(
                    key=it.key, outcome=outcome, category=it.category, criticality=it.criticality,
                    description=it.description, decision=decision, source=source, source_refs=it.source_refs,
                )
            )  # fmt: skip

        if item.criticality is Criticality.MINOR:
            out(
                ItemOutcome.ASSUMED,
                "Not stated in the BRD; nothing is built for it unless you add it."
                if item.rule is Rule.OPTIONAL_MISSING
                else "Minor detail: a disclosed default is used and can be changed.",
            )
            continue
        if item.key in questions.overflow:
            out(
                ItemOutcome.NEEDS_RESOLUTION,
                "Not asked (question limit reached): resolve or exclude before approval.",
            )
            continue
        question = asked[item.key]
        answer = by_question.get(question.question_id)
        if answer is None:
            out(ItemOutcome.EXCLUDED, "Unanswered: left out, not guessed.")
            continue
        if answer.not_needed:
            out(ItemOutcome.EXCLUDED, NOT_NEEDED, "user_answer")
            continue
        words = "; ".join([*answer.selected_options, *([answer.text] if answer.text else [])])
        if not words.strip():
            out(ItemOutcome.EXCLUDED, "Unanswered: left out, not guessed.")
            continue
        conflicting = question.kind is GapKind.CONFLICTING and len(answer.selected_options) > 1
        unsure = is_unsure(answer.text) or conflicting
        out(ItemOutcome.NEEDS_RESOLUTION if unsure else ItemOutcome.RESOLVED, words[:500], "user_answer")
    return tuple(merged)


def unresolved(merged: Iterable[MergedItem]) -> tuple[str, ...]:
    """Keys that block approval (Spec §5.4: resolve or explicitly exclude)."""
    return tuple(m.key for m in merged if m.outcome is ItemOutcome.NEEDS_RESOLUTION)


def resolve(
    merged: Sequence[MergedItem], key: str, *, text: str | None, exclude: bool
) -> tuple[MergedItem, ...]:
    """Inline edit on the approval screen: decide or exclude one highlighted item (re-checked here)."""
    if exclude == bool(text and text.strip()):
        raise AnswerError("give either a definite answer or exclude the item")
    found = False
    out: list[MergedItem] = []
    for item in merged:
        if item.key != key:
            out.append(item)
            continue
        found = True
        if item.outcome is not ItemOutcome.NEEDS_RESOLUTION:
            raise AnswerError("only a highlighted item can be resolved here")
        if exclude:
            out.append(_replace(item, ItemOutcome.EXCLUDED, "Excluded by the user on the approval screen."))
        else:
            assert text is not None  # noqa: S101 - checked above
            if is_unsure(text):
                raise AnswerError("the answer is still unsure; give a definite answer or exclude the item")
            out.append(_replace(item, ItemOutcome.RESOLVED, text.strip()[:500]))
    if not found:
        raise AnswerError("unknown item")
    return tuple(out)


def _replace(item: MergedItem, outcome: ItemOutcome, decision: str) -> MergedItem:
    return MergedItem(
        key=item.key,
        outcome=outcome,
        category=item.category,
        criticality=item.criticality,
        description=item.description,
        decision=decision,
        source="user_answer",
        source_refs=item.source_refs,
    )


def merged_from_json(rows: Iterable[Mapping[str, Any]]) -> tuple[MergedItem, ...]:
    return tuple(
        MergedItem(
            key=r["key"],
            outcome=ItemOutcome(r["outcome"]),
            category=GapCategory(r["category"]),
            criticality=Criticality(r["criticality"]),
            description=r["description"],
            decision=r.get("decision"),
            source=r.get("source", "assumption"),
            source_refs=tuple(r.get("source_refs", ())),
        )
        for r in rows
    )


def items_from_json(rows: Iterable[Mapping[str, Any]]) -> tuple[PolicyItem, ...]:
    return tuple(
        PolicyItem(
            key=r["key"],
            category=GapCategory(r["category"]),
            kind=GapKind(r["kind"]),
            criticality=Criticality(r["criticality"]),
            rule=Rule(r["rule"]),
            origin=Origin(r["origin"]),
            description=r["description"],
            gap_ids=tuple(r.get("gap_ids", ())),
            source_refs=tuple(r.get("source_refs", ())),
            options=tuple(r.get("options", ())),
        )
        for r in rows
    )


def questions_from_json(rows: Iterable[Mapping[str, Any]], overflow: Iterable[str]) -> QuestionSet:
    return QuestionSet(
        tuple(
            Question(
                question_id=r["question_id"],
                item_keys=tuple(r["item_keys"]),
                category=GapCategory(r["category"]),
                kind=GapKind(r["kind"]),
                prompt=r["prompt"],
                reason=r["reason"],
                options=tuple(r["options"]),
                allow_other=r["allow_other"],
                allow_not_needed=r["allow_not_needed"],
                impact_rank=r["impact_rank"],
                source_refs=tuple(r.get("source_refs", ())),
            )
            for r in rows
        ),
        tuple(overflow),
    )
