"""Write the BRD Analyst name-check evaluation dataset (KI-066; HC-09).

    uv run python scripts/build_verify_dataset.py

The analyst checks one extracted name per call (``verify_names``). Each case is exactly the material that
call sends (``_check_material``; a test pins this), and its expected answer says whether the name really is a
technology or a connected external system (``is_technology``). Forty names: the first 22 were used while the
prompt was designed, the 18 ``held-*`` names were written before the final prompt was first run on them. The
names are deliberately unlike any test fixture's sentence, so the evaluation measures the check, not one test.
"""

from __future__ import annotations

import json
from pathlib import Path

from devteam_agents.brd_analyst.behaviour import _check_material

ROOT = Path(__file__).resolve().parents[1]

# (case_id, name, excerpt, is_technology)
CASES: tuple[tuple[str, str, str, bool], ...] = (
    ("common-stack-1", "React 18", "Staff use a React 18 single-page screen to record loans.", True),
    ("common-stack-2", "FastAPI", "The service layer is written with FastAPI and exposes JSON.", True),
    ("common-stack-3", "SQLite", "All records are kept in one SQLite file on the office server.", True),
    ("unusual-stack-1", "Rust", "The pricing engine must be implemented in Rust for speed.", True),
    ("unusual-stack-2", "CockroachDB", "Orders are stored in a CockroachDB cluster across regions.", True),
    (
        "unusual-stack-3",
        "Harbour-12 discount clause",
        "The Harbour-12 discount clause gives members ten percent off on Tuesdays.",
        False,
    ),
    (
        "rule-as-tech-1",
        "Silver renewal policy",
        "Under the Silver renewal policy a member may renew a loan twice.",
        False,
    ),
    (
        "rule-as-tech-2",
        "Kestrel-40 return rule",
        "Librarians check out reference books at the desk. The Kestrel-40 return rule "
        "says reference books go back within four hours. Members see their loans on the account page.",
        False,
    ),
    ("rule-as-tech-3", "PostgreSQL", "Data must live in PostgreSQL 16 managed by the IT team.", True),
    (
        "own-data-as-integration-1",
        "Member record",
        "Each member record holds a name, a card number and an email.",
        False,
    ),
    ("own-data-as-integration-2", "Twilio", "Overdue reminders are sent as SMS through Twilio.", True),
    (
        "external-systems-1",
        "SAP",
        "The library charges fees for lost items. Invoices are posted nightly to the "
        "company's SAP finance system, which returns a payment status the next morning.",
        True,
    ),
    ("external-systems-2", "Stripe", "Customers pay late fees online by card through Stripe.", True),
    ("external-systems-3", "Late fee", "A late fee of 50 cents per day is charged for overdue items.", False),
    (
        "generic-database-wording-1",
        "SQL database",
        "The application stores everything in a SQL database.",
        True,
    ),
    (
        "generic-database-wording-2",
        "Branch manager",
        "The branch manager approves every write-off of a lost item.",
        False,
    ),
    (
        "auth-and-hosting-1",
        "Single sign-on",
        "Staff sign in with the council's single sign-on using Azure AD.",
        True,
    ),
    ("auth-and-hosting-2", "Azure", "The system is hosted on Microsoft Azure App Service.", True),
    (
        "auth-and-hosting-3",
        "Overdue notice",
        "An overdue notice is printed and posted to the member after 14 days.",
        False,
    ),
    ("low-code-and-language-1", "Power Apps", "The intake form is built in Microsoft Power Apps.", True),
    (
        "low-code-and-language-2",
        "SQL Server",
        "Reports read from the existing SQL Server 2019 warehouse.",
        True,
    ),
    ("low-code-and-language-3", "Python", "Batch jobs are scripts written in Python 3.12.", True),
    ("held-mongodb", "MongoDB", "Product listings are saved in MongoDB collections.", True),
    ("held-vue-3", "Vue 3", "The kiosk screens are built with Vue 3 components.", True),
    ("held-go", "Go", "The import service is a small program written in Go.", True),
    ("held-okta", "Okta", "Volunteers log in through Okta before they can edit shifts.", True),
    (
        "held-salesforce",
        "Salesforce",
        "New donors are copied into the charity's Salesforce CRM every evening.",
        True,
    ),
    ("held-sendgrid", "SendGrid", "Booking confirmations are emailed through SendGrid.", True),
    (
        "held-oracle-database",
        "Oracle database",
        "Archived permits must remain in the existing Oracle database.",
        True,
    ),
    ("held-kubernetes", "Kubernetes", "The containers run on the city's Kubernetes cluster.", True),
    (
        "held-atlas-hr-system",
        "Atlas HR system",
        "Staff leave is read from Atlas, the council's HR system, through its API.",
        True,
    ),
    ("held-firebase", "Firebase", "Push notifications reach the mobile app through Firebase.", True),
    (
        "held-bronze-loyalty-tier",
        "Bronze loyalty tier",
        "Customers in the Bronze loyalty tier earn one point per euro spent.",
        False,
    ),
    (
        "held-orion-9-refund-clause",
        "Orion-9 refund clause",
        "The Orion-9 refund clause allows refunds within 30 days for unopened goods.",
        False,
    ),
    (
        "held-grace-period",
        "Grace period",
        "A grace period of three days applies before a booking is cancelled.",
        False,
    ),
    (
        "held-shift-roster",
        "Shift roster",
        "Each shift roster lists the volunteer, the date and the station.",
        False,
    ),
    (
        "held-warehouse-supervisor",
        "Warehouse supervisor",
        "The warehouse supervisor signs off every stock adjustment.",
        False,
    ),
    (
        "held-weekend-surcharge",
        "Weekend surcharge",
        "A weekend surcharge of 15 percent is added to Saturday bookings.",
        False,
    ),
    (
        "held-permit-application-form",
        "Permit application form",
        "Applicants fill in the permit application form and attach a site plan.",
        False,
    ),
    (
        "held-data-retention-policy",
        "Data retention policy",
        "Under the data retention policy, closed cases are deleted after seven years.",
        False,
    ),
)


def main() -> int:
    datasets = ROOT / "evals" / "datasets" / "brd_analyst" / "verify"
    expected = ROOT / "evals" / "expected" / "brd_analyst" / "verify"
    for folder in (datasets, expected):
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.json"):
            old.unlink()
    for case_id, name, excerpt, is_technology in CASES:
        case = {
            "case_id": case_id,
            "operation_id": "brd_analyst.verify_names",
            "slot": "instruct",
            "output_schema": "NameKindDraft",
            "data_label": "candidate_name",
            "data": _check_material(name, excerpt),
            "description": f"{name}: {'technology or system' if is_technology else 'not a technology'}",
        }
        for folder, body in ((datasets, case), (expected, {"is_technology": is_technology})):
            (folder / f"{case_id}.json").write_text(
                json.dumps(body, indent=2) + "\n", encoding="utf-8", newline="\n"
            )
    print(f"wrote {len(CASES)} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
