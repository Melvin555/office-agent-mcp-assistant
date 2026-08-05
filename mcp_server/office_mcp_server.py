"""Tiny MCP-style server for office tools.

This file intentionally keeps the protocol simple and readable:
the client sends one JSON object per line to stdin, and the server writes one
JSON object per line to stdout. That mirrors the request/response shape of MCP
without hiding the idea behind a large framework.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


def _load_json(name: str) -> Any:
    with (DATA_DIR / name).open("r", encoding="utf-8") as file:
        return json.load(file)


def list_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "lookup_employee",
            "description": "Find an employee by name and return role, team, manager, and skills.",
        },
        {
            "name": "get_team_workload",
            "description": "Return current workload by person so agents can avoid over-assigning work.",
        },
        {
            "name": "find_calendar_slots",
            "description": "Return shared calendar windows for follow-up meetings.",
        },
        {
            "name": "create_ticket_draft",
            "description": "Create a draft office ticket from an action item.",
        },
        {
            "name": "save_email_draft",
            "description": "Save a follow-up email draft and return its draft id.",
        },
    ]


def lookup_employee(name: str) -> dict[str, Any]:
    directory = _load_json("employees.json")
    normalized = name.strip().lower()
    for employee in directory:
        if employee["name"].lower() == normalized:
            return employee
    return {
        "name": name,
        "role": "Unknown",
        "team": "Unknown",
        "manager": "Unknown",
        "skills": [],
    }


def get_team_workload() -> dict[str, Any]:
    return {"workload": _load_json("workload.json")}


def find_calendar_slots(attendees: list[str] | None = None) -> dict[str, Any]:
    slots = _load_json("calendar_slots.json")
    attendee_set = {name.lower() for name in attendees or []}
    if not attendee_set:
        return {"slots": slots}

    matching = []
    for slot in slots:
        available = {name.lower() for name in slot["available_people"]}
        if attendee_set.issubset(available):
            matching.append(slot)
    return {"slots": matching}


def create_ticket_draft(title: str, owner: str, priority: str, due_date: str, details: str) -> dict[str, Any]:
    ticket_id = f"DRAFT-{abs(hash((title, owner, due_date))) % 10000:04d}"
    return {
        "ticket_id": ticket_id,
        "title": title,
        "owner": owner,
        "priority": priority,
        "due_date": due_date,
        "details": details,
        "status": "draft",
    }


def save_email_draft(to: list[str], subject: str, body: str) -> dict[str, Any]:
    draft_id = f"EMAIL-{abs(hash((subject, body))) % 10000:04d}"
    return {
        "draft_id": draft_id,
        "to": to,
        "subject": subject,
        "body": body,
        "status": "saved_draft",
    }


TOOLS = {
    "tools/list": lambda **_: {"tools": list_tools()},
    "lookup_employee": lookup_employee,
    "get_team_workload": lambda **_: get_team_workload(),
    "find_calendar_slots": find_calendar_slots,
    "create_ticket_draft": create_ticket_draft,
    "save_email_draft": save_email_draft,
}


def handle_request(request: dict[str, Any]) -> dict[str, Any]:
    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method not in TOOLS:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Unknown method: {method}"},
        }

    try:
        result = TOOLS[method](**params)
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    except Exception as exc:  # pragma: no cover - defensive server boundary
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32000, "message": str(exc)},
        }


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        request = json.loads(line)
        response = handle_request(request)
        print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
