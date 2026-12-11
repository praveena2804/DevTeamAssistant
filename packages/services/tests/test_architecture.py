"""Part J architecture & contract service: CRUD baseline and validators (each with a negative control)."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from devteam_services.architecture import (
    ERROR_REF,
    HEALTH_PATH,
    contract_problems,
    crud_baseline,
    error_format_problems,
    folder_problems,
    mapping_problems,
    openapi_problems,
    render_architecture,
    resource_name,
    stack_problems,
)

ENTITIES: list[dict[str, Any]] = [
    {"name": "Book", "attributes": [{"name": "Title", "data_type": "text", "required": True},
                                    {"name": "Published on", "data_type": "date"},
                                    {"name": "Copies", "data_type": "integer"}]},
    {"name": "Library Member", "attributes": [{"name": "Email", "data_type": "email", "required": True}]},
    {"name": "Audit Note", "attributes": []},
]  # fmt: skip
REQUIREMENTS = [
    {"requirement_id": "FR-001", "description": "Members can borrow a book."},
    {"requirement_id": "FR-002", "description": "Staff add books to the catalogue."},
    {"requirement_id": "FR-003", "description": "Staff register library members."},
    {"requirement_id": "NFR-001", "description": "Pages load within two seconds."},
    {"requirement_id": "FR-009", "description": "Out of scope book export."},
]
SCOPE = ("FR-001", "FR-002", "FR-003", "NFR-001")


def baseline() -> Any:
    return crud_baseline(title="Library", entities=ENTITIES, requirements=REQUIREMENTS, in_scope=SCOPE)


def test_baseline_exposes_only_entities_that_in_scope_requirements_mention() -> None:
    contract = baseline()
    assert contract.exposed == ("Book", "Library Member") and contract.not_exposed == ("Audit Note",)
    paths = contract.document["paths"]
    assert set(paths) == {HEALTH_PATH, "/api/books", "/api/books/{id}", "/api/library_members",
                          "/api/library_members/{id}"}  # fmt: skip
    assert paths["/api/books"]["post"]["x-requirement-ids"] == ["FR-001", "FR-002"]  # FR-009 is out of scope
    assert paths["/api/library_members/{id}"]["delete"]["x-requirement-ids"] == ["FR-003"]
    assert contract.unmapped_requirements == ("NFR-001",)
    book = contract.document["components"]["schemas"]["Book"]["properties"]
    assert (
        book["published_on"] == {"type": "string", "format": "date"} and book["copies"]["type"] == "integer"
    )


def test_baseline_is_valid_openapi_31_mapped_and_uses_one_error_format() -> None:
    contract = baseline()
    assert contract.document["openapi"] == "3.1.0"
    assert contract_problems(contract, in_scope=SCOPE, approved_stack={"backend": ["fastapi"]}) == []


def test_baseline_is_deterministic() -> None:
    assert baseline().canonical() == baseline().canonical()


def test_invalid_openapi_is_rejected() -> None:
    document = copy.deepcopy(baseline().document)
    document["paths"]["/api/books"]["get"]["responses"] = "not a mapping"
    assert openapi_problems(document)


def test_an_unmapped_or_out_of_scope_endpoint_is_rejected() -> None:
    document = copy.deepcopy(baseline().document)
    document["paths"]["/api/books"]["get"]["x-requirement-ids"] = []
    document["paths"]["/api/books"]["post"]["x-requirement-ids"] = ["FR-009"]
    document["paths"]["/api/admin"] = {
        "get": {"x-platform-endpoint": True, "responses": {"200": {"description": "x"}}}
    }
    problems = mapping_problems(document, SCOPE)
    assert any("GET /api/books: no x-requirement-ids" in p for p in problems)
    assert any("FR-009" in p for p in problems)
    assert any("/api/admin" in p for p in problems)
    assert mapping_problems(baseline().document, SCOPE) == []  # negative control


def test_a_nonconforming_error_response_is_rejected() -> None:
    document = copy.deepcopy(baseline().document)
    document["paths"]["/api/books/{id}"]["get"]["responses"]["404"] = {"description": "Not found"}
    assert error_format_problems(document) == [
        f"GET /api/books/{{id}} 404: error responses must use {ERROR_REF}"
    ]


@pytest.mark.parametrize(
    ("stack", "approved", "expected"),
    [
        ({"frontend": "angular", "backend": "fastapi", "database": "sqlite"}, {}, "not in the supported MVP"),
        ({"frontend": "react_vite", "backend": "fastapi", "database": "sqlite"},
         {"frontend": ["html_css_js"]},
         "differs from the approved choice"),
        ({"frontend": "react_vite", "backend": "fastapi"}, {}, "database: no stack choice"),
    ],
)  # fmt: skip
def test_stack_drift_is_rejected(
    stack: dict[str, str], approved: dict[str, list[str]], expected: str
) -> None:
    assert any(expected in p for p in stack_problems(stack, approved))


def test_the_default_stack_passes_the_drift_check() -> None:
    assert stack_problems(baseline().stack, {"frontend": ["react_vite"], "database": ["sqlite"]}) == []


def test_a_folder_outside_the_template_is_rejected() -> None:
    allowed = ("generated/backend/", "generated/frontend/")
    assert folder_problems(["generated/backend/app", "generated/frontend"], allowed) == []
    assert folder_problems(["generated/../etc", "src/app"], allowed) == [
        "folder 'generated/../etc' is outside the template's write scopes",
        "folder 'src/app' is outside the template's write scopes",
    ]


def test_resource_names() -> None:
    assert (resource_name("Book"), resource_name("Library Member"), resource_name("Category")) == (
        "books", "library_members", "categories",
    )  # fmt: skip


def test_architecture_document_lists_endpoints_with_requirements_and_the_checklist() -> None:
    contract = baseline()
    text = render_architecture(
        contract, spec_version=2, spec_checksum="a" * 64, contract_checksum="b" * 64,
        folders=["generated/backend/"], requirement_text={"NFR-001": "Pages load within two seconds."},
    )  # fmt: skip
    assert "| POST | `/api/books` | FR-001, FR-002 |" in text
    assert "- NFR-001: Pages load within two seconds." in text
    assert "Audit Note: not exposed" in text and "## Security checklist" in text and "b" * 64 in text
