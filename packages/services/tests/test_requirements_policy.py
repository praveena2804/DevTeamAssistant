"""Requirements Policy Engine (Part I, safety-critical): criticality table, questions, answers, resolution."""

from __future__ import annotations

from typing import Any

import pytest

from devteam_core.contracts.records import Criticality, GapCategory, GapKind
from devteam_services import requirements_policy as rp

C, K = GapCategory, GapKind
ALL = [c.value for c in GapCategory]


def _analysis(found: list[str] | None = None, gaps: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    found = ALL if found is None else found
    return {
        "checklist": [{"category": c, "status": "found" if c in found else "not_found"} for c in ALL],
        "gaps": gaps or [],
    }


def _gap(gid: str, category: str, kind: str, description: str = "x") -> dict[str, Any]:
    return {"gap_id": gid, "category": category, "kind": kind, "description": description}


# ------------------------------------------------------------------------------------ criticality table


@pytest.mark.parametrize("category", sorted(rp.NEVER_ASSUME, key=str))
def test_never_assume_categories_are_critical(category: GapCategory) -> None:
    assert rp.classify_gap(category, K.UNCLEAR, "wording") == (Criticality.CRITICAL, rp.Rule.NEVER_ASSUME)


@pytest.mark.parametrize("category", [C.GOAL, C.WORKFLOWS, C.ACCEPTANCE_CRITERIA, C.NON_FUNCTIONAL])
def test_other_categories_are_minor_unless_material(category: GapCategory) -> None:
    assert rp.classify_gap(category, K.UNCLEAR, "button colour") == (Criticality.MINOR, rp.Rule.MINOR)
    assert rp.classify_gap(category, K.UNCLEAR, "who has access to reports") == (
        Criticality.CRITICAL,
        rp.Rule.MATERIAL,
    )


@pytest.mark.parametrize("category", list(GapCategory))
def test_conflicts_are_always_critical(category: GapCategory) -> None:
    assert rp.classify_gap(category, K.CONFLICTING, "a") == (Criticality.CRITICAL, rp.Rule.CONFLICT)


@pytest.mark.parametrize(
    "text", ["payment refunds", "password reset", "data retention period", "GDPR consent", "audit log"]
)
def test_material_impact_words_make_any_gap_critical(text: str) -> None:
    assert rp.classify_gap(C.NON_FUNCTIONAL, K.UNCLEAR, text)[0] is Criticality.CRITICAL


def test_duplicates_in_never_assume_categories_are_not_questions() -> None:
    assert rp.classify_gap(C.FEATURES, K.DUPLICATE, "listed twice") == (Criticality.MINOR, rp.Rule.MINOR)


def test_missing_required_category_is_critical_and_optional_is_disclosed() -> None:
    items = rp.classify(_analysis(found=[c for c in ALL if c not in {"rules", "integrations"}]))
    by_cat = {i.category: i for i in items}
    assert by_cat[C.RULES].criticality is Criticality.CRITICAL
    assert by_cat[C.RULES].rule is rp.Rule.REQUIRED_MISSING
    assert by_cat[C.INTEGRATIONS].criticality is Criticality.MINOR
    assert by_cat[C.INTEGRATIONS].rule is rp.Rule.OPTIONAL_MISSING


def test_complete_brd_has_no_critical_items_and_skips_the_form() -> None:
    items = rp.classify(_analysis())
    assert items == ()
    assert not rp.build_questions(items).needs_form


def test_feasibility_gaps_are_critical_and_offer_the_alternative_first() -> None:
    fgap = rp.FeasibilityGapInput("fi-1", C.TECHNOLOGY, K.MISSING, "Power Apps is not supported", "react")
    items = rp.classify(_analysis(), [fgap], options_by_category={C.TECHNOLOGY: ["html", "react"]})
    assert len(items) == 1 and items[0].criticality is Criticality.CRITICAL
    assert items[0].rule is rp.Rule.FEASIBILITY
    assert items[0].options == ("react", "html")


def test_classification_is_deterministic_and_keys_are_stable() -> None:
    analysis = _analysis(found=["goal"], gaps=[_gap("gap-1", "rules", "unclear", "late fees?")])
    assert rp.classify(analysis) == rp.classify(analysis)
    assert len({i.key for i in rp.classify(analysis)}) == len(rp.classify(analysis))


# ------------------------------------------------------------------------------------------- questions


def test_questions_merge_duplicates_and_sort_by_impact() -> None:
    analysis = _analysis(
        gaps=[
            _gap("g1", "login", "unclear", "SSO or password"),
            _gap("g2", "rules", "unclear", "late fee amount"),
            _gap("g3", "rules", "unclear", "renewal limit"),
            _gap("g4", "features", "conflicting", "export: yes and no"),
        ]
    )
    qs = rp.build_questions(rp.classify(analysis))
    assert [q.category for q in qs.questions] == [C.FEATURES, C.RULES, C.LOGIN]
    rules = qs.questions[1]
    assert len(rules.item_keys) == 2 and "late fee amount" in rules.prompt and "renewal limit" in rules.prompt
    assert [q.impact_rank for q in qs.questions] == [1, 2, 3]
    assert all(q.reason and q.allow_other for q in qs.questions)


def test_features_offer_not_needed_and_goal_does_not() -> None:
    items = rp.classify(_analysis(found=[c for c in ALL if c not in {"goal", "features"}]))
    qs = {q.category: q for q in rp.build_questions(items).questions}
    assert qs[C.FEATURES].allow_not_needed and not qs[C.GOAL].allow_not_needed


def test_question_cap_leaves_the_rest_unresolved_not_decided() -> None:
    gaps = [
        _gap(f"g{i}", c, k)
        for i, (c, k) in enumerate((c, k) for c in ALL for k in ("unclear", "conflicting"))
    ]
    items = rp.classify(_analysis(gaps=gaps))
    qs = rp.build_questions(items, cap=12)
    assert len(qs.questions) == 12 and qs.overflow
    merged = rp.merge_answers(items, qs, [])
    assert set(qs.overflow) <= set(rp.unresolved(merged))  # overflow blocks approval, never assumed


# --------------------------------------------------------------------------------------------- answers


def _one_rule_question() -> tuple[tuple[rp.PolicyItem, ...], rp.QuestionSet]:
    items = rp.classify(_analysis(found=[c for c in ALL if c != "rules"]))
    return items, rp.build_questions(items)


def test_answer_resolves_item_with_user_source() -> None:
    items, qs = _one_rule_question()
    q = qs.questions[0]
    merged = rp.merge_answers(items, qs, [rp.Answer(q.question_id, text="Max five loans per member")])
    assert merged[0].outcome is rp.ItemOutcome.RESOLVED and merged[0].source == "user_answer"
    assert rp.unresolved(merged) == ()


def test_unanswered_critical_is_excluded_not_guessed() -> None:
    items, qs = _one_rule_question()
    merged = rp.merge_answers(items, qs, [])
    assert merged[0].outcome is rp.ItemOutcome.EXCLUDED and "not guessed" in (merged[0].decision or "")


def test_not_needed_excludes_with_user_source() -> None:
    items, qs = _one_rule_question()
    merged = rp.merge_answers(items, qs, [rp.Answer(qs.questions[0].question_id, not_needed=True)])
    assert (merged[0].outcome, merged[0].source) == (rp.ItemOutcome.EXCLUDED, "user_answer")


@pytest.mark.parametrize("text", ["not sure", "maybe 5?", "TBD", "I don't know", "either way"])
def test_unsure_answers_are_highlighted_and_block_approval(text: str) -> None:
    items, qs = _one_rule_question()
    merged = rp.merge_answers(items, qs, [rp.Answer(qs.questions[0].question_id, text=text)])
    assert rp.unresolved(merged) == (items[0].key,)


def test_conflict_answered_with_both_options_needs_resolution() -> None:
    fgap = rp.FeasibilityGapInput("fi-1", C.TECHNOLOGY, K.CONFLICTING, "React or Vue", None)
    items = rp.classify(_analysis(), [fgap], options_by_category={C.TECHNOLOGY: ["react", "html"]})
    qs = rp.build_questions(items)
    merged = rp.merge_answers(items, qs, [rp.Answer(qs.questions[0].question_id, ("react", "html"))])
    assert rp.unresolved(merged)


@pytest.mark.parametrize(
    "answer",
    [
        rp.Answer("q-unknown", text="x"),
        rp.Answer("Q", selected_options=("not offered",)),
        rp.Answer("Q", text="x", not_needed=True),
    ],
)
def test_invalid_answers_are_refused(answer: rp.Answer) -> None:
    items, qs = _one_rule_question()
    qid = qs.questions[0].question_id
    fixed = rp.Answer(
        qid if answer.question_id == "Q" else answer.question_id,
        answer.selected_options,
        answer.text,
        answer.not_needed,
    )
    with pytest.raises(rp.AnswerError):
        rp.merge_answers(items, qs, [fixed])


def test_goal_cannot_be_left_out() -> None:
    items = rp.classify(_analysis(found=[c for c in ALL if c != "goal"]))
    qs = rp.build_questions(items)
    with pytest.raises(rp.AnswerError, match="cannot be left out"):
        rp.check_answers(qs.questions, [rp.Answer(qs.questions[0].question_id, not_needed=True)])


def test_minor_items_are_disclosed_assumptions() -> None:
    items = rp.classify(_analysis(found=[c for c in ALL if c != "workflows"]))
    merged = rp.merge_answers(items, rp.build_questions(items), [])
    assert merged[0].outcome is rp.ItemOutcome.ASSUMED and merged[0].source == "assumption"


# ------------------------------------------------------------------------------------------ resolution


def _highlighted() -> tuple[rp.MergedItem, ...]:
    items, qs = _one_rule_question()
    return rp.merge_answers(items, qs, [rp.Answer(qs.questions[0].question_id, text="maybe")])


def test_resolution_with_definite_answer_unblocks() -> None:
    merged = _highlighted()
    after = rp.resolve(merged, merged[0].key, text="Five loans", exclude=False)
    assert rp.unresolved(after) == () and after[0].outcome is rp.ItemOutcome.RESOLVED


def test_resolution_by_exclusion_unblocks() -> None:
    merged = _highlighted()
    after = rp.resolve(merged, merged[0].key, text=None, exclude=True)
    assert after[0].outcome is rp.ItemOutcome.EXCLUDED


@pytest.mark.parametrize(("text", "exclude"), [("still not sure", False), (None, False), ("x", True)])
def test_resolution_is_rechecked(text: str | None, exclude: bool) -> None:
    merged = _highlighted()
    with pytest.raises(rp.AnswerError):
        rp.resolve(merged, merged[0].key, text=text, exclude=exclude)


def test_only_highlighted_items_can_be_resolved() -> None:
    items, qs = _one_rule_question()
    merged = rp.merge_answers(items, qs, [rp.Answer(qs.questions[0].question_id, text="Five")])
    with pytest.raises(rp.AnswerError, match="highlighted"):
        rp.resolve(merged, merged[0].key, text="Six", exclude=False)


def test_json_round_trip() -> None:
    items, qs = _one_rule_question()
    merged = rp.merge_answers(items, qs, [rp.Answer(qs.questions[0].question_id, text="maybe")])
    assert rp.items_from_json(i.to_json() for i in items) == items
    assert rp.questions_from_json([q.to_json() for q in qs.questions], qs.overflow) == qs
    assert rp.merged_from_json(m.to_json() for m in merged) == merged
