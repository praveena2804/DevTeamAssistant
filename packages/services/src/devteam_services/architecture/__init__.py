"""Architecture & API contract service (Part J; D-05, FR-018…FR-020): deterministic, no model, no I/O.

* :func:`crud_baseline` fills the **template**: an OpenAPI 3.1 contract with one CRUD resource per data
  entity that an in-scope requirement mentions. Every operation carries ``x-requirement-ids`` (the in-scope
  requirements that name the entity); an entity no in-scope requirement mentions is not exposed (nothing is
  built that was not asked for) and is listed as such. ``GET /api/health`` is the one platform endpoint.
* Validators, each returning human-readable problems (empty = valid):
  :func:`openapi_problems` (``openapi-spec-validator``), :func:`mapping_problems` (every endpoint maps to
  in-scope requirements), :func:`error_format_problems` (every 4xx/5xx uses the one ``Error`` schema),
  :func:`stack_problems` (stack ⊆ the MVP catalog and the approved choices) and :func:`folder_problems`
  (folder plan ⊆ the template's write scopes).
* :func:`render_architecture` writes ``ARCHITECTURE.md`` (overview, stack, folder plan, data flow, endpoint
  → requirement table, security checklist, decisions) from the same records.

The Architecture Agent's model output (design notes) never changes the contract: the contract is built
here, validated and then frozen by orchestration.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

OPENAPI_VERSION = "3.1.0"
ERROR_REF = "#/components/schemas/Error"
HEALTH_PATH = "/api/health"
#: Spec §8 / Capability Catalog MVP: what the generated application may use, per layer.
SUPPORTED_STACK: Mapping[str, frozenset[str]] = {
    "frontend": frozenset({"react_vite", "html_css_js"}),
    "backend": frozenset({"fastapi"}),
    "database": frozenset({"sqlite"}),
}
DEFAULT_STACK: Mapping[str, str] = {"frontend": "react_vite", "backend": "fastapi", "database": "sqlite"}
_TYPES = (
    (re.compile(r"\b(int|integer|count|number of|quantity|qty)\b", re.I), {"type": "integer"}),
    (re.compile(r"\b(decimal|float|number|amount|price|money|fee|cost|rate)\b", re.I), {"type": "number"}),
    (re.compile(r"\b(bool|boolean|flag|yes/no|true/false)\b", re.I), {"type": "boolean"}),
    (re.compile(r"\b(datetime|timestamp|date-time|time)\b", re.I), {"type": "string", "format": "date-time"}),
    (re.compile(r"\b(date|day)\b", re.I), {"type": "string", "format": "date"}),
    (re.compile(r"\b(e-?mail)\b", re.I), {"type": "string", "format": "email"}),
)


@dataclass(frozen=True, slots=True)
class Contract:
    document: dict[str, Any]
    exposed: tuple[str, ...]
    not_exposed: tuple[str, ...]
    unmapped_requirements: tuple[str, ...]
    stack: Mapping[str, str] = field(default_factory=lambda: dict(DEFAULT_STACK))

    def canonical(self) -> str:
        return json.dumps(self.document, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.casefold())


def _plural(word: str) -> str:
    if word.endswith("s"):
        return word
    if word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + "s"


def resource_name(entity: str) -> str:
    """``Library Member`` → ``library_members`` (URL segment); ``Book`` → ``books``."""
    words = _words(entity) or ["item"]
    return "_".join([*words[:-1], _plural(words[-1])])


def schema_name(entity: str) -> str:
    return "".join(w.capitalize() for w in _words(entity)) or "Item"


def _mentions(description: str, entity: str) -> bool:
    words = _words(entity)
    if not words:
        return False
    text = " ".join(_words(description))
    singular = " ".join(words)
    plural = " ".join([*words[:-1], _plural(words[-1])])
    return re.search(rf"\b({re.escape(singular)}|{re.escape(plural)})\b", text) is not None


def _attribute_schema(attribute: Mapping[str, Any]) -> dict[str, Any]:
    wording = f"{attribute.get('data_type') or ''} {attribute.get('name') or ''}"
    for pattern, schema in _TYPES:
        if pattern.search(wording):
            return dict(schema)
    return {"type": "string"}


def _error(description: str) -> dict[str, Any]:
    return {"description": description, "content": {"application/json": {"schema": {"$ref": ERROR_REF}}}}


def _json(schema: dict[str, Any], description: str) -> dict[str, Any]:
    return {"description": description, "content": {"application/json": {"schema": schema}}}


def crud_baseline(
    *,
    title: str,
    entities: Sequence[Mapping[str, Any]],
    requirements: Sequence[Mapping[str, Any]],
    in_scope: Iterable[str],
    stack: Mapping[str, str] = DEFAULT_STACK,
) -> Contract:
    scope = set(in_scope)
    described = [(str(r["requirement_id"]), str(r.get("description", ""))) for r in requirements]
    described = [(k, d) for k, d in described if k in scope]
    schemas: dict[str, Any] = {
        "Error": {
            "type": "object",
            "additionalProperties": False,
            "required": ["code", "message"],
            "properties": {"code": {"type": "string"}, "message": {"type": "string"}},
        }
    }
    paths: dict[str, Any] = {
        HEALTH_PATH: {
            "get": {
                "operationId": "health",
                "summary": "Liveness check of the generated backend",
                "x-platform-endpoint": True,
                "x-requirement-ids": [],
                "responses": {"200": {"description": "The backend is running"}},
            }
        }
    }
    exposed: list[str] = []
    not_exposed: list[str] = []
    mapped: set[str] = set()
    seen: set[str] = set()
    for entity in entities:
        name = str(entity.get("name", "")).strip()
        resource, schema = resource_name(name), schema_name(name)
        if not name or resource in seen:
            continue
        seen.add(resource)
        keys = sorted(k for k, d in described if _mentions(d, name))
        if not keys:
            not_exposed.append(name)
            continue
        exposed.append(name)
        mapped |= set(keys)
        props: dict[str, Any] = {}
        required: list[str] = []
        for attribute in entity.get("attributes", []) or []:
            prop = "_".join(_words(str(attribute.get("name", "")))) or None
            if prop is None or prop == "id" or prop in props:
                continue
            props[prop] = _attribute_schema(attribute)
            if attribute.get("required"):
                required.append(prop)
        create: dict[str, Any] = {"type": "object", "additionalProperties": False, "properties": props}
        if required:
            create["required"] = required
        schemas[f"{schema}Create"] = create
        schemas[schema] = {
            "type": "object",
            "additionalProperties": False,
            "required": ["id", *required],
            "properties": {"id": {"type": "integer"}, **props},
        }
        ref = {"$ref": f"#/components/schemas/{schema}"}
        body = {
            "required": True,
            "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema}Create"}}},
        }
        common = {"x-requirement-ids": keys, "tags": [resource]}
        paths[f"/api/{resource}"] = {
            "get": {"operationId": f"list_{resource}", "summary": f"List {name} records", **common,
                    "responses": {"200": _json({"type": "array", "items": ref}, f"{name} records"),
                                  "500": _error("Unexpected error")}},
            "post": {"operationId": f"create_{resource}", "summary": f"Create a {name}", **common,
                     "requestBody": body,
                     "responses": {"201": _json(ref, f"The created {name}"),
                                   "422": _error("The input is not valid"),
                                   "500": _error("Unexpected error")}},
        }  # fmt: skip
        paths[f"/api/{resource}/{{id}}"] = {
            "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
            "get": {"operationId": f"get_{resource}", "summary": f"Read one {name}", **common,
                    "responses": {"200": _json(ref, f"The {name}"), "404": _error("Not found")}},
            "put": {"operationId": f"update_{resource}", "summary": f"Update a {name}", **common,
                    "requestBody": body,
                    "responses": {"200": _json(ref, f"The updated {name}"), "404": _error("Not found"),
                                  "422": _error("The input is not valid")}},
            "delete": {"operationId": f"delete_{resource}", "summary": f"Delete a {name}", **common,
                       "responses": {"204": {"description": "Deleted"}, "404": _error("Not found")}},
        }  # fmt: skip
    document = {
        "openapi": OPENAPI_VERSION,
        "info": {"title": title[:200] or "Generated application", "version": "1.0.0"},
        "paths": paths,
        "components": {"schemas": schemas},
    }
    unmapped = tuple(sorted(k for k, _ in described if k not in mapped))
    return Contract(document, tuple(exposed), tuple(not_exposed), unmapped, dict(stack))


# ------------------------------------------------------------------------------------------ validators


def openapi_problems(document: Mapping[str, Any]) -> list[str]:
    """Structural validity against the OpenAPI 3.1 specification (``openapi-spec-validator``)."""
    from openapi_spec_validator import OpenAPIV31SpecValidator  # noqa: PLC0415 - heavy import

    try:
        errors = list(OpenAPIV31SpecValidator(dict(document)).iter_errors())
    except Exception as exc:  # a malformed document must fail closed, never crash the run
        return [f"openapi: the document could not be read ({type(exc).__name__})"]
    return [f"openapi: {e.message}"[:300] for e in errors][:20]


def _operations(document: Mapping[str, Any]) -> Iterable[tuple[str, str, Mapping[str, Any]]]:
    for path, item in (document.get("paths") or {}).items():
        for method, op in item.items():
            if method in {"get", "post", "put", "patch", "delete"} and isinstance(op, Mapping):
                yield path, method, op


def mapping_problems(document: Mapping[str, Any], in_scope: Iterable[str]) -> list[str]:
    scope = set(in_scope)
    problems = []
    for path, method, op in _operations(document):
        keys = op.get("x-requirement-ids")
        if op.get("x-platform-endpoint"):
            if path != HEALTH_PATH:
                problems.append(f"{method.upper()} {path}: only {HEALTH_PATH} may be a platform endpoint")
            continue
        if not isinstance(keys, list) or not keys:
            problems.append(f"{method.upper()} {path}: no x-requirement-ids")
            continue
        unknown = sorted(set(map(str, keys)) - scope)
        if unknown:
            problems.append(f"{method.upper()} {path}: not in the approved scope: {', '.join(unknown)}")
    return problems


def error_format_problems(document: Mapping[str, Any]) -> list[str]:
    problems = []
    for path, method, op in _operations(document):
        for code, response in (op.get("responses") or {}).items():
            if str(code)[0] in {"4", "5"}:
                schema = (((response or {}).get("content") or {}).get("application/json") or {}).get("schema")
                if not isinstance(schema, Mapping) or schema.get("$ref") != ERROR_REF:
                    problems.append(f"{method.upper()} {path} {code}: error responses must use {ERROR_REF}")
    return problems


def stack_problems(stack: Mapping[str, str], approved: Mapping[str, Iterable[str]]) -> list[str]:
    """Stack drift: every layer uses a catalog-supported choice and, when the spec chose, that choice."""
    problems = []
    for layer, choice in stack.items():
        if choice not in SUPPORTED_STACK.get(layer, frozenset()):
            problems.append(f"{layer}: '{choice}' is not in the supported MVP stack")
        chosen = set(approved.get(layer, ()))
        if chosen and choice not in chosen:
            problems.append(
                f"{layer}: '{choice}' differs from the approved choice ({', '.join(sorted(chosen))})"
            )
    missing = sorted(set(SUPPORTED_STACK) - set(stack))
    problems += [f"{layer}: no stack choice" for layer in missing]
    return problems


def folder_problems(folders: Iterable[str], allowed: Iterable[str]) -> list[str]:
    roots = tuple(a.rstrip("/") + "/" for a in allowed)
    return [f"folder '{f}' is outside the template's write scopes" for f in folders
            if not (f.rstrip("/") + "/").startswith(roots)]  # fmt: skip


def contract_problems(
    contract: Contract, *, in_scope: Iterable[str], approved_stack: Mapping[str, Iterable[str]]
) -> list[str]:
    scope = tuple(in_scope)
    return [
        *openapi_problems(contract.document),
        *mapping_problems(contract.document, scope),
        *error_format_problems(contract.document),
        *stack_problems(contract.stack, approved_stack),
    ]


# ------------------------------------------------------------------------------------------ rendering

SECURITY_CHECKLIST = (
    "Input validated by schema on every endpoint (Pydantic models generated from this contract).",
    "Errors use one format (`Error`: code, message) and never include stack traces or secrets.",
    "Database access only through the ORM with bound parameters (no string-built SQL).",
    "Configuration (including `DATABASE_URL`) comes from environment variables; no secrets in code.",
    "CORS limited to the frontend's origin; no wildcard credentials.",
    "Generated code runs and is tested only in the platform sandbox (no network, resource limits).",
)


def render_architecture(
    contract: Contract,
    *,
    spec_version: int,
    spec_checksum: str,
    contract_checksum: str,
    folders: Sequence[str],
    requirement_text: Mapping[str, str],
) -> str:
    lines = [
        "# Architecture",
        "",
        "Generated by the Architecture & Contract service from approved specification version",
        f"{spec_version} (`{spec_checksum[:16]}…`). The API contract `generated/contracts/openapi.json`",
        f"(SHA-256 `{contract_checksum}`) is frozen: no agent can change it.",
        "Nothing here has been built or tested yet.",
        "",
        "## Stack",
        "",
        *[f"- {layer}: `{choice}`" for layer, choice in sorted(contract.stack.items())],
        "",
        "## Folder plan",
        "",
        *[f"- `{f}`" for f in folders],
        "",
        "## Data flow",
        "",
        "Browser UI → HTTP JSON calls to the FastAPI backend (paths below) → SQLAlchemy ORM → SQLite file.",
        "",
        "## Endpoints and requirements",
        "",
        "| Method | Path | Requirements |",
        "|---|---|---|",
    ]
    for path, method, op in _operations(contract.document):
        keys = ", ".join(op.get("x-requirement-ids") or []) or "(platform)"
        lines.append(f"| {method.upper()} | `{path}` | {keys} |")
    lines += ["", "## Entities", ""]
    lines += [f"- {e}: exposed as a REST resource" for e in contract.exposed] or ["- None exposed."]
    lines += [f"- {e}: not exposed (no in-scope requirement mentions it)" for e in contract.not_exposed]
    lines += ["", "## In-scope requirements without an endpoint", ""]
    lines += [f"- {k}: {requirement_text.get(k, '')}"[:300] for k in contract.unmapped_requirements] or [
        "- None."
    ]
    lines += ["", "## Security checklist", "", *[f"- [ ] {item}" for item in SECURITY_CHECKLIST]]
    lines += [
        "",
        "## Decisions",
        "",
        "- ADR-T1: REST + JSON over HTTP, one resource per exposed entity, integer identifiers (template).",
        "- ADR-T2: one error format for every failure response (`Error`).",
        "- ADR-T3: the stack is limited to the Capability Catalog's MVP set and the approved choices.",
        "",
    ]
    return "\n".join(lines)
